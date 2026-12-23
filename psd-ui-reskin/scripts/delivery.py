"""Publish an overview JPEG with a small verification receipt in a JPEG comment."""
import hashlib
import io
import json
from math import ceil, sqrt

from PIL import Image, ImageDraw


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def overview(stage, keys):
    files = [stage / f"board{k.replace('/', '-')}.png" for k in keys]
    files = files or [stage / "preview.png"]
    cols = ceil(sqrt(len(files)))
    cols = min(cols, 6)
    w, h = 300, 400
    sheet = Image.new("RGB", (cols*w, ceil(len(files)/cols)*h), "#eaeaea")
    pen = ImageDraw.Draw(sheet)
    for i, file in enumerate(files):
        with Image.open(file) as source:
            profile = source.info.get("icc_profile")
            image = source.convert("RGBA")
        image.thumbnail((w-16, h-32), Image.Resampling.LANCZOS)
        x, y = i % cols*w, i//cols*h
        sheet.paste(image, (x+(w-image.width)//2, y+8), image.getchannel("A"))
        pen.text((x+8, y+h-20), str(i+1), fill="#222222")
    encoded = io.BytesIO()
    sheet.save(encoded, format="JPEG", quality=93, subsampling=0, icc_profile=profile)
    return encoded.getvalue()


def publish(stage, source, keys, report, destination):
    psd = stage / (stage.name + ".psd")
    data = overview(stage, keys)
    receipt = json.dumps(dict(version=1, source=digest(source), psd=digest(psd),
                              jpeg=hashlib.sha256(data).hexdigest(), report=report)).encode()
    # JPEG COM length includes the two length bytes. Keep the picture itself unchanged.
    stamped = data[:2] + b"\xff\xfe" + (len(receipt)+2).to_bytes(2, "big") + receipt + data[2:]
    ready = stage.parent / "publish"
    ready.mkdir(exist_ok=True)
    target = ready / stage.name
    target.mkdir()
    (target / "总览.jpg").write_bytes(stamped)
    psd.rename(target / psd.name)
    check_delivery(source, target)
    target.rename(destination)


def check_delivery(source, folder):
    data = (folder / "总览.jpg").read_bytes()
    if data[:4] != b"\xff\xd8\xff\xfe":
        raise ValueError("Missing original overview verification receipt")
    end = 4 + int.from_bytes(data[4:6], "big")
    receipt = json.loads(data[6:end])
    if (receipt["version"] != 1 or digest(source) != receipt["source"]
            or digest(folder / (folder.name+".psd")) != receipt["psd"]
            or hashlib.sha256(data[:2]+data[end:]).hexdigest() != receipt["jpeg"]):
        raise ValueError("Source, PSD or overview differs from the verified build")
    with Image.open(io.BytesIO(data)) as jpeg:
        jpeg.load()
    return receipt["report"]
