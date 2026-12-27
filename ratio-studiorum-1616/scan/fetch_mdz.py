#!/usr/bin/env python3
"""Download the page images of a Bayerische Staatsbibliothek (MDZ) digitisation.

Usage: fetch_mdz.py MDZ_ID OUT_DIR [--width N]

MDZ_ID is the MDZ number shown in the address of the viewer page, e.g.
bsb10569619 (https://www.digitale-sammlungen.de/en/view/bsb10569619). The pages
are read from the IIIF v2 manifest; each image is fetched from the IIIF image
service as a JPEG (full size, or N pixels wide). The manifest is saved next to
the images as manifest.json so the set and order of pages can be checked.
"""
import argparse
import concurrent.futures as cf
import json
import urllib.request
from pathlib import Path

MANIFEST = "https://api.digitale-sammlungen.de/iiif/presentation/v2/{}/manifest"
USER_AGENT = "wikisource-transcription-sources/1.0 (source edition download)"


def get(url: str, timeout: int = 120) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mdz_id")
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--width", type=int, help="image width in pixels (default: full size)")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    raw = get(MANIFEST.format(args.mdz_id))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "manifest.json").write_bytes(raw)
    manifest = json.loads(raw)
    canvases = manifest["sequences"][0]["canvases"]
    print(f"{args.mdz_id}: {manifest.get('label')}, {len(canvases)} page(s)")

    def fetch(item):
        n, canvas = item
        image = canvas["images"][0]["resource"]
        service = image["service"]["@id"]
        size = f"{args.width}," if args.width else "full"
        url = f"{service}/full/{size}/0/default.jpg"
        out = args.out_dir / f"{args.mdz_id}_{n:05d}.jpg"
        if not out.exists():
            out.write_bytes(get(url))
        return n

    with cf.ThreadPoolExecutor(args.workers) as pool:
        done = list(pool.map(fetch, enumerate(canvases, 1)))
    print(f"{args.out_dir}: {len(done)} image(s), {done[0]}..{done[-1]}")


if __name__ == "__main__":
    main()
