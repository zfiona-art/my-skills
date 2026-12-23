"""Read-back checks shared by both build modes."""
import hashlib
import json
from collections import Counter
from PIL import Image, ImageChops
from psd_tools import PSDImage
from psd_tools.constants import Resource
from psd_tools.api.utils import has_transparency
from states import inspect_saved
from pages import boards


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(layer):
    # Ordinary group bounds are derived from effectively visible descendants;
    # hiding the archive collapses those bounds. Compare every child instead.
    bounds = None if layer.kind == "group" else list(layer.bbox)
    record = [layer.kind, layer.name, bounds, layer.visible,
              layer.opacity, layer.blend_mode.name, layer.clipping]
    if layer.kind == "type":
        record += [layer.text, hashlib.sha256(layer._data.tobytes()).hexdigest()]
    return record


def tree(parent):
    return [[fields(layer), tree(layer) if layer.is_group() else []] for layer in parent]


def text_records(parent, inherited=True, prefix="", omit=()):
    for index, layer in enumerate(parent):
        key = f"{prefix}/{index}"
        if key in omit:
            continue
        visible = inherited and layer.visible
        if layer.kind == "type":
            yield json.dumps([fields(layer), visible], ensure_ascii=False)
        elif layer.is_group():
            yield from text_records(layer, visible, key, omit)


def compare_source(src, result, mode, targets, archived=()):
    require(src.size == result.size and src.color_mode == result.color_mode and
            src.depth == result.depth and src.channels == result.channels, "Document format changed")
    source_boards, output_boards = boards(src), boards(result)
    require(len(source_boards) == len(output_boards), "Artboard count changed")
    for old, new in zip(source_boards.values(), output_boards.values()):
        require(fields(old) == fields(new), f"{old.name}: artboard geometry/state changed")
    if mode == "pages":
        require(len(src) == len(result), "Root layer count changed")
        for index, (old, new) in enumerate(zip(src, result)):
            if old.kind != "artboard":
                require(fields(old) == fields(new) and
                        (not old.is_group() or tree(old) == tree(new)), "Non-artboard layer changed")
                continue
            require(len(new) == 2, f"{old.name}: expected backup and artwork")
            backup, active = new
            require(backup.is_group() and backup.name == "原稿备份" and not backup.visible
                    and active.is_group() and active.visible, f"{old.name}: group visibility")
            require(tree(old) == tree(backup), f"{old.name}: original layer tree changed")
            require(Counter(text_records(old, prefix=f"/{index}", omit=archived)) == Counter(text_records(active)),
                    f"{old.name}: active editable text or its visibility changed")
    else:
        def check_layers(before, after, prefix=""):
            pos = 0
            for i, original in enumerate(before):
                key = f"{prefix}/{i}"
                actual = after[pos]
                expected = fields(original)
                if key in targets:
                    expected[3] = False
                    inserted = after[pos + 1]
                    require(inserted.visible == original.visible and inserted.kind == "pixel" and inserted.bbox == original.bbox
                            and inserted.name == targets[key], f"{key}: replacement identity/position")
                    pos += 1
                require(fields(actual) == expected, f"{key}: original layer changed")
                if original.is_group():
                    check_layers(original, actual, key)
                pos += 1
            require(pos == len(after), f"{prefix}: unexpected layers")
        check_layers(src, result)


def render(doc):
    # Disjoint top-level artboards can be composited independently. For mixed
    # documents, render tiles in document order so inter-layer blending survives.
    pages = list(boards(doc).values())
    isolated = len(pages) == len(doc) and all(
        min(a.right, b.right) <= max(a.left, b.left) or min(a.bottom, b.bottom) <= max(a.top, b.top)
        for i, a in enumerate(pages) for b in pages[:i])
    canvas = Image.new("RGBA", doc.size, (255, 255, 255, 0))
    if isolated and pages:
        for page in pages:
            if page.is_visible():
                canvas.paste(page.composite(viewport=page.bbox, apply_icc=False), page.bbox[:2])
    else:
        for y in range(0, doc.height, 768):
            for x in range(0, doc.width, 768):
                box = (x, y, min(doc.width, x + 768), min(doc.height, y + 768))
                canvas.paste(doc.composite(viewport=box, ignore_preview=True, apply_icc=False), (x, y))
    if doc.channels == 3:
        return over(canvas, "white")
    return canvas


def over(image, color):
    rgba = image.convert("RGBA")
    bg = Image.new("RGB", rgba.size, color)
    bg.paste(rgba, mask=rgba.getchannel("A"))
    return bg


def png(image, path, doc):
    profile = doc.image_resources.get_data(Resource.ICC_PROFILE)
    image.save(path, icc_profile=profile)


def write_document(doc, image, path):
    doc._update_record()
    rgb = over(image, "white")
    channels = list(rgb.split())
    if doc.channels == 4:
        require(has_transparency(doc), "Fourth channel is not merged transparency")
        channels.append(image.getchannel("A"))
    doc._record.image_data.set_data([c.tobytes() for c in channels], doc._record.header)
    for resource in (Resource.THUMBNAIL_RESOURCE, Resource.THUMBNAIL_RESOURCE_PS4):
        if resource in doc.image_resources:
            del doc.image_resources[resource]
    with path.open("wb") as stream:
        doc._record.write(stream)


def difference(a, b):
    require(a.size == b.size, "Preview dimensions differ")
    diff = ImageChops.difference(a, b)
    return max(diff.getchannel(band).getextrema()[1] for band in diff.getbands())


def verify(source, folder):
    manifest = json.loads((folder / "manifest.json").read_text())
    src = PSDImage.open(source)
    result = PSDImage.open(folder / (folder.name + ".psd"))
    compare_source(src, result, manifest["mode"], manifest["targets"], manifest.get("archived", ()))
    require(tree(result) == manifest["tree"], "Saved layer tree differs from intended tree")
    require(src.image_resources.get_data(Resource.ICC_PROFILE) ==
            result.image_resources.get_data(Resource.ICC_PROFILE), "ICC profile changed")
    records = list(text_records(src))
    del src
    inspect_saved(result, manifest.get("states", []))
    fresh = render(result)
    profile = result.image_resources.get_data(Resource.ICC_PROFILE)
    with Image.open(folder / "preview.png") as preview:
        require(preview.info.get("icc_profile") == profile and preview.mode == fresh.mode and
                difference(fresh, preview) == 0, "Recomposited layers differ from PNG")
    embedded = result.topil(apply_icc=False)
    require(embedded is not None, "Missing embedded preview")
    require(difference(fresh.convert("RGBA").getchannel("A"),
                       embedded.convert("RGBA").getchannel("A")) == 0, "Embedded preview alpha differs")
    # PSD stores merged RGB over white. Unmatting 8-bit partial alpha rounds.
    errors = [difference(over(fresh, bg), over(embedded, bg)) for bg in ("black", "white")]
    require(max(errors) <= 2, f"Embedded preview color differs: {errors}")
    count = 0
    for key, board in boards(result).items():
        if board.is_visible():
            with Image.open(folder / f"board{key.replace('/', '-')}.png") as part:
                require(part.info.get("icc_profile") == profile and
                        difference(fresh.crop(board.bbox), part) == 0, f"{key}: page PNG differs")
            count += 1
    return dict(hidden_states_checked=len(manifest.get("states", [])), mode=manifest["mode"], artboards=len(boards(result)), page_previews=count,
                source_text_layers=len(records), saved_layers=sum(1 for _ in result.descendants()),
                png_channel_max_error=0, embedded_channel_max_error=max(errors))
