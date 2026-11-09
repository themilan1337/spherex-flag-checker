"""Does IRSA's own photometry code move the flux the way our fit does when the new flags are left out?

Runs the forced photometry of IRSA's public pipeline package (spherex-pipelines 7.1.1+public.1, the code behind the
Spectrophotometry Tool and its notebook) twice on the same DR1 image: once as released, and once after clearing, inside
the 15 x 15 pixels around the source, the fit-mask bits that the QR2 image does not have there. Calibration files and
task settings are those of IRSA's notebook. Needs the notebook's environment (results/irsa_notebook/README.md) and the
stamps of scripts/fetch_stamps.py. Each whole image is about 70 MB and is deleted after use.

    python -I scripts/irsa_notebook/refit_with_qr2_mask.py ROOT SLUG WORKDIR [--sample N]

ROOT is the repository. Chooses the points of results/qr2_vs_dr1/SLUG.csv where our fit moved by more than 1 percent or
a newly masked pixel lies within 2.5 pixels, and appends to results/qr2_vs_dr1/irsa_code_SLUG.csv (points already
there are skipped).
"""

import argparse
import csv
import random
import re
import sys
import urllib.request
from pathlib import Path

import astropy.units as u
import numpy as np
from astropy.io import fits
from astropy.table import Table
from spx_data import SPHERExImage
from spx_tasks.l3a import L3aTask

S3 = "https://nasa-irsa-spherex.s3.us-east-1.amazonaws.com/"
# Supplement Table 16; an image header names only some of these planes, and those are checked against this table
FIT = {
    "SUR_ERROR": 2, "NONFUNC": 6, "MISSING_DATA": 9, "HOT": 10, "COLD": 11, "NONLINEAR": 15, "PERSIST": 17,
    "BLOOM": 26, "SNOWBALL": 27, "HALO": 28, "SATELLITE_HALO": 29,
}  # fmt: skip
MASK = sum(1 << i for i in FIT.values())
FIELDS = [
    "key", "wavelength_um", "bits_cleared", "pixels_cleared", "flux_qr2_mask_ujy", "flux_dr1_mask_ujy",
    "effect_percent", "flags_qr2_mask", "flags_dr1_mask", "fit_ql_qr2_mask", "fit_ql_dr1_mask", "flux_err_dr1_mask_ujy",
]  # fmt: skip


def listing(prefix):
    text = urllib.request.urlopen(f"{S3}?list-type=2&prefix={prefix}&delimiter=/", timeout=60).read().decode()
    return [x for x in re.findall(r"<(?:Key|Prefix)>([^<]+)</", text) if x != prefix]


def newest(product, det):
    """Newest calibration file of one product for one detector (version number, then date), as the notebook picks it."""

    def order(folder):
        parts = folder.rstrip("/").split("/")[-1].split("-")
        version = next((int(p[1:]) for p in parts if re.fullmatch(r"v\d+", p)), -1)
        return version, tuple(int(p) for p in parts[-2:])

    for folder in sorted(listing(f"dr1/{product}/"), key=order, reverse=True):
        files = [f for f in listing(f"{folder}{det}/") if f.endswith(".fits")]
        if files:
            return files[0]
    return None


def get(key, folder):
    path = folder / key.split("/")[-1]
    if not path.exists():
        part = path.with_suffix(".part")
        urllib.request.urlretrieve(S3 + key, part)
        part.rename(path)
    return path


def catalogue(ra, dec):
    one = np.ones(1, dtype=np.float32)
    return Table({
        "SPHERExRefID": np.array([1], dtype=np.int64), "ra": [ra] * u.deg, "dec": [dec] * u.deg,
        "ra_error": [0.0] * u.deg, "dec_error": [0.0] * u.deg, "ref_ra": [ra] * u.deg, "ref_dec": [dec] * u.deg,
        "sersic": 0 * one, "shape_r": 0 * one * u.arcsecond, "ab_ratio": one, "phi": 0 * one,
        "do_phot": np.ones(1, dtype=bool),
    })  # fmt: skip


def make_task():
    config = L3aTask.ConfigClass()
    phot = config.perform_forced_photometry
    phot.combinedOutput = True
    phot.psf_extension = "EPSF"
    phot.override_epsf = True
    phot.fit_sso = False
    phot.phot_tool_mode = True
    return L3aTask(config=config)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("slug")
    parser.add_argument("work", type=Path)
    parser.add_argument("--sample", type=int, help="only a random sample of this size, drawn with a fixed seed")
    a = parser.parse_args()
    a.work.mkdir(parents=True, exist_ok=True)
    out = a.root / f"results/qr2_vs_dr1/irsa_code_{a.slug}.csv"
    done = {r["key"] for r in csv.DictReader(open(out))} if out.exists() else set()
    rows = [
        r for r in csv.DictReader(open(a.root / f"results/qr2_vs_dr1/{a.slug}.csv"))
        if int(r["pixels_newly_masked"])
        and (int(r["newly_masked_within_2p5"]) or abs(float(r["mask_effect_percent"])) > 1)
    ]  # fmt: skip
    eligible = len(rows)
    if a.sample and a.sample < eligible:
        rows = random.Random(20261222).sample(rows, a.sample)
    chosen = len(rows)
    rows = sorted((r for r in rows if r["key"] not in done), key=lambda r: int(r["det_id"]))
    print(f"{eligible} points qualify, {chosen} chosen, {len(rows)} to do", flush=True)
    task, cals = make_task(), {}
    stamps = a.root / "data/cache/stamps" / a.slug
    for r in rows:
        key, det = r["key"], int(r["det_id"])
        name = key.replace("/", "") + "_spx_*.npz"
        q, d = (np.load(next((stamps / rel).glob("level2_" + name))) for rel in ("qr2", "dr1"))
        if det not in cals:
            c = {p: newest(p, det) for p in ("solid_angle_pixel_map", "spectral_wcs", "epsf", "he_template")}
            print(det, c, flush=True)
            c = {p: get(k, a.work) if k else None for p, k in c.items()}
            cals[det] = {
                "sapm": SPHERExImage.read(c["solid_angle_pixel_map"]), "wcs": fits.open(c["spectral_wcs"]),
                "epsf": SPHERExImage.read(c["epsf"]),
                "he": SPHERExImage.read(c["he_template"]) if c["he_template"] else None,
            }  # fmt: skip
        cal = cals[det]
        path = get(str(d["uri"]).replace("ibe/data/spherex/", ""), a.work)
        with fits.open(path) as hdul:
            named = {str(v): int(k[4:]) for k, v in hdul["FLAGS"].header.items() if k.startswith("MSKN")}
        if any(named.get(n, i) != i for n, i in FIT.items()):
            sys.exit(f"{key}: the image header numbers a flag differently")
        # bits to clear: set in DR1, not in QR2, for the same detector pixel
        qx, qy = round(float(q["x_image"] - q["x0"])), round(float(q["y_image"] - q["y0"]))
        dx, dy = round(float(d["x_image"] - d["x0"])), round(float(d["y_image"] - d["y0"]))
        clear = np.zeros((15, 15), dtype=np.int64)
        for i in range(15):
            for j in range(15):
                b, c = i + dy - qy, j + dx - qx
                if 0 <= b < 15 and 0 <= c < 15:
                    clear[i, j] = int(d["flag_stamp"][i, j]) & ~int(q["flag_stamp"][b, c]) & MASK
        result = {}
        srccat = catalogue(float(d["ra"]), float(d["dec"]))
        background = task.estimate_diffuse_background.run(
            spximg=SPHERExImage.read(path, hdu_layers=["PSF", "CATALOG"]),
            spectral_wcs=cal["wcs"],
            he_template=cal["he"],
        ).global_bkgd
        for which in ("dr1", "qr2"):
            img = SPHERExImage.read(path, hdu_layers=["PSF", "CATALOG"])
            box = img.flags[dy : dy + 15, dx : dx + 15]
            if not np.array_equal(np.asarray(box, dtype=np.int64), d["flag_stamp"]):
                sys.exit(f"{key}: flags of the whole image and the stamp differ")
            if which == "qr2":
                img.flags[dy : dy + 15, dx : dx + 15] = (np.asarray(box, dtype=np.int64) & ~clear).astype(
                    img.flags.dtype
                )
            t = task.perform_forced_photometry.run(
                spximg=img, srccat=srccat, global_bkgd=background.copy(), solid_angle_pixel_map=cal["sapm"],
                spectral_wcs=cal["wcs"], epsf=cal["epsf"],
            ).phot_meas_combined  # fmt: skip
            result[which] = {c: np.asarray(t[c])[0] for c in ("flux", "flux_err", "flags", "fit_ql")}
        new, old = result["dr1"], result["qr2"]
        total = int(np.bitwise_or.reduce(clear, axis=None))
        row = [
            key, r["wavelength_um"], ";".join(n for n in FIT if total >> FIT[n] & 1), int((clear != 0).sum()),
            f"{old['flux']:.6g}", f"{new['flux']:.6g}", f"{100 * (new['flux'] / old['flux'] - 1):.4f}",
            int(old["flags"]), int(new["flags"]), f"{old['fit_ql']:.4g}", f"{new['fit_ql']:.4g}",
            f"{new['flux_err']:.4g}",
        ]  # fmt: skip
        first = not out.exists()
        with open(out, "a", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            if first:
                w.writerow(FIELDS)
            w.writerow(row)
        print(*row, "| our fit", r["mask_effect_percent"], flush=True)
        path.unlink()


if __name__ == "__main__":
    main()
