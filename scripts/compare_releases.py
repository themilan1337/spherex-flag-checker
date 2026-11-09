"""QR2 against DR1 for the sources in sources.json: which flags changed, and what the new flags do to the fitted flux.

    uv run python scripts/fetch_stamps.py       # once; about 1.3 GB read, small stamps kept in data/cache/stamps
    uv run python scripts/compare_releases.py   # offline, under a minute

Writes results/qr2_vs_dr1/<slug>.csv (one row per paired point) and summary.json. Every flux is this
repository's own fit, not the IRSA Tool's. Three things are kept apart:

* flags changed: the flags of the point (all pixels within 2.5 pixels of the source, as in the Tool) differ;
* mask changed: at least one pixel of the 15 x 15 fit region is left out of the fit in one release and not the other;
* mask effect: the DR1 pixels fitted with the DR1 mask against the same pixels fitted with the QR2 mask, in percent.
  The new calibration can't enter it. The plain DR1/QR2 flux ratio, which contains both, is a separate column.
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

from spherex_flags.extract import EpsfLibrary, measure_stamp
from spherex_flags.flags import FIT_MASK, classify, decode
from spherex_flags.photometry import APERTURE_RADIUS
from spherex_flags.release_effect import HALO, distances, halo_residuals, mask_effect, shift_to, usable

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/cache/stamps"
OUT = ROOT / "results/qr2_vs_dr1"
# QR2 images from earlier planning periods have no BLOOM, SNOWBALL and HALO masks (Supplement v2.1, Sect. 3.4.10)
MASKING_SINCE = "2025W51_1A"
RNG = np.random.default_rng(20261222)


def load(folder: Path) -> dict[str, dict]:
    """Stamps by exposure and detector, without the images where the source is too near an edge."""
    points = {}
    for path in sorted(folder.glob("*.npz")):
        with np.load(path) as z:
            stamp = {k: (z[k].item() if z[k].ndim == 0 else z[k]) for k in z.files}
        if "skipped" not in stamp:
            points[f"{stamp['obsid']}/D{stamp['det_id']}"] = stamp
    return points


def names(bits: int) -> str:
    return ";".join(decode(bits))


def compare_point(key: str, q: dict, d: dict, epsfs: EpsfLibrary) -> tuple[dict, tuple | None]:
    pq, pd = measure_stamp(q, epsfs), measure_stamp(d, epsfs)
    fq, fd = pq["flags"], pd["flags"]
    # corner of each stamp on the detector, so both flag stamps can be put on the DR1 grid
    corner = [(round(s["x_image"] - s["x0"]), round(s["y_image"] - s["y0"])) for s in (q, d)]
    dx, dy = corner[1][0] - corner[0][0], corner[1][1] - corner[0][1]
    q_flags = shift_to(q["flag_stamp"], dx, dy, d["flag_stamp"])
    image, var, d_flags = d["image"], d["variance"], d["flag_stamp"]
    psf = epsfs.stamp(d["det_id"], d["x_orig"], d["y_orig"], d["x0"], d["y0"])
    r = distances(image.shape, d["x0"], d["y0"])
    good_q, good_d = usable(image, var, q_flags), usable(image, var, d_flags)
    no_halo = usable(image, var, d_flags, FIT_MASK & ~HALO)
    omega = d["omega_arcsec2"]
    core = r <= APERTURE_RADIUS
    # as in ``fit_point_source``: no flux when a mask leaves no pixel within 2.5 pixels of the source
    fits = (good_d & core).any()
    eff = mask_effect(image, var, psf, good_q, good_d, omega) if fits and (good_q & core).any() else None
    halo_eff = mask_effect(image, var, psf, no_halo, good_d, omega) if fits else None
    changed = good_q != good_d
    new_bits = int(np.bitwise_or.reduce((d_flags & ~q_flags & FIT_MASK)[good_q & ~good_d], initial=0))
    row = {
        "key": key,
        "det_id": d["det_id"],
        "wavelength_um": round(d["wavelength"], 4),
        "period": key[:10],
        "qr2_pipeline": q["pipeline_version"],
        "dr1_pipeline": d["pipeline_version"],
        "flags_qr2": fq,
        "flags_dr1": fd,
        "class_qr2": classify(fq).value,
        "class_dr1": classify(fd).value,
        "bits_gained": names(fd & ~fq),
        "bits_lost": names(fq & ~fd),
        "flux_qr2_ujy": pq["flux"],
        "flux_dr1_ujy": pd["flux"],
        "flux_err_dr1_ujy": pd["flux_err"],
        "ratio_dr1_over_qr2": pd["flux"] / pq["flux"],
        "position_shift_pix": float(np.hypot(d["x_image"] - q["x_image"], d["y_image"] - q["y_image"])),
        "pixels_newly_masked": int((good_q & ~good_d).sum()),
        "pixels_unmasked": int((~good_q & good_d).sum()),
        "newly_masked_within_2p5": int((good_q & ~good_d & core).sum()),
        "psf_light_newly_masked_percent": 100 * float(psf[good_q & ~good_d].sum()),
        "psf_light_masked_dr1_percent": 100 * float(psf[~good_d].sum()),
        "bits_newly_masked": names(new_bits),
        "flux_dr1_pixels_qr2_mask_ujy": eff.flux_a if eff else float("nan"),
        "mask_effect_percent": eff.percent if eff else float("nan"),
        "mask_effect_error_percent": eff.percent_error if eff else float("nan"),
        "halo_effect_percent": halo_eff.percent if halo_eff else float("nan"),
        "halo_effect_error_percent": halo_eff.percent_error if halo_eff else float("nan"),
        "halo_pixels": int((no_halo & ~good_d).sum()),
        "halo_pixels_within_2p5": int((no_halo & ~good_d & core).sum()),
        "mask_changed": int(changed.any()),
    }
    return row, halo_residuals(image, var, d_flags, psf, d["x0"], d["y0"])


def spread(values) -> dict | None:
    v = np.asarray([x for x in values if np.isfinite(x)], float)
    if not len(v):
        return None
    p = np.percentile(v, [0, 10, 50, 90, 100])
    return {"n": len(v), "min": p[0], "p10": p[1], "median": p[2], "p90": p[3], "max": p[4]}


def halo_excess(groups: list[tuple]) -> dict | None:
    """Mean residual / sigma of halo pixels more than 2.5 pixels from the source, and of unmasked pixels there.

    The interval comes from resampling images, because the halo pixels of one image belong to one or two events.
    """
    per_image = [(a / s)[r > APERTURE_RADIUS] for a, s, r, _ in groups]
    per_image = [p for p in per_image if len(p)]
    if len(per_image) < 5:
        return None
    pooled, ordinary = np.concatenate(per_image), np.concatenate([g[3] for g in groups])
    boot = []
    for _ in range(4000):
        pick = RNG.integers(0, len(per_image), len(per_image))
        boot.append(np.concatenate([per_image[i] for i in pick]).mean())
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return {
        "images": len(per_image), "pixels": len(pooled), "mean_sigma": pooled.mean(), "lo": lo, "hi": hi,
        "median_sigma": float(np.median(pooled)), "share_positive": float((pooled > 0).mean()),
        "unmasked_pixels": len(ordinary), "unmasked_mean_sigma": float(ordinary.mean()),
    }  # fmt: skip


def newly_masked(rows: list[dict], flag: str, without: str = "") -> list[dict]:
    """Rows with ``flag`` (and not ``without``) among the bits of the newly masked pixels."""
    return [r for r in rows if flag in (b := r["bits_newly_masked"].split(";")) and without not in b]


def moves(pick: list[dict]) -> dict:
    """How often the mask moves the flux of these points; all of them need a flux with both masks."""
    size = np.array([abs(r["mask_effect_percent"]) for r in pick])
    return {
        "points": len(pick),
        "over_1_percent": int((size > 1).sum()),
        "over_5_percent": int((size > 5).sum()),
        "median_light_newly_masked_percent": float(np.median([r["psf_light_newly_masked_percent"] for r in pick]))
        if pick
        else None,
    }


def halo_moves(rows: list[dict]) -> dict:
    """Moves with new HALO and no new BLOOM pixels, split by whether HALO shows up in the flags of the point.

    The flags of a point cover 2.5 pixels around the source, so without it the halo lies only in the background region.
    """
    pick = newly_masked(rows, "HALO", without="BLOOM")
    shown = [r for r in pick if "HALO" in r["bits_gained"].split(";")]
    return moves(pick) | {
        "halo_within_2p5": moves(shown),
        "halo_only_beyond_2p5": moves([r for r in pick if r not in shown]),
    }


def bloom_moves(rows: list[dict], finite: list[dict]) -> dict:
    """Moves with new BLOOM pixels, and the points that can't have one because the DR1 mask leaves no fit."""
    unfitted = [r for r in newly_masked(rows, "BLOOM") if not fitted(r, "dr1")]
    return moves(newly_masked(finite, "BLOOM")) | {
        "more_points_without_dr1_fit": len(unfitted),
        "of_these_fitted_with_qr2_mask": sum(fitted(r, "qr2") for r in unfitted),
    }


def departure(chosen: list[dict], flux: str, reference: list[dict]) -> dict[str, float]:
    """Percent by which each chosen point lies off a smooth spectrum.

    The smooth spectrum is a line in log flux through the 16 reference points nearest in wavelength, without the point
    itself (least absolute deviations by reweighting), so one bad neighbour does not pull it.
    """

    def positive(rows: list[dict]) -> list[dict]:
        return [r for r in rows if np.isfinite(r[flux]) and r[flux] > 0]

    ref = positive(reference)
    keys = np.array([r["key"] for r in ref])
    lam, val = (np.log([r[c] for r in ref]) for c in ("wavelength_um", flux))
    out = {}
    for r in positive(chosen):
        shift = lam - np.log(r["wavelength_um"])
        near = np.argsort(np.abs(shift))
        near = near[keys[near] != r["key"]][:16]
        x, y, w = shift[near], val[near], np.ones(len(near))
        for _ in range(30):
            a = np.stack([np.ones(len(x)), x], 1) * np.sqrt(w)[:, None]
            level, slope = np.linalg.lstsq(a, y * np.sqrt(w), rcond=None)[0]
            w = 1 / np.maximum(np.abs(y - level - slope * x), 1e-4)
        out[r["key"]] = 100 * (np.exp(np.log(r[flux]) - level) - 1)
    return out


def smoothness(chosen: list[dict], reference: list[dict]) -> dict | None:
    """Do the chosen points lie closer to a smooth spectrum with the DR1 mask than with the QR2 mask?"""
    old = departure(chosen, "flux_dr1_pixels_qr2_mask_ujy", reference)
    new = departure(chosen, "flux_dr1_ujy", reference)
    both = [(abs(old[k]), abs(new[k])) for k in old if k in new]
    if len(both) < 5:
        return None
    a, b = np.array(both).T
    return {
        "points": len(both),
        "median_departure_qr2_mask_percent": float(np.median(a)),
        "median_departure_dr1_mask_percent": float(np.median(b)),
        "closer_with_dr1_mask": int((b < a).sum()),
    }


def fitted(row: dict, release: str) -> bool:
    return bool(np.isfinite(row[f"flux_{release}_ujy"]))


def summarise(slug: str, rows: list[dict], halo: list, counts: dict) -> dict:
    changed = [r for r in rows if r["flags_qr2"] != r["flags_dr1"]]
    masked = [r for r in rows if r["mask_changed"]]
    finite = [r for r in masked if np.isfinite(r["mask_effect_percent"])]
    moved = [r for r in finite if abs(r["mask_effect_percent"]) > 1]
    effect = np.array([r["mask_effect_percent"] for r in finite])
    err = np.array([r["mask_effect_error_percent"] for r in finite])
    size, rel = np.abs(effect), np.array([100 * r["flux_err_dr1_ujy"] / abs(r["flux_dr1_ujy"]) for r in finite])
    gained, lost, by_period = Counter(), Counter(), {}
    for r in changed:
        gained.update(filter(None, r["bits_gained"].split(";")))
        lost.update(filter(None, r["bits_lost"].split(";")))
    for r in rows:
        b = by_period.setdefault(f"before {MASKING_SINCE}" if r["period"] < MASKING_SINCE else "later", Counter())
        b["paired"] += 1
        b["flags_changed"] += r["flags_qr2"] != r["flags_dr1"]
        b["halo_qr2"] += bool(r["flags_qr2"] & HALO)
        b["halo_dr1"] += bool(r["flags_dr1"] & HALO)
        b["halo_gained"] += bool(r["flags_dr1"] & ~r["flags_qr2"] & HALO)
        b["mask_changed"] += r["mask_changed"]
    class_moves = Counter(f"{r['class_qr2']} -> {r['class_dr1']}" for r in rows if r["class_qr2"] != r["class_dr1"])
    halo_rows = [r for r in rows if r["halo_pixels"] and np.isfinite(r["halo_effect_percent"])]
    inner = [r for r in halo_rows if r["halo_pixels_within_2p5"]]
    return {
        "slug": slug,
        **counts,
        "paired": len(rows),
        "flags_identical": len(rows) - len(changed),
        "flags_changed": len(changed),
        "bits_gained": dict(sorted(gained.items())),
        "bits_lost": dict(sorted(lost.items())),
        "class_changes": dict(sorted(class_moves.items())),
        "by_planning_period": {k: dict(v) for k, v in sorted(by_period.items())},
        "mask_changed": len(masked),
        "fit_lost_with_dr1_mask": len([r for r in rows if fitted(r, "qr2") and not fitted(r, "dr1")]),
        "no_fit_in_either": len([r for r in rows if not fitted(r, "qr2") and not fitted(r, "dr1")]),
        "mask_effect_percent": spread(effect),
        "mask_effect_abs_over_1_percent": int((size > 1).sum()),
        "mask_effect_abs_over_5_percent": int((size > 5).sum()),
        "mask_effect_abs_over_flux_err": int((size > rel).sum()),
        "mask_effect_over_2_sigma": int((size > 2 * err).sum()),
        "smoothness_against_all_points": smoothness(moved, rows),
        "smoothness_against_points_with_the_same_mask": smoothness(moved, [r for r in rows if not r["mask_changed"]]),
        "moves_with_bloom_newly_masked": bloom_moves(rows, finite),
        "moves_with_halo_newly_masked_and_no_bloom": halo_moves(finite),
        "mask_effect_error_percent_over_1_percent": spread(r["mask_effect_error_percent"] for r in moved),
        "mask_effect_abs_percent_over_1_percent": spread(abs(r["mask_effect_percent"]) for r in moved),
        "mask_effect_by_new_bits": {
            bits: spread(r["mask_effect_percent"] for r in finite if r["bits_newly_masked"] == bits)
            for bits in sorted({r["bits_newly_masked"] for r in finite})
        },
        "halo_effect_percent_all_points_with_halo_pixels": spread(r["halo_effect_percent"] for r in halo_rows),
        "halo_effect_percent_halo_within_2p5": spread(r["halo_effect_percent"] for r in inner),
        "ratio_dr1_over_qr2_mask_unchanged": spread(r["ratio_dr1_over_qr2"] for r in rows if not r["mask_changed"]),
        "ratio_dr1_over_qr2_flags_changed": spread(r["ratio_dr1_over_qr2"] for r in changed),
        "max_position_shift_pix": max(r["position_shift_pix"] for r in rows),
        "halo_pixel_excess_beyond_2p5": halo_excess(halo),
    }


def rounded(obj):
    if isinstance(obj, dict):
        return {k: rounded(v) for k, v in obj.items()}
    return float(f"{obj:.5g}") if isinstance(obj, float) else obj


def compare_source(slug: str, epsfs: EpsfLibrary, out: Path) -> dict | None:
    """Compare the cached stamps of one source, write <out>/<slug>.csv and return the summary."""
    qr2, dr1 = load(CACHE / slug / "qr2"), load(CACHE / slug / "dr1")
    keys = sorted(set(qr2) & set(dr1), key=lambda k: dr1[k]["wavelength"])
    if not keys:
        return None
    rows, halo = [], []
    for key in keys:
        row, res = compare_point(key, qr2[key], dr1[key], epsfs)
        rows.append(row)
        if res is not None:
            halo.append(res)
    listed = [i["uri"].split("/")[3] for i in json.loads((CACHE / slug / "dr1_images.json").read_text())["images"]]
    counts = {
        "images_listed_now": dict(sorted(Counter(listed).items())),
        "qr2_points": len(qr2),
        "paired_releases": dict(sorted(Counter(dr1[k]["data_collection"] for k in keys).items())),
        "qr2_points_without_partner": len(set(qr2) - set(dr1)),
    }
    out.mkdir(parents=True, exist_ok=True)
    with open(out / f"{slug}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()} for r in rows)
    return rounded(summarise(slug, rows, halo, counts))


def main() -> None:
    epsfs = EpsfLibrary(ROOT / "data/cache/epsf")
    slugs = [e["slug"] for e in json.loads((ROOT / "sources.json").read_text())]
    everything = [s for slug in slugs if (s := compare_source(slug, epsfs, OUT))]
    text = json.dumps(everything, indent=1) + "\n"
    (OUT / "summary.json").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
