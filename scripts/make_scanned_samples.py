"""Make "scanned" copies of three sample lectures (English, Russian, Kazakh) for the OCR evaluation.

Every page is rendered to a grey image, turned, blurred, given noise and saved as JPEG inside a PDF, so
the files have no text layer at all. Two profiles: "scan" (150 dpi, 0.8 degrees, light noise: a flatbed
scan) and "rough" (100 dpi, 2 degrees, strong blur and noise, JPEG quality 30: a bad phone photo).

Run:  python scripts/make_scanned_samples.py
"""
from __future__ import annotations

import io
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "sample_scans"
LECTURES = ["sample_lectures/lecture02_linear_models.pdf",
            "sample_lectures_ru/lecture05_clustering_trees_ru.pdf",
            "sample_lectures_kk/lecture06_time_series_kk.pdf"]


PROFILES = {"scan": dict(dpi=150, angle=0.8, blur=0.6, noise=0.12, quality=55),
            "rough": dict(dpi=100, angle=2.0, blur=1.0, noise=0.25, quality=30)}


def scan_like(img: Image.Image, angle: float, blur: float, noise: float, quality: int, **_) -> Image.Image:
    img = img.convert("L").rotate(angle, expand=True, fillcolor=255, resample=Image.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(blur))
    img = Image.blend(img, Image.effect_noise(img.size, 18), noise)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=quality)
    return Image.open(io.BytesIO(buf.getvalue()))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for rel in LECTURES:
        src = ROOT / "data" / rel
        for profile, opts in PROFILES.items():
            pdf = pdfium.PdfDocument(str(src))
            pages = [scan_like(pdf[i].render(scale=opts["dpi"] / 72).to_pil(), **opts) for i in range(len(pdf))]
            pdf.close()
            out = OUT / src.name.replace(".pdf", f"_{profile}.pdf")
            pages[0].save(out, "PDF", resolution=opts["dpi"], save_all=True, append_images=pages[1:])
            print("wrote", out, f"({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
