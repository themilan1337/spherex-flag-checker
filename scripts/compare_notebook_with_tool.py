"""Compare the table written by IRSA's Python notebook with a web Spectrophotometry Tool file, point by point.

Both files are read with the checker's own reader. Points are paired by ``lvf_id`` (the Tool file also carries
``obs_publisher_did``; the notebook file does not). Writes one JSON with: the flag comparison (the same numbers as
``spherex-flags compare``), how the two runs differ in flux, flux_err, fit_ql, flux_bkg, wavelength and detector
position of the target, and the points that are in only one file.

Usage: uv run python scripts/compare_notebook_with_tool.py TOOL_FILE NOTEBOOK_FILE OUT.json
"""

from __future__ import annotations

import json
import sys

import numpy as np

from spherex_flags.compare import compare_tables
from spherex_flags.flags import decode
from spherex_flags.spectrum import read_spectrum


def _stats(values: np.ndarray) -> dict:
    values = np.asarray(values, float)
    values = values[np.isfinite(values)]
    return {
        "rms": float(np.sqrt(np.mean(values**2))),
        "n": int(len(values)),
        "median": float(np.median(values)),
        "p10": float(np.percentile(values, 10)),
        "p90": float(np.percentile(values, 90)),
        "max_abs": float(np.max(np.abs(values))),
    }


def main(tool_path: str, notebook_path: str, out_path: str) -> None:
    tool, nb = read_spectrum(tool_path), read_spectrum(notebook_path)
    summary, changes = compare_tables(tool, nb, "web_Tool_DR1", "notebook_DR1")
    tool_row = {int(v): i for i, v in enumerate(tool["lvf_id"])}
    nb_row = {int(v): i for i, v in enumerate(nb["lvf_id"])}
    shared = sorted(set(tool_row) & set(nb_row))
    t = np.array([tool_row[k] for k in shared])
    n = np.array([nb_row[k] for k in shared])

    def col(table, name):
        return np.asarray(table[name], float)

    differences = {
        "flux_ratio_notebook_over_tool": _stats(col(nb, "flux")[n] / col(tool, "flux")[t]),
        "flux_difference_in_units_of_tool_flux_err": _stats(
            (col(nb, "flux")[n] - col(tool, "flux")[t]) / col(tool, "flux_err")[t]
        ),
        "flux_err_ratio_notebook_over_tool": _stats(col(nb, "flux_err")[n] / col(tool, "flux_err")[t]),
        "fit_ql_difference_notebook_minus_tool": _stats(col(nb, "fit_ql")[n] - col(tool, "fit_ql")[t]),
        "flux_bkg_difference_uJy": _stats(col(nb, "flux_bkg")[n] - col(tool, "flux_bkg")[t]),
        "wavelength_difference_um": _stats(col(nb, "wavelength")[n] - col(tool, "wavelength")[t]),
        "x_image_difference_pix": _stats(col(nb, "x_image")[n] - col(tool, "x_image")[t]),
        "y_image_difference_pix": _stats(col(nb, "y_image")[n] - col(tool, "y_image")[t]),
        "flux_differs_by_more_than_1_percent": int(
            (np.abs(col(nb, "flux")[n] / col(tool, "flux")[t] - 1) > 0.01).sum()
        ),
        "flux_differs_by_more_than_5_percent": int(
            (np.abs(col(nb, "flux")[n] / col(tool, "flux")[t] - 1) > 0.05).sum()
        ),
    }
    only_tool = [
        {
            "lvf_id": k,
            "obs_publisher_did": str(tool["obs_publisher_did"][tool_row[k]]),
            "det_id": int(tool["det_id"][tool_row[k]]),
            "wavelength_um": float(tool["wavelength"][tool_row[k]]),
            "x_image": float(tool["x_image"][tool_row[k]]),
            "y_image": float(tool["y_image"][tool_row[k]]),
            "flags": int(tool["flags"][tool_row[k]]),
            "flag_names": decode(int(tool["flags"][tool_row[k]])),
        }
        for k in sorted(set(tool_row) - set(nb_row))
    ]
    only_nb = sorted(set(nb_row) - set(tool_row))
    result = {
        "tool_file": tool_path.rsplit("/", 1)[-1],
        "notebook_file": notebook_path.rsplit("/", 1)[-1],
        "tool_target_position_deg": [float(tool["ra"][0]), float(tool["dec"][0])],
        "notebook_target_position_deg": [float(nb["ra"][0]), float(nb["dec"][0])],
        "flags": {
            k: summary[k]
            for k in (
                "pairing",
                "old_points",
                "new_points",
                "paired",
                "flags_identical",
                "flags_changed",
                "only_old",
                "only_new",
                "classes_old",
                "classes_new",
                "class_transitions",
                "bits_gained",
                "bits_lost",
            )
        },  # fmt: skip
        "differences_on_shared_points": differences,
        "points_only_in_tool_file": only_tool,
        "points_only_in_notebook_file": only_nb,
        "changed_points": [
            {k: (v.item() if hasattr(v, "item") else v) for k, v in zip(changes.colnames, row, strict=True)}
            for row in changes[changes["status"] == "changed"]
        ],
    }
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main(*sys.argv[1:4])
