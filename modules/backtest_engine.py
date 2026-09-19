import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from typing import Callable, Dict, List

_HOLDOUT_START = pd.Timestamp("2024-01-01")


class BacktestEngine:

    def __init__(
        self,
        initial_capital: float = 100_000.0,
        commission: float = 0.001,
        slippage: float = 0.0005,
    ):
        self.initial_capital = initial_capital
        self.commission = commission
        self.slippage = slippage
        self._reset()

    def _reset(self):
        self.cash = self.initial_capital
        self.position = 0
        self.equity_curve: List[float] = []
        self.trades: List[Dict] = []

    def _fill_price(self, price: float, direction: int) -> float:
        return price * (1 + direction * self.slippage)

    def run(
        self,
        data: pd.DataFrame,
        strategy_func: Callable[[pd.DataFrame, int], int],
        warmup_periods: int = 0,
        allow_holdout: bool = False,
    ) -> "BacktestEngine":
        tz = getattr(data.index, "tz", None)
        holdout_start = _HOLDOUT_START if tz is None else _HOLDOUT_START.tz_localize(tz)
        n_holdout = (data.index >= holdout_start).sum()
        if n_holdout > 0 and not allow_holdout:
            raise ValueError(
                f"Data contains {n_holdout} rows from the hold-out period (≥ 2024-01-01). "
                "data_loader.load() strips this automatically. "
                "Only pass allow_holdout=True for final out-of-sample evaluation."
            )

        self._reset()
        data = data.copy().sort_index()

        for i in range(len(data)):
            price = float(data["Close"].iloc[i])
            self.equity_curve.append(self.cash + self.position * price)

            if i < warmup_periods:
                continue

            target = strategy_func(data.iloc[: i + 1], i)
            if target is None:
                target = self.position

            delta = int(target) - self.position
            if delta == 0:
                continue

            direction = 1 if delta > 0 else -1
            fill = self._fill_price(price, direction)

            if direction > 0:
                cost_per_share = fill * (1 + self.commission)
                max_shares = int(self.cash / cost_per_share)
                shares = min(delta, max_shares)
                if shares <= 0:
                    continue
                self.cash -= shares * fill * (1 + self.commission)
                self.position += shares
            else:
                shares = min(abs(delta), self.position)
                if shares <= 0:
                    continue
                self.cash += shares * fill * (1 - self.commission)
                self.position -= shares

            self.trades.append({
                "date": data.index[i],
                "bar": i,
                "price": price,
                "fill": fill,
                "shares": shares * direction,
                "position": self.position,
                "cash": self.cash,
            })

        return self

    def calculate_metrics(self, risk_free_rate: float = 0.04, periods_per_year: int = 252) -> Dict:
        """Metrics over the equity curve (one point per bar, marked at the bar's close BEFORE
        that bar's trade — so the final bar's fill cost is not in final_equity; audit M2,
        kept as the frozen convention). periods_per_year: 252 for daily bars (default, frozen
        for every stored result); pass e.g. 252*390 for 1-minute bars (audit M3). The flat
        risk_free_rate is a documented simplification."""
        equity = pd.Series(self.equity_curve)
        if len(equity) < 2:
            return {}

        daily_ret = equity.pct_change().dropna()
        total_return = (equity.iloc[-1] / equity.iloc[0]) - 1
        n_days = len(equity)
        ann_return = (1 + total_return) ** (periods_per_year / n_days) - 1

        excess = daily_ret - risk_free_rate / periods_per_year
        sharpe = float((excess.mean() / excess.std()) * np.sqrt(periods_per_year)) if excess.std() > 0 else 0.0

        running_max = equity.cummax()
        drawdowns = (equity - running_max) / running_max
        max_dd = float(drawdowns.min())

        calmar = ann_return / abs(max_dd) if max_dd != 0 else float("nan")

        # Win rate over closed round trips: each sell is scored against the average
        # (commission-inclusive) cost of the shares it closes. Long-only engine.
        pnl, pos, avg_cost = [], 0, 0.0
        for t in self.trades:
            if t["shares"] > 0:
                cost = t["fill"] * (1 + self.commission)
                avg_cost = (avg_cost * pos + cost * t["shares"]) / (pos + t["shares"])
                pos += t["shares"]
            else:
                sold = -t["shares"]
                pnl.append(sold * (t["fill"] * (1 - self.commission) - avg_cost))
                pos -= sold
        win_rate = float(np.mean([x > 0 for x in pnl])) if pnl else float("nan")

        return {
            "total_return":     round(total_return, 4),
            "annualised_return": round(ann_return, 4),
            "sharpe_ratio":     round(sharpe, 4),
            "max_drawdown":     round(max_dd, 4),
            "calmar_ratio":     round(calmar, 4) if not np.isnan(calmar) else float("nan"),
            "win_rate":         round(win_rate, 4) if not np.isnan(win_rate) else float("nan"),
            "num_trades":       len(self.trades),
            "final_equity":     round(float(equity.iloc[-1]), 2),
        }

    def plot_results(self, ticker: str = None):
        if not self.equity_curve:
            print("No results to plot — run the backtest first.")
            return

        equity = pd.Series(self.equity_curve)
        metrics = self.calculate_metrics()

        running_max = equity.cummax()
        drawdown = (equity - running_max) / running_max

        # Build index — use data dates if available via trades, else integer range
        idx = equity.index

        trade_df = pd.DataFrame(self.trades) if self.trades else pd.DataFrame()

        fig, axes = plt.subplots(3, 1, figsize=(12, 9), sharex=False)

        label = ticker if ticker else "Portfolio"
        title = (
            f"{label} — "
            f"Return: {metrics.get('total_return', 0):.1%}  |  "
            f"Sharpe: {metrics.get('sharpe_ratio', 0):.2f}  |  "
            f"Max DD: {metrics.get('max_drawdown', 0):.1%}"
        )
        fig.suptitle(title, fontsize=13, fontweight="bold")

        # Panel 1: equity curve
        ax1 = axes[0]
        ax1.plot(equity.values, color="steelblue", linewidth=1.5, label="Portfolio value")
        ax1.axhline(self.initial_capital, color="grey", linestyle="--", linewidth=0.8, label="Starting capital")
        ax1.set_ylabel("Portfolio Value ($)")
        ax1.legend(fontsize=8)
        ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x:,.0f}"))

        # Panel 2: price with trade markers
        ax2 = axes[1]
        if not trade_df.empty and "date" in trade_df.columns:
            # We need the full price series — reconstruct from equity curve isn't ideal,
            # so we store it in trades and fill gaps with None
            buys  = trade_df[trade_df["shares"] > 0]
            sells = trade_df[trade_df["shares"] < 0]

            ax2.plot(equity.values, color="lightgrey", linewidth=1, label="Equity (proxy)")

            # x = the bar the trade happened on (recorded in run()), not its ordinal in the trade list
            buy_x  = buys["bar"].tolist()
            sell_x = sells["bar"].tolist()
            buy_y  = [equity.iloc[x] for x in buy_x]
            sell_y = [equity.iloc[x] for x in sell_x]

            ax2.scatter(buy_x,  buy_y,  marker="^", color="green", s=80, zorder=5, label="Buy")
            ax2.scatter(sell_x, sell_y, marker="v", color="red",   s=80, zorder=5, label="Sell")
            ax2.legend(fontsize=8)

        ax2.set_ylabel("Price / Equity")

        # Panel 3: drawdown
        ax3 = axes[2]
        ax3.fill_between(range(len(drawdown)), drawdown.values, 0, color="red", alpha=0.4)
        ax3.plot(drawdown.values, color="darkred", linewidth=0.8)
        ax3.set_ylabel("Drawdown")
        ax3.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
        ax3.set_xlabel("Bar")

        plt.tight_layout()
        plt.show()

    def equity_series(self) -> pd.Series:
        return pd.Series(self.equity_curve, name="equity")
