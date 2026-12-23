"""Compose page-local artwork and retain native PSD objects at document coordinates."""
from PIL import Image
from psd_tools.api.layers import Group, PixelLayer
from psd_tools.constants import BlendMode


def boards(doc):
    return {f"/{i}": layer for i, layer in enumerate(doc) if layer.kind == "artboard"}


def insert_stack(parent, entries, board, key, source_layers, base, states=None):
    for entry in entries:
        if "source" in entry:
            ref = entry["source"]
            if not ref.startswith(key + "/"):
                raise ValueError(f"{ref}: reference belongs to a different artboard")
            layer = source_layers[ref].copy_to(parent)
        elif "layers" in entry:
            layer = Group.new(parent, entry["name"])
            layer.name = entry["name"]
            insert_stack(layer, entry["layers"], board, key, source_layers, base, states)
        else:
            with Image.open(base / entry["png"]) as image:
                x, y = entry["xy"]
                layer = PixelLayer.frompil(image.convert("RGBA"), parent, name=entry["name"],
                                           left=board.left + x, top=board.top + y)
            layer.name = entry["name"]  # also populate the Unicode name record
        if "visible" in entry:
            layer.visible = entry["visible"]
        if "state_of" in entry:
            ref = entry["state_of"]
            if states is None or ref in states or not ref.startswith(key + "/") or "source" in entry:
                raise ValueError(f"{ref}: expected unique redrawn state on the same artboard")
            states[ref] = layer
            layer.visible = False
        if "opacity" in entry:
            layer.opacity = entry["opacity"]
        if "blend" in entry:
            layer.blend_mode = BlendMode[entry["blend"]]


def redraw(doc, pages, theme, base, source_layers):
    states = {}
    targets = boards(doc)
    if not targets or pages.keys() != targets.keys():
        raise ValueError(f"Page map must cover input artboards exactly: {list(targets)}")
    for key, board in targets.items():
        archive = board.create_group(list(board), name="原稿备份")
        archive.name = "原稿备份"
        archive.visible = False
        active = Group.new(board, theme)
        active.name = theme
        insert_stack(active, pages[key], board, key, source_layers, base, states)
        if not len(active):
            raise ValueError(f"{key}: empty redraw")
    return states
