"""Second, separate count of everything in results/qr2_vs_dr1, straight from the raw flag bits.

    uv run python scripts/check_release_counts.py            # offline: cached stamps and the saved Tool files
    uv run python scripts/check_release_counts.py --full 2   # also 2 whole images per release from IRSA (70 MB each)

Nothing is imported from spherex_flags. Bit names come from the FLAGS headers read by --full, the circle
and the masks are written out as plain loops, and the flux fit uses numpy's least-squares solver with its own ePSF
evaluation. Any disagreement stops the script.
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import random
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.io.votable import parse_single_table
from scipy.interpolate import RectBivariateSpline

ROOT = Path(__file__).resolve().parents[1]
BUCKET = "https://nasa-irsa-spherex.s3.us-east-1.amazonaws.com/"
CACHE = ROOT / "data/cache/stamps"
RES = ROOT / "results/qr2_vs_dr1"
HEADER_BITS = RES / "flag_bits_from_header.json"
FIT = "SUR_ERROR NONFUNC MISSING_DATA HOT COLD NONLINEAR PERSIST BLOOM SNOWBALL HALO SATELLITE_HALO".split()
BAD = FIT + "TRANSIENT OVERFLOW DICHROIC CROSSTALK GHOST GHOST_FPA GHOST_EXT STREAK".split()


def check(what: str, a, b) -> None:
    if a != b:
        raise SystemExit(f"DISAGREE {what}: {a} != {b}")


def full_images(n: int) -> None:
    """Whole files, opened by astropy: the cached stamps must be the same numbers, and the header names the bits."""
    import requests

    rng, folder = random.Random(5), ROOT / "data/cache/full"
    folder.mkdir(parents=True, exist_ok=True)
    bits: dict[str, dict[str, int]] = {}
    for release in ("qr2", "dr1"):
        for path in rng.sample(sorted(CACHE.glob(f"*/{release}/*.npz")), n):
            z = np.load(path)
            if "skipped" in z.files:
                continue
            local = folder / Path(str(z["uri"])).name
            if not local.exists():
                got = requests.get(BUCKET + str(z["uri"]).removeprefix("ibe/data/spherex/"), timeout=900)
                got.raise_for_status()
                local.write_bytes(got.content)
            x, y = round(float(z["x_image"] - z["x0"])), round(float(z["y_image"] - z["y0"]))
            with fits.open(local) as hdul:
                for ext, key in (("IMAGE", "image"), ("VARIANCE", "variance"), ("FLAGS", "flag_stamp")):
                    part = np.asarray(hdul[ext].data[y : y + 15, x : x + 15])
                    if not np.array_equal(part.astype(z[key].dtype), z[key], equal_nan=ext != "FLAGS"):
                        raise SystemExit(f"DISAGREE {ext} pixels of {local.name}")
                head = hdul["FLAGS"].header
                # QR2 headers say MP_<name> = bit, DR1 headers MSKN<bit> = name, and only for the planes in use
                named = {k[3:]: int(head[k]) for k in head if k.startswith("MP_")}
                named |= {str(head[k]): int(k[4:]) for k in head if k.startswith("MSKN")}
                bits.setdefault(release, {}).update(named)
            print(f"full image {release} {local.name}: IMAGE, VARIANCE and FLAGS stamps identical")
    HEADER_BITS.write_text(json.dumps(bits, indent=1, sort_keys=True) + "\n")


def circle_flags(z, bit: dict[str, int]) -> int:
    total = 0
    for row in range(15):
        for col in range(15):
            if math.hypot(col - float(z["x0"]), row - float(z["y0"])) <= 2.5:
                total |= int(z["flag_stamp"][row, col])
    return total | (1 << 32 if any(total >> bit[n] & 1 for n in BAD) else 0)


def epsf_stamp(table, x_orig, y_orig, x0, y0) -> np.ndarray:
    data, over = table
    k = np.argmin((data["XCENTER"] - x_orig) ** 2 + (data["YCENTER"] - y_orig) ** 2)
    e = np.asarray(data["EPSF"][k], float)
    n, m = e.shape
    row, col = (np.arange(15) - y0) * over + (n - 1) / 2, (np.arange(15) - x0) * over + (m - 1) / 2
    p = RectBivariateSpline(np.arange(n), np.arange(m), e)(np.clip(row, 0, n - 1), np.clip(col, 0, m - 1))
    p[(row < 0) | (row > n - 1), :] = 0  # the model is 33 x 33 samples, 6.6 image pixels wide, and zero outside
    p[:, (col < 0) | (col > m - 1)] = 0
    return p / p.sum()


def usable(z, bad) -> np.ndarray:
    return ~bad & np.isfinite(z["image"]) & np.isfinite(z["variance"]) & (z["variance"] > 0)


def can_fit(z, bad) -> bool:
    """20 usable pixels in the stamp and at least one of them within 2.5 pixels of the source."""
    ok = usable(z, bad)
    near = [ok[i, j] for i in range(15) for j in range(15)
            if math.hypot(j - float(z["x0"]), i - float(z["y0"])) <= 2.5]  # fmt: skip
    return bool(ok.sum() >= 20 and any(near))


def fit(z, psf, bad) -> float:
    if not can_fit(z, bad):
        return math.nan
    ok = usable(z, bad)
    s = np.sqrt(z["variance"][ok])
    return float(np.linalg.lstsq(np.stack([psf[ok] / s, 1 / s], 1), z["image"][ok] / s, rcond=None)[0][0])


def tool_star(bit: dict[str, int]) -> None:
    """The 225 paired points of the web Tool runs of 9 and 24 November (the 13 changed points of the tech note)."""

    def read(path):
        t = parse_single_table(ROOT / path).array
        return {str(k).split("?")[1]: int(f) for k, f in zip(t["obs_publisher_did"], t["flags"], strict=True)}

    a = read("results/irsa_tool_check/tool_output_149.7728_30.2069.xml")
    b = read("results/tool_dr1/tool_output_149.7728_30.2069_dr1.xml")
    both = a.keys() & b.keys()
    moved = [k for k in both if a[k] != b[k]]
    gained = collections.Counter(n for k in moved for n, i in bit.items() if (b[k] & ~a[k]) >> i & 1)
    lost = sum(1 for k in moved if a[k] & ~b[k])
    halo = 1 << bit["HALO"]
    new = sorted(k[:7] for k in both if b[k] & halo and not a[k] & halo)
    old = sorted(k[:7] for k in a if a[k] & halo)
    before = sum(1 for k in both if k < "2025W51")
    got = (len(both), len(moved), gained["HALO"], gained["NONFUNC"], lost, before, len(new), len(old))
    check("Tool star", got, (225, 13, 11, 2, 0, 115, 11, 6))
    check("Tool star, periods that gained HALO", (new[0], new[-1]), ("2025W45", "2025W47"))
    check("Tool star, periods that had HALO", (old[0], old[-1]), ("2026W17", "2026W19"))
    print(f"Tool star: 225 paired, 13 changed; HALO gained on 11 of {before} points from before 2025W51; agrees")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--full", type=int, default=0)
    args = parser.parse_args()
    if args.full:
        full_images(args.full)
    header = json.loads(HEADER_BITS.read_text())
    bit = header["dr1"]
    for name, number in (("SNOWBALL", 27), ("SATELLITE_HALO", 29)):  # Supplement Table 16; not in every header
        check(f"bit of {name}", bit.setdefault(name, number), number)
    for name, number in header["qr2"].items():
        check(f"QR2 bit of {name}", number, bit.get(name, number))
    tool_star(bit)
    fit_mask = sum(1 << bit[n] for n in FIT)
    epsf = {}
    for det in range(1, 7):
        with fits.open(ROOT / f"data/cache/epsf/epsf_D{det}.fits") as h:
            epsf[det] = (np.array(h["EPSF"].data), int(h["EPSF"].header["OVSMPX"]))

    total = collections.Counter()
    for summary in json.loads((RES / "summary.json").read_text()):
        slug = summary["slug"]
        rows = {r["key"]: r for r in csv.DictReader(open(RES / f"{slug}.csv"))}
        stamps: dict[str, dict] = {"qr2": {}, "dr1": {}}
        for release, found in stamps.items():
            for path in (CACHE / slug / release).glob("*.npz"):
                z = np.load(path)
                if "skipped" not in z.files:
                    found[f"{z['obsid']}/D{z['det_id']}"] = {k: z[k] for k in z.files}
        keys = stamps["qr2"].keys() & stamps["dr1"].keys()
        check(f"{slug} pairs", keys, rows.keys())
        gained, lost, n_changed, n_mask, worst, worst_light = (
            collections.Counter(),
            collections.Counter(),
            0,
            0,
            0.0,
            0.0,
        )
        for key in keys:
            q, d, r = stamps["qr2"][key], stamps["dr1"][key], rows[key]
            fq, fd = circle_flags(q, bit), circle_flags(d, bit)
            fq |= 0 if can_fit(q, (q["flag_stamp"] & fit_mask) != 0) else 1 << 33
            fd |= 0 if can_fit(d, (d["flag_stamp"] & fit_mask) != 0) else 1 << 33
            check(f"{key} flags", (fq, fd), (int(r["flags_qr2"]), int(r["flags_dr1"])))
            n_changed += fq != fd
            for name, i in {**bit, "CONTAINS_BAD_PIXEL": 32, "FIT_ERROR": 33}.items():
                gained[name] += (fd & ~fq) >> i & 1
                lost[name] += (fq & ~fd) >> i & 1
            # the QR2 flags of the same detector pixels; a pixel outside the QR2 stamp keeps its DR1 flag
            qx, qy = round(float(q["x_image"] - q["x0"])), round(float(q["y_image"] - q["y0"]))
            dx, dy = round(float(d["x_image"] - d["x0"])), round(float(d["y_image"] - d["y0"]))
            old = d["flag_stamp"].copy()
            for row in range(15):
                for col in range(15):
                    a, b = row + dy - qy, col + dx - qx
                    if 0 <= a < 15 and 0 <= b < 15:
                        old[row, col] = q["flag_stamp"][a, b]
            bad_q, bad_d = (old & fit_mask) != 0, (d["flag_stamp"] & fit_mask) != 0
            differs = bool((usable(d, bad_q) != usable(d, bad_d)).any())
            check(f"{key} mask changed", int(differs), int(r["mask_changed"]))
            n_mask += differs
            psf = epsf_stamp(epsf[int(d["det_id"])], *(float(d[k]) for k in ("x_orig", "y_orig", "x0", "y0")))
            light = 100 * psf[usable(d, bad_q) & bad_d].sum()
            worst_light = max(worst_light, abs(light - float(r["psf_light_newly_masked_percent"])))
            mine, theirs = 100 * (fit(d, psf, bad_d) / fit(d, psf, bad_q) - 1), float(r["mask_effect_percent"])
            check(f"{key} fit exists", math.isfinite(mine), math.isfinite(theirs))
            new = d["flag_stamp"] & ~old
            fresh = usable(d, bad_q) & bad_d
            halo, bloom = (bool((fresh & (new >> bit[n] & 1 != 0)).any()) for n in ("HALO", "BLOOM"))
            if bloom:
                total["bloom"] += 1
                total["bloom, no DR1 fit"] += fd >> 33 & 1
                total["bloom, fit lost"] += (fd & ~fq) >> 33 & 1
            if halo and not bloom and math.isfinite(mine):
                where = "halo within 2.5" if (fd & ~fq) >> bit["HALO"] & 1 else "halo beyond 2.5"
                size = abs(mine)
                total.update({where: 1, f"{where}, over 1%": size > 1, f"{where}, over 5%": size > 5})
            if math.isfinite(mine):
                worst = max(worst, abs(mine - theirs) / max(1.0, abs(theirs)))
        check(f"{slug} changed", n_changed, summary["flags_changed"])
        check(f"{slug} mask changed", n_mask, summary["mask_changed"])
        check(f"{slug} gained", {k: v for k, v in gained.items() if v}, summary["bits_gained"])
        check(f"{slug} lost", {k: v for k, v in lost.items() if v}, summary["bits_lost"])
        if worst > 0.001 or worst_light > 0.001:
            raise SystemExit(f"DISAGREE {slug}: mask effect differs by {worst}, light by {worst_light}")
        print(f"{slug}: {len(keys)} pairs, {n_changed} flags changed, {n_mask} masks changed, bits agree; "
              f"mask effect agrees to {worst:.1e} (percentage points, or relative above 1 percent), "
              f"masked light to {worst_light:.0e} points")  # fmt: skip
    want = collections.Counter()
    for summary in json.loads((RES / "summary.json").read_text()):
        b, h = summary["moves_with_bloom_newly_masked"], summary["moves_with_halo_newly_masked_and_no_bloom"]
        want["bloom"] += b["points"] + b["more_points_without_dr1_fit"]
        want["bloom, no DR1 fit"] += b["more_points_without_dr1_fit"]
        want["bloom, fit lost"] += b["of_these_fitted_with_qr2_mask"]
        for where, part in (("halo within 2.5", h["halo_within_2p5"]), ("halo beyond 2.5", h["halo_only_beyond_2p5"])):
            want.update({where: part["points"], f"{where}, over 1%": part["over_1_percent"]})
            want[f"{where}, over 5%"] += part["over_5_percent"]
    check("BLOOM and HALO totals", dict(total), dict(want))
    print("all sources:", ", ".join(f"{k}: {v}" for k, v in sorted(total.items())))


if __name__ == "__main__":
    main()
