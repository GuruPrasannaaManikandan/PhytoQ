"""RCBD field layout generator, verifier, printable map, and FieldDataStore integration.

Default planning baseline (Phase 14):
- 6 cultivars x 3 treatments (T0_F0I, T1_0F0I, T2_0FI1) = 18 plots/block
- 5 blocks/season = 90 plots/season, 2 seasons = 180 plot-season assignments
- Configurable local meter coordinates only (never fabricates site GPS coordinates).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from src.field_data.storage.store import FieldDataStore, utc_now_iso

DEFAULT_CULTIVARS: Tuple[str, ...] = (
    "CH_CLARO",
    "RIBAND",
    "ARINA",
    "MONTALBANO",
    "EXTASE",
    "CELLULE",
)

DEFAULT_TREATMENTS: Dict[str, Dict[str, Any]] = {
    "T0_F0I": {"description": "Negative / Fungicide-Protected Control (GS31/GS39/GS55)", "inoculated": 0, "fungicide_protected": 1},
    "T1_0F0I": {"description": "Natural Infection Control (untreated, natural inoculum)", "inoculated": 0, "fungicide_protected": 0},
    "T2_0FI1": {"description": "Controlled Z. tritici Inoculation (untreated + spray)", "inoculated": 1, "fungicide_protected": 0},
}


@dataclass(frozen=True)
class FieldGeometry:
    """Configurable plot and buffer geometry in local meters (no fabricated GPS)."""

    plot_width_m: float = 1.5
    plot_length_m: float = 6.0
    alley_width_m: float = 1.5
    block_buffer_m: float = 2.0
    origin_x_m: float = 0.0
    origin_y_m: float = 0.0


def generate_rcbd_layout(
    season_id: str,
    n_blocks: int = 5,
    cultivars: Sequence[str] = DEFAULT_CULTIVARS,
    treatments: Sequence[str] = tuple(DEFAULT_TREATMENTS.keys()),
    seed: int = 2027,
    geometry: FieldGeometry = FieldGeometry(),
    excluded_plots: Mapping[str, str] | None = None,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Generate a reproducible RCBD layout for one season without silent replacements."""
    if n_blocks < 1:
        raise ValueError("n_blocks must be >= 1")
    combos = [(c, t) for c in cultivars for t in treatments]
    n_per_block = len(combos)
    rng = np.random.default_rng(seed)
    excl = dict(excluded_plots or {})

    rows: List[Dict[str, Any]] = []
    for b in range(1, n_blocks + 1):
        perm = rng.permutation(n_per_block)
        block_id = f"S{season_id}_B{b}"
        y_m = geometry.origin_y_m + (b - 1) * (geometry.plot_length_m + geometry.block_buffer_m)
        for pos_idx, combo_idx in enumerate(perm, start=1):
            cul, trt = combos[int(combo_idx)]
            plot_id = f"S{season_id}_B{b}_P{pos_idx:02d}"
            x_m = geometry.origin_x_m + (pos_idx - 1) * (geometry.plot_width_m + geometry.alley_width_m)
            status = "EXCLUDED" if plot_id in excl else "ACTIVE"
            reason = excl.get(plot_id, "")
            rows.append({
                "season_id": str(season_id),
                "block_id": block_id,
                "block_number": b,
                "plot_number": pos_idx,
                "plot_id": plot_id,
                "cultivar_id": cul,
                "treatment_id": trt,
                "x_local_m": round(x_m, 3),
                "y_local_m": round(y_m, 3),
                "width_m": geometry.plot_width_m,
                "length_m": geometry.plot_length_m,
                "alley_buffer_m": geometry.alley_width_m,
                "block_buffer_m": geometry.block_buffer_m,
                "label_text": f"{plot_id} | {cul} | {trt}",
                "status": status,
                "exclusion_reason": reason,
                "random_seed": seed,
            })

    df = pd.DataFrame(rows)
    meta = {
        "season_id": str(season_id),
        "n_blocks": n_blocks,
        "n_cultivars": len(cultivars),
        "n_treatments": len(treatments),
        "plots_per_block": n_per_block,
        "total_plots": len(df),
        "excluded_count": int((df["status"] == "EXCLUDED").sum()),
        "random_seed": seed,
        "geometry": asdict(geometry),
        "generated_at_utc": utc_now_iso(),
    }
    return df, meta


def verify_randomization(
    df: pd.DataFrame,
    n_blocks: int = 5,
    cultivars: Sequence[str] = DEFAULT_CULTIVARS,
    treatments: Sequence[str] = tuple(DEFAULT_TREATMENTS.keys()),
) -> Dict[str, Any]:
    """Prove all RCBD constraints: uniqueness, per-block completeness, and balance."""
    expected_combos = {(c, t) for c in cultivars for t in treatments}
    expected_total = n_blocks * len(expected_combos)
    if len(df) != expected_total:
        raise AssertionError(f"Expected {expected_total} plots, got {len(df)}")
    if df["plot_id"].nunique() != len(df):
        raise AssertionError("Duplicate plot_id detected in randomization")
    if df.groupby(["block_id", "plot_number"]).ngroups != len(df):
        raise AssertionError("Duplicate (block_id, plot_number) detected")

    for blk, grp in df.groupby("block_id"):
        blk_combos = set(zip(grp["cultivar_id"], grp["treatment_id"]))
        if blk_combos != expected_combos or len(grp) != len(expected_combos):
            raise AssertionError(f"Block {blk} does not contain all {len(expected_combos)} combinations once")

    combo_counts = df.groupby(["cultivar_id", "treatment_id"]).size()
    if not (combo_counts == n_blocks).all():
        raise AssertionError("Treatment-cultivar combinations are not balanced across blocks")

    return {
        "valid": True,
        "total_plots": len(df),
        "n_blocks": int(df["block_id"].nunique()),
        "active_plots": int((df["status"] == "ACTIVE").sum()),
        "excluded_plots": int((df["status"] == "EXCLUDED").sum()),
    }


def render_printable_field_map(df: pd.DataFrame) -> str:
    """Render an ASCII/Markdown printable block-by-plot field map."""
    lines = [f"# Printable Field Map — Season {df['season_id'].iloc[0]}", ""]
    for bnum, grp in df.sort_values(["block_number", "plot_number"]).groupby("block_number"):
        cells = []
        for _, r in grp.iterrows():
            tag = "[EXCL]" if r["status"] == "EXCLUDED" else ""
            cells.append(f"{r['plot_number']:02d}:{r['cultivar_id'][:4]}/{r['treatment_id']}{tag}")
        lines.append(f"Block {bnum}: " + " | ".join(cells))
    return "\n".join(lines)


def render_svg_field_map(df: pd.DataFrame, out_svg: Path) -> Path:
    """Render a vector SVG field map showing local meter coordinates, buffers, and treatments."""
    out_svg = Path(out_svg)
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    scale = 28.0
    pad = 40.0
    max_x = float((df["x_local_m"] + df["width_m"]).max()) * scale + 2 * pad
    max_y = float((df["y_local_m"] + df["length_m"]).max()) * scale + 2 * pad
    colors = {"T0_F0I": "#cfe8cf", "T1_0F0I": "#f9e79f", "T2_0FI1": "#f5b7b1"}
    elems = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(max_x)}" height="{int(max_y)}">',
        f'<text x="{pad}" y="24" font-family="Arial" font-size="14" font-weight="bold">PhytoQ Field Map - Season {df["season_id"].iloc[0]}</text>',
    ]
    for _, r in df.iterrows():
        x = pad + float(r["x_local_m"]) * scale
        y = pad + float(r["y_local_m"]) * scale
        w = float(r["width_m"]) * scale
        h = float(r["length_m"]) * scale
        fill = "#d5d8dc" if r["status"] == "EXCLUDED" else colors.get(str(r["treatment_id"]), "#ebf5fb")
        elems.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="#333" stroke-width="1"/>')
        elems.append(f'<text x="{x + 3:.1f}" y="{y + 18:.1f}" font-family="Arial" font-size="8">{r["plot_number"]:02d} {r["cultivar_id"][:4]}</text>')
        elems.append(f'<text x="{x + 3:.1f}" y="{y + 30:.1f}" font-family="Arial" font-size="7">{r["treatment_id"]}</text>')
    elems.append("</svg>")
    out_svg.write_text("\n".join(elems), encoding="utf-8")
    return out_svg


def render_pdf_field_map(df: pd.DataFrame, out_pdf: Path) -> Path:
    """Render a printable PDF field map using matplotlib PdfPages."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    out_pdf = Path(out_pdf)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    colors = {"T0_F0I": "#cfe8cf", "T1_0F0I": "#f9e79f", "T2_0FI1": "#f5b7b1"}
    fig, ax = plt.subplots(figsize=(14, 7))
    for _, r in df.iterrows():
        fill = "#d5d8dc" if r["status"] == "EXCLUDED" else colors.get(str(r["treatment_id"]), "#ebf5fb")
        rect = Rectangle((float(r["x_local_m"]), float(r["y_local_m"])), float(r["width_m"]), float(r["length_m"]), facecolor=fill, edgecolor="#333333", linewidth=0.8)
        ax.add_patch(rect)
        ax.text(float(r["x_local_m"]) + 0.1, float(r["y_local_m"]) + float(r["length_m"]) * 0.5, f"{r['plot_number']:02d}\n{r['cultivar_id'][:4]}\n{r['treatment_id']}", fontsize=5, va="center")
    ax.set_xlim(-1.0, float((df["x_local_m"] + df["width_m"]).max()) + 1.0)
    ax.set_ylim(-1.0, float((df["y_local_m"] + df["length_m"]).max()) + 1.0)
    ax.set_xlabel("Local X (m)")
    ax.set_ylabel("Local Y (m)")
    ax.set_title(f"PhytoQ Field Layout — Season {df['season_id'].iloc[0]}")
    fig.tight_layout()
    fig.savefig(out_pdf, format="pdf")
    plt.close(fig)
    return out_pdf


def map_seasons_table(df_s1: pd.DataFrame, df_s2: pd.DataFrame) -> pd.DataFrame:
    """Build explicit season-to-season assignment mapping by (block_number, plot_number) and (cultivar, treatment)."""
    m1 = df_s1[["block_number", "plot_number", "plot_id", "cultivar_id", "treatment_id"]].rename(
        columns={"plot_id": "s1_plot_id", "cultivar_id": "s1_cultivar", "treatment_id": "s1_treatment"}
    )
    m2 = df_s2[["block_number", "plot_number", "plot_id", "cultivar_id", "treatment_id"]].rename(
        columns={"plot_id": "s2_plot_id", "cultivar_id": "s2_cultivar", "treatment_id": "s2_treatment"}
    )
    return m1.merge(m2, on=["block_number", "plot_number"], how="outer")


def register_layout_in_store(
    store: FieldDataStore,
    df: pd.DataFrame,
    project_id: str = "PHYTOQ_FIELD",
    field_id: str = "F1",
    site_name: str = "TBD_SITE",
    tz_iana: str = "Europe/Zurich",
    year: int = 2027,
    leaves_per_plot: int = 0,
) -> Dict[str, int]:
    """Register randomized RCBD hierarchy into `FieldDataStore` using Phase 13 API."""
    season_id = str(df["season_id"].iloc[0])
    store.register_entity("research_project", {
        "project_id": project_id, "title": "PhytoQ Prospective Field Trial",
        "created_at_utc": utc_now_iso(), "schema_version": "1.0.0",
    }, ignore_dup=True)
    store.register_entity("season", {
        "season_id": season_id, "project_id": project_id, "year": year,
        "start_date_utc": f"{year}-01-01T00:00:00Z", "status": "PLANNED",
    }, ignore_dup=True)
    store.register_entity("field", {
        "field_id": field_id, "season_id": season_id, "site_name": site_name, "timezone_iana": tz_iana,
    }, ignore_dup=True)

    for trt_id, meta in DEFAULT_TREATMENTS.items():
        store.register_entity("treatment", {
            "treatment_id": trt_id, "treatment_code": trt_id,
            "description": meta["description"],
            "inoculated": meta["inoculated"],
            "fungicide_protected": meta["fungicide_protected"],
        }, ignore_dup=True)

    for cul_id in df["cultivar_id"].unique():
        store.register_entity("cultivar", {
            "cultivar_id": str(cul_id), "cultivar_name": str(cul_id), "species": "Triticum aestivum",
        }, ignore_dup=True)

    blocks_added = 0
    plots_added = 0
    leaves_added = 0
    for bid, bnum in df[["block_id", "block_number"]].drop_duplicates().itertuples(index=False):
        if store.register_entity("block", {"block_id": str(bid), "field_id": field_id, "block_number": int(bnum)}, ignore_dup=True):
            blocks_added += 1

    for _, r in df.iterrows():
        area = float(r["width_m"]) * float(r["length_m"])
        if store.register_entity("plot", {
            "plot_id": str(r["plot_id"]), "block_id": str(r["block_id"]),
            "cultivar_id": str(r["cultivar_id"]), "treatment_id": str(r["treatment_id"]),
            "plot_number": int(r["plot_number"]), "area_m2": area,
        }, ignore_dup=True):
            plots_added += 1
        if leaves_per_plot > 0 and r["status"] == "ACTIVE":
            plant_id = f"{r['plot_id']}_PL1"
            store.register_entity("plant", {"plant_id": plant_id, "plot_id": str(r["plot_id"]), "plant_number": 1}, ignore_dup=True)
            for li in range(1, leaves_per_plot + 1):
                pos = "F" if li <= (leaves_per_plot // 2) else "F-1"
                leaf_id = f"{r['plot_id']}_L{li}"
                if store.register_entity("leaf", {
                    "leaf_id": leaf_id, "plant_id": plant_id, "leaf_position": pos,
                    "tagged_at_utc": utc_now_iso(),
                }, ignore_dup=True):
                    leaves_added += 1

    return {"blocks": blocks_added, "plots": plots_added, "leaves": leaves_added}


def export_season_randomizations(out_dir: Path, seed_s1: int = 2027, seed_s2: int = 2028) -> Tuple[Path, Path]:
    """Generate and verify Season 1 and Season 2 5x6x3 (90-plot) CSVs."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    df1, _ = generate_rcbd_layout("2027", n_blocks=5, seed=seed_s1)
    df2, _ = generate_rcbd_layout("2028", n_blocks=5, seed=seed_s2)
    verify_randomization(df1, n_blocks=5)
    verify_randomization(df2, n_blocks=5)
    p1 = out_dir / "SEASON1_RANDOMIZATION.csv"
    p2 = out_dir / "SEASON2_RANDOMIZATION.csv"
    df1.to_csv(p1, index=False)
    df2.to_csv(p2, index=False)
    return p1, p2
