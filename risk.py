class RiskManager:
    def __init__(self, risk_pct: float = 0.05, max_margin_pct: float = 0.80):
        self.risk_pct = risk_pct
        self.max_margin_pct = max_margin_pct

    def calculate_quantity(
        self,
        balance: float,
        price: float,
        atr: float,
        leverage: int,
        atr_multiplier: float,
    ) -> float:
        """
        仓位计算逻辑：
          risk_amount  = balance × risk_pct          （最大亏损金额）
          stop_dist    = atr × atr_multiplier         （价格止损距离）
          qty          = risk_amount / stop_dist       （BTC 数量）

        上限约束：单笔保证金 ≤ balance × max_margin_pct
        """
        risk_amount = balance * self.risk_pct
        stop_dist   = atr * atr_multiplier

        if stop_dist <= 0:
            return 0.001

        qty = risk_amount / stop_dist

        # 保证金上限
        max_qty = (balance * self.max_margin_pct * leverage) / price
        qty = min(qty, max_qty)

        return max(0.001, round(qty, 3))
