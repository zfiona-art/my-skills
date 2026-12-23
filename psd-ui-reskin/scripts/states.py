"""Classify source visibility gates and exercise functional states without saving toggles."""
import hashlib


def under(key, root):
    return key == root or key.startswith(root + "/")


def gates(layers, policy):
    hidden = {k for k, l in layers.items() if not l.visible and l.kind != "artboard"}
    if set(policy) - hidden or set(policy.values()) - {"functional", "archive"}:
        raise ValueError("hidden_states must map locally hidden layer IDs to functional or archive")
    archived = {k for k, value in policy.items() if value == "archive"}
    for k in hidden:
        if not any(under(k, a) for a in archived) and k not in policy:
            raise ValueError(f"{k}: classify this hidden state in hidden_states")
    functional = {k for k, value in policy.items() if value == "functional"}
    if any(under(k, a) for k in functional for a in archived):
        raise ValueError("Functional state cannot be inside an archived branch")
    return functional, archived


def snapshot(layer):
    changed = []
    current = layer
    while current.parent is not None:
        if not current.visible:
            changed.append(current)
            current.visible = True
        current = current.parent
    try:
        box = layer.bbox
        if box[2] <= box[0] or box[3] <= box[1]:
            raise ValueError(f"{layer.name}: empty functional state bounds")
        image = layer.composite(viewport=box, color=0, alpha=0, apply_icc=False).convert("RGBA")
        if not image.getchannel("A").getbbox():
            raise ValueError(f"{layer.name}: empty functional state rendering")
        h = hashlib.sha256(str(box).encode())
        h.update(image.tobytes())
        return h.hexdigest()
    finally:
        for item in reversed(changed):
            item.visible = False


def inspect_saved(doc, checks):
    for state in checks:
        layer = doc
        for i in state["path"].strip("/").split("/"):
            layer = layer[int(i)]
        if layer.visible or snapshot(layer) != state["appearance"] or layer.visible:
            raise ValueError(f"{state['source']}: hidden state failed read-back")
