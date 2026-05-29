# ── Binance API ──────────────────────────────────────────────────────────────
API_KEY    = "oPvfpZr3eRzvaMDlBg39ewoTnIokXPPctokOiLjNIzVeUOSUOrMXstkTIjWHoD6D"
API_SECRET = "lMiSk86DwZZxRy0ExAgdZI4IM3txFDevzWa7GplJ2Wdztl2MMqR2tqZw5gtf86yK"
TESTNET    = True   # ← 先用测试网跑通，确认无误后改 False

# ── 交易标的 ──────────────────────────────────────────────────────────────────
SYMBOL          = "BTCUSDT"
KLINE_INTERVAL  = "1h"

# ── Donchian 参数 ─────────────────────────────────────────────────────────────
DONCHIAN_PERIOD = 20   # 突破通道周期（入场）
EXIT_PERIOD     = 10   # 反向通道周期（出场）
ATR_PERIOD      = 14
ATR_MULTIPLIER  = 2.0  # 止损 = ATR × 2

# ── 资金管理 ──────────────────────────────────────────────────────────────────
LEVERAGE        = 20
RISK_PER_TRADE  = 0.05  # 每笔最大亏损：账户净值 5%
MAX_MARGIN_PCT  = 0.80  # 单笔最多使用 80% 余额作为保证金
