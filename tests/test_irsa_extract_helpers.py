"""Query text and proper-motion helper (no network)."""

import pytest

from spherex_flags.extract import Target, position_at
from spherex_flags.irsa import coverage_query, find_qr2_partner


def test_coverage_query_uses_the_documented_tables_and_a_point_in_polygon_test():
    q = coverage_query(300.18213726, 22.71085365)
    assert "FROM spherex.artifact a JOIN spherex.plane p ON a.planeid = p.planeid" in q
    assert "1 = CONTAINS(POINT('ICRS', 300.18213726, 22.71085365), p.poly)" in q
    assert q.endswith("ORDER BY p.time_bounds_lower")


def test_proper_motion_moves_the_position_linearly_from_j2000():
    t = Target("x", 100.0, 0.0, pmra_masyr=1000.0, pmdec_masyr=-500.0)
    ra, dec = position_at(t, 51544.5)
    assert (ra, dec) == (100.0, 0.0)
    ra, dec = position_at(t, 51544.5 + 10 * 365.25)  # ten years later
    assert ra == pytest.approx(100.0 + 10 * 1.0 / 3600.0)  # 1 arcsec/yr at dec 0
    assert dec == pytest.approx(-10 * 0.5 / 3600.0)


def test_right_ascension_shift_is_divided_by_cos_dec():
    t = Target("x", 10.0, 60.0, pmra_masyr=1000.0)
    ra, _ = position_at(t, 51544.5 + 365.25)
    assert ra - 10.0 == pytest.approx(1.0 / 3600.0 / 0.5, rel=1e-6)


def test_gaia_positions_are_moved_back_to_j2000():
    from spherex_flags.irsa import gaia_to_j2000

    ra0, dec0 = gaia_to_j2000(10.0, 0.0, pmra_masyr=1000.0, pmdec_masyr=2000.0, epoch=2016.0)
    assert ra0 == pytest.approx(10.0 - 16.0 / 3600.0)
    assert dec0 == pytest.approx(-32.0 / 3600.0)
    assert gaia_to_j2000(10.0, 20.0, 5.0, 5.0, epoch=2000.0) == (10.0, 20.0)


class FakeBucket:
    """Answers like IRSA's bucket for one planning period with two processing folders."""

    FILES = ("qr2/level2/2026W18_1A/l2b-v24-2026-124/5/level2_2026W18_1A_0385_4D5_spx_l2b-v24-2026-124.fits",)
    FOLDERS = ("qr2/level2/2026W18_1A/l2b-v24-2026-124/", "qr2/level2/2026W18_1A/l2b-v24-2026-125/")

    def __init__(self):
        self.asked = []

    def get(self, url, params, timeout):
        prefix = params["prefix"]
        self.asked.append(prefix)
        found = [f"<Prefix>{f}</Prefix>" for f in self.FOLDERS if f.startswith(prefix)]
        found += [f"<Key>{f}</Key>" for f in self.FILES if f.startswith(prefix)]
        text = f"<Prefix>{prefix}</Prefix>" + "".join(found)
        return type("Reply", (), {"text": text, "raise_for_status": lambda self: None})()


def test_qr2_partner_is_the_same_exposure_and_detector_and_folders_are_listed_once():
    bucket, folders = FakeBucket(), {}
    root = "ibe/data/spherex/dr1/level2/2026W18_1A/l2b-v27-2026-244"
    hit = find_qr2_partner(f"{root}/5/level2_2026W18_1A_0385_4D5_spx_l2b-v27-2026-244.fits", bucket, folders)
    assert hit.uri == "ibe/data/spherex/" + FakeBucket.FILES[0]
    assert find_qr2_partner(f"{root}/2/level2_2026W18_1A_0385_4D2_spx_l2b-v27-2026-244.fits", bucket, folders) is None
    assert bucket.asked.count("qr2/level2/2026W18_1A/") == 1
