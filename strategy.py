from typing import List, Dict, Tuple


class DonchianStrategy:
    def __init__(
        self,
        donchian_period: int = 20,
        exit_period: int = 10,
        atr_period: int = 14,
        atr_multiplier: float = 2.0,
    ):
        self.donchian_period = donchian_period
        self.exit_period = exit_period
        self.atr_period = atr_period
        self.atr_multiplier = atr_multiplier

    # ── Donchian 入场通道（用前 N 根，不含当前未收盘 K 线）─────────────────────
    def get_entry_bands(self, klines: List[Dict]) -> Tuple[float, float]:
        window = klines[-(self.donchian_period + 1) : -1]
        return max(k["high"] for k in window), min(k["low"] for k in window)

    # ── Donchian 出场通道（用前 exit_period 根）──────────────────────────────
    def get_exit_bands(self, klines: List[Dict]) -> Tuple[float, float]:
        window = klines[-(self.exit_period + 1) : -1]
        return max(k["high"] for k in window), min(k["low"] for k in window)

    # ── ATR ──────────────────────────────────────────────────────────────────
    def get_atr(self, klines: List[Dict]) -> float:
        recent = klines[-(self.atr_period + 1) :]
        trs = [
            max(
                recent[i]["high"] - recent[i]["low"],
                abs(recent[i]["high"] - recent[i - 1]["close"]),
                abs(recent[i]["low"]  - recent[i - 1]["close"]),
            )
            for i in range(1, len(recent))
        ]
        return sum(trs) / len(trs)

    # ── 入场信号：当前收盘价突破通道 ─────────────────────────────────────────
    def get_entry_signal(self, klines: List[Dict]) -> int:
        upper, lower = self.get_entry_bands(klines)
        close = klines[-1]["close"]
        if close > upper:
            return 1    # 做多
        if close < lower:
            return -1   # 做空
        return 0

    # ── 出场信号：价格触碰反向出场通道 ──────────────────────────────────────
    def should_exit(self, klines: List[Dict], side: str) -> bool:
        exit_high, exit_low = self.get_exit_bands(klines)
        close = klines[-1]["close"]
        if side == "LONG"  and close < exit_low:
            return True
        if side == "SHORT" and close > exit_high:
            return True
        return False
