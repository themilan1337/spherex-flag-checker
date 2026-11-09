"""Save the pixel stamps of QR2 and DR1 images for the sources in sources.json, so both releases can be fitted offline.

    uv run python scripts/fetch_stamps.py                      # all sources, both releases
    uv run python scripts/fetch_stamps.py --only galaxy_ngc4151 --release dr1

QR2: the images of the committed run of 2026-10-16 (the ``uri`` column of results/<slug>/spectrum.csv). IRSA searches
no longer return them, but the files are kept through February 2027.
DR1: the images that the IRSA coverage query returns for the position (the list is saved in dr1_images.json next to
the stamps), of which only exposures with a QR2 image are fetched. Images of survey 3 and later come as QR3 and have
no QR2 version, or were in QR2 for a few weeks.
Both releases use the position and proper motion of the October run (results/<slug>/run.json), so a flag cannot
change because the target moved.

One small .npz per image goes to data/cache/stamps/<slug>/<release>/ (not in git). Images already there are skipped,
so an interrupted run can be started again. About 0.45 MB per image is read with range requests, three at a time, from
IRSA's public cloud bucket (https://irsa.ipac.caltech.edu/cloud_access/), which holds the same files.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import json
import threading
import time
from pathlib import Path

import numpy as np

from spherex_flags.extract import Target, quiet_astropy, read_stamp
from spherex_flags.irsa import ImageRef, cloud_url, find_images
from spherex_flags.remote import HttpRange

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/cache/stamps"


def target_of(slug: str) -> Target:
    meta = json.loads((ROOT / "results" / slug / "run.json").read_text())["meta"]
    return Target(slug, meta["ra_j2000_deg"], meta["dec_j2000_deg"], meta["pmra_masyr"], meta["pmdec_masyr"])


def qr2_images(slug: str) -> list[ImageRef]:
    with open(ROOT / "results" / slug / "spectrum.csv") as f:
        return [
            ImageRef(r["uri"], f"SPHEREx-D{r['det_id']}", float(r["mjd"]), float(r["mjd"]), r["pipeline_version"])
            for r in csv.DictReader(f)
        ]


def dr1_images(slug: str, target: Target) -> list[ImageRef]:
    path = CACHE / slug / "dr1_images.json"
    if not path.exists():
        query, images = find_images(target.ra, target.dec)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"query": query, "images": [vars(i) for i in images]}, indent=1))
    return [ImageRef(**i) for i in json.loads(path.read_text())["images"]]


def exposure(uri: str) -> str:
    """Exposure and detector from a file name, for example 2026W18_2A_0439_1D1; the same in every release."""
    return Path(uri).name.split("_spx_")[0].removeprefix("level2_")


def stamp_path(slug: str, release: str, uri: str) -> Path:
    return CACHE / slug / release / (Path(uri).stem + ".npz")


def fetch(slug: str, release: str, images: list[ImageRef], target: Target, workers: int = 3) -> list[str]:
    """Save the stamps that are not in the cache yet. Returns the images that failed, with the reason."""
    todo = [i for i in images if not stamp_path(slug, release, i.uri).exists()]
    (CACHE / slug / release).mkdir(parents=True, exist_ok=True)
    local = threading.local()

    def work(ref: ImageRef) -> str | None:
        if not hasattr(local, "http"):  # one keep-alive session per worker thread
            local.http = HttpRange()
        try:
            stamp = read_stamp(ref, target, local.http, cloud_url(ref.uri))
        except Exception as exc:  # keep going; a second run picks the image up again
            return f"{ref.uri}: {type(exc).__name__}: {exc}"
        path = stamp_path(slug, release, ref.uri)
        part = path.with_suffix(".part.npz")
        np.savez_compressed(part, **stamp)
        part.rename(path)
        return None

    started = time.time()
    with quiet_astropy(), cf.ThreadPoolExecutor(max_workers=workers) as pool:
        errors = [e for e in pool.map(work, todo) if e]
    print(
        f"{slug} {release}: {len(images)} images, {len(todo)} fetched, {len(errors)} failed, "
        f"{time.time() - started:.0f} s",
        flush=True,
    )
    for e in errors:
        print("  ", e, flush=True)
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", help="slug of one source")
    parser.add_argument("--release", choices=("qr2", "dr1"))
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    for entry in json.loads((ROOT / "sources.json").read_text()):
        slug = entry["slug"]
        if args.only and slug != args.only:
            continue
        target = target_of(slug)
        old = qr2_images(slug)
        have_qr2 = {exposure(i.uri) for i in old}
        new = [i for i in dr1_images(slug, target) if exposure(i.uri) in have_qr2]
        for release, images in (("qr2", old), ("dr1", new)):
            if args.release in (None, release):
                fetch(slug, release, images, target, args.workers)


if __name__ == "__main__":
    main()
