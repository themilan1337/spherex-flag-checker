"""How much of a flux change between two releases comes from the flags alone.

Between QR2 and DR1 both the pixel values (gain, wavelength, variance) and the pixel flags changed, so the plain ratio
of two fluxes mixes the two. Here the pixels stay the same (the DR1 image) and only the mask changes: one fit leaves
out the pixels that the QR2 flags mark, the other the pixels that the DR1 flags mark. The difference is the effect of
the flag changes.

Both fits use the same pixels, so their errors are strongly correlated. Each flux is a weighted sum of the pixels
(the fit is linear), so the error of the difference follows from the difference of the two sets of weights. It
contains the VARIANCE image only: no 3 percent term (it is common to both fits) and nothing for an imperfect PSF model.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .flags import FIT_MASK, FLAGS
from .photometry import APERTURE_RADIUS, ARCSEC2_TO_SR, MIN_PIXELS, MJY_TO_UJY

HALO = FLAGS["HALO"].value


def usable(image: np.ndarray, variance: np.ndarray, flag_stamp: np.ndarray, mask: int = FIT_MASK) -> np.ndarray:
    """Pixels the fit may use: finite, positive variance and none of the ``mask`` bits (as in ``photometry``)."""
    return np.isfinite(image) & np.isfinite(variance) & (variance > 0) & ((flag_stamp & mask) == 0)


def flux_weights(variance: np.ndarray, good: np.ndarray, psf: np.ndarray) -> np.ndarray | None:
    """Weights ``a`` with ``amplitude = sum(a * image)`` for the PSF-plus-constant fit; None if it can't be solved."""
    if good.sum() < MIN_PIXELS:
        return None
    w = 1.0 / variance[good]
    design = np.column_stack([psf[good], np.ones(good.sum())])
    normal = design.T @ (design * w[:, None])
    if np.linalg.cond(normal) > 1e12:
        return None
    out = np.zeros(variance.shape)
    out[good] = np.linalg.solve(normal, (design * w[:, None]).T)[0]
    return out


@dataclass(frozen=True)
class MaskEffect:
    flux_a: float  # uJy, fit with mask a
    flux_b: float  # uJy, fit with mask b
    sigma_diff: float  # uJy, error of flux_b - flux_a from the VARIANCE image

    @property
    def percent(self) -> float:
        return 100.0 * (self.flux_b / self.flux_a - 1.0)

    @property
    def percent_error(self) -> float:
        return 100.0 * self.sigma_diff / abs(self.flux_a)


def mask_effect(
    image: np.ndarray,
    variance: np.ndarray,
    psf: np.ndarray,
    good_a: np.ndarray,
    good_b: np.ndarray,
    omega_arcsec2: float,
) -> MaskEffect | None:
    """Flux of the same pixels with two masks. None when either fit can't be solved."""
    a, b = flux_weights(variance, good_a, psf), flux_weights(variance, good_b, psf)
    if a is None or b is None:
        return None
    unit = omega_arcsec2 * ARCSEC2_TO_SR * MJY_TO_UJY
    used = good_a | good_b
    d = image[used]
    diff = np.sqrt(np.sum((b[used] - a[used]) ** 2 * variance[used]))
    return MaskEffect(float(a[used] @ d) * unit, float(b[used] @ d) * unit, float(diff) * unit)


def distances(shape: tuple[int, int], x0: float, y0: float) -> np.ndarray:
    yy, xx = np.mgrid[0 : shape[0], 0 : shape[1]]
    return np.hypot(xx - x0, yy - y0)


def shift_to(stamp: np.ndarray, dx: int, dy: int, fill: np.ndarray) -> np.ndarray:
    """``stamp`` moved onto a grid whose corner is (dx, dy) pixels further; pixels it doesn't cover come from ``fill``.

    The position of the target on the detector can differ by a fraction of a pixel between releases (new astrometry),
    and then the two 15 x 15 stamps may start at different detector pixels.
    """
    out = fill.copy()
    n, m = stamp.shape
    ys, xs = np.mgrid[0:n, 0:m]
    sy, sx = ys + dy, xs + dx
    ok = (sy >= 0) & (sy < n) & (sx >= 0) & (sx < m)
    out[ok] = stamp[sy[ok], sx[ok]]
    return out


def halo_residuals(
    image: np.ndarray, variance: np.ndarray, flag_stamp: np.ndarray, psf: np.ndarray, x0: float, y0: float
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None:
    """(residual in MJy/sr, sigma, distance) of the pixels whose only fit-mask bit is HALO.

    The model is fitted without those pixels, so a positive residual means a halo pixel reads high. The last item is
    residual / sigma of the unmasked pixels more than 2.5 pixels from the source, for comparison.
    """
    good = usable(image, variance, flag_stamp)
    only_halo = usable(image, variance, flag_stamp, FIT_MASK & ~HALO) & ((flag_stamp & HALO) != 0)
    a = flux_weights(variance, good, psf)
    if a is None or not only_halo.any():
        return None
    amp = float(a[good] @ image[good])
    w = 1.0 / variance[good]
    bkg = float(np.sum(w * (image[good] - amp * psf[good])) / np.sum(w))
    residual, sigma, r = image - amp * psf - bkg, np.sqrt(variance), distances(image.shape, x0, y0)
    outer = good & (r > APERTURE_RADIUS)
    return residual[only_halo], sigma[only_halo], r[only_halo], residual[outer] / sigma[outer]
