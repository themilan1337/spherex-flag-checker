# SPHEREx flags in Quick Release 2 and Data Release 1: what changed, and what it does to a spectrum

Milan Gorislavets and Kamilya Mukhametkaliyeva, 22 December 2026. PDF version: [spherex_flags_qr2_dr1.pdf](spherex_flags_qr2_dr1.pdf).

If you measured a SPHEREx spectrum before the first Data Release (DR1, 12 November 2026) and measure it again now, some points carry new flags, and some fluxes are different. This note, for users of IRSA's Spectrophotometry Tool ("the Tool"), explains why, gives numbers for five sources, and shows how to check your own target.

**In short.** Quick Release 2 (QR2) images taken before planning period 2025W51_1A have no flags for blooming, snowballs and cosmic-ray halos. DR1 has them everywhere, and the Tool leaves the flagged pixels out of its fit.

- For a star of magnitude Ks 13.5, 13 of 225 points changed flags in the Tool's own output. Eleven of them gained `HALO`. Ten of the 13 fluxes moved by less than 7 percent.
- `HALO` is the usual new flag for faint sources, and its effect depends on where it falls. In our fits of five sources, 281 points had new `HALO` pixels and no new `BLOOM`. In 239 of them the halo lies only in the background region, and 22 moved by more than 1 percent. In the 42 with a halo pixel within 2.5 pixels of the source, where the Tool shows the flag, 17 moved by more than 1 percent and 4 by more than 5 percent.
- `BLOOM` matters more for bright sources: it covers their core. 226 points had new `BLOOM` pixels. In 113 of them, all of HD 189733, no usable pixel is left near the star and our fit gives no flux. Of the other 113, 110 moved by more than 1 percent and 95 by more than 5 percent. The quoted flux error usually does not cover the move.
- In DR1, a `fit_ql` close to 0 can mean that the core of the source is masked, and then it is not a sign of a good fit. Look for `BLOOM` in the flags of the point.

## 1. What changed between the releases

QR2 images were made with pipeline versions 6.4 and 6.5. DR1 is the same survey data processed again with version 7 (R7), with new calibrations and several new or extended flags [1, Table 4]. In QR2 the masks for blooming, snowballs and halos start with planning period 2025W51_1A (December 2025); images from earlier periods "have these artifacts unmasked", and after the DR1 release all images have the masks [1, Sect. 3.4.10]. The planning period is the start of every image name, for example `2025W45_1A_0498_4`.

**HALO** (bit 28) marks the pixels around a transient, such as a cosmic ray or a snowball. For an ordinary cosmic ray these are the four pixels that share an edge with a flagged one; for a snowball it is a circle whose radius grows with the size of the event. The pixels tend to read slightly high, so the Tool leaves them out of the fit, although some of them have reasonable fluxes. Details are in Section 3.2.1 of the SPHEREx Explanatory Supplement [1]; the measured halo profiles are in [2].

**BLOOM** (bit 26) marks pixels around a source so bright that charge spills over to the neighbours. The Supplement says that these pixels "may be useful for some science analyses" [1, Sect. 3.2.1]. The Tool leaves them out as well.

Both flags belong to the eleven that remove a pixel from the photometry fit [1, Sect. 3.3]. The `flags` column of a spectrum lists only what lies within 2.5 pixels of the source, but the fit also uses pixels further out for the background. A new mask can therefore move a flux without any change in the `flags` column.

## 2. One star in the Tool: 13 of 225 points changed

We ran the Tool for 2MASS J09590546+3012246 (Ks 13.50; RA 149.7728, Dec 30.2069; point source, default settings) on QR2 images on 9 November 2026 and on DR1 images on 24 November. The two outputs have 225 exposures in common. The flags are identical at 212 points and changed at 13. No flag was lost. `HALO` was gained at 11 points and `NONFUNC` (a permanently unusable pixel) at 2; five points went from clean to warning.

![Flux ratio against wavelength for 225 points](fig1_tool_star.png)

**Figure 1.** Tool flux in DR1 divided by the Tool flux in QR2, for the 225 common points. The three labelled points are the largest drops.

All 11 new `HALO` points come from planning periods 2025W45 to 2025W47, before the masking started. The six points that already had `HALO` in QR2 are from 2026W17 to 2026W19, and they kept it. This is what the Supplement describes.

**Table 1.** The 13 changed points. S/N is `flux` / `flux_err` as the Tool gives them.

| Exposure and detector | λ (µm) | Flag gained | Class | DR1/QR2 flux | S/N, QR2 → DR1 |
|:--------------------|-----:|:--------|:------------------|------:|------------:|
| 2025W45_1A_0498_4/D1 | 0.975 | HALO | warning | **0.763** | 22.9 → 2.3 |
| 2025W45_1A_0528_2/D1 | 1.023 | HALO | clean → warning | 1.006 | 27.1 → 27.1 |
| 2025W46_2A_0521_3/D2 | 1.489 | HALO | warning | 1.009 | 28.1 → 28.0 |
| 2025W45_2A_0513_3/D2 | 1.561 | HALO | clean → warning | 0.999 | 28.5 → 28.5 |
| 2025W46_2A_0606_4/D3 | 1.640 | HALO | warning | 1.020 | 27.8 → 27.9 |
| 2025W47_1A_0473_2/D3 | 1.882 | HALO | warning | 1.013 | 27.2 → 27.1 |
| 2025W47_1A_0552_4/D3 | 2.062 | HALO | warning | 1.029 | 27.4 → 27.1 |
| 2025W45_1A_0498_1/D4 | 3.034 | HALO | warning | **0.780** | 18.0 → 9.8 |
| 2025W46_2A_0521_3/D5 | 4.268 | NONFUNC | warning | 0.981 | 8.3 → 8.4 |
| 2025W45_2A_0513_3/D5 | 4.341 | HALO | clean → warning | 0.933 | 6.4 → 6.3 |
| 2025W47_1A_0179_1/D6 | 4.457 | HALO | clean → warning | 0.970 | 7.1 → 6.8 |
| 2025W47_2A_0047_1/D6 | 4.791 | HALO | clean → warning | 0.966 | 6.0 → 6.0 |
| 2025W46_2A_0660_1/D6 | 5.015 | NONFUNC | warning | **0.460** | 3.2 → 1.8 |

At the 212 unchanged points the ratio is 0.972 to 1.020 (10th to 90th percentile). In the two `HALO` points with a large drop, the new mask covers the middle of the star: in our own fit it removes 48 and 44 percent of the star's light, and 96 and 75 percent are masked in total. The Tool's error grows with it: the drop at 0.975 µm is smaller than the new error, the one at 3.034 µm is 2.8 times that error.

## 3. Five sources: how far the new masks move the flux

A plain DR1/QR2 ratio mixes the new masks with the new calibration. To separate them we used our own point-source fit (`src/spherex_flags/photometry.py`, written after [1, Sect. 3.3]) and fitted the same DR1 pixels twice, once without the pixels that the DR1 flags exclude and once without those that the QR2 flags exclude. The difference comes from the masks alone.

**Table 2.** All exposures with both a QR2 and a DR1 (or QR3) image. "Moved" counts the points whose flux changes by more than 1 or 5 percent because of the mask; "typical move" is the median size of the moves above 1 percent, with the median error of such a move. That error follows from the variance image and leaves out what both fits share. The row of HD 189733 counts only points with a flux in both fits: 83 more had a flux with the QR2 mask and have none with the DR1 mask.

| Source | Points | Flags changed | Gained HALO / BLOOM / NONFUNC | Mask changed | Moved >1% / >5% | Typical move | Larger than `flux_err` |
|:-------------------|----:|-----:|:-------------|-----:|:---------|:----------|-----:|
| Star, Gaia G 19.3 | 225 | 27 | 8 / 0 / 5 | 69 | 25 / 4 | 2.5 ± 0.8% | 0 |
| Star, Ks 13.50 | 222 | 11 | 10 / 0 / 1 | 73 | 6 / 2 | 1.9 ± 0.5% | 1 |
| Star, Ks 8.56 | 222 | 43 | 9 / 33 / 3 | 82 | 34 / 16 | 4.3 ± 0.4% | 23 |
| NGC 4151, as a point source | 295 | 75 | 20 / 51 / 8 | 149 | 59 / 54 | 76 ± 0.5% | 54 |
| Star, HD 189733 (Ks 5.5) | 292 | 150 | 5 / 142 / 12 | 177 | 29 / 28 | 37 ± 0.3% | 28 |

Every mask change is in an image from before 2025W51_1A. The 500 later points keep their masks. Four of them changed flags all the same: one lost an `OUTLIER` flag, and at three the new astrometry moved the source relative to the flagged pixels (by 0.02 to 0.03 pixels at two of them, where one pixel crossed the 2.5-pixel circle, and by 1.4 pixels in one image of HD 189733).

**Faint stars.** Halo pixels do read high: beyond 2.5 pixels from the star they lie 0.57 σ (95% interval 0.39 to 0.75) above the model for the Ks 13.50 star and 0.77 σ (0.56 to 0.96) for the G 19.3 star, against 0.07 and 0.05 σ for unmasked pixels in the same images. About 4 in 10 of them read below the model, so many are good pixels. For the G 19.3 star the moves of a few percent mostly come from halo pixels in the background region, and all are smaller than the flux error. In one image a snowball covers the whole region and no fit is left. A halo pixel close to the star matters more: of the 10 points of the Ks 13.50 star with a new `HALO` pixel within 2.5 pixels, 4 moved by more than 1 percent and 2 by more than 5 percent.

**Bright sources.** New `BLOOM` pixels take away most of the light: a median of 87 percent for the Ks 8.56 star and 72 percent for NGC 4151. The fit then rests on the wings. For the Ks 8.56 star the spectrum looks less smooth. Of the 34 points that moved by more than 1 percent, 25 lie further from a smooth curve through their neighbours with the new mask than with the old one, and the median distance grows from 3.3 to 6.4 percent. With the curve drawn only through points whose masks did not change, it is 23 of 34, and 3.2 to 5.4 percent. That second count could still be chance (sign test, p = 0.06), and HD 189733 shows no such change: against the same two curves, 16 and 13 of its 29 moved points lie further away with the new mask (median distance 8.3 to 8.1 and 19.7 to 16.8 percent). For NGC 4151 the new mask makes the flux 1.8 times higher at the median of the 59 moved points, because a point source fitted to the wings picks up the light of the galaxy.

![Flux change against wavelength in four panels, one per source](fig2_mask_effect.png)

**Figure 2.** Flux change caused by the new mask alone, for the four sources other than the star of Section 2. The scale is linear inside the grey band and logarithmic outside. Error bars come from the variance image and are mostly smaller than the symbols.

**Very bright stars.** For HD 189733 the DR1 mask leaves no usable pixel within 2.5 pixels of the star in 177 of 292 images, against 93 in QR2. Our fit then gives no flux and sets `FIT_ERROR`. IRSA's code gives one (Section 4).

## 4. The same test with IRSA's own code

Our fit is simpler than the Tool, so we repeated the test with the public code behind it (`spherex-pipelines` 7.1.1+public.1, the package that IRSA's Spectrophotometry notebook uses). We ran it twice on 99 DR1 images, once as released and once with the new flags cleared around the source.

- For the Ks 8.56 star (39 images) the flux moves agree with ours to 0.2 percentage points at the median and 1.4 at worst. Of its 33 points with new `BLOOM` pixels, 28 move by more than 1 percent with IRSA's code and 30 with ours. For NGC 4151 (16 images) they agree to 2.5 and 7.3 points, on moves of up to 150 percent.
- For the two faint stars (28 images) the size of single moves differs, by up to 9 points for the G 19.3 star. IRSA's code fits a smaller region (11 x 11 pixels, ours 15 x 15), so distant halo pixels matter less. In one point of the Ks 13.50 star, with 96 percent of the light masked, our fit gives -17 ± 35 percent and IRSA's code -1 percent.
- For HD 189733, 12 of the 16 images have no usable pixel within 2.5 pixels in DR1. IRSA's code still returns a flux for all 12. Their flags contain `BLOOM` and `CONTAINS_BAD_PIXEL`, but not `FIT_ERROR`. The statistical errors are below 3 percent, `fit_ql` is between 0.00003 and 0.11, and the fluxes are up to 70 percent off the values with the old mask.

`fit_ql` is the mean distance between data and model within 2.5 pixels, in units of the pixel error [1, Eq. 20], and masked pixels count as almost zero. A value far below 0.8, which is what pure noise gives, therefore says that the core is masked. The Tool's help page warns only about values above 1 [4]. The Tool's DR1 run of Section 2 shows it too: its lowest `fit_ql`, 0.24, is the 0.975 µm point with the S/N of 2.3.

## 5. How to check your own target

Your target can be affected if it was observed before 2025W51_1A. Expect `BLOOM` for a bright source (at Ks 8.56 it is new only below 2 µm) and a few `HALO` points for a faint one.

**With two saved Tool files.** This needs no download. It lists every point whose flags changed, by exposure and detector.

```bash
git clone https://github.com/themilan1337/spherex-flag-checker && cd spherex-flag-checker
uv sync
uv run spherex-flags compare old_run.xml new_run.xml --out-dir out --name my_source
```

**With coordinates only.** This finds the DR1 images of the position and the QR2 image of each exposure, fits both and separates the effect of the mask. It takes about a quarter of an hour for 240 exposures. IRSA no longer lists QR2 images in searches but keeps the files for download through February 2027 [3], so the comparison has to be made before then.

```bash
uv run python scripts/fetch_epsf.py      # once, 48 MB
uv run python scripts/compare_my_target.py --ra 149.7728 --dec 30.2069 --name my_star
```

Two columns of `out/my_star.csv` tell most of the story. `mask_effect_percent` is the flux change from the mask alone, and `psf_light_masked_dr1_percent` is the share of the source's light that DR1 leaves out of the fit. In the Tool's own output, treat a point with `BLOOM`, or with a `fit_ql` far below 0.8, as a measurement from the wings of the star, and compare it with its neighbours in wavelength before you use it. With `HALO`, compare it as well: most such points hardly move, some do.

## 6. How the numbers were made, and their limits

`scripts/fetch_stamps.py` saves a 15 x 15 pixel stamp of every image, `scripts/compare_releases.py` writes `results/qr2_vs_dr1/`, and `scripts/make_technote_figures.py` draws the figures. `scripts/check_release_counts.py` repeats it from the raw flag bits with separate code; every flag and mask count agrees, and so does every flux change, to five digits. `scripts/irsa_notebook/refit_with_qr2_mask.py` is the test of Section 4. `tests/test_technote_numbers.py` compares the numbers in this text with those files.

- Five sources, chosen for their brightness, say how large the effect can be. They do not give a rate for the sky, nor the magnitude at which `BLOOM` starts to matter.
- Table 2 uses our own fit with one set of point-spread functions for both releases. Its fluxes are not the Tool's. NGC 4151 is an extended galaxy, and a point-source fit is the wrong model for it; it is here to show what the masks do.
- We ran the Tool itself for one star only. The statements about `fit_ql` near 0 come from IRSA's public code, not from a Tool run on HD 189733.
- The images with IRSA's code are all that qualified for the Ks 8.56 and Ks 13.50 stars, and random samples of 16 for the other three. An image qualifies if our flux moved by more than 1 percent or if a new masked pixel lies within 2.5 pixels.
- Less smooth does not prove that the `BLOOM` pixels hold the right flux. That needs a star with a known spectrum.

This is an unofficial note. It is not affiliated with or endorsed by IRSA, Caltech, JPL or NASA.

## References

[1] SPHEREx Explanatory Supplement, version 2.1, 10 November 2026, <https://irsa.ipac.caltech.edu/data/SPHEREx/docs/SPHEREx_Expsupp.pdf>. The file `SPHEREx_Expsupp_QR.pdf` in the same folder is version 2.0; its Section 3.2.1 differs only in spelling.

[2] C. Fazar et al. 2026, "A bestiary of low-level electrical artifacts in SPHEREx flight data", <https://arxiv.org/abs/2608.09862>.

[3] SPHEREx Quick Release overview, IRSA, <https://irsa.ipac.caltech.edu/data/SPHEREx/docs/overview_qr.html>, read on 22 December 2026.

[4] Spectrophotometry Tool help page, IRSA, <https://irsa.ipac.caltech.edu/onlinehelp/spherex/spherex/sp.html>, read on 22 December 2026.

Data: SPHEREx QR2 (doi:10.26131/IRSA652), QR3 (doi:10.26131/IRSA662) and DR1 (doi:10.26131/IRSA678) spectral images. This publication makes use of data products from the Spectro-Photometer for the History of the Universe, Epoch of Reionization and Ices Explorer (SPHEREx), which is a joint project of the Jet Propulsion Laboratory and the California Institute of Technology, and is funded by the National Aeronautics and Space Administration. This research has made use of the NASA/IPAC Infrared Science Archive, which is funded by the National Aeronautics and Space Administration and operated by the California Institute of Technology.
