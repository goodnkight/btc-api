"""
回测脚本：从币安拉取历史数据，在本地模拟 Donchian 策略运行。
用法：python backtest.py
"""
import time
import pandas as pd
from binance.client import Client
from strategy import DonchianStrategy
from config import (
    API_KEY, API_SECRET, SYMBOL, LEVERAGE,
    DONCHIAN_PERIOD, EXIT_PERIOD, ATR_PERIOD, ATR_MULTIPLIER, RISK_PER_TRADE,
)

# ── 回测参数 ─────────────────────────────────────────────────────────────────
INITIAL_BALANCE = 1000.0   # USDT 初始资金
START_DATE      = "1 Jan 2026"
INTERVAL        = Client.KLINE_INTERVAL_1HOUR
FEE_RATE        = 0.0004   # 吃单手续费 0.04%


def fetch_klines(client: Client) -> pd.DataFrame:
    print(f"Fetching {SYMBOL} {INTERVAL} data from {START_DATE}...")
    raw = client.futures_historical_klines(SYMBOL, INTERVAL, START_DATE)
    df = pd.DataFrame(raw, columns=[
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "qv", "trades", "tbbav", "tbqav", "ignore"
    ])
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")
    for col in ["open", "high", "low", "close"]:
        df[col] = df[col].astype(float)
    df.set_index("open_time", inplace=True)
    print(f"  {len(df)} candles loaded ({df.index[0].date()} → {df.index[-1].date()})")
    return df


def run_backtest(df: pd.DataFrame) -> dict:
    strat   = DonchianStrategy(DONCHIAN_PERIOD, EXIT_PERIOD, ATR_PERIOD, ATR_MULTIPLIER)
    balance = INITIAL_BALANCE
    equity_curve = [balance]
    trades  = []

    position_side  = "NONE"
    position_qty   = 0.0
    position_entry = 0.0
    stop_loss      = 0.0

    warmup = max(DONCHIAN_PERIOD, ATR_PERIOD) + 5

    for i in range(warmup, len(df)):
        klines = [
            {"open": r["open"], "high": r["high"], "low": r["low"], "close": r["close"]}
            for _, r in df.iloc[: i + 1].iterrows()
        ]
        price = klines[-1]["close"]

        # ── 止损触发检查（用当前 K 线的高低价） ───────────────────────────────
        if position_side == "LONG" and df.iloc[i]["low"] <= stop_loss:
            pnl = (stop_loss - position_entry) * position_qty
            fee = stop_loss * position_qty * FEE_RATE
            balance += pnl - fee
            trades.append({"type": "SL-LONG",  "pnl": pnl - fee, "balance": balance})
            position_side = "NONE"
            equity_curve.append(balance)
            continue
        if position_side == "SHORT" and df.iloc[i]["high"] >= stop_loss:
            pnl = (position_entry - stop_loss) * position_qty
            fee = stop_loss * position_qty * FEE_RATE
            balance += pnl - fee
            trades.append({"type": "SL-SHORT", "pnl": pnl - fee, "balance": balance})
            position_side = "NONE"
            equity_curve.append(balance)
            continue

        entry_signal = strat.get_entry_signal(klines)

        # ── 无仓位 ────────────────────────────────────────────────────────────
        if position_side == "NONE":
            atr = strat.get_atr(klines)
            if entry_signal == 1:
                qty = _calc_qty(balance, price, atr)
                fee = price * qty * FEE_RATE
                balance -= fee
                position_side, position_qty, position_entry = "LONG",  qty, price
                stop_loss = price - ATR_MULTIPLIER * atr
            elif entry_signal == -1:
                qty = _calc_qty(balance, price, atr)
                fee = price * qty * FEE_RATE
                balance -= fee
                position_side, position_qty, position_entry = "SHORT", qty, price
                stop_loss = price + ATR_MULTIPLIER * atr

        # ── 持多 ──────────────────────────────────────────────────────────────
        elif position_side == "LONG":
            if strat.should_exit(klines, "LONG") or entry_signal == -1:
                pnl = (price - position_entry) * position_qty
                fee = price * position_qty * FEE_RATE
                balance += pnl - fee
                trades.append({"type": "CLOSE-LONG",  "pnl": pnl - fee, "balance": balance})
                position_side = "NONE"
                if entry_signal == -1:
                    atr = strat.get_atr(klines)
                    qty = _calc_qty(balance, price, atr)
                    fee = price * qty * FEE_RATE
                    balance -= fee
                    position_side, position_qty, position_entry = "SHORT", qty, price
                    stop_loss = price + ATR_MULTIPLIER * atr

        # ── 持空 ──────────────────────────────────────────────────────────────
        elif position_side == "SHORT":
            if strat.should_exit(klines, "SHORT") or entry_signal == 1:
                pnl = (position_entry - price) * position_qty
                fee = price * position_qty * FEE_RATE
                balance += pnl - fee
                trades.append({"type": "CLOSE-SHORT", "pnl": pnl - fee, "balance": balance})
                position_side = "NONE"
                if entry_signal == 1:
                    atr = strat.get_atr(klines)
                    qty = _calc_qty(balance, price, atr)
                    fee = price * qty * FEE_RATE
                    balance -= fee
                    position_side, position_qty, position_entry = "LONG",  qty, price
                    stop_loss = price - ATR_MULTIPLIER * atr

        equity_curve.append(balance)

    return {"final_balance": balance, "trades": trades, "equity_curve": equity_curve}


def _calc_qty(balance: float, price: float, atr: float) -> float:
    risk   = balance * RISK_PER_TRADE
    stop   = atr * ATR_MULTIPLIER
    qty    = risk / stop if stop > 0 else 0.001
    max_q  = (balance * 0.80 * LEVERAGE) / price
    return max(0.001, round(min(qty, max_q), 3))


def print_stats(result: dict):
    trades  = result["trades"]
    eq      = result["equity_curve"]
    final   = result["final_balance"]

    if not trades:
        print("No trades executed.")
        return

    pnls    = [t["pnl"] for t in trades]
    wins    = [p for p in pnls if p > 0]
    losses  = [p for p in pnls if p <= 0]

    # Sharpe（简化：年化收益 / 年化标准差）
    import math
    returns = [eq[i] / eq[i - 1] - 1 for i in range(1, len(eq)) if eq[i - 1] > 0]
    mean_r  = sum(returns) / len(returns) if returns else 0
    std_r   = (sum((r - mean_r) ** 2 for r in returns) / len(returns)) ** 0.5
    sharpe  = (mean_r / std_r * math.sqrt(8760)) if std_r > 0 else 0  # 8760h/year

    # 最大回撤
    peak, max_dd = eq[0], 0.0
    for v in eq:
        if v > peak:
            peak = v
        dd = (peak - v) / peak
        if dd > max_dd:
            max_dd = dd

    # 盈亏比
    avg_win  = sum(wins)   / len(wins)   if wins   else 0
    avg_loss = abs(sum(losses) / len(losses)) if losses else 1
    pf_ratio = avg_win / avg_loss if avg_loss > 0 else 0

    total_return = (final - INITIAL_BALANCE) / INITIAL_BALANCE * 100

    print("\n" + "=" * 55)
    print(f"  回测结果 | {SYMBOL} 1h | {START_DATE} ~ now")
    print("=" * 55)
    print(f"  初始资金        : {INITIAL_BALANCE:.2f} USDT")
    print(f"  最终资金        : {final:.2f} USDT")
    print(f"  总收益率        : {total_return:+.2f}%")
    print(f"  总交易次数      : {len(trades)}")
    print(f"  胜率            : {len(wins)/len(trades)*100:.1f}%")
    print(f"  盈亏比          : {pf_ratio:.2f}")
    print(f"  夏普比率 (年化) : {sharpe:.2f}")
    print(f"  最大回撤        : {max_dd*100:.2f}%")
    print("=" * 55)


if __name__ == "__main__":
    client = Client(API_KEY, API_SECRET)
    df     = fetch_klines(client)
    result = run_backtest(df)
    print_stats(result)
