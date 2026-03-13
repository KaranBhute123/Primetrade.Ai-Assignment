"""
Visualization utilities for chart generation and styling.
Provides reusable plotting functions with consistent styling across all analyses.
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import pandas as pd
import numpy as np
from pathlib import Path

FIGURES_DIR = Path(__file__).resolve().parent.parent / "outputs" / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

SENTIMENT_COLORS = {
    "Extreme Fear": "#D62728",
    "Fear":         "#FF7F0E",
    "Neutral":      "#AAAAAA",
    "Greed":        "#2CA02C",
    "Extreme Greed":"#17BECF",
}

BROAD_COLORS = {
    "Fear Zone":  "#D62728",
    "Neutral":    "#AAAAAA",
    "Greed Zone": "#2CA02C",
}

SENTIMENT_ORDER = ["Extreme Fear", "Fear", "Neutral", "Greed", "Extreme Greed"]


def set_style():
    """Apply publication-ready styling."""
    sns.set_theme(style="whitegrid", font_scale=1.1)
    plt.rcParams.update({
        "figure.dpi":       150,
        "figure.facecolor": "white",
        "axes.facecolor":   "#F8F8F8",
        "axes.spines.top":  False,
        "axes.spines.right":False,
        "font.family":      "DejaVu Sans",
    })


def save_fig(fig, name: str):
    """Save figure to outputs/figures directory."""
    path = FIGURES_DIR / f"{name}.png"
    fig.savefig(path, bbox_inches="tight", dpi=150)
    print(f"[viz] Saved > {path}")


def bar_by_sentiment(
    data: pd.DataFrame,
    x_col: str,
    y_col: str,
    ax,
    title: str = "",
    ylabel: str = "",
    fmt_millions: bool = False,
):
    """Bar chart colored by sentiment label."""
    ordered = data.set_index(x_col).reindex(SENTIMENT_ORDER).dropna()
    colors  = [SENTIMENT_COLORS.get(s, "#999") for s in ordered.index]
    bars    = ax.bar(ordered.index, ordered[y_col], color=colors, edgecolor="white", linewidth=0.5)

    for bar, val in zip(bars, ordered[y_col]):
        label = f"${val/1e6:.1f}M" if fmt_millions else f"{val:,.0f}"
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() * 1.01,
            label, ha="center", va="bottom", fontsize=9
        )

    ax.set_title(title, fontsize=12, fontweight="bold", pad=8)
    ax.set_xlabel("")
    ax.set_ylabel(ylabel, fontsize=10)
    ax.tick_params(axis="x", rotation=15)
    return ax


def box_pnl(
    df: pd.DataFrame,
    sentiment_col: str = "sentiment",
    pnl_col: str = "closed_pnl",
    ax=None,
    title: str = "PnL distribution by sentiment",
    clip_pct: float = 99.0,
):
    """Box plot showing PnL distribution with outlier clipping."""
    if ax is None:
        _, ax = plt.subplots(figsize=(10, 5))

    upper = np.nanpercentile(df[pnl_col], clip_pct)
    lower = np.nanpercentile(df[pnl_col], 100 - clip_pct)
    plot_df = df[(df[pnl_col] >= lower) & (df[pnl_col] <= upper)].copy()

    palette = {s: SENTIMENT_COLORS.get(s, "#999") for s in SENTIMENT_ORDER}
    sns.boxplot(
        data=plot_df, x=sentiment_col, y=pnl_col,
        order=SENTIMENT_ORDER, hue=sentiment_col, palette=palette,
        width=0.5, linewidth=0.8, legend=False,
        flierprops=dict(marker=".", markersize=2, alpha=0.3),
        ax=ax
    )
    ax.axhline(0, color="black", linestyle="--", linewidth=0.8, alpha=0.5)
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_xlabel("")
    ax.set_ylabel("Closed PnL (USD)", fontsize=10)
    ax.tick_params(axis="x", rotation=15)
    return ax


def win_rate_bar(summary_df: pd.DataFrame, ax=None, title: str = "Win rate by sentiment (%)"):
    """Bar chart of win rates by sentiment."""
    if ax is None:
        _, ax = plt.subplots(figsize=(8, 4))

    ordered = summary_df.set_index("sentiment").reindex(SENTIMENT_ORDER).dropna(subset=["win_rate_pct"])
    colors  = [SENTIMENT_COLORS.get(s, "#999") for s in ordered.index]
    bars    = ax.bar(ordered.index, ordered["win_rate_pct"], color=colors, edgecolor="white")
    ax.axhline(50, color="black", linestyle="--", linewidth=0.8, alpha=0.6, label="50% baseline")

    for bar, val in zip(bars, ordered["win_rate_pct"]):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.3,
            f"{val:.1f}%", ha="center", va="bottom", fontsize=9
        )

    ax.set_ylim(0, max(ordered["win_rate_pct"].max() * 1.15, 60))
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_xlabel("")
    ax.set_ylabel("Win rate (%)", fontsize=10)
    ax.legend(fontsize=9)
    ax.tick_params(axis="x", rotation=15)
    return ax


def timeseries_with_fg(
    daily_df: pd.DataFrame,
    metric_col: str,
    fg_col: str = "fg_value",
    ax1=None,
    title: str = "",
    ylabel: str = "",
):
    """
    Dual-axis chart: metric on left, Fear & Greed index on right.
    Background shaded by sentiment regime.
    """
    if ax1 is None:
        _, ax1 = plt.subplots(figsize=(14, 5))

    ax2 = ax1.twinx()

    for _, row in daily_df.iterrows():
        color = SENTIMENT_COLORS.get(str(row["sentiment"]), "#CCCCCC")
        ax1.axvspan(row["date"], row["date"] + pd.Timedelta(days=1),
                    alpha=0.08, color=color, linewidth=0)

    ax1.plot(daily_df["date"], daily_df[metric_col],
             color="#1F77B4", linewidth=1.5, label=ylabel)
    ax1.set_ylabel(ylabel, color="#1F77B4", fontsize=10)
    ax1.tick_params(axis="y", labelcolor="#1F77B4")

    ax2.plot(daily_df["date"], daily_df[fg_col],
             color="#FF7F0E", linewidth=1, alpha=0.7, linestyle="--", label="F&G Index")
    ax2.set_ylabel("Fear & Greed Index", color="#FF7F0E", fontsize=10)
    ax2.tick_params(axis="y", labelcolor="#FF7F0E")
    ax2.set_ylim(0, 100)

    ax1.set_title(title, fontsize=12, fontweight="bold")
    ax1.set_xlabel("")

    lines  = ax1.get_lines() + ax2.get_lines()
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, loc="upper left", fontsize=9)

    return ax1, ax2


def trader_heatmap(pivot_df: pd.DataFrame, ax=None, title: str = "", fmt: str = ".0f"):
    """Heatmap for trader performance across sentiments."""
    if ax is None:
        _, ax = plt.subplots(figsize=(10, 8))

    sns.heatmap(
        pivot_df,
        annot=True, fmt=fmt, cmap="RdYlGn", center=0,
        cbar_kws={"label": "PnL (USD)"}, ax=ax,
        linewidths=0.5, linecolor="white"
    )
    ax.set_title(title, fontsize=12, fontweight="bold")
    return ax
