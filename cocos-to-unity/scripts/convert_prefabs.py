#!/usr/bin/env python3
"""
Cocos Creator prefab -> Unity prefab converter.
Supports both single-file and batch conversion with configurable paths.
"""
import json
import os
import re
import random
import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from migration_support import load_config, preflight, quaternion, source_resources, unity_resources, resolve_resources, read_json, scalar_name

random.seed(42)


def gid():
    return random.randint(1000000000000000000, 9223372036854775806)


def yaml_string(value):
    """Quote arbitrary Cocos strings so names and multiline labels stay valid YAML."""
    return json.dumps("" if value is None else str(value), ensure_ascii=False)


def get_ref_idx(ref):
    if isinstance(ref, dict) and "__id__" in ref:
        return ref["__id__"]
    return None


# Unity built-in component GUIDs
GUID_IMAGE      = "fe87c0e1cc204ed48ad3b37840f39efc"
GUID_TEXT       = "5f7201a12d95ffc409449d95f23cf332"
GUID_BUTTON     = "4e29b1a8efbd4b44bb3f3716e73f07ff"
GUID_OUTLINE    = "e19747de3f5aca642ab2be37e372fb86"
GUID_INPUTFIELD = "d199490a83bb2b844b9695cbf13b01ef"
GUID_SLIDER     = "67db9e8f0e2ae9c40bc1e2b64352a6b4"
GUID_GRID       = "8a8695521f0d02e499659fee002a26c2"
GUID_VERTICAL   = "59f8146938fff824cb5fd77236b75775"
GUID_HORIZONTAL = "30649d3a9faa99c48a7b1166b86bf2a0"
GUID_SCROLLRECT = "1aa08ab6e0800fa44ae55d278d1423e3"
GUID_RECTMASK2D = "3312d7739989d2b4e91e6319e9a96d76"
GUID_FONT       = "1f61a3045ca384d658e06ced93fe9bc9"


def _format_border(left, bottom, right, top):
    return "{x: %g, y: %g, z: %g, w: %g}" % (left, bottom, right, top)


def _set_sprite_border_field(content, border):
    """Set the TextureImporter-level `spriteBorder` line (Single sprite mode)."""
    return re.sub(
        r'(spriteBorder:\s*)\{x: [^}]*\}',
        lambda m: m.group(1) + _format_border(*border),
        content,
        count=1,
    )


def parse_prefab(path):
    return read_json(path)


def convert_prefab(data, out_path, cocos_uuid_map=None, unity_guid_map=None, script_guid=None,
                   cocos_border_map=None, config=None, sprite_references=None,
                   unknown_components='error', diagnostics=None):
    config = load_config(config)
    local_diagnostics = diagnostics if diagnostics is not None else []
    root_idx = preflight(data, config, unknown_components, local_diagnostics)
    if diagnostics is None:
        for diagnostic in local_diagnostics:
            print('WARNING: ' + json.dumps(diagnostic, ensure_ascii=False), file=sys.stderr)
    cocos_uuid_map = cocos_uuid_map or {}
    unity_guid_map = unity_guid_map or {}
    GUID_IMAGE = config['component_guids'].get('Image', globals()['GUID_IMAGE'])
    GUID_TEXT = config['component_guids'].get('Text', globals()['GUID_TEXT'])
    GUID_BUTTON = config['component_guids'].get('Button', globals()['GUID_BUTTON'])
    GUID_OUTLINE = config['component_guids'].get('Outline', globals()['GUID_OUTLINE'])
    GUID_INPUTFIELD = config['component_guids'].get('InputField', globals()['GUID_INPUTFIELD'])
    GUID_SLIDER = config['component_guids'].get('Slider', globals()['GUID_SLIDER'])
    GUID_GRID = config['component_guids'].get('GridLayoutGroup', globals()['GUID_GRID'])
    GUID_VERTICAL = config['component_guids'].get('VerticalLayoutGroup', globals()['GUID_VERTICAL'])
    GUID_HORIZONTAL = config['component_guids'].get('HorizontalLayoutGroup', globals()['GUID_HORIZONTAL'])
    GUID_SCROLLRECT = config['component_guids'].get('ScrollRect', globals()['GUID_SCROLLRECT'])
    GUID_RECTMASK2D = config['component_guids'].get('RectMask2D', globals()['GUID_RECTMASK2D'])
    GUID_FONT = config['font'].get('guid', globals()['GUID_FONT'])
    node_infos = {}

    def get_sprite_reference(comp_item):
        sf = comp_item.get('_spriteFrame')
        if not sf:
            return None
        if not isinstance(sf, dict) or not isinstance(sf.get('__uuid__'), str):
            raise ValueError('Invalid SpriteFrame reference.')
        uuid = sf['__uuid__']
        if sprite_references is not None:
            if uuid not in sprite_references:
                raise ValueError('Unresolved Sprite UUID: ' + uuid)
            return sprite_references[uuid]
        # Compatibility for callers providing explicit in-memory Single-Sprite maps.
        filename = cocos_uuid_map.get(uuid)
        if filename not in unity_guid_map:
            raise ValueError('Unresolved Sprite UUID: ' + uuid)
        return {'guid':unity_guid_map[filename], 'file_id':21300000}

    def get_sprite_border(comp_item):
        sf = comp_item.get("_spriteFrame", {})
        if isinstance(sf, dict) and "__uuid__" in sf:
            border = (cocos_border_map or {}).get(sf["__uuid__"])
            if border and any(v != 0 for v in border):
                return border
        return None

    def assign_ids(node_idx, parent_trans_id=None):
        node = data[node_idx]
        go_id = gid()
        trans_id = gid()

        pos_x, pos_y, pos_z = 0, 0, 0
        scale_x, scale_y, scale_z = 1, 1, 1
        trs = node.get("_trs", {})
        if isinstance(trs, dict):
            arr = trs.get("array", [])
            if isinstance(arr, list):
                if len(arr) >= 3:
                    pos_x, pos_y, pos_z = arr[0], arr[1], arr[2]
                if len(arr) >= 10:
                    scale_x, scale_y, scale_z = arr[7], arr[8], arr[9]

        sz = node.get("_contentSize", {})
        if isinstance(sz, dict):
            w, h = sz.get("width", 100), sz.get("height", 100)
        else:
            w, h = 100, 100

        ap = node.get("_anchorPoint", {})
        if isinstance(ap, dict):
            ax, ay = ap.get("x", 0.5), ap.get("y", 0.5)
        else:
            ax, ay = 0.5, 0.5

        active = 1 if node.get("_active", True) else 0
        name = node.get("_name", "Node")

        opacity = node.get("_opacity", 255) / 255.0
        color_data = node.get("_color", {})
        if isinstance(color_data, dict):
            r = color_data.get("r", 255) / 255.0
            g = color_data.get("g", 255) / 255.0
            b = color_data.get("b", 255) / 255.0
            a = color_data.get("a", 255) / 255.0
        else:
            r = g = b = a = 1.0

        components = []
        needs_canvas_renderer = False

        def referenced_component_node(ref):
            component_idx = get_ref_idx(ref)
            if component_idx is None or not 0 <= component_idx < len(data):
                return None
            component = data[component_idx]
            if not isinstance(component, dict):
                return None
            return get_ref_idx(component.get("node"))

        def referenced_node(ref):
            node_idx = get_ref_idx(ref)
            if node_idx is None or not 0 <= node_idx < len(data):
                return None
            node = data[node_idx]
            return node_idx if isinstance(node, dict) and node.get("__type__") == "cc.Node" else None

        for cref in node.get("_components", []):
            cidx = get_ref_idx(cref)
            if cidx is None or cidx >= len(data):
                continue
            citem = data[cidx]
            ctype = config["component_aliases"].get(citem.get("__type__"), citem.get("__type__", ""))

            if ctype == "cc.Sprite":
                needs_canvas_renderer = True
                sprite_ref = get_sprite_reference(citem)
                sprite_frame = citem.get("_spriteFrame")
                sprite_border = get_sprite_border(citem)
                components.append({
                    "type": "Image",
                    "id": gid(),
                    "guid": sprite_ref["guid"] if sprite_ref else None,
                    "file_id": sprite_ref["file_id"] if sprite_ref else 0,
                    "has_sprite_frame": isinstance(sprite_frame, dict) and "__uuid__" in sprite_frame,
                    "sliced": sprite_border is not None,
                })
            elif ctype == "cc.Label" or ctype == "cc.RichText":
                needs_canvas_renderer = True
                text = citem.get("_string", "")
                font_size = citem.get("_fontSize", 28)
                line_height = citem.get("_lineHeight", font_size)
                h_align = citem.get("_N$horizontalAlign", 1)
                h_map = {0: 0, 1: 4, 2: 2}
                components.append({
                    "type": "Text",
                    "id": gid(),
                    "text": text,
                    "fontSize": font_size,
                    "lineHeight": line_height,
                    "alignment": h_map.get(h_align, 4),
                    "bestFit": True
                })
            elif ctype == "cc.LabelOutline":
                outline_color = citem.get("_color", {})
                outline_width = citem.get("_width", 1)
                components.append({
                    "type": "Outline",
                    "id": gid(),
                    "color": outline_color,
                    "width": outline_width
                })
            elif ctype == "cc.Button":
                components.append({
                    "type": "Button",
                    "id": gid()
                })
            elif ctype == "cc.Layout":
                layout_type = citem.get("_N$layoutType", 0)
                if layout_type == 0:
                    continue  # NONE preserves the source transforms without a LayoutGroup.
                components.append({
                    "type": "Layout",
                    "id": gid(),
                    "layoutType": layout_type,
                    "paddingLeft": citem.get("_N$paddingLeft", 0),
                    "paddingRight": citem.get("_N$paddingRight", 0),
                    "paddingTop": citem.get("_N$paddingTop", 0),
                    "paddingBottom": citem.get("_N$paddingBottom", 0),
                    "spacingX": citem.get("_N$spacingX", 0),
                    "spacingY": citem.get("_N$spacingY", 0),
                })
            elif ctype == "cc.ScrollView":
                content_node = referenced_node(citem.get("content") or citem.get("_N$content"))
                viewport_node = None
                if content_node is not None:
                    viewport_node = get_ref_idx(data[content_node].get("_parent"))
                components.append({
                    "type": "ScrollRect",
                    "id": gid(),
                    "content_node": content_node,
                    "viewport_node": viewport_node,
                    "horizontal": bool(citem.get("horizontal", False)),
                    "vertical": bool(citem.get("vertical", True)),
                })
            elif ctype == "cc.ProgressBar" or ctype == "cc.Slider":
                is_progress_bar = ctype == "cc.ProgressBar"
                mode = citem.get("_N$mode", citem.get("_N$direction", 0))
                reverse = bool(citem.get("_N$reverse", False))
                direction = (2 if mode == 1 else 0) + (1 if reverse else 0)
                components.append({
                    "type": "Slider",
                    "id": gid(),
                    "fill_node": referenced_component_node(citem.get("_N$barSprite")),
                    "handle_node": referenced_component_node(citem.get("_N$handle")),
                    "direction": direction,
                    "value": citem.get("_N$progress", 0),
                    "interactable": not is_progress_bar,
                })
            elif ctype == "cc.Mask":
                components.append({
                    "type": "RectMask2D",
                    "id": gid()
                })
            elif ctype == "cc.EditBox":
                components.append({
                    "type": "InputField",
                    "id": gid(),
                    "background_node": referenced_component_node(citem.get("_N$background")),
                    "text_node": referenced_component_node(citem.get("_N$textLabel")),
                    "placeholder_node": referenced_component_node(citem.get("_N$placeholderLabel")),
                    "character_limit": citem.get("maxLength", 0),
                })
            elif ctype == "cc.BlockInputEvents":
                components.append({
                    "type": "CanvasGroup",
                    "id": gid()
                })

        if parent_trans_id is None and script_guid:
            components.append({
                "type": "Script",
                "id": gid(),
                "guid": script_guid,
            })

        children = []
        for c in node.get("_children", []):
            cidx = get_ref_idx(c)
            if cidx is not None and 0 <= cidx < len(data):
                if isinstance(data[cidx], dict) and data[cidx].get("__type__") == "cc.Node":
                    children.append(cidx)

        node_infos[node_idx] = {
            "go_id": go_id,
            "trans_id": trans_id,
            "parent_trans_id": parent_trans_id,
            "name": name,
            "active": active,
            "pos": (pos_x, pos_y, pos_z),
            "scale": (scale_x, scale_y, scale_z),
            "rotation": quaternion(node),
            "size": (w, h),
            "anchor": (ax, ay),
            "color": (r, g, b, a * opacity),
            "components": components,
            "needs_canvas_renderer": needs_canvas_renderer,
            "children": children,
        }

        for cidx in children:
            assign_ids(cidx, trans_id)

    assign_ids(root_idx)

    slider_fill_nodes = {
        component["fill_node"]
        for info in node_infos.values()
        for component in info["components"]
        if component["type"] == "Slider" and component.get("fill_node") in node_infos
    }

    def get_child_content_size(node_idx):
        children = node_infos[node_idx]["children"]
        if children:
            first_child = children[0]
            if first_child < len(data):
                child_node = data[first_child]
                sz = child_node.get("_contentSize", {})
                if isinstance(sz, dict):
                    return (sz.get("width", 100), sz.get("height", 100))
        return (180, 243)

    def component_id(node_idx, component_type):
        if node_idx not in node_infos:
            return 0
        return next(
            (component["id"] for component in node_infos[node_idx]["components"]
             if component["type"] == component_type),
            0,
        )

    lines = []
    lines.append("%YAML 1.1")
    lines.append("%TAG !u! tag:unity3d.com,2011:")
    lines.append("")

    def write_node(node_idx):
        info = node_infos[node_idx]
        go_id = info["go_id"]
        trans_id = info["trans_id"]
        name = info["name"]
        active = info["active"]
        px, py, pz = info["pos"]
        sx, sy, sz = info["scale"]
        w, h = info["size"]
        ax, ay = info["anchor"]
        r, g, b, a = info["color"]
        parent_trans = info.get("parent_trans_id")
        needs_canvas = info["needs_canvas_renderer"]

        # A prefab root is positioned by its parent Canvas at runtime. Keeping
        # the Cocos canvas-space offset here would shift the entire Unity view.
        if parent_trans is None and config["root_position"] == "zero":
            px = py = pz = 0

        comp_ids = [str(trans_id)]

        canvas_id = None
        if needs_canvas:
            canvas_id = gid()
            comp_ids.append(str(canvas_id))

        for c in info["components"]:
            comp_ids.append(str(c["id"]))

        lines.append("--- !u!1 &" + str(go_id))
        lines.append("GameObject:")
        lines.append("  m_ObjectHideFlags: 0")
        lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
        lines.append("  m_PrefabInstance: {fileID: 0}")
        lines.append("  m_PrefabAsset: {fileID: 0}")
        lines.append("  serializedVersion: 6")
        lines.append("  m_Component:")
        for cid in comp_ids:
            lines.append("  - component: {fileID: " + cid + "}")
        lines.append("  m_Layer: 5")
        lines.append("  m_Name: " + yaml_string(name))
        lines.append("  m_TagString: Untagged")
        lines.append("  m_Icon: {fileID: 0}")
        lines.append("  m_NavMeshLayer: 0")
        lines.append("  m_StaticEditorFlags: 0")
        lines.append("  m_IsActive: " + str(active))
        lines.append("")

        lines.append("--- !u!224 &" + str(trans_id))
        lines.append("RectTransform:")
        lines.append("  m_ObjectHideFlags: 0")
        lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
        lines.append("  m_PrefabInstance: {fileID: 0}")
        lines.append("  m_PrefabAsset: {fileID: 0}")
        lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
        qx, qy, qz, qw = info["rotation"]
        lines.append("  m_LocalRotation: {x: %s, y: %s, z: %s, w: %s}" % (qx, qy, qz, qw))
        lines.append("  m_LocalPosition: {x: " + str(px) + ", y: " + str(py) + ", z: " + str(pz) + "}")
        lines.append("  m_LocalScale: {x: " + str(sx) + ", y: " + str(sy) + ", z: " + str(sz) + "}")
        lines.append("  m_ConstrainProportionsScale: 0")
        if info["children"]:
            lines.append("  m_Children:")
            for cidx in info["children"]:
                cinfo = node_infos[cidx]
                lines.append("  - {fileID: " + str(cinfo["trans_id"]) + "}")
        else:
            lines.append("  m_Children: []")
        if parent_trans is not None:
            lines.append("  m_Father: {fileID: " + str(parent_trans) + "}")
        else:
            lines.append("  m_Father: {fileID: 0}")
        lines.append("  m_RootOrder: 0")
        lines.append("  m_LocalEulerAnglesHint: {x: 0, y: 0, z: 0}")
        if node_idx in slider_fill_nodes:
            lines.append("  m_AnchorMin: {x: 0, y: 0}")
            lines.append("  m_AnchorMax: {x: 1, y: 1}")
            lines.append("  m_AnchoredPosition: {x: 0, y: 0}")
            lines.append("  m_SizeDelta: {x: -6, y: -6}")
        else:
            lines.append("  m_AnchorMin: {x: 0.5, y: 0.5}")
            lines.append("  m_AnchorMax: {x: 0.5, y: 0.5}")
            lines.append("  m_AnchoredPosition: {x: " + str(px) + ", y: " + str(py) + "}")
            lines.append("  m_SizeDelta: {x: " + str(w) + ", y: " + str(h) + "}")
        lines.append("  m_Pivot: {x: " + str(ax) + ", y: " + str(ay) + "}")
        lines.append("")

        if needs_canvas and canvas_id:
            lines.append("--- !u!222 &" + str(canvas_id))
            lines.append("CanvasRenderer:")
            lines.append("  m_ObjectHideFlags: 0")
            lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
            lines.append("  m_PrefabInstance: {fileID: 0}")
            lines.append("  m_PrefabAsset: {fileID: 0}")
            lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
            lines.append("  m_CullTransparentMesh: 1")
            lines.append("")

        for c in info["components"]:
            cid = c["id"]
            ct = c["type"]

            if ct == "Image":
                image_alpha = a if c.get("has_sprite_frame", False) else 0
                lines.append("--- !u!114 &" + str(cid))
                lines.append("MonoBehaviour:")
                lines.append("  m_ObjectHideFlags: 0")
                lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
                lines.append("  m_PrefabInstance: {fileID: 0}")
                lines.append("  m_PrefabAsset: {fileID: 0}")
                lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
                lines.append("  m_Enabled: 1")
                lines.append("  m_EditorHideFlags: 0")
                lines.append("  m_Script: {fileID: 11500000, guid: " + GUID_IMAGE + ", type: 3}")
                lines.append("  m_Name: ")
                lines.append("  m_EditorClassIdentifier: ")
                lines.append("  m_Material: {fileID: 0}")
                lines.append("  m_Color: {r: " + str(r) + ", g: " + str(g) + ", b: " + str(b) + ", a: " + str(image_alpha) + "}")
                lines.append("  m_RaycastTarget: 1")
                lines.append("  m_RaycastPadding: {x: 0, y: 0, z: 0, w: 0}")
                lines.append("  m_Maskable: 1")
                lines.append("  m_OnCullStateChanged:")
                lines.append("    m_PersistentCalls:")
                lines.append("      m_Calls: []")
                if c.get("guid"):
                    lines.append("  m_Sprite: {fileID: " + str(c["file_id"]) + ", guid: " + c["guid"] + ", type: 3}")
                else:
                    lines.append("  m_Sprite: {fileID: 0}")
                if node_idx in slider_fill_nodes:
                    image_type = "3"
                elif c.get("sliced"):
                    image_type = "1"
                else:
                    image_type = "0"
                lines.append("  m_Type: " + image_type)
                lines.append("  m_PreserveAspect: 0")
                lines.append("  m_FillCenter: 1")
                lines.append("  m_FillMethod: " + ("0" if node_idx in slider_fill_nodes else "4"))
                lines.append("  m_FillAmount: 1")
                lines.append("  m_FillClockwise: 1")
                lines.append("  m_FillOrigin: 0")
                lines.append("  m_UseSpriteMesh: 0")
                lines.append("  m_PixelsPerUnitMultiplier: 1")
                lines.append("")

            elif ct == "Text":
                lines.append("--- !u!114 &" + str(cid))
                lines.append("MonoBehaviour:")
                lines.append("  m_ObjectHideFlags: 0")
                lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
                lines.append("  m_PrefabInstance: {fileID: 0}")
                lines.append("  m_PrefabAsset: {fileID: 0}")
                lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
                lines.append("  m_Enabled: 1")
                lines.append("  m_EditorHideFlags: 0")
                lines.append("  m_Script: {fileID: 11500000, guid: " + GUID_TEXT + ", type: 3}")
                lines.append("  m_Name: ")
                lines.append("  m_EditorClassIdentifier: ")
                lines.append("  m_Material: {fileID: 0}")
                lines.append("  m_Color: {r: " + str(r) + ", g: " + str(g) + ", b: " + str(b) + ", a: " + str(a) + "}")
                lines.append("  m_RaycastTarget: 1")
                lines.append("  m_RaycastPadding: {x: 0, y: 0, z: 0, w: 0}")
                lines.append("  m_Maskable: 1")
                lines.append("  m_OnCullStateChanged:")
                lines.append("    m_PersistentCalls:")
                lines.append("      m_Calls: []")
                lines.append("  m_FontData:")
                lines.append("    m_Font: {fileID: " + str(config["font"].get("file_id", 12800000)) + ", guid: " + GUID_FONT + ", type: 3}")
                lines.append("    m_FontSize: " + str(c["fontSize"]))
                lines.append("    m_FontStyle: 0")
                lines.append("    m_BestFit: " + str(int(config["text"]["best_fit"])))
                lines.append("    m_MinSize: 1")
                lines.append("    m_MaxSize: " + str(c["fontSize"]))
                lines.append("    m_Alignment: " + str(c["alignment"]))
                lines.append("    m_AlignByGeometry: 0")
                lines.append("    m_RichText: " + str(int(config["text"]["rich_text"])))
                lines.append("    m_HorizontalOverflow: 0")
                lines.append("    m_VerticalOverflow: 0")
                lines.append("    m_LineSpacing: 1")
                lines.append("  m_Text: " + yaml_string(c["text"]))
                lines.append("")

            elif ct == "Outline":
                outline_color = c.get("color", {})
                if isinstance(outline_color, dict):
                    oc_r = outline_color.get("r", 0) / 255.0
                    oc_g = outline_color.get("g", 0) / 255.0
                    oc_b = outline_color.get("b", 0) / 255.0
                    oc_a = outline_color.get("a", 255) / 255.0
                else:
                    oc_r = oc_g = oc_b = 0.0
                    oc_a = 1.0

                lines.append("--- !u!114 &" + str(cid))
                lines.append("MonoBehaviour:")
                lines.append("  m_ObjectHideFlags: 0")
                lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
                lines.append("  m_PrefabInstance: {fileID: 0}")
                lines.append("  m_PrefabAsset: {fileID: 0}")
                lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
                lines.append("  m_Enabled: 1")
                lines.append("  m_EditorHideFlags: 0")
                lines.append("  m_Script: {fileID: 11500000, guid: " + GUID_OUTLINE + ", type: 3}")
                lines.append("  m_Name: ")
                lines.append("  m_EditorClassIdentifier: ")
                lines.append("  m_EffectColor: {r: " + str(oc_r) + ", g: " + str(oc_g) + ", b: " + str(oc_b) + ", a: " + str(oc_a) + "}")
                lines.append("  m_EffectDistance: {x: " + str(c.get("width", 1)) + ", y: " + str(c.get("width", 1)) + "}")
                lines.append("  m_UseGraphicAlpha: 1")
                lines.append("")

            elif ct == "Button":
                lines.append("--- !u!114 &" + str(cid))
                lines.append("MonoBehaviour:")
                lines.append("  m_ObjectHideFlags: 0")
                lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
                lines.append("  m_PrefabInstance: {fileID: 0}")
                lines.append("  m_PrefabAsset: {fileID: 0}")
                lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
                lines.append("  m_Enabled: 1")
                lines.append("  m_EditorHideFlags: 0")
                lines.append("  m_Script: {fileID: 11500000, guid: " + GUID_BUTTON + ", type: 3}")
                lines.append("  m_Name: ")
                lines.append("  m_EditorClassIdentifier: ")
                lines.append("  m_Navigation:")
                lines.append("    m_Mode: 3")
                lines.append("    m_WrapAround: 0")
                lines.append("    m_SelectOnUp: {fileID: 0}")
                lines.append("    m_SelectOnDown: {fileID: 0}")
                lines.append("    m_SelectOnLeft: {fileID: 0}")
                lines.append("    m_SelectOnRight: {fileID: 0}")
                lines.append("  m_Transition: 1")
                lines.append("  m_Colors:")
                lines.append("    m_NormalColor: {r: 1, g: 1, b: 1, a: 1}")
                lines.append("    m_HighlightedColor: {r: 0.96, g: 0.96, b: 0.96, a: 1}")
                lines.append("    m_PressedColor: {r: 0.78, g: 0.78, b: 0.78, a: 1}")
                lines.append("    m_SelectedColor: {r: 0.96, g: 0.96, b: 0.96, a: 1}")
                lines.append("    m_DisabledColor: {r: 0.78, g: 0.78, b: 0.78, a: 0.5}")
                lines.append("    m_ColorMultiplier: 1")
                lines.append("    m_FadeDuration: 0.1")
                lines.append("  m_SpriteState:")
                lines.append("    m_HighlightedSprite: {fileID: 0}")
                lines.append("    m_PressedSprite: {fileID: 0}")
                lines.append("    m_SelectedSprite: {fileID: 0}")
                lines.append("    m_DisabledSprite: {fileID: 0}")
                lines.append("  m_AnimationTriggers:")
                lines.append("    m_NormalTrigger: Normal")
                lines.append("    m_HighlightedTrigger: Highlighted")
                lines.append("    m_PressedTrigger: Pressed")
                lines.append("    m_SelectedTrigger: Selected")
                lines.append("    m_DisabledTrigger: Disabled")
                lines.append("  m_Interactable: 1")
                lines.append("  m_TargetGraphic: {fileID: 0}")
                lines.append("  m_OnClick:")
                lines.append("    m_PersistentCalls:")
                lines.append("      m_Calls: []")
                lines.append("")

            elif ct == "Slider":
                fill_node = c.get("fill_node")
                handle_node = c.get("handle_node")
                fill_id = node_infos[fill_node]["trans_id"] if fill_node in node_infos else 0
                handle_id = node_infos[handle_node]["trans_id"] if handle_node in node_infos else 0
                target_graphic_id = next(
                    (component["id"] for component in info["components"] if component["type"] == "Image"),
                    0,
                )
                lines.append("--- !u!114 &" + str(cid))
                lines.append("MonoBehaviour:")
                lines.append("  m_ObjectHideFlags: 0")
                lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
                lines.append("  m_PrefabInstance: {fileID: 0}")
                lines.append("  m_PrefabAsset: {fileID: 0}")
                lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
                lines.append("  m_Enabled: 1")
                lines.append("  m_EditorHideFlags: 0")
                lines.append("  m_Script: {fileID: 11500000, guid: " + GUID_SLIDER + ", type: 3}")
                lines.append("  m_Name: ")
                lines.append("  m_EditorClassIdentifier: ")
                lines.append("  m_Navigation:")
                lines.append("    m_Mode: 3")
                lines.append("    m_WrapAround: 0")
                lines.append("    m_SelectOnUp: {fileID: 0}")
                lines.append("    m_SelectOnDown: {fileID: 0}")
                lines.append("    m_SelectOnLeft: {fileID: 0}")
                lines.append("    m_SelectOnRight: {fileID: 0}")
                lines.append("  m_Transition: 1")
                lines.append("  m_Colors:")
                lines.append("    m_NormalColor: {r: 1, g: 1, b: 1, a: 1}")
                lines.append("    m_HighlightedColor: {r: 0.96, g: 0.96, b: 0.96, a: 1}")
                lines.append("    m_PressedColor: {r: 0.78, g: 0.78, b: 0.78, a: 1}")
                lines.append("    m_SelectedColor: {r: 0.96, g: 0.96, b: 0.96, a: 1}")
                lines.append("    m_DisabledColor: {r: 0.78, g: 0.78, b: 0.78, a: 0.5}")
                lines.append("    m_ColorMultiplier: 1")
                lines.append("    m_FadeDuration: 0.1")
                lines.append("  m_SpriteState:")
                lines.append("    m_HighlightedSprite: {fileID: 0}")
                lines.append("    m_PressedSprite: {fileID: 0}")
                lines.append("    m_SelectedSprite: {fileID: 0}")
                lines.append("    m_DisabledSprite: {fileID: 0}")
                lines.append("  m_AnimationTriggers:")
                lines.append("    m_NormalTrigger: Normal")
                lines.append("    m_HighlightedTrigger: Highlighted")
                lines.append("    m_PressedTrigger: Pressed")
                lines.append("    m_SelectedTrigger: Selected")
                lines.append("    m_DisabledTrigger: Disabled")
                lines.append("  m_Interactable: " + ("1" if c.get("interactable", True) else "0"))
                lines.append("  m_TargetGraphic: {fileID: " + str(target_graphic_id) + "}")
                lines.append("  m_FillRect: {fileID: " + str(fill_id) + "}")
                lines.append("  m_HandleRect: {fileID: " + str(handle_id) + "}")
                lines.append("  m_Direction: " + str(c.get("direction", 0)))
                lines.append("  m_MinValue: 0")
                lines.append("  m_MaxValue: 1")
                lines.append("  m_WholeNumbers: 0")
                lines.append("  m_Value: " + str(c.get("value", 0)))
                lines.append("  m_OnValueChanged:")
                lines.append("    m_PersistentCalls:")
                lines.append("      m_Calls: []")
                lines.append("")

            elif ct == "ScrollRect":
                content_id = node_infos[c["content_node"]]["trans_id"] if c.get("content_node") in node_infos else 0
                viewport_id = node_infos[c["viewport_node"]]["trans_id"] if c.get("viewport_node") in node_infos else 0
                lines.append("--- !u!114 &" + str(cid))
                lines.append("MonoBehaviour:")
                lines.append("  m_ObjectHideFlags: 0")
                lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
                lines.append("  m_PrefabInstance: {fileID: 0}")
                lines.append("  m_PrefabAsset: {fileID: 0}")
                lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
                lines.append("  m_Enabled: 1")
                lines.append("  m_EditorHideFlags: 0")
                lines.append("  m_Script: {fileID: 11500000, guid: " + GUID_SCROLLRECT + ", type: 3}")
                lines.append("  m_Name: ")
                lines.append("  m_EditorClassIdentifier: ")
                lines.append("  m_Content: {fileID: " + str(content_id) + "}")
                lines.append("  m_Horizontal: " + ("1" if c.get("horizontal") else "0"))
                lines.append("  m_Vertical: " + ("1" if c.get("vertical") else "0"))
                lines.append("  m_MovementType: 1")
                lines.append("  m_Elasticity: 0.1")
                lines.append("  m_Inertia: 1")
                lines.append("  m_DecelerationRate: 0.135")
                lines.append("  m_ScrollSensitivity: 1")
                lines.append("  m_Viewport: {fileID: " + str(viewport_id) + "}")
                lines.append("  m_HorizontalScrollbar: {fileID: 0}")
                lines.append("  m_VerticalScrollbar: {fileID: 0}")
                lines.append("  m_HorizontalScrollbarVisibility: 0")
                lines.append("  m_VerticalScrollbarVisibility: 0")
                lines.append("  m_HorizontalScrollbarSpacing: 0")
                lines.append("  m_VerticalScrollbarSpacing: 0")
                lines.append("  m_OnValueChanged:")
                lines.append("    m_PersistentCalls:")
                lines.append("      m_Calls: []")
                lines.append("")

            elif ct == "Layout":
                layout_type = c.get("layoutType", 0)
                if layout_type == 3:
                    cell_w, cell_h = get_child_content_size(node_idx)
                    layout_guid = GUID_GRID
                    lines.append("--- !u!114 &" + str(cid))
                    lines.append("MonoBehaviour:")
                    lines.append("  m_ObjectHideFlags: 0")
                    lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
                    lines.append("  m_PrefabInstance: {fileID: 0}")
                    lines.append("  m_PrefabAsset: {fileID: 0}")
                    lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
                    lines.append("  m_Enabled: 1")
                    lines.append("  m_EditorHideFlags: 0")
                    lines.append("  m_Script: {fileID: 11500000, guid: " + layout_guid + ", type: 3}")
                    lines.append("  m_Name: ")
                    lines.append("  m_EditorClassIdentifier: ")
                    lines.append("  m_Padding:")
                    lines.append("    m_Left: " + str(c.get("paddingLeft", 0)))
                    lines.append("    m_Right: " + str(c.get("paddingRight", 0)))
                    lines.append("    m_Top: " + str(c.get("paddingTop", 0)))
                    lines.append("    m_Bottom: " + str(c.get("paddingBottom", 0)))
                    lines.append("  m_ChildAlignment: 0")
                    lines.append("  m_StartCorner: 0")
                    lines.append("  m_StartAxis: 0")
                    lines.append("  m_CellSize: {x: " + str(cell_w) + ", y: " + str(cell_h) + "}")
                    lines.append("  m_Spacing: {x: " + str(c.get("spacingX", 0)) + ", y: " + str(c.get("spacingY", 0)) + "}")
                    lines.append("  m_Constraint: 0")
                    lines.append("  m_ConstraintCount: 2")
                    lines.append("")

                elif layout_type == 2:
                    layout_guid = GUID_VERTICAL
                    lines.append("--- !u!114 &" + str(cid))
                    lines.append("MonoBehaviour:")
                    lines.append("  m_ObjectHideFlags: 0")
                    lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
                    lines.append("  m_PrefabInstance: {fileID: 0}")
                    lines.append("  m_PrefabAsset: {fileID: 0}")
                    lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
                    lines.append("  m_Enabled: 1")
                    lines.append("  m_EditorHideFlags: 0")
                    lines.append("  m_Script: {fileID: 11500000, guid: " + layout_guid + ", type: 3}")
                    lines.append("  m_Name: ")
                    lines.append("  m_EditorClassIdentifier: ")
                    lines.append("  m_Padding:")
                    lines.append("    m_Left: " + str(c.get("paddingLeft", 0)))
                    lines.append("    m_Right: " + str(c.get("paddingRight", 0)))
                    lines.append("    m_Top: " + str(c.get("paddingTop", 0)))
                    lines.append("    m_Bottom: " + str(c.get("paddingBottom", 0)))
                    lines.append("  m_ChildAlignment: 0")
                    lines.append("  m_Spacing: " + str(c.get("spacingY", 0)))
                    lines.append("  m_ChildForceExpandWidth: 0")
                    lines.append("  m_ChildForceExpandHeight: 0")
                    lines.append("  m_ChildControlWidth: 0")
                    lines.append("  m_ChildControlHeight: 0")
                    lines.append("  m_ChildScaleWidth: 0")
                    lines.append("  m_ChildScaleHeight: 0")
                    lines.append("")

                else:
                    layout_guid = GUID_HORIZONTAL
                    lines.append("--- !u!114 &" + str(cid))
                    lines.append("MonoBehaviour:")
                    lines.append("  m_ObjectHideFlags: 0")
                    lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
                    lines.append("  m_PrefabInstance: {fileID: 0}")
                    lines.append("  m_PrefabAsset: {fileID: 0}")
                    lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
                    lines.append("  m_Enabled: 1")
                    lines.append("  m_EditorHideFlags: 0")
                    lines.append("  m_Script: {fileID: 11500000, guid: " + layout_guid + ", type: 3}")
                    lines.append("  m_Name: ")
                    lines.append("  m_EditorClassIdentifier: ")
                    lines.append("  m_Padding:")
                    lines.append("    m_Left: " + str(c.get("paddingLeft", 0)))
                    lines.append("    m_Right: " + str(c.get("paddingRight", 0)))
                    lines.append("    m_Top: " + str(c.get("paddingTop", 0)))
                    lines.append("    m_Bottom: " + str(c.get("paddingBottom", 0)))
                    lines.append("  m_ChildAlignment: 0")
                    lines.append("  m_Spacing: " + str(c.get("spacingX", 0)))
                    lines.append("  m_ChildForceExpandWidth: 0")
                    lines.append("  m_ChildForceExpandHeight: 0")
                    lines.append("  m_ChildControlWidth: 0")
                    lines.append("  m_ChildControlHeight: 0")
                    lines.append("  m_ChildScaleWidth: 0")
                    lines.append("  m_ChildScaleHeight: 0")
                    lines.append("")

            elif ct == "Script":
                lines.append("--- !u!114 &" + str(cid))
                lines.append("MonoBehaviour:")
                lines.append("  m_ObjectHideFlags: 0")
                lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
                lines.append("  m_PrefabInstance: {fileID: 0}")
                lines.append("  m_PrefabAsset: {fileID: 0}")
                lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
                lines.append("  m_Enabled: 1")
                lines.append("  m_EditorHideFlags: 0")
                lines.append("  m_Script: {fileID: 11500000, guid: " + c["guid"] + ", type: 3}")
                lines.append("  m_Name: ")
                lines.append("  m_EditorClassIdentifier: ")
                lines.append("")

            elif ct == "RectMask2D":
                lines.append("--- !u!114 &" + str(cid))
                lines.append("MonoBehaviour:")
                lines.append("  m_ObjectHideFlags: 0")
                lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
                lines.append("  m_PrefabInstance: {fileID: 0}")
                lines.append("  m_PrefabAsset: {fileID: 0}")
                lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
                lines.append("  m_Enabled: 1")
                lines.append("  m_EditorHideFlags: 0")
                lines.append("  m_Script: {fileID: 11500000, guid: " + GUID_RECTMASK2D + ", type: 3}")
                lines.append("  m_Name: ")
                lines.append("  m_EditorClassIdentifier: ")
                lines.append("  m_Padding: {x: 0, y: 0, z: 0, w: 0}")
                lines.append("  m_Softness: {x: 0, y: 0}")
                lines.append("")

            elif ct == "InputField":
                target_graphic_id = component_id(c.get("background_node"), "Image")
                text_component_id = component_id(c.get("text_node"), "Text")
                placeholder_id = component_id(c.get("placeholder_node"), "Text")
                lines.append("--- !u!114 &" + str(cid))
                lines.append("MonoBehaviour:")
                lines.append("  m_ObjectHideFlags: 0")
                lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
                lines.append("  m_PrefabInstance: {fileID: 0}")
                lines.append("  m_PrefabAsset: {fileID: 0}")
                lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
                lines.append("  m_Enabled: 1")
                lines.append("  m_EditorHideFlags: 0")
                lines.append("  m_Script: {fileID: 11500000, guid: " + GUID_INPUTFIELD + ", type: 3}")
                lines.append("  m_Name: ")
                lines.append("  m_EditorClassIdentifier: ")
                lines.append("  m_Interactable: 1")
                lines.append("  m_TargetGraphic: {fileID: " + str(target_graphic_id) + "}")
                lines.append("  m_TextComponent: {fileID: " + str(text_component_id) + "}")
                lines.append("  m_Placeholder: {fileID: " + str(placeholder_id) + "}")
                lines.append("  m_ContentType: 0")
                lines.append("  m_InputType: 0")
                lines.append("  m_CharacterValidation: 0")
                lines.append("  m_LineType: 0")
                lines.append("  m_CaretBlinkRate: 0.85")
                lines.append("  m_CaretWidth: 1")
                lines.append("  m_ReadOnly: 0")
                lines.append("  m_CharacterLimit: " + str(c.get("character_limit", 0)))
                lines.append("")

            elif ct == "CanvasGroup":
                lines.append("--- !u!225 &" + str(cid))
                lines.append("CanvasGroup:")
                lines.append("  m_ObjectHideFlags: 0")
                lines.append("  m_CorrespondingSourceObject: {fileID: 0}")
                lines.append("  m_PrefabInstance: {fileID: 0}")
                lines.append("  m_PrefabAsset: {fileID: 0}")
                lines.append("  m_GameObject: {fileID: " + str(go_id) + "}")
                lines.append("  m_Enabled: 1")
                lines.append("  m_Alpha: 1")
                lines.append("  m_Interactable: 1")
                lines.append("  m_BlocksRaycasts: 1")
                lines.append("  m_IgnoreParentGroups: 0")
                lines.append("")

        for cidx in info["children"]:
            write_node(cidx)

    write_node(root_idx)

    with open(out_path, 'w', encoding='utf-8') as f:
        f.write("\n".join(lines))

    return True


def find_script_guid(unity_scripts_dir, prefab_name):
    if not unity_scripts_dir:
        return None
    root = Path(unity_scripts_dir)
    if not root.is_dir():
        raise ValueError('Missing Unity scripts directory: ' + str(root))
    matches = []
    for meta in sorted(root.rglob('*.cs.meta')):
        source = Path(str(meta)[:-5])
        if source.is_file() and re.search(r'\bclass\s+' + re.escape(prefab_name) + r'\b', source.read_text(encoding='utf-8-sig')):
            match = re.search(r'(?m)^guid:\s*([0-9a-fA-F]{32})\s*$', meta.read_text(encoding='utf-8-sig'))
            if not match:
                raise ValueError('Invalid script GUID: ' + str(meta))
            matches.append(match.group(1))
    if len(matches) > 1:
        raise ValueError('Ambiguous Unity script class: ' + prefab_name)
    return matches[0] if matches else None


def _set_sprite_entry_border(content, name, border):
    lines = content.splitlines(keepends=True)
    current, entry_indent = None, None
    for index, line in enumerate(lines):
        marker = re.match(r'([ \t]*)- serializedVersion:', line)
        if marker:
            current = None; entry_indent = len(marker.group(1))
            continue
        if entry_indent is None: continue
        indent = len(line) - len(line.lstrip())
        if line.strip() and indent <= entry_indent:
            current = None; entry_indent = None
            continue
        if indent != entry_indent + 2: continue
        match = re.match(r'\s*name:\s*(.*?)\s*$', line)
        if match: current = scalar_name(match.group(1))
        if current == name and re.match(r'\s*border:', line):
            newline = '\r\n' if line.endswith('\r\n') else '\n' if line.endswith('\n') else ''
            prefix = re.match(r'(\s*border:\s*)', line).group(1)
            lines[index] = prefix + _format_border(*border) + newline
            return ''.join(lines)
    raise ValueError('Missing border field for Sprite entry: ' + str(name))


def border_writes(references, targets, skip=False):
    if skip:
        return {}
    content_by_meta, assignments = {}, {}
    for ref in references.values():
        if ref['border'] is None:
            continue
        key = (ref['guid'], ref['file_id'])
        if key in assignments and assignments[key] != ref['border']:
            raise ValueError('Conflicting source borders for target Sprite: ' + str(key))
        assignments[key] = ref['border']
        path = ref['meta']
        content = content_by_meta.get(path, targets[ref['path']]['text'])
        if ref['mode'] == 2:
            content = _set_sprite_entry_border(content, ref['sprite'], ref['border'])
        else:
            if not re.search(r'spriteBorder:\s*\{[^}]*\}', content):
                raise ValueError('Missing Single Sprite border field: ' + path)
            content = _set_sprite_border_field(content, ref['border'])
        content_by_meta[path] = content
    return {Path(p):content.encode('utf-8') for p, content in content_by_meta.items()
            if content.encode('utf-8') != next(t['text'].encode('utf-8') for t in targets.values() if t['meta']==p)}


def commit_writes(writes, expected):
    # Validate the entire plan before replacing anything. Roll back on an I/O failure.
    for path in writes:
        current = path.read_bytes() if path.exists() else None
        if current != expected[path]:
            raise ValueError('File changed during planning: ' + str(path))
    replaced = []
    try:
        for path, payload in writes.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            staging = None
            try:
                with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
                    staging = Path(handle.name)
                    handle.write(payload)
                os.replace(staging, path)
            finally:
                if staging is not None:
                    staging.unlink(missing_ok=True)
            replaced.append(path)
    except Exception:
        for path in reversed(replaced):
            if expected[path] is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(expected[path])
        raise


def run_conversion(input_path, output_path, cocos_sprite_dir, unity_textures_dir, *, batch=False,
                   prefix_module=False, unity_scripts_dir=None, skip_borders=False,
                   config=None, unknown_components='error', dry_run=False, overwrite=False,
                   report=None, pattern='*.prefab'):
    report = report if report is not None else {}
    report.clear()
    report.update({'status':'planning', 'source_format':'legacy-cc-node', 'diagnostics':[], 'outputs':[]})
    cfg = load_config(config)
    legacy_guids = {'Image':GUID_IMAGE,'Text':GUID_TEXT,'Button':GUID_BUTTON,'Outline':GUID_OUTLINE,
                    'InputField':GUID_INPUTFIELD,'Slider':GUID_SLIDER,'GridLayoutGroup':GUID_GRID,
                    'VerticalLayoutGroup':GUID_VERTICAL,'HorizontalLayoutGroup':GUID_HORIZONTAL,
                    'ScrollRect':GUID_SCROLLRECT,'RectMask2D':GUID_RECTMASK2D}
    cfg['component_guids'] = dict(legacy_guids, **cfg['component_guids'])
    cfg['font'] = dict({'guid':GUID_FONT,'file_id':12800000}, **cfg['font'])
    report['config'] = cfg
    source = Path(input_path).resolve()
    output = Path(output_path).resolve()
    if batch:
        if not source.is_dir():
            raise ValueError('Batch input must be a directory.')
        source_key = str(source).casefold()
        if str(output).casefold() == source_key or source_key in {str(p).casefold() for p in output.parents}:
            raise ValueError('Batch output must be outside the source prefab tree.')
        files = sorted(p for p in source.rglob(pattern) if p.is_file())
        if not files:
            raise ValueError('No prefab inputs found.')
        jobs = [(p, output / p.relative_to(source)) for p in files]
    else:
        if output.suffix.lower() != '.prefab':
            raise ValueError('Single output must use the .prefab extension.')
        if not source.is_file():
            raise ValueError('Single input must be a file.')
        jobs = [(source, output)]
    destinations = set()
    for src, dest in jobs:
        identity = str(dest).casefold()
        if identity in destinations:
            raise ValueError('Output path collision: ' + str(dest))
        destinations.add(identity)
        if dest == src or (dest.exists() and os.path.samefile(src, dest)):
            raise ValueError('Output must not replace the Cocos input.')
        if dest.exists() and not overwrite:
            raise ValueError('Output exists; use --overwrite explicitly: ' + str(dest))
        if dest.is_dir():
            raise ValueError('Output path is a directory: ' + str(dest))
    output_snapshots = {dest:dest.read_bytes() if dest.exists() else None for _,dest in jobs}
    # All source formats/graphs/components are checked before resource resolution or writes.
    prepared, used = [], set()
    for src, dest in jobs:
        data = parse_prefab(src)
        preflight(data, cfg, unknown_components, report['diagnostics'], src)
        for obj in data:
            if cfg['component_aliases'].get(obj.get('__type__'), obj.get('__type__')) == 'cc.Sprite':
                sf = obj.get('_spriteFrame')
                if sf:
                    if not isinstance(sf, dict) or not isinstance(sf.get('__uuid__'), str):
                        raise ValueError('Invalid SpriteFrame at ' + str(src))
                    used.add(sf['__uuid__'])
        prepared.append((src, dest, data))
    origins = source_resources(cocos_sprite_dir)
    targets = unity_resources(unity_textures_dir)
    references = resolve_resources(used, origins, targets, cfg, prefix_module, report['diagnostics'])
    report['resources'] = references
    writes = border_writes(references, targets, skip_borders)
    metadata_snapshots = {Path(t['meta']):t['text'].encode('utf-8') for t in targets.values()}
    expected = {p:metadata_snapshots[p] for p in writes}
    borders = {uuid:r['border'] for uuid,r in references.items() if r['border'] is not None}
    with tempfile.TemporaryDirectory(prefix='cocos-unity-render-') as tmp:
        for index, (src, dest, data) in enumerate(prepared):
            script_key = src.relative_to(source).as_posix() if batch else src.name
            script_guid = cfg['prefab_scripts'].get(script_key)
            if script_guid is None:
                script_guid = find_script_guid(unity_scripts_dir, src.stem)
            rendered = Path(tmp) / (str(index)+'.prefab')
            convert_prefab(data, rendered, script_guid=script_guid, cocos_border_map=borders,
                           config=cfg, sprite_references=references,
                           unknown_components=unknown_components, diagnostics=[])
            if dest in writes:
                raise ValueError('Prefab output conflicts with a texture metadata path.')
            expected[dest] = output_snapshots[dest]
            writes[dest] = rendered.read_bytes()
            report['outputs'].append({'source':str(src), 'output':str(dest)})
    report['lossy'] = any(x['kind']=='unknown_component' for x in report['diagnostics'])
    report['planned_texture_meta_updates'] = [str(p) for p in writes if str(p).endswith('.meta')]
    if not dry_run:
        commit_writes(writes, expected)
    report['status'] = 'checked' if dry_run else 'converted'
    return report


def convert_single(src_path, out_path, cocos_sprite_dir, unity_textures_dir,
                   prefix_module=False, unity_scripts_dir=None, skip_borders=False, **kwargs):
    run_conversion(src_path, out_path, cocos_sprite_dir, unity_textures_dir,
                   prefix_module=prefix_module, unity_scripts_dir=unity_scripts_dir,
                   skip_borders=skip_borders, **kwargs)
    return True


def convert_batch(cocos_prefab_dir, output_dir, cocos_sprite_dir, unity_textures_dir,
                  pattern='*.prefab', prefix_module=False, unity_scripts_dir=None,
                  skip_borders=False, **kwargs):
    result = run_conversion(cocos_prefab_dir, output_dir, cocos_sprite_dir, unity_textures_dir,
                            batch=True, prefix_module=prefix_module, unity_scripts_dir=unity_scripts_dir,
                            skip_borders=skip_borders, pattern=pattern, **kwargs)
    return len(result['outputs'])


def main():
    parser = argparse.ArgumentParser(description='Preflight and convert legacy Cocos JSON prefabs to Unity UGUI.')
    parser.add_argument('--input','-i',required=True)
    parser.add_argument('--output','-o',required=True)
    parser.add_argument('--cocos-sprites',required=True)
    parser.add_argument('--unity-textures',required=True)
    parser.add_argument('--batch','-b',action='store_true')
    parser.add_argument('--prefix-module',action='store_true')
    parser.add_argument('--unity-scripts')
    parser.add_argument('--skip-borders',action='store_true')
    parser.add_argument('--config',help='Project mapping JSON.')
    parser.add_argument('--unknown-components',choices=['error','warn'],default='error')
    parser.add_argument('--dry-run',action='store_true',help='Validate and render without changing prefabs or texture metadata.')
    parser.add_argument('--overwrite',action='store_true',help='Explicitly allow existing Unity prefab outputs to be replaced.')
    parser.add_argument('--report',help='Optional JSON report path; also available with --dry-run.')
    args = parser.parse_args()
    report = {}
    report_allowed = False
    try:
        if args.report:
            report_path = Path(args.report).resolve()
            protected = [Path(args.input).resolve(), Path(args.output).resolve(), Path(args.config).resolve() if args.config else None]
            if report_path in protected or report_path.suffix.lower() != '.json':
                raise ValueError('Report must be a distinct .json path.')
            if report_path.exists():
                raise ValueError('Report path already exists; choose a new report path.')
            ancestor = report_path.parent
            while not ancestor.exists():
                ancestor = ancestor.parent
            if not ancestor.is_dir():
                raise ValueError('Report parent must be a directory.')
            report_allowed = True
        run_conversion(args.input,args.output,args.cocos_sprites,args.unity_textures,
                       batch=args.batch,prefix_module=args.prefix_module,unity_scripts_dir=args.unity_scripts,
                       skip_borders=args.skip_borders,config=args.config,unknown_components=args.unknown_components,
                       dry_run=args.dry_run,overwrite=args.overwrite,report=report)
        code = 0
    except (ValueError, OSError, json.JSONDecodeError, RecursionError) as error:
        report.update({'status':'failed','error':str(error)})
        code = 1
    for diagnostic in report.get('diagnostics',[]):
        print(diagnostic.get('severity','warning').upper()+': '+json.dumps(diagnostic,ensure_ascii=False),file=sys.stderr)
    if report_allowed:
        created = False
        try:
            report_path.parent.mkdir(parents=True,exist_ok=True)
            with report_path.open('x',encoding='utf-8') as handle:
                created = True
                handle.write(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        except OSError as error:
            if created:
                try:
                    report_path.unlink(missing_ok=True)
                except OSError:
                    pass
            report['report_error'] = str(error)
            report.setdefault('error','Failed to save report: '+str(error))
            print('ERROR: failed to save report: '+str(error),file=sys.stderr)
            code = 1
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return code


if __name__=='__main__':
    sys.exit(main())
