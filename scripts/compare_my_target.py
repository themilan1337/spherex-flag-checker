"""QR2 against DR1 for any sky position: which flags changed, and what the new mask does to the fitted flux.

    uv run python scripts/fetch_epsf.py                                                  # once, 48 MB
    uv run python scripts/compare_my_target.py --ra 149.7728 --dec 30.2069 --name my_star

Finds the DR1 images of the position with the IRSA coverage query, the QR2 image of each exposure in IRSA's public
bucket (searches no longer return QR2; IRSA keeps the files through February 2027), reads a 15 x 15 pixel stamp of
each and fits a point source. Reads about 1 MB per exposure, three at a time: 10 to 20 minutes for 230 exposures.
Stamps are cached in data/cache/stamps/<name>, so a second run is quick. Writes <out>/<name>.csv and
<out>/<name>_summary.json. The fluxes are this repository's fit, not the IRSA Tool's.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import requests
from compare_releases import CACHE, ROOT, compare_source
from fetch_stamps import dr1_images, exposure, fetch

from spherex_flags.extract import EpsfLibrary, Target
from spherex_flags.irsa import ImageRef, find_qr2_partner


def qr2_partners(slug: str, new: list[ImageRef]) -> list[ImageRef]:
    path = CACHE / slug / "qr2_images.json"
    if not path.exists():
        session, folders = requests.Session(), {}
        found = [find_qr2_partner(i.uri, session, folders) for i in new]
        path.write_text(json.dumps([vars(i) for i in found if i], indent=1))
    return [ImageRef(**i) for i in json.loads(path.read_text())]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ra", type=float, required=True, help="degrees, ICRS, J2000")
    parser.add_argument("--dec", type=float, required=True)
    parser.add_argument("--pmra", type=float, default=0.0, help="mas/yr, including cos(dec)")
    parser.add_argument("--pmdec", type=float, default=0.0)
    parser.add_argument("--name", required=True, help="short name without spaces, used for the files")
    parser.add_argument("--out", type=Path, default=ROOT / "out")
    parser.add_argument("--max-images", type=int, help="only the first images, for a quick try")
    args = parser.parse_args()
    target = Target(args.name, args.ra, args.dec, args.pmra, args.pmdec)
    new = dr1_images(args.name, target)[: args.max_images]
    old = qr2_partners(args.name, new)
    print(f"{len(new)} DR1 or QR3 images, {len(old)} with a QR2 image")
    have_qr2 = {exposure(i.uri) for i in old}
    fetch(args.name, "dr1", [i for i in new if exposure(i.uri) in have_qr2], target)
    fetch(args.name, "qr2", old, target)
    summary = compare_source(args.name, EpsfLibrary(ROOT / "data/cache/epsf"), args.out)
    if summary is None:
        raise SystemExit("no exposure has both a QR2 and a DR1 image here")
    text = json.dumps(summary, indent=1) + "\n"
    (args.out / f"{args.name}_summary.json").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
