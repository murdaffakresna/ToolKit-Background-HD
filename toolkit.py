#!/usr/bin/env python3
"""Remove image backgrounds and prepare transparent HD canvases."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageOps
from rembg import new_session, remove

SUPPORTED = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
FIXED_ORIENTATION_SIZES = {
    "1080x1350": (1080, 1350),
    "1024x1024": (1024, 1024),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Remove image backgrounds and export transparent HD assets."
    )
    parser.add_argument("input", type=Path, help="Image file or folder of images")
    parser.add_argument("--out", type=Path, default=Path("output"), help="Output folder (default: output)")
    parser.add_argument("--resolution", choices=("fhd", "2k", "4k"), default="fhd",
                        help="Canvas resolution: fhd, 2k, or 4k (default: fhd)")
    parser.add_argument("--orientation", choices=("landscape", "portrait", *FIXED_ORIENTATION_SIZES.keys()), default="landscape",
                        help="Canvas orientation or fixed preset (default: landscape)")
    parser.add_argument("--position", choices=("center", "top", "bottom"), default="center",
                        help="Vertical placement on canvas (default: center)")
    parser.add_argument("--model", default="u2net", help="rembg model (default: u2net)")
    return parser.parse_args()


def input_images(source: Path) -> list[Path]:
    if source.is_file():
        if source.suffix.lower() not in SUPPORTED:
            raise ValueError(f"Unsupported image format: {source.suffix}")
        return [source]
    if source.is_dir():
        files = sorted(p for p in source.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED)
        if not files:
            raise ValueError(f"No supported images found in {source}")
        return files
    raise ValueError(f"Input path does not exist: {source}")


def asset_canvas(subject: Image.Image, resolution: str, orientation: str, position: str) -> Image.Image:
    if orientation in FIXED_ORIENTATION_SIZES:
        canvas_size = FIXED_ORIENTATION_SIZES[orientation]
    else:
        sizes = {"fhd": (1920, 1080), "2k": (2560, 1440), "4k": (3840, 2160)}
        canvas_size = sizes[resolution]
        if orientation == "portrait":
            canvas_size = (canvas_size[1], canvas_size[0])
    canvas = Image.new("RGBA", canvas_size, (0, 0, 0, 0))
    subject = ImageOps.exif_transpose(subject).convert("RGBA")
    # Fit without upscaling so low-resolution originals are not artificially enlarged.
    ratio = min(canvas_size[0] / subject.width, canvas_size[1] / subject.height, 1.0)
    if ratio < 1:
        subject = subject.resize((max(1, round(subject.width * ratio)), max(1, round(subject.height * ratio))), Image.Resampling.LANCZOS)
    x = (canvas.width - subject.width) // 2
    if position == "top":
        y = 0
    elif position == "bottom":
        y = canvas.height - subject.height
    else:
        y = (canvas.height - subject.height) // 2
    canvas.alpha_composite(subject, (x, y))
    return canvas


def process(path: Path, args: argparse.Namespace, session) -> None:
    with Image.open(path) as source:
        source = ImageOps.exif_transpose(source).convert("RGBA")
    cutout = remove(source, session=session).convert("RGBA")
    args.out.mkdir(parents=True, exist_ok=True)
    stem = path.stem
    cutout.save(args.out / f"{stem}_no_bg.png", "PNG")
    label = args.orientation if args.orientation in FIXED_ORIENTATION_SIZES else args.resolution
    asset_canvas(cutout, args.resolution, args.orientation, args.position).save(
        args.out / f"{stem}_{label}.png", "PNG"
    )
    print(f"Selesai: {path.name}")


def main() -> int:
    args = parse_args()
    try:
        files = input_images(args.input)
        session = new_session(args.model)
        for path in files:
            try:
                process(path, args, session)
            except Exception as exc:
                print(f"Gagal memproses {path.name}: {exc}", file=sys.stderr)
        print(f"Hasil disimpan di: {args.out.resolve()}")
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

