# IRSA's Python notebook against the web Spectrophotometry Tool, for one star

Run on 2026-12-09 (UTC) for 2MASS J09590546+3012246 (typed position RA 149.7728, Dec 30.2069, the Ks 13.50 star of
the other results here). Everything below comes from the files in this folder; the numbers can be re-made with the
commands at the end.

## Question

IRSA released a Python notebook version of the Spectrophotometry Tool on 2026-12-07
(<https://caltech-ipac.github.io/irsa-tutorials/spherex-spectrophotometry-tool/>). It says its code is equivalent to
the web Tool in multi-object mode. Do the flags of its output agree with the web Tool run of 2026-11-24 on DR1
(`results/tool_dr1/`, one object), can this checker read the file the notebook writes, and if not, what stopped it?

## Answer in numbers

| | web Tool, 24 Nov (DR1) | notebook, as released | notebook, target at the typed position |
|---|---|---|---|
| points | 241 | 240 | 240 |
| clean / warning / DICHROIC / FIT_ERROR | 213 / 27 / 1 / 0 | 212 / 27 / 1 / 0 | 212 / 27 / 1 / 0 |
| points paired with the web run (on `lvf_id`) | | 240 | 240 |
| paired points with identical flags | | 238 | 240 |
| paired points with different flags | | 2 | 0 |
| flux, notebook over web, median (10th to 90th percentile) | | 1.010 (0.987 to 1.032) | 1.000 (all 240 equal) |
| `fit_ql` difference, notebook minus web: median, largest absolute | | -0.09, 0.82 | 0 on all 240 |
| `flux_err` ratio, notebook over web: 10th to 90th percentile | | 0.992 to 1.022 | 1 on all 240 |

1. **The checker reads the notebook's output.** `spherex-flags check` read the ECSV (the notebook's default), the
   VOTable and the IVOA SDM FITS file it can also write. The ECSV and the VOTable worked unchanged. The SDM file names
   its columns `WAVELENGTH, FLUX, ERROR, QUALITY`, so the reader now maps `ERROR` and `QUALITY` to `flux_err` and
   `flags` (`spectrum.py`, with tests). All three formats give 212 clean, 27 warning, 1 DICHROIC, 0 FIT_ERROR.
2. **The flags agree on 238 of 240 shared points; the two that differ come from the target position.** As released,
   the notebook fits the target at its Gaia DR3 position moved to the mean epoch of the images (MJD 61055.554), which is
   0.43 arcsec (0.07 pixel) from the position typed into the web Tool. The two flag differences are one point
   (lvf_id 202545201051332, detector 2, 1.561 um) that is a warning in the web run (CONTAINS_BAD_PIXEL and HALO) and clean
   in the notebook run, and one point (lvf_id 202618101038545, detector 5, 4.216 um) that is clean in the web run and a
   warning in the notebook run (CONTAINS_BAD_PIXEL and PERSIST). The median flux ratio is 1.010 and the median absolute difference 1.5 percent; 149 of 240 points differ
   by more than 1 percent and 10 by more than 5 percent (the largest ratio is 1.45, on a point with signal-to-noise 2.3). The difference in flux, in units of the web run's
   `flux_err`, has an rms of 0.42 and a largest value of 2.1 (`web_tool_vs_notebook_details.json`).
3. **With the target at the typed position, the notebook reproduces the web Tool exactly.** The control run
   (`fixed_position/`) changes one thing in the notebook: the target is fitted at RA 149.7728, Dec 30.2069. All 240
   shared points then have identical flags, and `flux`, `flux_err`, `flux_err_tractor`, `fit_ql`, `flux_bkg`,
   `lambda`, `lambda_width`, `x_image` and `y_image` are equal to the last digit the files store.
4. **One point is only in the web run.** Detector 5 of exposure 2026W18_2A_0310_2 (4.437 um, clean; its `y_image` is 1.27, the
   smallest of any point in the web file, the next one is 4.87). The notebook picks its images with a TAP query,
   `CONTAINS(POINT(...), s_region) = 1` on `spherex.obscore`, and that query returns 240 images for this position:
   for exposure 2026W18_2A_0310_2 it returns detector 2 and not detector 5. The web Tool measured both. The image is in
   the archive: on 2026-12-13 `spherex.obscore` listed all six detectors of this exposure (collection `spherex_dr1`),
   so this is not a missing image. The `s_region` of detector 5 is a four-corner outline that does not contain the
   position (about 23 arcsec outside it, a flat-sky estimate from the polygon's corners), while the web run's
   `y_image` puts the star 1.27 pixels inside the real detector edge. The footprint test of the notebook's query
   therefore leaves out an image that holds the star close to its edge.

## Both open points, explained (checked against IRSA's public pages on 2026-12-13)

- **Position.** IRSA's help page for the Spectrophotometry Tool says the tool "does not fit the position; it uses the
  exact position as entered by the user or returned from the name resolver"
  (<https://irsa.ipac.caltech.edu/onlinehelp/spherex/spherex/sp.html>, section "Evaluating Photometry Tool Outputs"), and
  the search help says a typed name is resolved by NED then SIMBAD or SIMBAD then NED
  (<https://irsa.ipac.caltech.edu/onlinehelp/spherex/spherex/searching.html>). We typed coordinates, so the web run
  used RA 149.7728, Dec 30.2069 as typed. The notebook's code takes the target to be the closest Gaia DR3 source within
  15 arcsec of the coordinates it is given, moved with the Gaia proper motion to the mean epoch of the images, and uses the
  given coordinates only when no Gaia source is that close
  (<https://caltech-ipac.github.io/irsa-tutorials/spherex-spectrophotometry-tool/>, Section 5 and the cell that builds the
  source catalogue). The 0.43 arcsec between the two positions is that choice, and the control run in item 3 confirms it.
- **Missing detector.** The Explanatory Supplement (v2.0, Section 3.2.12, p. 40) says the data quality assessment is
  made per spectral image band, so "some observations will not include all 6 bands in the archive". That is a real
  reason why a detector can be absent from a query. It is not the reason here, because the archive table lists detector 5
  of this exposure; the notebook's query misses it because of the footprint outline described in item 4.
5. **This field has no neighbours to fit.** The notebook's Gaia DR3 query within 0.80 arcmin returned one source, the
   target, so "multi-object mode" is the same fit as "single object" here, apart from the position. The multi-object
   mode of the web Tool (an uploaded source table) was not run.

## What was needed to run it

IRSA's notebook documents a conda environment (`conda-spherex_spt.yml`) and a build script
(`build-spherex_spt-env.sh`). On an Apple silicon Mac (macOS, 12 cores, 32 GB) they do not install as written:

- conda-forge has `astrometry` only for linux-64 and osx-64, so the file does not solve on osx-arm64.
- Forcing osx-64 (conda-forge `astrometry` under Rosetta) solves the conda part, but the pip part then fails: `kete<2.0`
  has macOS wheels for arm64 only (pip: "No matching distribution found for kete<2.0").
- Working route used: micromamba, osx-arm64, `conda-spherex_spt.yml` without the `astrometry` line, then
  `build-spherex_spt-env.sh` as written (tractor-spherex 066680f0, spherex-pipelines 7.1.1+public.1, Python 3.13.0).
  tractor imports `astrometry.util` (pure Python: `miscutils`, `ttime`, `starutil_numpy`), so those `.py` files of
  astrometry.net 0.97 were copied from the conda-forge osx-64 package into the environment's site-packages. With that,
  `from spx_tasks.l3a import L3aTask` and the other imports of notebook Section 1 work. pip also reports that
  botocore 1.44.21 does not match what aiobotocore 3.10.0 wants; `s3fs` still read the public bucket anonymously.
- The notebook reads IRSA's public S3 bucket without an account.

Changes to the notebook's code, all made by `scripts/irsa_notebook/prepare_notebook.py` (the notebook is fetched at
the pinned commit, so no copy of IRSA's text is kept here beyond the cells that were run):

- Section 2 parameters: target, `RA`, `DEC`, `MAX_IMAGES = None` (all images), `OUTPUT_DIR`.
  `INCLUDE_DEEP_FIELD`, `TIME_RANGE`, `DETECTORS` and the other options stay at their defaults.
- A first cell sets the `fork` start method. The notebook starts worker processes from functions defined in the
  notebook, and macOS starts workers with `spawn` by default, which cannot find them.
- A last cell also writes the VOTable and the SDM FITS file from the same table.
- Sections 9 and 10 (image panel, residual plots) only draw pictures and were not run.
- The control run (`--fixed-position`) adds one cell that sets the target source's `ra`, `dec`, `ref_ra`, `ref_dec` to
  the typed values.

Source of the notebook: `Caltech-IPAC/irsa-tutorials`, `tutorials/spherex/spherex_spectrophotometry/`
(BSD-3-Clause), file last changed in commit `147709833e0859aa7bb2b6c170ddb69c4cef8f4d` (2026-11-30, "Updated: 30
November 2026" in the notebook); repository head when fetched was `0f1e736b7136952a1044943415e7dc8a83c9bc7a`.

Cost: 240 images and 15 GB were downloaded from S3; the first run took 15.5 minutes (download-limited), the control run
4 minutes with the images cached.

## Files

- `irsa_spectrophotometry_notebook.ipynb`, `irsa_spectrophotometry_notebook.executed.ipynb`: the notebook as run (cells
  of Sections 1 to 8 with the changes above) and with its outputs (local paths removed).
- `spherex_spectrum_ra149.7728_dec30.2069.{ecsv,vot}` and `..._sdm.fits`: the three formats the notebook writes.
- `check/`: `spherex-flags check` on the ECSV (figure, per-point lists, summary).
- `web_tool_vs_notebook_{report.txt,summary.json,changes.csv,details.json}`: `spherex-flags compare` and
  `scripts/compare_notebook_with_tool.py`, web run against the notebook as released.
- `fixed_position/`: the same files for the control run, with its own `check/` and comparison.

## Re-make the comparison (no network)

```bash
uv run spherex-flags check results/irsa_notebook/spherex_spectrum_ra149.7728_dec30.2069.ecsv --out-dir out --name nb
uv run spherex-flags compare results/tool_dr1/tool_output_149.7728_30.2069_dr1.xml \
    results/irsa_notebook/spherex_spectrum_ra149.7728_dec30.2069.ecsv --old-label web_Tool_DR1 --new-label notebook_DR1
uv run python scripts/compare_notebook_with_tool.py results/tool_dr1/tool_output_149.7728_30.2069_dr1.xml \
    results/irsa_notebook/spherex_spectrum_ra149.7728_dec30.2069.ecsv out/details.json
```

To run the notebook again: set up the environment as described above, fetch `spherex_spectrophotometry_tool.md` from
the pinned commit, then `python -I scripts/irsa_notebook/prepare_notebook.py SOURCE.md run.ipynb --ra 149.7728
--dec 30.2069 --name "2MASS J09590546+3012246"` and `jupyter nbconvert --to notebook --execute run.ipynb`.

## Limits

- One star, one run of each kind. A crowded field (neighbours fitted together) was not tested, and neither was the web
  Tool in multi-object mode.
- The web Tool's software version is not recorded in its output, so what the control run shows is only that the notebook
  (spherex-pipelines 7.1.1+public.1) and the web Tool of 24 November give the same numbers at the same position. It
  does not show that the flags themselves are right.
- The position effect is shown for this star only: a shift of 0.07 pixel changed two flags out of 240.
- The footprint finding is one image of one exposure. How often the `s_region` outline of an image leaves out a star that the
  image holds was not measured. The distance of about 23 arcsec is a flat-sky estimate from the four corners in the table.
