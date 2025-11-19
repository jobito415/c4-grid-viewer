#!/usr/bin/env python3
import argparse
import os
from typing import Optional, Tuple

import pandas as pd
import matplotlib.pyplot as plt
import yaml


def load_c4(path: str) -> pd.DataFrame:
    """Load a simple C4 CSV with columns: x, y, net."""
    df = pd.read_csv(path)
    required = {"x", "y", "net"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"{path} missing required columns: {missing}")
    return df


def snap_to_grid(
    df: pd.DataFrame,
    pitch_x: float,
    pitch_y: float,
    x0: float = 0.0,
    y0: float = 0.0,
    flip_y: bool = False,
) -> pd.DataFrame:
    """
    Compute grid indices (i, j) for each bump based on pitch and origin offset.

    i corresponds to x-axis index, j corresponds to y-axis index.

    If flip_y is True, the y-coordinate is multiplied by -1 before grid snapping.
    """
    snapped = df.copy()

    # Effective y coordinate (for face-down vs face-up)
    if flip_y:
        y_eff = -snapped["y"]
    else:
        y_eff = snapped["y"]

    snapped["i"] = ((snapped["x"] - x0) / pitch_x).round().astype(int)
    snapped["j"] = ((y_eff - y0) / pitch_y).round().astype(int)

    # Keep effective y for plotting
    snapped["y_effective"] = y_eff

    return snapped


def build_grid_table(
    df: pd.DataFrame,
    collision_mode: str = "join",
    collision_sep: str = "|",
) -> pd.DataFrame:
    """
    Build a 2D grid (DataFrame) where rows = j, columns = i, values = net.

    collision_mode:
      - "join": join net names with collision_sep
      - "multi": mark as "MULTI" when multiple nets share a cell
    """
    if collision_mode not in {"join", "multi"}:
        raise ValueError("collision_mode must be 'join' or 'multi'")

    grouped = df.groupby(["j", "i"])["net"].apply(list).reset_index()

    def resolve_nets(nets):
        if len(nets) == 1:
            return nets[0]
        if collision_mode == "join":
            return collision_sep.join(nets)
        return "MULTI"

    grouped["net_cell"] = grouped["net"].apply(resolve_nets)

    min_i, max_i = grouped["i"].min(), grouped["i"].max()
    min_j, max_j = grouped["j"].min(), grouped["j"].max()

    cols = list(range(min_i, max_i + 1))
    idx = list(range(min_j, max_j + 1))
    grid = pd.DataFrame(index=idx, columns=cols, dtype=object)

    for _, row in grouped.iterrows():
        j = row["j"]
        i = row["i"]
        grid.at[j, i] = row["net_cell"]

    grid = grid.sort_index(axis=0).sort_index(axis=1)
    grid.index.name = "j"
    grid.columns.name = "i"
    return grid


def export_to_excel(grid: pd.DataFrame, path: str) -> None:
    """Export the grid table to an Excel file."""
    if os.path.dirname(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        grid.to_excel(writer, sheet_name="C4_GRID")
    print(f"Excel grid written to {path}")


def plot_c4(
    df_snapped: pd.DataFrame,
    pitch_x: float,
    pitch_y: float,
    x0: float,
    y0: float,
    png_out: str,
    show_labels: bool = True,
) -> None:
    """
    Plot C4 locations and grid lines using matplotlib.

    - Uses original x and effective y (after flip if enabled) for scatter
    - Draws grid lines based on pitch and extents
    """
    if os.path.dirname(png_out):
        os.makedirs(os.path.dirname(png_out), exist_ok=True)

    fig, ax = plt.subplots()

    y_coord = df_snapped["y_effective"] if "y_effective" in df_snapped.columns else df_snapped["y"]

    # Scatter points
    ax.scatter(df_snapped["x"], y_coord)

    if show_labels:
        for _, row in df_snapped.iterrows():
            y_val = row["y_effective"] if "y_effective" in row else row["y"]
            ax.text(row["x"], y_val, str(row["net"]), fontsize=6)

    min_x, max_x = df_snapped["x"].min(), df_snapped["x"].max()
    min_y, max_y = y_coord.min(), y_coord.max()

    padding_x = pitch_x
    padding_y = pitch_y
    x_start = min_x - padding_x
    x_end = max_x + padding_x
    y_start = min_y - padding_y
    y_end = max_y + padding_y

    # Vertical grid lines (x = x0 + n * pitch_x)
    n_min = int((x_start - x0) / pitch_x) - 1
    n_max = int((x_end - x0) / pitch_x) + 1
    for n in range(n_min, n_max + 1):
        x_line = x0 + n * pitch_x
        ax.axvline(x=x_line, linewidth=0.5)

    # Horizontal grid lines (y = y0 + m * pitch_y)
    m_min = int((y_start - y0) / pitch_y) - 1
    m_max = int((y_end - y0) / pitch_y) + 1
    for m in range(m_min, m_max + 1):
        y_line = y0 + m * pitch_y
        ax.axhline(y=y_line, linewidth=0.5)

    ax.set_xlabel("x")
    ax.set_ylabel("y (effective)")
    ax.set_aspect("equal", adjustable="box")

    plt.tight_layout()
    fig.savefig(png_out, dpi=200)
    plt.close(fig)
    print(f"Plot written to {png_out}")


def load_config(config_path: str) -> dict:
    """Load YAML config file if provided."""
    with open(config_path, "r") as f:
        cfg = yaml.safe_load(f)
    return cfg or {}


def resolve_grid_params(
    args: argparse.Namespace,
    cfg: Optional[dict],
) -> Tuple[float, float, float, float, bool]:
    """
    Resolve pitch_x, pitch_y, x0, y0, flip_y from CLI args and/or config.
    CLI args take precedence over config.
    """
    grid_cfg = (cfg or {}).get("grid", {}) if cfg else {}

    # pitch_x / pitch_y
    if args.pitch_x is None and args.pitch_y is None:
        if args.pitch is not None:
            pitch_x = pitch_y = args.pitch
        else:
            if "pitch_x" in grid_cfg and "pitch_y" in grid_cfg:
                pitch_x = float(grid_cfg["pitch_x"])
                pitch_y = float(grid_cfg["pitch_y"])
            elif "pitch" in grid_cfg:
                pitch_x = pitch_y = float(grid_cfg["pitch"])
            else:
                raise ValueError("Grid pitch is not specified (CLI or config).")
    elif args.pitch_x is not None and args.pitch_y is not None:
        pitch_x = args.pitch_x
        pitch_y = args.pitch_y
    else:
        raise ValueError(
            "You must specify either --pitch, or both --pitch-x and --pitch-y."
        )

    # x0 / y0
    if args.x0 is not None:
        x0 = args.x0
    else:
        x0 = float(grid_cfg.get("x0", 0.0))

    if args.y0 is not None:
        y0 = args.y0
    else:
        y0 = float(grid_cfg.get("y0", 0.0))

    # flip_y
    if getattr(args, "flip_y", None) is not None:
        flip_y = args.flip_y
    else:
        flip_y = bool(grid_cfg.get("flip_y", False))

    return pitch_x, pitch_y, x0, y0, flip_y


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="C4 grid viewer: snap bumps to a grid and export Excel/PNG."
    )
    parser.add_argument(
        "-i",
        "--input",
        help="Input C4 CSV file (must contain x, y, net columns).",
    )
    parser.add_argument(
        "--config",
        help="YAML config file path (optional).",
    )
    parser.add_argument(
        "--pitch",
        type=float,
        help="Grid pitch (used for both x and y if --pitch-x/--pitch-y are not given).",
    )
    parser.add_argument(
        "--pitch-x",
        type=float,
        help="Grid pitch in x direction.",
    )
    parser.add_argument(
        "--pitch-y",
        type=float,
        help="Grid pitch in y direction.",
    )
    parser.add_argument(
        "--x0",
        type=float,
        help="Grid origin offset in x.",
    )
    parser.add_argument(
        "--y0",
        type=float,
        help="Grid origin offset in y.",
    )
    parser.add_argument(
        "--flip-y",
        action="store_true",
        help="Flip y-axis (face-down view). Overrides config if set.",
    )
    parser.add_argument(
        "--xlsx-out",
        help="Output Excel path for grid table.",
    )
    parser.add_argument(
        "--png-out",
        help="Output PNG path for matplotlib plot.",
    )
    parser.add_argument(
        "--collision-mode",
        choices=["join", "multi"],
        help="How to handle multiple nets in one grid cell: 'join' or 'multi'.",
    )
    parser.add_argument(
        "--collision-sep",
        help="Separator used when collision-mode is 'join'.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    cfg = None
    if args.config:
        cfg = load_config(args.config)

    # Input
    if args.input is not None:
        input_path = args.input
    else:
        if not cfg or "input" not in cfg:
            raise ValueError("Input file is not specified (CLI or config).")
        input_path = cfg["input"]

    # Outputs
    output_cfg = (cfg or {}).get("output", {}) if cfg else {}
    xlsx_out = args.xlsx_out if args.xlsx_out is not None else output_cfg.get("xlsx")
    png_out = args.png_out if args.png_out is not None else output_cfg.get("png")

    # Collision
    collision_cfg = (cfg or {}).get("collision", {}) if cfg else {}
    collision_mode = (
        args.collision_mode
        if args.collision_mode is not None
        else collision_cfg.get("mode", "join")
    )
    collision_sep = (
        args.collision_sep
        if args.collision_sep is not None
        else collision_cfg.get("sep", "|")
    )

    pitch_x, pitch_y, x0, y0, flip_y = resolve_grid_params(args, cfg)

    df = load_c4(input_path)
    df_snapped = snap_to_grid(
        df,
        pitch_x=pitch_x,
        pitch_y=pitch_y,
        x0=x0,
        y0=y0,
        flip_y=flip_y,
    )

    if xlsx_out:
        grid = build_grid_table(
            df_snapped,
            collision_mode=collision_mode,
            collision_sep=collision_sep,
        )
        export_to_excel(grid, xlsx_out)

    if png_out:
        plot_c4(
            df_snapped,
            pitch_x=pitch_x,
            pitch_y=pitch_y,
            x0=x0,
            y0=y0,
            png_out=png_out,
        )

    if not xlsx_out and not png_out:
        print(
            "Nothing to do: please specify --xlsx-out and/or --png-out, "
            "or set them in config."
        )


if __name__ == "__main__":
    main()