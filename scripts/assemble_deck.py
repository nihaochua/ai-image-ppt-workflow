#!/usr/bin/env python3
"""Assemble final full-page images into PNG pages, PPTX, HTML and an overview."""

import argparse
import base64
import html
import io
import json
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

SUPPORTED = {".png", ".jpg", ".jpeg", ".webp"}
PAGE_PATTERN = re.compile(r"^P(\d+)$", re.IGNORECASE)


def natural_key(path):
    return [int(part) if part.isdigit() else part.lower()
            for part in re.split(r"(\d+)", path.name)]


def load_manifest(path):
    if not path:
        return []
    manifest_path = Path(path).expanduser().resolve()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    pages = data.get("pages", [])
    if not isinstance(pages, list):
        raise ValueError("Manifest 'pages' must be a list")
    return pages


def resolve_pages(input_dir, manifest_pages):
    all_images = sorted(
        [p for p in input_dir.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED],
        key=natural_key,
    )
    if not all_images:
        raise ValueError(f"No supported images found in: {input_dir}")

    if manifest_pages:
        resolved = []
        for index, page in enumerate(manifest_pages, start=1):
            page_id = page.get("id", f"P{index:02d}")
            filename = page.get("image")
            candidates = []
            if filename:
                candidates.append(input_dir / filename)
            candidates.extend(input_dir / f"{page_id}{suffix}" for suffix in SUPPORTED)
            match = next((p for p in candidates if p.is_file()), None)
            if not match:
                raise ValueError(f"Missing final image for {page_id}: expected {filename or page_id + '.png'}")
            resolved.append((page_id, match, page))
        return resolved

    exact_pages = [p for p in all_images if PAGE_PATTERN.match(p.stem)]
    selected = exact_pages or all_images
    resolved = []
    for index, path in enumerate(selected, start=1):
        match = PAGE_PATTERN.match(path.stem)
        page_id = f"P{int(match.group(1)):02d}" if match else f"P{index:02d}"
        resolved.append((page_id, path, {"id": page_id, "title": path.stem, "notes": ""}))
    return resolved


def normalize_image(source_path, size):
    with Image.open(source_path) as source:
        source = source.convert("RGB")
        source_ratio = source.width / source.height
        target_ratio = size[0] / size[1]
        if abs(source_ratio - target_ratio) > 0.01:
            print(f"WARNING {source_path.name}: aspect ratio differs from target; center crop will be applied")
        return ImageOps.fit(source, size, Image.Resampling.LANCZOS, centering=(0.5, 0.5))


def make_overview(page_images, output_path, page_ids):
    thumb_w, thumb_h, label_h, cols = 480, 270, 32, 3
    rows = math.ceil(len(page_images) / cols)
    overview = Image.new("RGB", (cols * thumb_w, rows * (thumb_h + label_h)), "#E8EEF6")
    draw = ImageDraw.Draw(overview)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 20)
    except OSError:
        font = ImageFont.load_default()
    for index, (image, page_id) in enumerate(zip(page_images, page_ids)):
        x = (index % cols) * thumb_w
        y = (index // cols) * (thumb_h + label_h)
        thumb = image.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        overview.paste(thumb, (x, y))
        draw.text((x + 8, y + thumb_h + 4), page_id, font=font, fill="#163A64")
    overview.save(output_path, quality=90, optimize=True)


def make_html(page_images, records, output_path, title, quality):
    cards = []
    for image, (page_id, _, page) in zip(page_images, records):
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=quality, optimize=True)
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        page_title = html.escape(str(page.get("title") or page_id))
        cards.append(
            f'<section class="card" id="{html.escape(page_id)}">'
            f'<div class="meta"><strong>{html.escape(page_id)}</strong><span>{page_title}</span></div>'
            f'<img src="data:image/jpeg;base64,{encoded}" alt="{html.escape(page_id)} - {page_title}">'
            '</section>'
        )
    document = f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#eaf1f8;color:#163a64;font-family:system-ui,-apple-system,"Segoe UI","Microsoft YaHei",sans-serif}}
header{{position:sticky;top:0;z-index:2;padding:16px 24px;background:#123f73;color:#fff;box-shadow:0 2px 12px #0002}}
header h1{{margin:0;font-size:20px}}header p{{margin:4px 0 0;font-size:13px;opacity:.8}}
main{{max-width:1280px;margin:24px auto;padding:0 20px}}.card{{margin:0 0 26px;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 5px 20px #153b6418}}
.meta{{display:flex;gap:14px;align-items:center;padding:10px 14px}}.meta strong{{color:#0b4f91}}.meta span{{color:#536b84}}
.card img{{display:block;width:100%;height:auto}}footer{{text-align:center;padding:8px 20px 28px;color:#60778f;font-size:13px}}
@media print{{header,footer,.meta{{display:none}}body{{background:#fff}}main{{max-width:none;margin:0;padding:0}}.card{{box-shadow:none;margin:0;break-after:page}}}}
</style>
</head>
<body>
<header><h1>{html.escape(title)}</h1><p>{len(records)} pages · self-contained preview</p></header>
<main>{''.join(cards)}</main>
<footer>Generated by ai-image-ppt-workflow · 整页图片版PPT</footer>
</body>
</html>'''
    output_path.write_text(document, encoding="utf-8")


def make_pptx(output_path, page_paths, records, size, title):
    try:
        from pptx import Presentation
        from pptx.util import Inches
    except ImportError as exc:
        raise RuntimeError("python-pptx is required: python -m pip install python-pptx") from exc

    presentation = Presentation()
    presentation.slide_width = Inches(13.333333)
    presentation.slide_height = Inches(7.5)
    blank = presentation.slide_layouts[6]
    for image_path, (_, _, page) in zip(page_paths, records):
        slide = presentation.slides.add_slide(blank)
        slide.shapes.add_picture(str(image_path), 0, 0, width=presentation.slide_width, height=presentation.slide_height)
        notes = str(page.get("notes") or "").strip()
        if notes:
            slide.notes_slide.notes_text_frame.text = notes
    presentation.core_properties.title = title
    presentation.core_properties.subject = "AI-generated full-page image presentation"
    presentation.core_properties.author = "ai-image-ppt-workflow"
    presentation.save(output_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Directory containing only final page images")
    parser.add_argument("--output", required=True, help="Delivery directory")
    parser.add_argument("--manifest", help="Optional page_manifest.json with page order and notes")
    parser.add_argument("--name", default="presentation", help="Base filename for deliverables")
    parser.add_argument("--width", type=int, default=1920, help="Final page width")
    parser.add_argument("--height", type=int, default=1080, help="Final page height")
    parser.add_argument("--jpeg-quality", type=int, default=86, help="HTML preview JPEG quality")
    args = parser.parse_args()

    if args.width < 320 or args.height < 180:
        parser.error("Output dimensions are too small")
    input_dir = Path(args.input).expanduser().resolve()
    if not input_dir.is_dir():
        parser.error(f"Input directory does not exist: {input_dir}")
    output_dir = Path(args.output).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    pages_dir = output_dir / "pages"
    pages_dir.mkdir(exist_ok=True)

    base_name = Path(args.name).stem.strip()
    if not base_name:
        parser.error("--name cannot be empty")
    manifest_pages = load_manifest(args.manifest)
    records = resolve_pages(input_dir, manifest_pages)
    page_ids = [record[0] for record in records]
    if len(set(page_ids)) != len(page_ids):
        raise ValueError("Duplicate page IDs detected")

    size = (args.width, args.height)
    page_images = []
    page_paths = []
    for page_id, source_path, _ in records:
        image = normalize_image(source_path, size)
        target = pages_dir / f"{page_id}.png"
        image.save(target, optimize=True)
        page_images.append(image)
        page_paths.append(target)
        print(f"NORMALIZED {source_path.name} -> {target.name}")

    title = base_name.replace("_", " ")
    pptx_path = output_dir / f"{base_name}.pptx"
    html_path = output_dir / f"{base_name}_preview.html"
    overview_path = output_dir / f"{base_name}_overview.jpg"
    make_pptx(pptx_path, page_paths, records, size, title)
    make_html(page_images, records, html_path, title, args.jpeg_quality)
    make_overview(page_images, overview_path, page_ids)

    report = {
        "title": title,
        "page_count": len(records),
        "page_size": list(size),
        "aspect_ratio": round(args.width / args.height, 4),
        "notes_count": sum(bool(str(page.get("notes") or "").strip()) for _, _, page in records),
        "pages": [{"id": page_id, "source": str(source), "final": str(target)}
                  for (page_id, source, _), target in zip(records, page_paths)],
        "pptx": str(pptx_path),
        "html": str(html_path),
        "overview": str(overview_path),
    }
    report_path = output_dir / "delivery_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"DONE {len(records)} pages")
    print(f"PPTX {pptx_path}")
    print(f"HTML {html_path}")
    print(f"OVERVIEW {overview_path}")
    print(f"REPORT {report_path}")


if __name__ == "__main__":
    main()
