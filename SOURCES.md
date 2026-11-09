# Sources (SPHEREx Quick Release spectrum checker)

Pages and files were read on 2026-10-16 (UTC) unless a section gives another date. Raw downloads live in `data/raw/` and `data/cache/` (git-ignored).

## 1. The two IRSA documents this checker is built on

### 1a. SPHEREx Explanatory Supplement (PDF)
- URL: https://irsa.ipac.caltech.edu/data/SPHEREx/docs/SPHEREx_Expsupp_QR.pdf
- SSDC-DP-017, SPHEREx Explanatory Supplement, **Version 2.0, 2026-08-25**, 82 pages (SPHEREx Science Data Center Team). The change record (p. 3) says version 2.0 describes pipeline version R7. The printed page number equals the PDF page index.
- Used from it:
  - **Table 16, "Image pixel flags used in spectral images at Level 2", pp. 31-33** (Sect. 3.2.5): symbolic name, bit number and description of 23 pixel flags: TRANSIENT 0, OVERFLOW 1, SUR_ERROR 2, NONFUNC 6, DICHROIC 7, MISSING_DATA 9, HOT 10, COLD 11, FULLSAMPLE 12, PHANMISS 14, NONLINEAR 15, PERSIST 17, OUTLIER 19, CROSSTALK 20, SOURCE 21, GHOST 22, GHOST_FPA 23, GHOST_EXT 24, STREAK 25, BLOOM 26, SNOWBALL 27, HALO 28, SATELLITE_HALO 29.
  - **Sect. 3.3 "Photometric Measurements", pp. 40-43**: Note 1, photometric uncertainty correction (Eq. 19, 3 % of the flux added in quadrature, p. 42); Note 2, fit quality metric `fit_quality = <|p_k - m_k| / sigma_k>` over a circle of radius 2.5 SPHEREx pixels (Eq. 20, p. 42: "close to 1 for good fits and ... significantly larger if something went wrong"); the 12-step algorithm (p. 41-42: 15 x 15 background region, local background fitted with the flux); the flag lists for background masking and photometry masking (pp. 42-43); and the paragraph on the `flags` bitmask and the summary bit **CONTAINS_BAD_PIXEL (bit 32)** with its 19-flag list (p. 43).
  - **Sect. 2.4 "Known Limitations", p. 18**: "Pixels where the throughput is below 50% have the DICHROIC flag set (see Table 16)"; "users should exercise caution when working with sources in these areas".
  - **Sect. 1.3 (p. 6)**: band wavelength ranges (band 3: 1.636-2.421 um, band 4: 2.423-3.822 um), used only to place the dichroic join near 2.42 um in the synthetic fixture.
  - Page 44 (Sect. 3.4.3): list of flags that the mosaic tool masks (not used by the checker).
- The name `FIT_ERROR` appears nowhere in it. CONTAINS_BAD_PIXEL is mentioned only on p. 43, not in Table 16.
- `scripts/verify_flags_against_docs.py` re-extracts Table 16 from the PDF and compares name and bit number with `src/spherex_flags/flags.py`.

### 1b. IRSA online help, Spectrophotometry Tool
- Help entry page: https://irsa.ipac.caltech.edu/onlinehelp/spherex/#id=spectrophotometry. The page behind it, which holds the text: **https://irsa.ipac.caltech.edu/onlinehelp/spherex/spherex/sp.html**.
- Used from it:
  - Section "Outputs": the output columns `wavelength` (um), `flux` (uJy), `flux_err` (uJy), `lambda_width` (um), `flags` (integer bitmask), `fit_ql` (formula `<|p_k - m_k| / sigma_k>`, "Values near 1 indicate good fits; larger values suggest potential problems"), `flux_bkg`, `lvf_id`, `det_id`, `deep_flg`, `mjd`, `data_collection`, `x_image`, `y_image`, `ra`, `dec`.
  - Section "Notes on SPHEREx Photometry Flags": the table of names, Python expressions, values and whether a bit can appear in images and in the spectrophotometry output; the sentence "The existence of any of these flags in the measurement should be considered a warning ... However, there are two exceptions. The first is DICHROIC (bit 7). ... users would be advised to be skeptical ... The second exception is FIT_ERROR (bit 33), indicating a failure to converge."; the list of pixel flags ignored when fitting.
  - Section "Exploring Bitflags": "measurements with flag values of 0 (no flags) or 2097152 (source mask) include only pixels in a nominal state"; "anything that starts with 429xxxxxxx is something to be suspicious about"; "The dichroic flag only matters between bands 3 and 4"; the Python snippet `dichroic = 1 << 7; np.where(phot_flags & dichroic)`; the example `flags = 4297064449`.
  - Output format: the tool saves a VOTable (file names `[ra]_[dec].xml`); IRSA Viewer can convert it. The tool is a UWS job (see 3a).
- **Finding that matters for correctness.** In the HTML source of the flag table, five rows are inside HTML comments and are therefore not shown to a reader: PHANTOM (bit 4), REFERENCE (5), SUR_MISMATCH (13), VAR_UNDER (16), PERSIST_UNK (18). Another comment says that BLOOM, SNOWBALL and HALO "are new and not yet available in the spectrophotometry tool output". The visible table has 25 rows (the 23 Supplement bits plus CONTAINS_BAD_PIXEL 32 and FIT_ERROR 33). `flags.py` follows the visible table and keeps the five hidden bits only as `HIDDEN_IN_HELP_SOURCE`.
- `scripts/verify_flags_against_docs.py` parses the page source (visible and commented rows) and compares them with the code.

## 2. Other IRSA pages

| URL | Used for |
|---|---|
| https://irsa.ipac.caltech.edu/onlinehelp/spherex/spherex/spectra.html | the Spectra tool identifies the axis columns `flux` and `flux_err` in uJy |
| https://irsa.ipac.caltech.edu/onlinehelp/spherex/spherex/api.html | the Data Explorer URL API only opens search panels; it has no spectrophotometry endpoint |
| https://irsa.ipac.caltech.edu/onlinehelp/spherex/spherex/cutouts.html and https://irsa.ipac.caltech.edu/data/SPHEREx/docs/cutout_tool.html | cutouts keep all five extensions; the five HDUs IMAGE, FLAGS, VARIANCE, ZODI, PSF |
| https://irsa.ipac.caltech.edu/onlinehelp/spherex/spherex/downloads.html | "the spectrophotometry tool is type = UWS" (a Job Monitor job, started from the web app) |
| https://irsa.ipac.caltech.edu/data/SPHEREx/docs/overview_qr.html | QR1/QR2/QR3 history, DOIs 10.26131/IRSA629 (QR1), 10.26131/IRSA652 (QR2), 10.26131/IRSA662 (QR3), acknowledgement text |
| https://irsa.ipac.caltech.edu/ibe/cutouts.html | cutout parameters (`center`, `size`); "All extensions are cut out in the same way"; SPHEREx cutouts are not gzipped |
| https://github.com/Caltech-IPAC/spherex-archive-documentation (`documentation/spherex_data_access.md`) | SIA2 collections `spherex_qr2`, `spherex_qr3` and the cloud bucket; no programmatic spectrophotometry interface is documented there |
| https://github.com/Caltech-IPAC/irsa-tutorials (`tutorials/spherex/`) and the rendered notebooks https://caltech-ipac.github.io/irsa-tutorials/spherex-cutouts/, `.../spherex-psf/`, `.../spherex-intro/`, `.../spherex-source-discovery-tool-demo/` | the TAP query on `spherex.artifact` and `spherex.plane`; reading `IMAGE`, `FLAGS`, `VARIANCE` and the `WCS-WAVE` table; the wavelength lookup `WCS(header, fobj=hdul, key="W")`; the ePSF recipe (Sect. 5-7 of the PSF tutorial: files in `qr3/epsf`, 5x oversampling, render at pixel centres, normalise to unit sum); the aperture-photometry `bad_flags` list of the source discovery tool |

- Explanatory Supplement, Table 16 (p. 32), DICHROIC (bit 7): "Pixels in the 'dark corners' of Bands 3 and 4, where the 'smile' effect results in pixels with a bandpass incompatible with which side of the dichroic they are on. This flag indicates pixels with low expected throughput that are not usefully calibrateable or of value for photometry.". This is stronger wording than the help page's "skeptical"; the classifier keeps DICHROIC as its own serious class either way.

## 3. How a Quick Release spectrum is produced and retrieved

### 3a. Is there a programmatic interface to the Spectrophotometry Tool?
- **None is documented** in the pages read. The tool runs inside the SPHEREx Data Explorer as a UWS job (minutes to hours; at most 20 sources per job and 2 jobs at once, per the help page). The Data Explorer URL API (`api.html`) covers spectral image search only, and `spherex-archive-documentation` and `irsa-tutorials` contain no spectrophotometry endpoint. This rests on reading those pages and repositories: "not documented", not "does not exist".
- An IRSA slide deck at the IVOA Interop meeting (May 2025, wiki.ivoa.net, SPHEREx_VO_IRSA_laity_interopMay2025.pdf) appears to describe the tool as "UWS protocol - callable via SPHEREx portal or directly"; the deck itself could not be opened, so this is not verified. The UWS service and the web app's internal endpoints were not called.

### 3b. The route this repository uses (documented, public, programmatic)
The Quick Release products are **spectral images**, not spectra. A spectrum for one position is made by measuring the position in every image that covers it.
1. Coverage: IRSA TAP (`https://irsa.ipac.caltech.edu/TAP`), tables `spherex.artifact` and `spherex.plane`, ADQL `CONTAINS(POINT('ICRS', ra, dec), p.poly)`; the exact text is `spherex_flags.irsa.coverage_query` and is saved in each `results/<slug>/run.json`. It is the query of the IRSA cutout and PSF tutorials. On 2026-10-16 the tables returned QR2 images only.
2. Pixels: IRSA's image server `https://irsa.ipac.caltech.edu/ibe/data/spherex/qr2/level2/...` answers HTTP range requests (checked: HTTP 206). A cutout from the cutout service is about 5 MB because it carries the 101 x 101 x 121 PSF cube, so for about 300 images per position the code reads only the headers, 15 pixel rows of `IMAGE`, `FLAGS`, `VARIANCE` and the `WCS-WAVE` table (about 0.5 MB per image). `scripts/validate_against_cutout.py` compares these arrays with the official cutout service for one image (identical, see README).
3. PSF: the ePSF calibration files that the PSF tutorial recommends (public S3 bucket `nasa-irsa-spherex`, `qr3/epsf/cal-epsf-v1-2026-191/{1,2,4,5,6}/` and `cal-epsf-v2-2026-191/3/`, 48 MB, `scripts/fetch_epsf.py`). The tutorial says it is "safe to just exchange the PSFs" for QR2 images.
4. Photometry: the repository's own point-source forced photometry that follows Supplement Sect. 3.3 (`src/spherex_flags/photometry.py`). It is **not** the IRSA tool and says so in every output.

## 4. Queries (UTC date 2026-10-16)

Each source's own queries (SIMBAD, IRSA TAP 2MASS, Gaia TAP, IRSA TAP coverage, with the number of images and the byte counts) are saved in `results/<slug>/run.json`. Services:
- SIMBAD TAP: https://simbad.cds.unistra.fr/simbad/sim-tap (name to position and proper motion)
- IRSA TAP: https://irsa.ipac.caltech.edu/TAP (`fp_psc` for 2MASS point sources, `spherex.artifact`, `spherex.plane`)
- Gaia TAP: https://gea.esac.esa.int/tap-server/tap (`gaiadr3.gaia_source`, proper motion)
- IRSA image server (range requests) and the cutout service (one validation cutout)
- S3 bucket `nasa-irsa-spherex` (ePSF files)

Exploratory queries that chose the targets (not saved in `run.json`): IRSA TAP `fp_psc` in a 0.5 deg cone around RA 150, Dec +30 with `ph_qual='AAA'`, `cc_flg='000'`, `gal_contam=0`, `mp_flg=0`, `ext_key IS NULL`, then a 60 arcsec nearest-neighbour cut using all 2MASS sources with Ks < 16 in the same cone. Candidates were picked by magnitude (Ks 8 to 10 and Ks 12.8 to 13.6). The very faint star came from a Gaia TAP query (`gaiadr3.gaia_source`, 0.25 deg cone around RA 150, Dec +30, `phot_g_mean_mag` between 18.8 and 19.4) with a nearest-neighbour cut at 40 arcsec among all Gaia sources with G < 21 in the same cone; Gaia DR3 743972413947537664 (G 19.33, proper motion 0.6 and -0.3 mas/yr) was taken because its nearest neighbour is 75.7 arcsec away.

## 5. Used to reproduce one published number
- 2MASS isophotal wavelengths and zero-magnitude fluxes, Cohen et al. (2003) via https://irsa.ipac.caltech.edu/data/2MASS/docs/releases/allsky/doc/sec6_4a.html, Table 1: J 1.235 um 1594 Jy, H 1.662 um 1024 Jy, Ks 2.159 um 666.7 Jy. 2MASS magnitudes of the targets come from IRSA TAP `fp_psc`. Used by `scripts/compare_2mass.py` (see README, Results).

## 6. Acknowledgement pages and the pipeline paper (2026-10-18)

| URL | Used for |
|---|---|
| https://irsa.ipac.caltech.edu/Missions/spherex.html | SPHEREx acknowledgement sentence |
| https://irsa.ipac.caltech.edu/data/SPHEREx/docs/overview_qr.html | same sentence; DOI 10.26131/IRSA652 for QR2 (also 10.26131/IRSA629 QR1 and 10.26131/IRSA662 QR3); "please cite the appropriate Digital Object Identifier" |
| https://irsa.ipac.caltech.edu/ack.html | IRSA acknowledgement sentence (item 2 on the page) |
| https://irsa.ipac.caltech.edu/Missions/2mass.html | the standard 2MASS acknowledgement |
| https://gea.esac.esa.int/archive/documentation/GDR3/Miscellaneous/sec_credit_and_citation_instructions/ | Gaia DR3 acknowledgement. The ESA page https://www.cosmos.esa.int/web/gaia/dr3 has no acknowledgement text; the Gaia Archive documentation page does |
| https://cds.unistra.fr/help/acknowledgement/ | SIMBAD acknowledgement sentence |
| https://arxiv.org/abs/2511.15823 | "The SPHEREx Image and Spectrophotometry Processing Pipeline" (first author Akeson, Rachel) |

## 7. A real Tool output file (2026-11-09)

No real Tool output file was found in public sources, so one was made by running the Tool by hand in the browser (https://irsa.ipac.caltech.edu/applications/spherex/, Spectrophotometry Tool, single object "149.7728 30.2069 equ j2000", point-source model, default options). It is saved as `results/irsa_tool_check/tool_output_149.7728_30.2069.xml`; see README Results item 7.

## 8. The DR1 (R7) reprocessing (2026-11-19)

### What the reprocessing is and when it came out

| URL | Used for |
|---|---|
| https://irsa.ipac.caltech.edu/news.html | "November 12, 2026: SPHEREx DR1. SPHEREx Data Release 1 (DR1) is now available at IRSA. DR1 includes reprocessed spectral images that form a uniformly processed dataset with Quick Release 3 (QR3). It also includes an all-sky spectral cube covering 102 spectral channels"; "September 16, 2026: SPHEREx QR3 ... The SPHEREx Spectrophotometry Tool has also been updated to use the improved calibrations" |
| https://irsa.ipac.caltech.edu/data/SPHEREx/docs/overview_dr1.html | "IRSA released SPHEREx Data Release 1 (DR1) in November 2026. DR1 includes reprocessed versions of the QR2 spectral images"; DOIs 10.26131/IRSA678 (DR1 spectral images) and 10.26131/IRSA679 (all-sky cube); directory `/ibe/data/spherex/dr1/level2` |
| https://irsa.ipac.caltech.edu/data/SPHEREx/docs/overview_qr.html | "With the release of DR1, QR2 data are no longer returned in IRSA or VO searches, but remain available for direct download through February 2027" |
| https://irsa.ipac.caltech.edu/data/SPHEREx/docs/SPHEREx_Expsupp.pdf | SSDC-DP-017 **Version 2.1, 2026-11-10** (84 pages, 30 MB, `Last-Modified: Tue, 10 Nov 2026`). Change record: "2.0, 2026-08-25: Major update for pipeline version R7. Includes significant updates to the following modules: Persistence Masks, Bad Pixel Flagging, Fine Astrometry, Outliers Pixel Detection, Zodi Prediction, Photometric Measurements, Point Spread Function, Spectral Channels". Sect. 2.1 (p. 11): the Year 1 reprocessing "produced the DR1 products ... pipeline versions R7.0 and up"; images made with R7 "are labeled as DR1 for reprocessed survey 1 and 2 data and QR3 for survey 3 and 4 data"; "The spectrophotometry tool has been updated to apply the new gain calibrations to QR2 data." Sect. 3.2.4 (pp. 30-32, persistence masks) and Table 16 (pp. 33-35, 23 pixel flags) |
| https://irsa.ipac.caltech.edu/onlinehelp/spherex/spherex/sp.html | the Tool help page, `Last-Modified: Thu, 12 Nov 2026 18:20:34 GMT` (59 130 bytes; 58 917 bytes on 2026-10-16). The only text change found: "The primary data come from the SPHEREx Quick Release Spectral Images (version 2 or 3)". No mention of DR1 or R7. Its flag table is unchanged (checked by `scripts/verify_flags_against_docs.py`, below) |

The reprocessing with pipeline R7 is DR1 (Supplement Sect. 2.1: Year 1, that is surveys 1 and 2, is DR1). The images of the 2MASS J09590546+3012246 position end in survey 2 (2026W19).

### Checks against the current documents

- `uv run python scripts/verify_flags_against_docs.py` on 2026-11-19, against the help page of 12 November and Supplement v2.1: `Supplement Version 2.1, 2026-11-10; Table 16 on pages 33 to 35`, `FIT_ERROR appears in the Supplement: False`, `OK: 25 visible help rows, 5 hidden rows, 23 Table 16 rows match the code`. The script now finds Table 16 by its caption, because it moved from pages 31-33 (v2.0) to pages 33-35 (v2.1).
- IRSA TAP on 2026-11-19, the same coverage query as in 3b for the position of 2MASS J09590546+3012246: 240 images, all `dr1`, pipeline version 7.0.5, the last one 2026W19_2A. On 2026-10-16 the same query returned 225 `qr2` images.
- The public S3 bucket `nasa-irsa-spherex`, listing with prefix `dr1/epsf/`: the ePSF files carry the same version tags as `qr3/epsf/` (`cal-epsf-v1-2026-191`, `cal-epsf-v2-2026-191`), so `scripts/fetch_epsf.py` serves DR1 images as well.
- The FLAGS extension of a DR1 image is tile-compressed (RICE_1, one row per tile, `ZIMAGE = T` in the header read from `ibe/data/spherex/dr1/level2/2025W18_1B/l2b-v27-2026-196/1/level2_2025W18_1B_0306_1D1_spx_l2b-v27-2026-196.fits`), where the QR2 FLAGS extension was a plain 32-bit image. The first DR1 extraction failed on all 238 readable images for that reason (`ValueError: operands could not be broadcast together with shapes (15,15) (15,0)`); `RemoteMEF.read_compressed_band` now reads it.
- astropy documentation: reading a tile-compressed image through `fits.open(...)[1].data` returns the decompressed numpy array; `CompImageHDU` tiles are one row by default (docs: `usage/unfamiliar.rst`, `appendix/history.rst`, `CHANGES.rst` v5.3 for `tile_shape`). The reader builds a small compressed HDU from the wanted rows and lets astropy decompress it (the FITS standard layout of the table and heap, Sect. 10.1).

### The one point where the own fit and the Tool disagreed

`uv run python scripts/explain_flag_difference.py results/star_faint_2mass_09590546p3012246/spectrum.csv results/irsa_tool_check/tool_output_149.7728_30.2069.xml results/irsa_tool_check/flag_difference.json` (one range read of the FLAGS plane of the QR2 image `2026W18_1A_0385_4`, detector 5). Result in `results/irsa_tool_check/flag_difference.json`: one PERSIST pixel, 2.494 pixels from the position of the own fit and 2.525 pixels from the position in the Tool file (`x_image`, `y_image`); the circle of the own fit has radius 2.5.

## 9. Public routes to the Tool, second check (2026-11-24)

| URL | What it says |
|---|---|
| .../spherex/api.html | The Data Explorer API is one URL pattern, `https://irsa.ipac.caltech.edu/applications/spherex/?api=spectral-images&...`, that opens or runs a Spectral Image search in the browser; there is no parameter for the Spectrophotometry Tool |
| .../spherex/downloads.html | Job Monitor: "the spectrophotometry tool is type = UWS -- UWS is Universal Worker Service"; two running jobs per user; jobs older than 2 weeks disappear. It describes the web app's job handling and gives no endpoint or client |
| .../spherex/sp.html | The Tool "performs forced photometry" with The Tractor, point-source or Sersic model, run from the web app; results are saved as a VOTable through "Prepare Download"; the output has a `data_collection` column (`qr2`, `qr3` or `dr1`). No API section |
| https://irsa.ipac.caltech.edu/TAP/tables | `spherex.*` tables: `spherex`, `artifact`, `obscore`, `observation`, `plane`, `provenance_input`. Images and provenance only, no spectra |
| irsa-tutorials, `tutorials/spherex/` (GitHub) | intro, cutouts, hipscube, mosaic, psf, source_discovery. The hipscube notebook says the Tool should be used for scientific spectra; the psf notebook shows how to use the ePSF in Tractor and warns that results can differ from the Tool |
| astroquery `Irsa` docs and repository | `query_sia`, `query_tap`, `query_region`, MOST (which lists SPHEREx frames). No Spectrophotometry Tool method (code search for "spectrophotometry" and "spherex" finds only keyword lists and the MOST page) |

No documented public API for the Spectrophotometry Tool was found, so the DR1 run was made by hand in the browser, like the first one.

## 10. IRSA's Python notebook for the Spectrophotometry Tool (2026-12-09)

| URL | What it says or provides |
|---|---|
| https://caltech-ipac.github.io/irsa-tutorials/spherex-spectrophotometry-tool/ | "SPHEREx Standalone Spectrophotometry Tool": runs the Tool's forced photometry in Python; the code "is equivalent to the IRSA SPHEREx Spectrophotometry online tool in multi-object mode", with the neighbours taken from a Gaia DR3 query within about 0.8 arcmin; "not equivalent to requesting a single-source spectrum". Page says last updated 2026-12-03; the notebook says "Updated: 30 November 2026" |
| https://caltech-ipac.github.io/irsa-tutorials/spherex/ | Index of the SPHEREx tutorials; lists the Spectrophotometry Tool notebook; page dated 2026-12-06 |
| https://github.com/Caltech-IPAC/irsa-tutorials, `tutorials/spherex/spherex_spectrophotometry/` | `spherex_spectrophotometry_tool.md` (the notebook, MyST), `conda-spherex_spt.yml`, `build-spherex_spt-env.sh`; the directory was last changed in commit `147709833e0859aa7bb2b6c170ddb69c4cef8f4d` (2026-11-30); repository head when fetched `0f1e736b7136952a1044943415e7dc8a83c9bc7a`; licence BSD-3-Clause (GitHub API) |
| https://github.com/Caltech-IPAC/spherex-pipelines (commit `2cd6ca41e5c204a0e1b3ecf803c666fcd052f469`, tag 7.1.1+public.1) and https://github.com/Caltech-IPAC/tractor-spherex (commit `066680f0`) | The two packages the build script installs |
| conda-forge `astrometry` (api.anaconda.org/package/conda-forge/astrometry): platforms linux-64 and osx-64, version 0.97 | Why the environment file does not solve on osx-arm64 |
| PyPI `kete` (pypi.org/pypi/kete/json): releases 1.x have wheels for macOS arm64 and manylinux x86_64, none for macOS x86_64 | Why the osx-64 route fails at `pip install "kete<2.0"` |

Queries: IRSA TAP at https://irsa.ipac.caltech.edu/TAP, `spherex.obscore`, `CONTAINS(POINT('ICRS', 149.7728, 30.2069), s_region) = 1 AND obs_intent = 'science'` (240 rows, all `spherex_dr1`), the same for `obs_id = '2026W18_2A_0310_2'` (detector 2 only), and IRSA's Gaia DR3 table within 0.797 arcmin (one source). Everything else in `results/irsa_notebook/README.md` comes from the files in that folder.

## 11. QR2 against DR1 for five sources, and the tech note (2026-12-22)

| Source | What it was used for |
|---|---|
| https://irsa.ipac.caltech.edu/data/SPHEREx/docs/SPHEREx_Expsupp.pdf (v2.1, 2026-11-10) | Sect. 3.2.1 (p. 24 to 28): BLOOM, SNOWBALL, HALO, SATELLITE_HALO; "the 4 immediate edge-adjacent neighbors are set to the HALO flag"; Eq. 1, radius sqrt(2 n) for a snowball of n pixels. Sect. 3.3 (p. 44 to 45): the eleven flags left out of the photometry fit, Eq. 20 for `fit_ql`. Sect. 3.4.10 (p. 50): masking "introduced starting with planning period 2025W51 1A (December 2025) and pipeline version 6.5. Quick Release 2 images from prior planning periods have these artifacts unmasked." Table 4 (p. 24): pipeline versions |
| .../SPHEREx_Expsupp_QR.pdf (v2.0, 2026-08-25, `Last-Modified: Thu, 10 Sep 2026`) | Sect. 3.2.1 compared with v2.1 by `diff`: only spelling differs ("and and", NONFUNCT) |
| https://irsa.ipac.caltech.edu/data/SPHEREx/docs/overview_qr.html | "With the release of DR1, QR2 data are no longer returned in IRSA or VO searches, but remain available for direct download through February 2027." DOIs of QR2 and QR3 |
| https://irsa.ipac.caltech.edu/data/SPHEREx/docs/overview_dr1.html | DOI of the DR1 spectral images, 10.26131/IRSA678 |
| https://irsa.ipac.caltech.edu/onlinehelp/spherex/spherex/sp.html | "Pixels with any of the following flags will be ignored when fitting with Tractor": the same eleven flags. On `fit_ql`: "Values near 1 indicate good fits; larger values suggest potential problems." FIT_ERROR (bit 33): "indicating a failure to converge" |
| https://arxiv.org/abs/2608.09862 (Fazar et al. 2026) | Sect. 3 and 4: how BLOOM, SNOWBALL and HALO are set, excess signal around snowballs (Fig. 5 to 7) |
| `spherex-pipelines` 7.1.1+public.1, `spx_tasks/perform_forced_photometry.py` | Masked pixels are set to 0 with 1000 times the largest variance; 5-pixel windows with a 3-pixel frame, so 11 x 11 pixels are fitted |
| https://nasa-irsa-spherex.s3.us-east-1.amazonaws.com/ (IRSA's public bucket, https://irsa.ipac.caltech.edu/cloud_access/) | QR2 and DR1 image files; stamps of 4 images read from the bucket and from IRSA's server are identical, and stamps of 4 whole files read with astropy are identical |

Coverage query: the one of section 3b, run on 2026-12-22 for each source (240 to 302 DR1 images per source; the lists are kept next to the cached stamps, not in git). Both releases use the target positions and proper motions of the October run.
