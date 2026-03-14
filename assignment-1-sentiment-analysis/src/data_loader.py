"""
Data loading and preprocessing.
Loads both sentiment and trader datasets and merges them by date.
"""

import gzip
import pandas as pd
import numpy as np
from pathlib import Path

ROOT        = Path(__file__).resolve().parent.parent
DATA_DIR    = ROOT / "data"
OUTPUTS_DIR = ROOT / "outputs"

TRADER_FILE = DATA_DIR / "historical_data.csv"
FG_FILE     = DATA_DIR / "fear_greed_index.csv"

SENTIMENT_ORDER = ["Extreme Fear", "Fear", "Neutral", "Greed", "Extreme Greed"]

SENTIMENT_COLORS = {
    "Extreme Fear": "#D62728",
    "Fear":         "#FF7F0E",
    "Neutral":      "#7F7F7F",
    "Greed":        "#2CA02C",
    "Extreme Greed":"#17BECF",
}

SENTIMENT_BROAD = {
    "Extreme Fear": "Fear Zone",
    "Fear":         "Fear Zone",
    "Neutral":      "Neutral",
    "Greed":        "Greed Zone",
    "Extreme Greed":"Greed Zone",
}


def load_fear_greed() -> pd.DataFrame:
    """Load and clean Fear & Greed Index CSV."""
    fg = pd.read_csv(FG_FILE)
    fg["date"] = pd.to_datetime(fg["date"]).dt.normalize()
    fg = fg.sort_values("date").reset_index(drop=True)

    fg["classification"] = pd.Categorical(
        fg["classification"], categories=SENTIMENT_ORDER, ordered=True
    )
    fg["broad_sentiment"] = fg["classification"].map(SENTIMENT_BROAD)
    return fg


def load_trader_data() -> pd.DataFrame:
    """Load and clean Hyperliquid historical trade data."""
    try:
        with gzip.open(TRADER_FILE, "rt") as f:
            df = pd.read_csv(f)
    except (OSError, gzip.BadGzipFile):
        df = pd.read_csv(TRADER_FILE)

    df["date"] = pd.to_datetime(
        df["Timestamp IST"], format="mixed", dayfirst=True
    ).dt.normalize()

    df = df.rename(columns={
        "Account":          "account",
        "Coin":             "coin",
        "Execution Price":  "exec_price",
        "Size Tokens":      "size_tokens",
        "Size USD":         "size_usd",
        "Side":             "side",
        "Timestamp IST":    "timestamp_ist",
        "Start Position":   "start_position",
        "Direction":        "direction",
        "Closed PnL":       "closed_pnl",
        "Transaction Hash": "tx_hash",
        "Order ID":         "order_id",
        "Crossed":          "crossed",
        "Fee":              "fee",
        "Trade ID":         "trade_id",
        "Timestamp":        "timestamp_ms",
    })

    CLOSING_DIRECTIONS = {
        "Close Long", "Close Short", "Short > Long",
        "Long > Short", "Sell", "Auto-Deleveraging",
        "Liquidated Isolated Short", "Settlement"
    }
    df["is_closing"] = df["direction"].isin(CLOSING_DIRECTIONS)
    df["net_pnl"]       = df["closed_pnl"] - df["fee"]
    df["is_profitable"] = (df["is_closing"]) & (df["net_pnl"] > 0)
    df["trade_type"] = df["direction"].apply(_classify_trade_type)

    return df


def _classify_trade_type(direction: str) -> str:
    long_kw  = {"Open Long", "Close Long", "Long > Short"}
    short_kw = {"Open Short", "Close Short", "Short > Long", "Liquidated Isolated Short"}
    if direction in long_kw:
        return "Long"
    if direction in short_kw:
        return "Short"
    return "Other"


def merge_datasets(df: pd.DataFrame, fg: pd.DataFrame) -> pd.DataFrame:
    """Merge trader and sentiment data by date."""
    fg_slim = fg[["date", "value", "classification", "broad_sentiment"]].copy()
    fg_slim = fg_slim.rename(columns={
        "value":          "fg_value",
        "classification": "sentiment",
    })

    merged = df.merge(fg_slim, on="date", how="inner")
    print(f"[data_loader] Merged: {len(merged):,} rows | "
          f"{merged['date'].nunique()} unique trading days | "
          f"{merged['account'].nunique()} traders")
    return merged


def load_all(save_cache: bool = False):
    """Load and merge all datasets."""
    fg     = load_fear_greed()
    df     = load_trader_data()
    merged = merge_datasets(df, fg)

    if save_cache:
        OUTPUTS_DIR.mkdir(exist_ok=True)
        merged.to_csv(OUTPUTS_DIR / "merged_data.csv", index=False)
        print("[data_loader] Saved merged_data.csv")

    return merged, fg


if __name__ == "__main__":
    merged, fg = load_all()
    print("\n-- Merged sample --")
    print(merged[["date", "account", "coin", "direction",
                  "closed_pnl", "sentiment", "fg_value"]].head(10))
    print("\n-- Sentiment distribution --")
    print(merged["sentiment"].value_counts())
