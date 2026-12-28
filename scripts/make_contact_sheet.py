#!/usr/bin/env python3
"""Create labeled contact sheets from reference slides or image assets."""

import argparse
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

SUPPORTED = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


def natural_key(path):
    return [int(part) if part.isdigit() else part.lower()
            for part in re.split(r"(\d+)", path.name)]


def load_font(font_path, size):
    candidates = [font_path] if font_path else []
    candidates += [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        if not candidate:
            continue
        try:
            return ImageFont.truetype(candidate, size)
        except (OSError, ValueError):
            pass
    return ImageFont.load_default()


def collect_images(input_dir, recursive):
    iterator = input_dir.rglob("*") if recursive else input_dir.iterdir()
    return sorted(
        [p for p in iterator if p.is_file() and p.suffix.lower() in SUPPORTED],
        key=natural_key,
    )


def save_image(image, output_path, quality):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.suffix.lower() in {".jpg", ".jpeg"}:
        image.save(output_path, quality=quality, optimize=True)
    else:
        image.save(output_path, optimize=True)


def make_sheet(files, output_path, args, font):
    thumb_w = args.width
    thumb_h = args.height or round(args.width * 9 / 16)
    label_h = args.label_height
    rows = math.ceil(len(files) / args.cols)
    sheet = Image.new(
        "RGB",
        (args.cols * thumb_w, rows * (thumb_h + label_h)),
        args.background,
    )
    draw = ImageDraw.Draw(sheet)

    for index, path in enumerate(files):
        x = (index % args.cols) * thumb_w
        y = (index // args.cols) * (thumb_h + label_h)
        with Image.open(path) as source:
            source = source.convert("RGB")
            thumb = ImageOps.contain(source, (thumb_w - 8, thumb_h - 8), Image.Resampling.LANCZOS)
        px = x + (thumb_w - thumb.width) // 2
        py = y + (thumb_h - thumb.height) // 2
        sheet.paste(thumb, (px, py))
        draw.rectangle((x, y, x + thumb_w - 1, y + thumb_h - 1), outline="#B8C7D9")
        label = path.name
        if len(label) > 42:
            label = label[:39] + "..."
        try:
            draw.text((x + 8, y + thumb_h + 5), label, font=font, fill="#163A64")
        except UnicodeEncodeError:
            draw.text((x + 8, y + thumb_h + 5), f"Image {index + 1:02d}", font=font, fill="#163A64")

    save_image(sheet, output_path, args.quality)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Directory containing images")
    parser.add_argument("--output", required=True, help="Output JPG or PNG path")
    parser.add_argument("--cols", type=int, default=3, help="Columns per sheet")
    parser.add_argument("--width", type=int, default=480, help="Thumbnail cell width")
    parser.add_argument("--height", type=int, default=0, help="Thumbnail cell height; default is 16:9")
    parser.add_argument("--label-height", type=int, default=32, help="Caption height in pixels")
    parser.add_argument("--per-sheet", type=int, default=15, help="Maximum images per sheet; 0 disables splitting")
    parser.add_argument("--recursive", action="store_true", help="Scan subdirectories")
    parser.add_argument("--font", help="Optional font file path for Chinese filenames")
    parser.add_argument("--background", default="#E8EEF6", help="Sheet background color")
    parser.add_argument("--quality", type=int, default=90, help="JPEG quality")
    args = parser.parse_args()

    if args.cols < 1 or args.width < 100:
        parser.error("--cols must be positive and --width must be at least 100")

    input_dir = Path(args.input).expanduser().resolve()
    if not input_dir.is_dir():
        parser.error(f"Input directory does not exist: {input_dir}")
    files = collect_images(input_dir, args.recursive)
    if not files:
        parser.error(f"No supported images found in: {input_dir}")

    output = Path(args.output).expanduser().resolve()
    font = load_font(args.font, max(14, args.label_height - 12))
    batch_size = args.per_sheet if args.per_sheet > 0 else len(files)
    batches = [files[i:i + batch_size] for i in range(0, len(files), batch_size)]
    outputs = []
    for index, batch in enumerate(batches, start=1):
        if len(batches) == 1:
            target = output
        else:
            target = output.with_name(f"{output.stem}_{index}{output.suffix}")
        make_sheet(batch, target, args, font)
        outputs.append(target)
        print(f"CREATED {target} ({len(batch)} images)")
    print(f"TOTAL {len(files)} images, {len(outputs)} sheet(s)")


if __name__ == "__main__":
    main()
