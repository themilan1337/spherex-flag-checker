"""Turn IRSA's SPHEREx Spectrophotometry Tool notebook into a runnable .ipynb for one target.

Input: the tutorial's MyST source (spherex_spectrophotometry_tool.md, pinned commit in
results/irsa_notebook/RUN.md). Output: a notebook that is the tutorial's code cells for Sections 1 to 8
with only the Section 2 parameters changed, plus two small additions (marked "ADDED" in the cells):
a first cell that selects the fork start method (the notebook starts worker processes from functions
defined in the notebook; macOS starts workers with spawn by default, which cannot find them), and a
last cell that also writes the VOTable and the IVOA SDM FITS file, so the checker can be tried on
every format the notebook offers. Sections 9 and 10 (image panel, residuals) only draw pictures and are cut.

With --fixed-position the target is fitted at exactly (RA, DEC) as typed, instead of at the Gaia DR3 position moved to
the mean epoch of the images (the notebook's default). This is the one change made to the tutorial's logic, for a
control run: the web Tool fits at the typed position. It needs a field with a single Gaia source (asserted in the cell).

Usage: python -I prepare_notebook.py SOURCE.md OUT.ipynb --ra 149.7728 --dec 30.2069 --name "2MASS J09590546+3012246"
       [--max-images N] [--output-dir DIR] [--fixed-position]
"""

import argparse
import re

import jupytext
import nbformat

FORK_CELL = """# ADDED: macOS starts worker processes with spawn; the tutorial was written for fork (Linux).
import multiprocessing
multiprocessing.set_start_method("fork", force=True)
"""

SAVE_ALL_CELL = """# ADDED: write the other two formats the notebook offers, from the same spectrum table.
_stem = os.path.join(OUTPUT_DIR, f"spherex_spectrum_ra{RA:.4f}_dec{DEC:.4f}")
spectrum.write(f"{_stem}.vot", format="votable", overwrite=True)
_sdm = Table()
_sdm["WAVELENGTH"] = np.array(spectrum["lambda"], dtype=np.float64) * u.um
_sdm["FLUX"] = np.array(spectrum["flux"], dtype=np.float64) * u.uJy
_sdm["ERROR"] = np.array(spectrum["flux_err"], dtype=np.float64) * u.uJy
_sdm["QUALITY"] = np.array(spectrum["flags"], dtype=np.int32)
_sdm.meta.update({"EXTNAME": "SPECTRUM", "VOCLASS": "Spectrum-1.0", "TELESCOP": "SPHEREx",
                  "INSTRUME": "SPHEREx", "RA_TARG": RA, "DEC_TARG": DEC})
_sdm.write(f"{_stem}_sdm.fits", format="fits", overwrite=True)
print("also wrote", sorted(f for f in os.listdir(OUTPUT_DIR)))
"""


FIXED_POSITION = """
# ADDED (control run, --fixed-position): fit the target at the typed position, as the web Tool does.
assert len(srccat) == 1, "fixed-position control run is only defined for a single-source field"
for _c in ("ra", "ref_ra"):
    srccat[_c][0] = RA  # degrees, the column unit
for _c in ("dec", "ref_dec"):
    srccat[_c][0] = DEC
"""


def set_param(src: str, name: str, value: str) -> str:
    new, n = re.subn(rf"^{name} = .*$", f"{name} = {value}", src, count=1, flags=re.M)
    if n != 1:
        raise SystemExit(f"parameter {name} not found in the Section 2 cell")
    return new


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("out")
    ap.add_argument("--ra", type=float, required=True)
    ap.add_argument("--dec", type=float, required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--max-images", type=int, default=0, help="0 = all images")
    ap.add_argument("--output-dir", default="output")
    ap.add_argument("--fixed-position", action="store_true")
    a = ap.parse_args()

    nb = jupytext.read(a.source, fmt="md:myst")
    cut = next(i for i, c in enumerate(nb.cells) if c.cell_type == "markdown" and c.source.startswith("## 9."))
    cells = nb.cells[:cut]
    done = 0
    for c in cells:
        if c.cell_type == "code" and c.source.startswith("# --- Required ---"):
            s = set_param(c.source, "target_name", repr(a.name))
            s = set_param(s, "RA", f"{a.ra!r}")
            s = set_param(s, "DEC", f"{a.dec!r}")
            s = set_param(s, "MAX_IMAGES", "None" if a.max_images == 0 else str(a.max_images))
            s = set_param(s, "OUTPUT_DIR", repr(a.output_dir))
            c.source = s
            done += 1
    if a.fixed_position:
        hit = [c for c in cells if c.cell_type == "code" and "srccat = build_srccat_from_gaia(" in c.source]
        if len(hit) != 1:
            raise SystemExit("srccat cell not found exactly once")
        marker = "srccat = build_srccat_from_gaia(gaia_raw, RA, DEC, obs_epoch_mjd=_obs_epoch_mjd)\n"
        if marker not in hit[0].source:
            raise SystemExit("srccat call changed upstream; update the marker")
        hit[0].source = hit[0].source.replace(marker, marker + FIXED_POSITION, 1)
    if done != 1:
        raise SystemExit("Section 2 parameter cell not found exactly once")
    nb.cells = [nbformat.v4.new_code_cell(FORK_CELL), *cells, nbformat.v4.new_code_cell(SAVE_ALL_CELL)]
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "python3", "language": "python"}
    nbformat.write(nb, a.out)
    print(f"wrote {a.out}: {len(nb.cells)} cells")


if __name__ == "__main__":
    main()
