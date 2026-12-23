"""Blend aligned design and Unity frames at the Unity capture resolution."""
import argparse
from pathlib import Path

from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design", type=Path)
    parser.add_argument("capture", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.resolve() in {args.design.resolve(), args.capture.resolve()}:
        parser.error("Choose an output path distinct from both inputs.")
    with Image.open(args.design) as design, Image.open(args.capture) as capture:
        if design.width * capture.height != design.height * capture.width:
            parser.error("Canvas aspect ratios differ. Verify the artboard and crop.")
        reference = design.convert("RGBA").resize(capture.size, Image.Resampling.LANCZOS)
        Image.blend(reference, capture.convert("RGBA"), 0.5).save(args.output, "PNG")


if __name__ == "__main__":
    main()
