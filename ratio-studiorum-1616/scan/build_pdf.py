#!/usr/bin/env python3
"""Build the source-edition PDF from MDZ IIIF images and tesseract hOCR.

Usage: build_pdf.py IMAGE_DIR HOCR_DIR OUT_PDF [--work DIR]

Pages are binarised with a local-mean threshold (the 2011 MDZ scans of this book
are noisy grey JPEGs; a plain global threshold turns them black), and stored as
1-bit PNG at 300 dpi, which keeps the book near 12 MB. Every hOCR word is then
written into the page as invisible text (render mode 3) at its scan position:
words of an hOCR line share one baseline and one font size, so
`pdftotext -layout` (what the toolkit reads) rebuilds the scan's lines.

The hOCR files are made first (one per image, same stem):
    for f in IMAGE_DIR/*.jpg; do tesseract "$f" HOCR_DIR/$(basename "$f" .jpg) -l lat --psm 6 hocr; done

Requires: numpy, pillow, img2pdf, pikepdf.
"""
import argparse
import glob
import html
import os
import re
import tempfile
from pathlib import Path

import img2pdf
import numpy as np
import pikepdf
from PIL import Image, ImageFilter

DPI = 300
THRESHOLD = 0.88                   # word pixels darker than this share of the local mean
LINE = re.compile(r"<span[^>]*class=['\"]ocr_line['\"][^>]*>(.*?)</span>\s*</span>", re.S | re.I)
WORD = re.compile(r"<span[^>]*class=['\"]ocrx_word['\"][^>]*title=['\"]([^'\"]*)['\"][^>]*>(.*?)</span>",
                  re.S | re.I)
BBOX = re.compile(r"bbox (\d+) (\d+) (\d+) (\d+)")

# Helvetica advance widths (thousandths of an em), only used to place word gaps
WIDTHS = {c: 0.556 for c in "abcdeghknopqsuvxyz0123456789ABCDEFGHIJKLNOPQRSTUVXYZ"}
WIDTHS.update({c: 0.667 for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"})
WIDTHS.update({c: 0.222 for c in "Ijl"}
              | {"!": 0.278, "f": 0.333, "r": 0.333, "t": 0.278, "m": 0.833, "w": 0.722,
                 "W": 0.944, "M": 0.833, ",": 0.278, ".": 0.278, ":": 0.278, ";": 0.278,
                 "'": 0.191, "-": 0.333, "§": 0.556, "&": 0.667, "(": 0.333, ")": 0.333})


def binarise(path: Path, out: Path) -> None:
    g = Image.open(path).convert("L").filter(ImageFilter.MedianFilter(3))
    a = np.asarray(g, dtype=np.float32)
    bg = np.asarray(g.filter(ImageFilter.BoxBlur(20)), dtype=np.float32)
    b = Image.fromarray(np.where(a < bg * THRESHOLD, 0, 255).astype(np.uint8)).convert("1")
    b.save(out, dpi=(DPI, DPI), optimize=True)


def hocr_lines(path: Path):
    """[(baseline_px, size_px, [(x0_px, text)])] of the hOCR, in reading order."""
    for body in LINE.findall(path.read_text(encoding="utf-8")):
        line = BBOX.search(body)
        if not line:
            continue
        _, y0, _, y1 = (int(v) for v in line.groups())
        words = [(int(m.group(1)), html.unescape(re.sub(r"<[^>]+>", "", word)).strip())
                 for title, word in WORD.findall(body) if (m := BBOX.search(title))]
        words = [(x, text) for x, text in words if text]
        if words:
            yield y1 - (y1 - y0) * 0.22, (y1 - y0) * 0.70, words


def escape(text: str) -> bytes:
    return re.sub(rb"([()\\])", rb"\\\1", text.encode("cp1252", errors="ignore"))


def width(text: str, size: float) -> float:
    return sum(WIDTHS.get(c, 0.556) for c in text) * size


def text_stream(hocr: Path, height: float) -> bytes:
    scale = 72.0 / DPI
    out = [b"BT 3 Tr"]
    for baseline, size, words in hocr_lines(hocr):
        s = max(1.0, size * scale)
        x0, first = words[0]
        out.append(b"/F1 %.2f Tf" % s)
        out.append(b"1 0 0 1 %.2f %.2f Tm" % (x0 * scale, height - baseline * scale))
        items, end = [b"(%s)" % escape(first)], x0 * scale + width(first, s)
        for x, text in words[1:]:                  # TJ: word, then the gap to the next word
            gap = x * scale - end
            items.append(b"%.0f" % (-gap * 1000 / s) if abs(gap) > 0.05 else b"0")
            items.append(b"(%s)" % escape(text))
            end = x * scale + width(text, s)
        out.append(b"[" + b" ".join(items) + b"] TJ")
    out.append(b"ET")
    return b"\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("image_dir", type=Path)
    parser.add_argument("hocr_dir", type=Path)
    parser.add_argument("out_pdf", type=Path)
    parser.add_argument("--work", type=Path, default=None, help="keep the 1-bit PNGs here")
    args = parser.parse_args()
    work = args.work or Path(tempfile.mkdtemp(prefix="bilevel-"))
    work.mkdir(parents=True, exist_ok=True)
    images = sorted(glob.glob(str(args.image_dir / "*.jpg")))
    pngs = []
    for i, image in enumerate(images, 1):
        png = work / (Path(image).stem + ".png")
        if not png.exists():
            binarise(Path(image), png)
        pngs.append(str(png))
        if i % 40 == 0:
            print(f"binarised {i}/{len(images)}", flush=True)
    base = str(args.out_pdf) + ".images"
    img2pdf.convert(pngs, outputstream=open(base, "wb"))   # 300 dpi from the PNGs

    pdf = pikepdf.open(base)
    for n, page in enumerate(pdf.pages):
        hocr = args.hocr_dir / (Path(images[n]).stem + ".hocr")
        if not hocr.exists():
            continue
        res = page.obj.get("/Resources", pikepdf.Dictionary())
        fonts = res.get("/Font", pikepdf.Dictionary())
        fonts["/F1"] = pdf.make_indirect(pikepdf.Dictionary(
            Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1, BaseFont=pikepdf.Name.Helvetica,
            Encoding=pikepdf.Name.WinAnsiEncoding))
        res["/Font"] = fonts
        page.obj["/Resources"] = res
        page.contents_add(pikepdf.Stream(pdf, text_stream(hocr, float(page.obj.MediaBox[3]))),
                          prepend=True)
    pdf.docinfo["/Title"] = "Ratio atque institutio studiorum Societatis Iesu (Roma: Collegio Romano, 1616)"
    pdf.docinfo["/Author"] = "Societas Iesu"
    pdf.docinfo["/Subject"] = "Digitised by the Bayerische Staatsbibliothek (MDZ, bsb10569619)"
    pdf.docinfo["/Keywords"] = "CAMENA; Ratio studiorum; 1616; bsb10569619"
    pdf.docinfo["/Creator"] = "img2pdf + tesseract hOCR text layer"
    pdf.save(str(args.out_pdf), compress_streams=True)
    pdf.close()
    os.remove(base)
    print(f"{args.out_pdf}: {len(images)} pages, {args.out_pdf.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
