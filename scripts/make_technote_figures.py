"""Figures of technote/: the Tool run of the Ks 13.50 star, and the effect of the new masks on the other four sources.

    uv run python scripts/make_technote_figures.py

Reads the two saved Tool files and results/qr2_vs_dr1/*.csv; writes technote/fig1_tool_star.png and
technote/fig2_mask_effect.png.
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from spherex_flags.compare import pair_points
from spherex_flags.flags import FLAGS
from spherex_flags.spectrum import read_spectrum

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "technote"
INK, MUTED, GRID, REST = "#191919", "#5c6470", "#e4e7ec", "#aab2bd"
# colour and marker both carry the flag, so the figure also works in grey
STYLE = {"HALO": ("#1f5fae", "o"), "BLOOM": ("#d9591c", "D"), "NONFUNC": ("#0b8f74", "s")}
HALO, NONFUNC = FLAGS["HALO"].value, FLAGS["NONFUNC"].value
PANELS = [
    ("star_bright_2mass_09591989p3000275", "Ks 8.56 star"),
    ("galaxy_ngc4151", "NGC 4151 (galaxy)"),
    ("star_faintest_gaia_743972413947537664", "G 19.3 star"),
    ("star_verybright_hd189733", "HD 189733 (Ks 5.5)"),
]

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 8.5,
        "axes.edgecolor": "#c3c9d2",
        "axes.linewidth": 0.7,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
    }
)


def tool_star() -> None:
    old = read_spectrum(ROOT / "results/irsa_tool_check/tool_output_149.7728_30.2069.xml")
    new = read_spectrum(ROOT / "results/tool_dr1/tool_output_149.7728_30.2069_dr1.xml")
    pairs, _ = pair_points(old, new)
    a, b = np.array(pairs).T
    lam, ratio = np.asarray(new["wavelength"], float)[b], np.asarray(new["flux"], float)[b] / np.asarray(old["flux"])[a]
    gained = np.asarray(new["flags"], np.int64)[b] & ~np.asarray(old["flags"], np.int64)[a]
    changed = gained != 0
    fig, ax = plt.subplots(figsize=(6.9, 1.8), layout="constrained")
    ax.axhline(1, color="#8a93a0", lw=0.8, zorder=1)
    ax.scatter(
        lam[~changed], ratio[~changed], s=9, color=REST, lw=0, zorder=2, label=f"same flags ({(~changed).sum()})"
    )
    for name, bit in (("HALO", HALO), ("NONFUNC", NONFUNC)):
        pick = (gained & bit) != 0
        colour, marker = STYLE[name]
        ax.scatter(lam[pick], ratio[pick], s=36, marker=marker, color=colour, edgecolor="white", lw=0.8, zorder=3,
                   label=f"{name} gained ({pick.sum()})")  # fmt: skip
    for i in np.flatnonzero(changed & (ratio < 0.9)):
        ax.annotate(f"{ratio[i]:.2f}", (lam[i], ratio[i]), xytext=(7, 0), textcoords="offset points", va="center")
    ax.set(xlabel="Wavelength (µm)", ylabel="Flux, DR1 / QR2", xlim=(0.68, 5.12), ylim=(0.4, 1.12))
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="lower left", bbox_to_anchor=(0.2, 0), frameon=False, handletextpad=0.3)
    fig.savefig(OUT / "fig1_tool_star.png", dpi=300)
    plt.close(fig)


def group(bits: str) -> str | None:
    """BLOOM wins over HALO, HALO over the rest: the flag that takes most of the light out of the fit."""
    return next((n for n in ("BLOOM", "HALO") if n in bits.split(";")), None)


def mask_effect() -> None:
    fig, axes = plt.subplots(2, 2, figsize=(6.9, 3.7), sharex=True, sharey=True, layout="constrained")
    for ax, (slug, title) in zip(axes.flat, PANELS, strict=True):
        rows = [r for r in csv.DictReader(open(ROOT / f"results/qr2_vs_dr1/{slug}.csv")) if int(r["mask_changed"])]
        # fitted in QR2, but the DR1 mask leaves no pixel within 2.5 pixels of the source
        lost = [float(r["wavelength_um"]) for r in rows if r["flux_qr2_ujy"] != "nan" and r["flux_dr1_ujy"] == "nan"]
        masks = len(rows)
        rows = [r for r in rows if r["mask_effect_percent"] != "nan"]
        ax.axhspan(-1, 1, color="#f2f4f7", zorder=0, lw=0)
        ax.axhline(0, color="#8a93a0", lw=0.8, zorder=1)
        for name in (None, "HALO", "BLOOM"):
            pick = [r for r in rows if group(r["bits_newly_masked"]) == name]
            colour, marker = STYLE.get(name, (REST, "o"))
            x, y, e = (
                [float(r[c]) for r in pick]
                for c in ("wavelength_um", "mask_effect_percent", "mask_effect_error_percent")
            )
            ax.errorbar(x, y, yerr=e, fmt="none", ecolor=colour, elinewidth=0.7, alpha=0.5, zorder=2)
            ax.scatter(x, y, s=20 if name else 11, marker=marker, color=colour, edgecolor="white", lw=0.5, zorder=3,
                       label={None: "neither"}.get(name, name))  # fmt: skip
        if lost:
            ax.plot(lost, np.full(len(lost), 0.02), "|", transform=ax.get_xaxis_transform(), color=MUTED,
                    ms=7, mew=0.9)  # fmt: skip
            ax.text(5.1, 0.075, f"{len(lost)} {'point' if len(lost) == 1 else 'points'} (ticks): no usable pixel left",
                    transform=ax.get_xaxis_transform(), fontsize=7.5, color=MUTED, ha="right")  # fmt: skip
        ax.set_title(f"{title}: {masks} masks changed", loc="left", fontsize=8.8, fontweight="bold")
        ax.set_yscale("symlog", linthresh=1, linscale=0.6)
        ax.set(xlim=(0.68, 5.12), ylim=(-150, 550))
        ax.set_yticks([-100, -10, -1, 0, 1, 10, 100], ["-100%", "-10%", "-1%", "0", "+1%", "+10%", "+100%"])
        ax.minorticks_off()
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
    fig.supxlabel("Wavelength (µm)", fontsize=8.5)
    fig.supylabel("Flux change from the new mask alone", fontsize=8.5)
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles[::-1], [f"{t} newly masked" if t != "neither" else "other flags only" for t in labels[::-1]],
               loc="outside upper center", ncol=3, frameon=False)  # fmt: skip
    fig.savefig(OUT / "fig2_mask_effect.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    tool_star()
    mask_effect()
