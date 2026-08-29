"""Create low-resolution page contact sheets for visual QA of rendered PDFs."""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw


def build_sheet(page_paths: list[Path], output: Path, columns: int = 3) -> None:
    thumbs: list[Image.Image] = []
    for path in page_paths:
        image = Image.open(path).convert("RGB")
        image.thumbnail((360, 480), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (380, 520), "white")
        x = (380 - image.width) // 2
        canvas.paste(image, (x, 26))
        draw = ImageDraw.Draw(canvas)
        draw.text((10, 6), path.stem, fill="black")
        thumbs.append(canvas)
    rows = (len(thumbs) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * 380, rows * 520), "#d9dde3")
    for index, thumb in enumerate(thumbs):
        sheet.paste(thumb, ((index % columns) * 380, (index // columns) * 520))
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output, optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    for directory in sorted(p for p in args.root.iterdir() if p.is_dir()):
        pages = sorted(directory.glob("page-*.png"))
        if pages:
            build_sheet(pages, args.output / f"{directory.name}_contact.png")


if __name__ == "__main__":
    main()
