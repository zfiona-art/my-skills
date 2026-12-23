# /// script
# requires-python = ">=3.11,<3.15"
# dependencies = ["psd-tools[composite]==1.27.0"]
# ///
from states import gates, under, snapshot
from pages import boards, redraw
from checks import render, tree, png, write_document, verify
from delivery import publish, check_delivery
import argparse
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageColor, ImageOps
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer


def walk(parent, prefix=""):
    for index, layer in enumerate(parent):
        key = f"{prefix}/{index}"
        yield key, layer
        if layer.is_group():
            yield from walk(layer, key)


def inventory(doc):
    return [dict(id=k, name=l.name, kind=l.kind, bbox=l.bbox, visible=l.visible, effective_visible=l.is_visible())
            for k, l in walk(doc)]


def artwork(layer, spec, base):
    if isinstance(spec, str):
        file = base / spec
        with Image.open(file) as src:
            image = src.convert("RGBA")
        if image.size != layer.size:
            raise ValueError(f"{file}: expected {layer.size}, got {image.size}")
        return image
    src = layer.topil().convert("RGBA")
    colors = [ImageColor.getrgb(spec[k]) for k in ("shadow", "light")]
    image = ImageOps.colorize(ImageOps.grayscale(src), *colors).convert("RGBA")
    image.putalpha(src.getchannel("A"))
    return image


def apply_theme(doc, roles, styles, base, functional=(), archived=()):
    replacements = {}
    layers = dict(walk(doc))
    for role, keys in roles.items():
        for key in keys:
            layer = layers[key]
            style = styles[role]
            spec = style[key] if isinstance(style, dict) and key in style else style
            if any(under(key, a) for a in archived):
                raise ValueError(f"{key}: archived artwork cannot be a replacement target")
            hidden_target = any(under(key, f) for f in functional)
            if layer.kind not in {"pixel", "shape", "smartobject", "solidcolorfill"} or (not layer.is_visible() and not hidden_target) or layer.clipping:
                raise ValueError(f"{key} {layer.name}: expected a visible artwork layer outside a clipping stack")
            if not isinstance(spec, str) and re.search(r"icon|道具|图标", role + " " + layer.name, re.I):
                raise ValueError(f"{key}: draw a themed icon PNG instead of applying a palette")
            if not isinstance(spec, str) and (
                layer.kind != "pixel" or layer.has_mask() or layer.has_vector_mask() or len(layer.effects)
            ):
                raise ValueError(f"{key} {layer.name}: provide complete replacement PNG artwork")
            image = artwork(layer, spec, base)
            parent = layer.parent
            index = parent.index(layer)
            new = PixelLayer.frompil(image, parent, name=f"{role} · {layer.name}",
                                     top=layer.top, left=layer.left)
            new.name = f"{role} · {layer.name}"
            new.opacity, new.blend_mode = layer.opacity, layer.blend_mode
            parent.remove(new)
            parent.insert(index + 1, new)
            new.visible = layer.visible
            layer.visible = False
            replacements[key] = new
    return replacements


def batch(source, config, out):
    conf = json.loads(config.read_text(encoding="utf-8"))
    mode = conf.get("mode", "layers")
    if mode not in ("pages", "layers"):
        raise ValueError(f"Unknown build mode {mode}")
    roles, themes = conf.get("roles", {}), conf["themes"]
    keys = [k for group in roles.values() for k in group]
    if not themes or (mode == "layers" and (not roles or not all(roles.values()) or len(set(keys)) != len(keys))):
        raise ValueError("Provide nonempty roles and themes; map each target only once")
    out.mkdir(parents=True, exist_ok=True)
    for name, styles in themes.items():
        if not re.fullmatch(r"[\w-]+", name) or (mode == "layers" and set(styles) != set(roles)):
            raise ValueError(f"Invalid theme name or incomplete role coverage: {name}")
        if (out / name).exists():
            raise FileExistsError(out / name)
    for name, styles in themes.items():
        doc = PSDImage.open(source)
        if doc.color_mode.name != "RGB" or doc.depth != 8:
            raise ValueError("Use an 8-bit RGB working copy")
        if doc.channels not in (3, 4):
            raise ValueError("Expected RGB or RGB with merged transparency")
        original = dict(walk(doc))
        functional, archived = gates(original, conf.get("hidden_states", {}))
        originals = {k: snapshot(original[k]) for k in functional}
        targets = {}
        if mode == "pages":
            def check_sources(entries):
                for entry in entries:
                    ref = entry.get("source")
                    if ref and (any(under(ref, a) or under(a, ref) for a in archived)
                                or any(under(f, ref) for f in functional)):
                        raise ValueError(f"{ref}: split source reference around hidden states and archives")
                    check_sources(entry.get("layers", ()))
            for entries in styles.values():
                check_sources(entries)
            states = redraw(doc, styles, name, config.parent, original)
        else:
            targets = {key: f"{role} · {original[key].name}" for role, ids in roles.items() for key in ids}
            replacements = apply_theme(doc, roles, styles, config.parent, functional, archived)
            states = {k: replacements.get(k, original[k]) for k in functional
                      if any(under(target, k) for target in replacements)}
        if set(states) != functional:
            raise ValueError(f"Hidden functional states do not match redraws: {functional ^ set(states)}")
        paths = {id(l): k for k, l in walk(doc)}
        state_checks = []
        for key, layer in states.items():
            for ancestor in functional:
                if ancestor != key and under(key, ancestor) and not under(paths[id(layer)], paths[id(states[ancestor])]):
                    raise ValueError(f"{key}: hidden state lost its parent state {ancestor}")
            appearance = snapshot(layer)
            if layer.visible or appearance == originals[key]:
                raise ValueError(f"{key}: expected hidden state with changed artwork")
            state_checks.append(dict(source=key, path=paths[id(layer)], appearance=appearance))
        del original
        with TemporaryDirectory(dir=out) as temp:
            stage = Path(temp) / name
            stage.mkdir()
            manifest = dict(mode=mode, targets=targets, tree=tree(doc), states=state_checks, archived=sorted(archived))
            (stage / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
            preview = render(doc)
            png(preview, stage / "preview.png", doc)
            for key, board in boards(doc).items():
                if board.is_visible():
                    png(preview.crop(board.bbox), stage / f"board{key.replace('/', '-')}.png", doc)
            visible_keys = [key for key, board in boards(doc).items() if board.is_visible()]
            write_document(doc, preview, stage / f"{name}.psd")
            del doc, preview
            report = verify(source, stage)
            publish(stage, source, visible_keys, report, out / name)
            print(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("inspect")
    scan.add_argument("source", type=Path)
    build = commands.add_parser("build")
    for arg in ("source", "config", "out"):
        build.add_argument(arg, type=Path)
    validate = commands.add_parser("verify")
    validate.add_argument("source", type=Path)
    validate.add_argument("folder", type=Path)
    args = parser.parse_args()
    if args.command == "inspect":
        print(json.dumps(inventory(PSDImage.open(args.source)), ensure_ascii=False, indent=2))
    elif args.command == "verify":
        check = verify if (args.folder / "manifest.json").exists() else check_delivery
        print(json.dumps(check(args.source, args.folder), indent=2))
    else:
        batch(args.source, args.config, args.out)
