"""Core logic: find partners and join header + image + footer.

A "partner" is simply a folder inside the partners folder:

    partners/
        Acme Corp/
            header.png
            footer.png
        Blue Studio/
            header.jpg
            footer.jpg

The folder name IS the partner name. Any file whose name starts with
"header" is the header, any file starting with "footer" is the footer.
That is how the app knows which header belongs with which footer.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from PIL import Image, ImageOps

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}

MODE_STACK = "stack"      # header above image, footer below (image gets taller)
MODE_OVERLAY = "overlay"  # header/footer placed on top of the image's top/bottom edge


@dataclass
class Partner:
    name: str
    folder: str
    header: Optional[str]
    footer: Optional[str]

    @property
    def ok(self) -> bool:
        return bool(self.header or self.footer)


def _find(folder: str, prefix: str) -> Optional[str]:
    for f in sorted(os.listdir(folder)):
        stem, ext = os.path.splitext(f)
        if ext.lower() in IMAGE_EXTS and stem.lower().startswith(prefix):
            return os.path.join(folder, f)
    return None


def load_partners(partners_dir: str) -> list[Partner]:
    os.makedirs(partners_dir, exist_ok=True)
    result = []
    for name in sorted(os.listdir(partners_dir), key=str.lower):
        folder = os.path.join(partners_dir, name)
        if not os.path.isdir(folder) or name.startswith("."):
            continue
        result.append(Partner(name, folder, _find(folder, "header"), _find(folder, "footer")))
    return result


def _fit_width(img: Image.Image, width: int) -> Image.Image:
    if img.width == width:
        return img
    height = max(1, round(img.height * width / img.width))
    return img.resize((width, height), Image.LANCZOS)


def _open(path: str) -> Image.Image:
    img = Image.open(path)
    img = ImageOps.exif_transpose(img)  # respect camera rotation
    return img.convert("RGBA")


def compose(base_path: str, partner: Partner, mode: str = MODE_STACK) -> Image.Image:
    base = _open(base_path)
    w = base.width
    header = _fit_width(_open(partner.header), w) if partner.header else None
    footer = _fit_width(_open(partner.footer), w) if partner.footer else None
    hh = header.height if header else 0
    fh = footer.height if footer else 0

    if mode == MODE_STACK:
        canvas = Image.new("RGBA", (w, hh + base.height + fh), (255, 255, 255, 0))
        canvas.paste(base, (0, hh))
        if header:
            canvas.alpha_composite(header, (0, 0))
        if footer:
            canvas.alpha_composite(footer, (0, hh + base.height))
    else:
        canvas = base.copy()
        if header:
            canvas.alpha_composite(header, (0, 0))
        if footer:
            canvas.alpha_composite(footer, (0, max(0, base.height - fh)))
    return canvas


def save(img: Image.Image, out_path: str, src_path: str) -> None:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    ext = os.path.splitext(out_path)[1].lower()
    kwargs = {}
    try:
        dpi = Image.open(src_path).info.get("dpi")
        if dpi:
            kwargs["dpi"] = dpi
    except Exception:
        pass
    if ext in (".jpg", ".jpeg"):
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img, mask=img.getchannel("A"))
        bg.save(out_path, quality=95, subsampling=0, **kwargs)
    else:
        img.save(out_path, **kwargs)


def output_path(out_dir: str, partner: Partner, src_path: str, fmt: str) -> str:
    stem, ext = os.path.splitext(os.path.basename(src_path))
    if fmt == "same":
        new_ext = ext if ext.lower() in IMAGE_EXTS else ".png"
    else:
        new_ext = "." + fmt
    return os.path.join(out_dir, partner.name, f"{stem}_{partner.name}{new_ext}")
