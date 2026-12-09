#!/usr/bin/env python3
"""Generate the component icons in tcp/Resources from assets/logo.png.

The source artwork can be any PNG; the component ships a 1024x1024 RGBA
logo.png and a 64x64 logo.svg that embeds it, matching the format 4D's
component tooling expects. Run this after editing assets/logo.png; the
publish workflow also regenerates the icons before packing, so a stale
Resources copy never fails the build.
"""
import argparse
import base64
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ICON_SIZE = 1024
SVG_SIZE = 64

SVG_TEMPLATE = """<?xml version="1.0" encoding="UTF-8" standalone="no" ?>
<svg xmlns="http://www.w3.org/2000/svg" height="{size}" viewport-fill-opacity="0" width="{size}" xmlns:xlink="http://www.w3.org/1999/xlink">

  <image height="{size}" width="{size}" x="0" xlink:href="data:image/png;base64,{data}" y="0"/>

</svg>
"""


def render(source):
    try:
        from PIL import Image
    except ImportError:
        raise ValueError("Pillow is required: python3 -m pip install pillow")
    if not source.is_file():
        raise ValueError("missing source logo: " + str(source))
    with Image.open(source) as image:
        image.load()
        icon = image.convert("RGBA")
        if icon.size != (ICON_SIZE, ICON_SIZE):
            icon = icon.resize((ICON_SIZE, ICON_SIZE), Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    icon.save(buffer, format="PNG", optimize=True)
    png = buffer.getvalue()
    svg = SVG_TEMPLATE.format(size=SVG_SIZE, data=base64.b64encode(png).decode("ascii"))
    return {"logo.png": png, "logo.svg": svg.encode("utf-8")}


def generate(root=ROOT, check=False):
    root = Path(root)
    resources = root / "tcp" / "Resources"
    outputs = render(root / "assets" / "logo.png")
    for name, content in outputs.items():
        path = resources / name
        if path.is_symlink():
            raise ValueError("icon destination must not be a symlink: " + str(path))
        if check:
            if not path.is_file() or path.read_bytes() != content:
                raise ValueError("icon is missing or stale: " + str(path))
        else:
            resources.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    return resources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true", help="verify Resources match assets without writing")
    args = parser.parse_args()
    try:
        generate(args.root, args.check)
    except (ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
