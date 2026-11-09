"""Every number in technote/README.md against the committed result files (offline; no image stamps needed)."""

import csv
import json
import math
import re
from pathlib import Path

import numpy as np

from spherex_flags.compare import pair_points
from spherex_flags.flags import FLAGS, decode
from spherex_flags.spectrum import read_spectrum

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results/qr2_vs_dr1"
NOTE = (ROOT / "technote/README.md").read_text()
FLAT = " ".join(NOTE.split())
BRIGHT, NGC, FAINT, FAINTEST, HD = (
    "star_bright_2mass_09591989p3000275",
    "galaxy_ngc4151",
    "star_faint_2mass_09590546p3012246",
    "star_faintest_gaia_743972413947537664",
    "star_verybright_hd189733",
)
SUMMARY = {s["slug"]: s for s in json.loads((RES / "summary.json").read_text())}


def rows(name):
    with open(RES / f"{name}.csv") as f:
        return list(csv.DictReader(f))


def says(*sentences):
    for s in sentences:
        assert s in FLAT, s


def tool():
    old = read_spectrum(ROOT / "results/irsa_tool_check/tool_output_149.7728_30.2069.xml")
    new = read_spectrum(ROOT / "results/tool_dr1/tool_output_149.7728_30.2069_dr1.xml")
    return old, new, pair_points(old, new)[0]


def test_table_1_lists_exactly_the_changed_points_of_the_tool():
    old, new, pairs = tool()
    expected, ratios = {}, []
    for i, j in pairs:
        a, b = int(old["flags"][i]), int(new["flags"][j])
        ratio = float(new["flux"][j]) / float(old["flux"][i])
        if a == b:
            ratios.append(ratio)
            continue
        assert a & ~b == 0  # no flag was lost
        gained = [n for n in decode(b & ~a) if n != "CONTAINS_BAD_PIXEL"]
        snr = [float(t["flux"][k]) / float(t["flux_err"][k]) for t, k in ((old, i), (new, j))]
        kind = "clean → warning" if a in (0, FLAGS["SOURCE"].value) else "warning"
        key = str(new["obs_publisher_did"][j]).split("?")[1]
        lam = float(new["wavelength"][j])
        expected[key] = [f"{lam:.3f}", *gained, kind, f"{ratio:.3f}", f"{snr[0]:.1f} → {snr[1]:.1f}"]
    table = re.findall(r"^\| (2025W\S+) \| (.*) \|$", NOTE, re.M)
    assert {k: v.replace("*", "").split(" | ") for k, v in table} == expected
    assert (len(pairs), len(ratios), len(expected)) == (225, 212, 13)
    assert [round(float(np.percentile(ratios, q)), 3) for q in (10, 90)] == [0.972, 1.020]
    assert sum(abs(float(v[3]) - 1) < 0.07 for v in expected.values()) == 10
    halo = FLAGS["HALO"].value
    gained = [k for k, v in expected.items() if v[1] == "HALO"]
    kept = [
        str(old["obs_publisher_did"][i]).split("?")[1]
        for i, j in pairs
        if int(old["flags"][i]) & halo and int(new["flags"][j]) & halo
    ]
    assert (len(gained), min(gained)[:7], max(gained)[:7]) == (11, "2025W45", "2025W47")
    assert (len(kept), min(kept)[:7], max(kept)[:7]) == (6, "2026W17", "2026W19")


def test_the_two_large_halo_drops_against_the_new_error():
    old, new, pairs = tool()
    size = {}
    for i, j in pairs:
        key = str(new["obs_publisher_did"][j]).split("?")[1]
        size[key] = (float(old["flux"][i]) - float(new["flux"][j])) / float(new["flux_err"][j])
    assert 0 < size["2025W45_1A_0498_4/D1"] < 1
    assert round(size["2025W45_1A_0498_1/D4"], 1) == 2.8
    own = {r["key"]: r for r in rows(FAINT)}
    light = [
        round(float(own[k][c]))
        for c in ("psf_light_newly_masked_percent", "psf_light_masked_dr1_percent")
        for k in ("2025W45_1A_0498_4/D1", "2025W45_1A_0498_1/D4")
    ]
    assert light == [48, 44, 96, 75]
    k = int(np.argmin(np.asarray(new["fit_ql"], float)))
    assert (round(float(new["fit_ql"][k]), 2), round(float(new["wavelength"][k]), 3)) == (0.24, 0.975)


def test_table_2():
    table = [[c.strip() for c in line.strip("|").split("|")] for line in re.findall(r"^\| (?:Star|NGC).*$", NOTE, re.M)]
    assert len(table) == 5
    for cells, slug in zip(table, (FAINTEST, FAINT, BRIGHT, NGC, HD), strict=True):
        s = SUMMARY[slug]
        gained = " / ".join(str(s["bits_gained"].get(n, 0)) for n in ("HALO", "BLOOM", "NONFUNC"))
        size = s["mask_effect_abs_percent_over_1_percent"]["median"]
        error = s["mask_effect_error_percent_over_1_percent"]["median"]
        assert cells[1:] == [
            str(s["paired"]),
            str(s["flags_changed"]),
            gained,
            str(s["mask_changed"]),
            f"{s['mask_effect_abs_over_1_percent']} / {s['mask_effect_abs_over_5_percent']}",
            f"{size:.0f} ± {error:.1f}%" if size > 10 else f"{size:.1f} ± {error:.1f}%",
            str(s["mask_effect_abs_over_flux_err"]),
        ]


def test_totals_by_flag_and_period():
    halo = [s["moves_with_halo_newly_masked_and_no_bloom"] for s in SUMMARY.values()]
    bloom = [s["moves_with_bloom_newly_masked"] for s in SUMMARY.values()]
    fields = ("points", "over_1_percent", "over_5_percent")
    assert [sum(m[k] for m in halo) for k in fields] == [281, 39, 7]
    assert [sum(m[k] for m in bloom) for k in fields] == [113, 110, 95]
    later = [s["by_planning_period"]["later"] for s in SUMMARY.values()]
    assert [sum(p[k] for p in later) for k in ("paired", "flags_changed", "mask_changed")] == [500, 4, 0]
    assert [round(bloom[i]["median_light_newly_masked_percent"]) for i in (0, 1)] == [87, 72]
    new = [r for r in rows(BRIGHT) if "BLOOM" in r["bits_gained"]]
    assert 1.9 < max(float(r["wavelength_um"]) for r in new) < 2.0


def test_halo_near_the_source_and_in_the_background():
    """The split by the HALO bit of the point's flags, counted here from the CSV files and in summary.json."""
    count = {}
    for slug in SUMMARY:
        for r in rows(slug):
            new, size = r["bits_newly_masked"].split(";"), abs(float(r["mask_effect_percent"]))
            if "HALO" in new and "BLOOM" not in new and math.isfinite(size):
                near = "HALO" in r["bits_gained"].split(";")
                assert near == (int(r["halo_pixels_within_2p5"]) > 0)
                for k in (None, slug):
                    c = count.setdefault((k, near), [0, 0, 0])
                    count[k, near] = [c[0] + 1, c[1] + (size > 1), c[2] + (size > 5)]
    assert (count[None, True], count[None, False]) == ([42, 17, 4], [239, 22, 3])
    fields = ("points", "over_1_percent", "over_5_percent")
    for slug, s in SUMMARY.items():
        m = s["moves_with_halo_newly_masked_and_no_bloom"]
        assert [m["halo_within_2p5"][k] for k in fields] == count[slug, True]
        assert [m["halo_only_beyond_2p5"][k] for k in fields] == count[slug, False]
    says("281 points had new `HALO` pixels and no new `BLOOM`")
    says("In 239 of them the halo lies only in the background region, and 22 moved by more than 1 percent")
    says(
        "In the 42 with a halo pixel within 2.5 pixels", "17 moved by more than 1 percent and 4 by more than 5 percent"
    )
    assert count[FAINT, True] == [10, 4, 2]
    says("of the 10 points of the Ks 13.50 star", "4 moved by more than 1 percent and 2 by more than 5 percent")


def test_bloom_points_without_a_fit_are_counted():
    new = {slug: [r for r in rows(slug) if "BLOOM" in r["bits_newly_masked"].split(";")] for slug in SUMMARY}
    unfitted = {slug: [r for r in v if r["flux_dr1_ujy"] == "nan"] for slug, v in new.items()}
    assert sum(map(len, new.values())) == 226
    assert {k: len(v) for k, v in unfitted.items() if v} == {HD: 113}
    assert sum(r["flux_qr2_ujy"] != "nan" for r in unfitted[HD]) == 83
    m = SUMMARY[HD]["moves_with_bloom_newly_masked"]
    assert (m["more_points_without_dr1_fit"], m["of_these_fitted_with_qr2_mask"]) == (113, 83)
    says("226 points had new `BLOOM` pixels. In 113 of them, all of HD 189733", "83 more had a flux with the QR2 mask")
    says("Of the other 113, 110 moved by more than 1 percent and 95 by more than 5 percent")


def test_public_readme_gives_the_same_split():
    text = " ".join((ROOT / "README.md").read_text().split())
    for s in ("at 22 of 239 points", "17 of 42", "226 points", "In 113 of them", "Of the other 113, 110 moved"):
        assert s in text, s


def test_halo_pixels_and_smoothness():
    for slug, text in ((FAINT, "0.57 0.39 0.75 0.07"), (FAINTEST, "0.77 0.56 0.96 0.05")):
        h = SUMMARY[slug]["halo_pixel_excess_beyond_2p5"]
        assert " ".join(f"{h[k]:.2f}" for k in ("mean_sigma", "lo", "hi", "unmasked_mean_sigma")) == text
        assert 0.6 < h["share_positive"] < 0.66
    everything, same = "smoothness_against_all_points", "smoothness_against_points_with_the_same_mask"
    for slug, key, text in (
        (BRIGHT, everything, "34 25 3.3 6.4"),
        (BRIGHT, same, "34 23 3.2 5.4"),
        (HD, everything, "29 16 8.3 8.1"),
        (HD, same, "29 13 19.7 16.8"),
    ):
        t = SUMMARY[slug][key]
        got = f"{t['points']} {t['points'] - t['closer_with_dr1_mask']} "
        got += f"{t['median_departure_qr2_mask_percent']:.1f} {t['median_departure_dr1_mask_percent']:.1f}"
        assert got == text
    assert round(2 * sum(math.comb(34, k) for k in range(23, 35)) / 2**34, 2) == 0.06
    says("(sign test, p = 0.06)", "16 and 13 of its 29 moved points", "8.3 to 8.1 and 19.7 to 16.8 percent")
    moved = [float(r["mask_effect_percent"]) for r in rows(NGC)]
    assert round(1 + np.median([m for m in moved if abs(m) > 1]) / 100, 1) == 1.8


def test_hd189733_without_usable_pixels():
    r = rows(HD)
    no_fit = [[x[f"flux_{release}_ujy"] == "nan" for x in r].count(True) for release in ("qr2", "dr1")]
    assert (no_fit, len(r)) == ([93, 177], 292)
    says("in 177 of 292 images, against 93 in QR2")


def test_section_4_irsa_code():
    difference, count = {}, {}
    for slug in SUMMARY:
        own, irsa = {r["key"]: r for r in rows(slug)}, rows(f"irsa_code_{slug}")
        count[slug] = len(irsa)
        pairs = [(float(r["effect_percent"]), float(own[r["key"]]["mask_effect_percent"])) for r in irsa]
        difference[slug] = [abs(a - b) for a, b in pairs if math.isfinite(b)]
    assert count == {BRIGHT: 39, NGC: 16, FAINT: 12, FAINTEST: 16, HD: 16}
    assert sum(count.values()) == 99
    assert [round(f(difference[BRIGHT]), 1) for f in (np.median, max)] == [0.2, 1.4]
    assert [round(f(difference[NGC]), 1) for f in (np.median, max)] == [2.5, 7.3]
    assert round(max(difference[FAINTEST])) == 9
    own = {r["key"]: r for r in rows(BRIGHT) if "BLOOM" in r["bits_newly_masked"].split(";")}
    irsa = [r for r in rows(f"irsa_code_{BRIGHT}") if r["key"] in own]
    ours = sum(abs(float(r["mask_effect_percent"])) > 1 for r in own.values())
    assert (len(own), len(irsa), sum(abs(float(r["effect_percent"])) > 1 for r in irsa), ours) == (33, 33, 28, 30)
    says("Of its 33 points with new `BLOOM` pixels, 28 move by more than 1 percent with IRSA's code and 30 with ours")
    own = {r["key"]: r for r in rows(HD)}
    empty = [r for r in rows(f"irsa_code_{HD}") if own[r["key"]]["flux_dr1_ujy"] == "nan"]
    assert len(empty) == 12
    assert all(float(r["flux_dr1_mask_ujy"]) > 0 for r in empty)
    assert not any(int(r["flags_dr1_mask"]) & FLAGS["FIT_ERROR"].value for r in empty)
    for name in ("BLOOM", "CONTAINS_BAD_PIXEL"):
        assert all(int(r["flags_dr1_mask"]) & FLAGS[name].value for r in empty)
    fit_ql = [float(r["fit_ql_dr1_mask"]) for r in empty]
    assert (f"{min(fit_ql):.5f}", f"{max(fit_ql):.2f}") == ("0.00003", "0.11")
    assert max(float(r["flux_err_dr1_mask_ujy"]) / float(r["flux_dr1_mask_ujy"]) for r in empty) < 0.03
    assert 0.69 < max(abs(float(r["effect_percent"])) for r in empty) / 100 < 0.70


def test_pdf_was_built_from_this_text():
    from pypdf import PdfReader

    pdf = PdfReader(ROOT / "technote/spherex_flags_qr2_dr1.pdf")
    text = re.sub(r"\s+", "", "".join(page.extract_text() for page in pdf.pages))
    assert len(pdf.pages) == 4
    for piece in (
        "17movedbymorethan1percent",
        "Oftheother113,110moved",
        "2.8timesthaterror",
        "177of292images",
        "between0.00003and0.11",
        "tofivedigits",
    ):
        assert piece in text, piece
