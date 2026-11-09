"""The mask-only comparison: weights reproduce the fit, the error of a difference is right, halo pixels are found."""

import numpy as np
import pytest

from spherex_flags.flags import FIT_MASK, FLAGS
from spherex_flags.photometry import fit_point_source
from spherex_flags.release_effect import HALO, flux_weights, halo_residuals, mask_effect, shift_to, usable

X0, Y0, OMEGA = 7.2, 6.9, 37.9


def psf():
    yy, xx = np.mgrid[0:15, 0:15]
    p = np.exp(-((xx - X0) ** 2 + (yy - Y0) ** 2) / (2 * 0.9**2))
    return p / p.sum()


def scene(rng, amp=50.0, bkg=0.3, sigma=0.05):
    return amp * psf() + bkg + rng.normal(0, sigma, (15, 15)), np.full((15, 15), sigma**2)


def test_weights_give_the_same_flux_as_the_fit():
    image, var = scene(np.random.default_rng(1))
    flags = np.zeros((15, 15), dtype=np.int64)
    flags[7, 9] = HALO
    good = usable(image, var, flags)
    eff = mask_effect(image, var, psf(), np.ones((15, 15), bool), good, OMEGA)
    assert eff.flux_b == pytest.approx(fit_point_source(image, var, flags, psf(), X0, Y0, OMEGA).flux_ujy, rel=1e-10)


def test_error_of_the_difference_matches_simulation():
    rng = np.random.default_rng(2)
    everything, fewer = np.ones((15, 15), bool), np.ones((15, 15), bool)
    fewer[6:8, 6] = False
    diffs = []
    for _ in range(3000):
        image, var = scene(rng)
        eff = mask_effect(image, var, psf(), everything, fewer, OMEGA)
        diffs.append(eff.flux_b - eff.flux_a)
    assert np.std(diffs) == pytest.approx(eff.sigma_diff, rel=0.05)
    assert abs(np.mean(diffs)) < 4 * eff.sigma_diff / np.sqrt(3000)


def test_same_mask_means_no_effect_and_too_few_pixels_means_no_answer():
    image, var = scene(np.random.default_rng(3))
    good = np.ones((15, 15), bool)
    eff = mask_effect(image, var, psf(), good, good, OMEGA)
    assert (eff.percent, eff.sigma_diff) == (0.0, 0.0)
    assert flux_weights(var, np.zeros((15, 15), bool), psf()) is None


def test_halo_residual_recovers_an_added_excess_and_ignores_pixels_with_other_bad_bits():
    image, var = scene(np.random.default_rng(4), sigma=0.001)
    flags = np.zeros((15, 15), dtype=np.int64)
    flags[2, 3] = HALO
    flags[2, 4] = HALO | FLAGS["HOT"].value
    image[2, 3] += 0.5
    image[2, 4] += 99
    res, sig, dist, ordinary = halo_residuals(image, var, flags, psf(), X0, Y0)
    assert len(res) == 1
    assert res[0] == pytest.approx(0.5, abs=0.01)
    assert dist[0] == pytest.approx(np.hypot(3 - X0, 2 - Y0))
    assert usable(image, var, flags, FIT_MASK).sum() == 223
    assert abs(ordinary.mean()) < 0.2


def test_shift_puts_a_detector_pixel_back_in_place():
    detector = np.arange(400).reshape(20, 20)
    old, new = detector[2:17, 3:18], detector[3:18, 2:17]
    moved = shift_to(old, dx=-1, dy=1, fill=np.full((15, 15), -1))
    assert (moved[moved >= 0] == new[moved >= 0]).all()
    assert (moved >= 0).sum() == 14 * 14
