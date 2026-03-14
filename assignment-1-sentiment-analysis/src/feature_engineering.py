"""
Feature engineering and aggregation utilities.
Derives metrics and aggregations for analysis modules.
"""

import pandas as pd
import numpy as np


def add_trade_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add derived metrics to merged dataset."""
    out = df.copy()

    out["abs_pnl"] = out["closed_pnl"].abs()
    out["fee_ratio"] = np.where(
        out["size_usd"] > 0,
        out["fee"] / out["size_usd"] * 100,
        np.nan
    )
    out["return_pct"] = np.where(
        (out["is_closing"]) & (out["size_usd"] > 0),
        out["net_pnl"] / out["size_usd"] * 100,
        np.nan
    )

    out["sentiment_broad"] = out["sentiment"].map({
        "Extreme Fear": "Fear Zone",
        "Fear":         "Fear Zone",
        "Neutral":      "Neutral",
        "Greed":        "Greed Zone",
        "Extreme Greed":"Greed Zone",
    })

    out["fg_quartile"] = pd.qcut(
        out["fg_value"], q=4,
        labels=["Q1 (Fearful)", "Q2", "Q3", "Q4 (Greedy)"]
    )

    out["is_liquidation"] = out["direction"] == "Liquidated Isolated Short"
    out["is_contrarian"] = (
        ((out["side"] == "BUY") & (out["sentiment_broad"] == "Fear Zone")) |
        ((out["side"] == "SELL") & (out["sentiment_broad"] == "Greed Zone"))
    )
    out["is_momentum"] = (
        ((out["side"] == "BUY") & (out["sentiment_broad"] == "Greed Zone")) |
        ((out["side"] == "SELL") & (out["sentiment_broad"] == "Fear Zone"))
    )

    return out


def get_daily_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate to daily level with sentiment labels."""
    closing = df[df["is_closing"]]

    daily = df.groupby(["date", "sentiment", "fg_value", "broad_sentiment"]).agg(
        total_trades       = ("trade_id", "count"),
        total_volume_usd   = ("size_usd", "sum"),
        total_pnl          = ("closed_pnl", "sum"),
        avg_trade_size_usd = ("size_usd", "mean"),
        unique_traders     = ("account", "nunique"),
        unique_coins       = ("coin", "nunique"),
        total_fees         = ("fee", "sum"),
    ).reset_index()

    win_day = closing.groupby("date").agg(
        closing_trades = ("trade_id", "count"),
        winning_trades = ("is_profitable", "sum"),
    ).reset_index()
    win_day["daily_win_rate"] = (
        win_day["winning_trades"] / win_day["closing_trades"] * 100
    )

    daily = daily.merge(win_day, on="date", how="left")
    daily["date"] = pd.to_datetime(daily["date"])
    return daily.sort_values("date").reset_index(drop=True)


def get_sentiment_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate by sentiment label."""
    from .data_loader import SENTIMENT_ORDER
    closing = df[df["is_closing"]]

    base = df.groupby("sentiment", observed=True).agg(
        total_trades       = ("trade_id", "count"),
        total_volume_usd   = ("size_usd", "sum"),
        avg_trade_size_usd = ("size_usd", "mean"),
        unique_traders     = ("account", "nunique"),
        unique_days        = ("date", "nunique"),
        total_fees         = ("fee", "sum"),
    ).reset_index()

    pnl_agg = closing.groupby("sentiment", observed=True).agg(
        total_pnl          = ("closed_pnl", "sum"),
        avg_pnl_per_trade  = ("closed_pnl", "mean"),
        median_pnl         = ("closed_pnl", "median"),
        closing_trades     = ("trade_id", "count"),
        winning_trades     = ("is_profitable", "sum"),
    ).reset_index()
    pnl_agg["win_rate_pct"] = (
        pnl_agg["winning_trades"] / pnl_agg["closing_trades"] * 100
    )

    summary = base.merge(pnl_agg, on="sentiment", how="left")
    summary["trades_per_day"] = (
        summary["total_trades"] / summary["unique_days"]
    )
    summary["sentiment"] = pd.Categorical(
        summary["sentiment"], categories=SENTIMENT_ORDER, ordered=True
    )
    return summary.sort_values("sentiment").reset_index(drop=True)


def get_trader_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate by trader and sentiment."""
    closing = df[df["is_closing"]]

    base = df.groupby(["account", "sentiment"], observed=True).agg(
        total_trades       = ("trade_id", "count"),
        total_volume_usd   = ("size_usd", "sum"),
        avg_trade_size_usd = ("size_usd", "mean"),
        total_fees         = ("fee", "sum"),
    ).reset_index()

    pnl_agg = closing.groupby(["account", "sentiment"], observed=True).agg(
        total_pnl          = ("closed_pnl", "sum"),
        avg_pnl_per_trade  = ("closed_pnl", "mean"),
        closing_trades     = ("trade_id", "count"),
        winning_trades     = ("is_profitable", "sum"),
    ).reset_index()
    pnl_agg["win_rate_pct"] = (
        pnl_agg["winning_trades"] / pnl_agg["closing_trades"] * 100
    )

    summary = base.merge(pnl_agg, on=["account", "sentiment"], how="left")
    return summary


def get_trader_overall(df: pd.DataFrame) -> pd.DataFrame:
    """Rank traders by overall performance."""
    closing = df[df["is_closing"]]

    base = df.groupby("account").agg(
        total_trades    = ("trade_id", "count"),
        total_volume    = ("size_usd", "sum"),
        total_fees      = ("fee", "sum"),
        active_days     = ("date", "nunique"),
    ).reset_index()

    pnl_agg = closing.groupby("account").agg(
        total_pnl       = ("closed_pnl", "sum"),
        closing_trades  = ("trade_id", "count"),
        winning_trades  = ("is_profitable", "sum"),
        best_trade      = ("closed_pnl", "max"),
        worst_trade     = ("closed_pnl", "min"),
    ).reset_index()
    pnl_agg["win_rate_pct"] = (
        pnl_agg["winning_trades"] / pnl_agg["closing_trades"] * 100
    )
    pnl_agg["profit_factor"] = pnl_agg.apply(
        lambda r: _profit_factor(closing[closing["account"] == r["account"]]),
        axis=1
    )

    overall = base.merge(pnl_agg, on="account", how="left")
    overall["short_account"] = overall["account"].str[:8] + "…"
    overall = overall.sort_values("total_pnl", ascending=False).reset_index(drop=True)
    overall["rank"] = overall.index + 1
    return overall


def _profit_factor(trades: pd.DataFrame) -> float:
    """Win sum / abs(loss sum). >1 = profitable."""
    wins   = trades.loc[trades["closed_pnl"] > 0, "closed_pnl"].sum()
    losses = trades.loc[trades["closed_pnl"] < 0, "closed_pnl"].sum()
    return round(wins / abs(losses), 2) if losses != 0 else np.nan


def get_coin_summary(df: pd.DataFrame, top_n: int = 20) -> pd.DataFrame:
    """Aggregate by coin and sentiment for top coins by volume."""
    closing = df[df["is_closing"]]
    top_coins = (
        df.groupby("coin")["size_usd"].sum()
        .nlargest(top_n).index.tolist()
    )

    sub = df[df["coin"].isin(top_coins)]
    sub_c = closing[closing["coin"].isin(top_coins)]

    base = sub.groupby(["coin", "sentiment"], observed=True).agg(
        trade_count  = ("trade_id", "count"),
        total_volume = ("size_usd", "sum"),
    ).reset_index()

    pnl_agg = sub_c.groupby(["coin", "sentiment"], observed=True).agg(
        total_pnl        = ("closed_pnl", "sum"),
        avg_pnl          = ("closed_pnl", "mean"),
        closing_trades   = ("trade_id", "count"),
        winning_trades   = ("is_profitable", "sum"),
    ).reset_index()
    pnl_agg["win_rate"] = (
        pnl_agg["winning_trades"] / pnl_agg["closing_trades"] * 100
    )

    return base.merge(pnl_agg, on=["coin", "sentiment"], how="left")


def get_contrarian_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Compare contrarian vs momentum trading performance."""
    feat = add_trade_features(df)
    closing = feat[feat["is_closing"]].copy()

    def _agg(mask_col):
        sub = closing[closing[mask_col]]
        return sub.groupby("sentiment_broad", observed=True).agg(
            trade_count   = ("trade_id", "count"),
            avg_pnl       = ("closed_pnl", "mean"),
            win_rate      = ("is_profitable", "mean"),
            total_pnl     = ("closed_pnl", "sum"),
        ).reset_index().assign(style=mask_col.replace("is_", "").title())

    contrarian = _agg("is_contrarian")
    momentum   = _agg("is_momentum")
    return pd.concat([contrarian, momentum], ignore_index=True)
