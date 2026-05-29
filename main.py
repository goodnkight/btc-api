import time
import logging
import schedule
from exchange import BinanceClient
from strategy import DonchianStrategy
from risk import RiskManager
from config import (
    API_KEY, API_SECRET, TESTNET,
    SYMBOL, KLINE_INTERVAL, LEVERAGE,
    DONCHIAN_PERIOD, EXIT_PERIOD, ATR_PERIOD, ATR_MULTIPLIER,
    RISK_PER_TRADE, MAX_MARGIN_PCT,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("btc_strategy.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

client   = BinanceClient(API_KEY, API_SECRET, testnet=TESTNET)
strategy = DonchianStrategy(DONCHIAN_PERIOD, EXIT_PERIOD, ATR_PERIOD, ATR_MULTIPLIER)
risk_mgr = RiskManager(RISK_PER_TRADE, MAX_MARGIN_PCT)


def run():
    try:
        klines   = client.get_klines(SYMBOL, KLINE_INTERVAL, limit=120)
        position = client.get_position(SYMBOL)
        balance  = client.get_balance()

        upper, lower   = strategy.get_entry_bands(klines)
        atr            = strategy.get_atr(klines)
        entry_signal   = strategy.get_entry_signal(klines)
        price          = klines[-1]["close"]

        logger.info(
            f"BTC={price:.1f} | Upper={upper:.1f} Lower={lower:.1f} | "
            f"ATR={atr:.1f} | Signal={entry_signal:+d} | "
            f"Pos={position['side']} | Balance={balance:.2f}U"
        )

        # ── 无持仓：等待突破信号开仓 ──────────────────────────────────────────
        if position["side"] == "NONE":
            if entry_signal == 1:
                _open(SIDE="LONG",  price=price, atr=atr, balance=balance)
            elif entry_signal == -1:
                _open(SIDE="SHORT", price=price, atr=atr, balance=balance)

        # ── 持多：检查出场或反转 ──────────────────────────────────────────────
        elif position["side"] == "LONG":
            if strategy.should_exit(klines, "LONG") or entry_signal == -1:
                client.close_position(SYMBOL, position)
                logger.info(f"CLOSE LONG  @ {price:.1f}")
                if entry_signal == -1:
                    time.sleep(1)
                    _open(SIDE="SHORT", price=price, atr=atr, balance=client.get_balance())

        # ── 持空：检查出场或反转 ──────────────────────────────────────────────
        elif position["side"] == "SHORT":
            if strategy.should_exit(klines, "SHORT") or entry_signal == 1:
                client.close_position(SYMBOL, position)
                logger.info(f"CLOSE SHORT @ {price:.1f}")
                if entry_signal == 1:
                    time.sleep(1)
                    _open(SIDE="LONG",  price=price, atr=atr, balance=client.get_balance())

    except Exception as e:
        logger.error(f"run() error: {e}", exc_info=True)


def _open(SIDE: str, price: float, atr: float, balance: float):
    qty = risk_mgr.calculate_quantity(balance, price, atr, LEVERAGE, ATR_MULTIPLIER)
    if qty < 0.001:
        logger.warning("Quantity too small, skip opening.")
        return

    if SIDE == "LONG":
        client.open_long(SYMBOL, qty, LEVERAGE)
        sl = round(price - ATR_MULTIPLIER * atr, 1)
        client.set_stop_loss(SYMBOL, "LONG", sl)
        logger.info(f"OPEN LONG  qty={qty} @ {price:.1f}  SL={sl:.1f}")
    else:
        client.open_short(SYMBOL, qty, LEVERAGE)
        sl = round(price + ATR_MULTIPLIER * atr, 1)
        client.set_stop_loss(SYMBOL, "SHORT", sl)
        logger.info(f"OPEN SHORT qty={qty} @ {price:.1f}  SL={sl:.1f}")


if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info(f"BTC Donchian Strategy | {SYMBOL} | {LEVERAGE}x | Risk={RISK_PER_TRADE*100:.0f}%")
    logger.info(f"Testnet: {TESTNET}")
    logger.info("=" * 60)

    run()  # 启动时立即执行一次

    # 每小时 :01 执行（等 K 线完全收盘后 1 分钟）
    schedule.every().hour.at(":01").do(run)
    logger.info("Scheduled: every hour at :01")

    while True:
        schedule.run_pending()
        time.sleep(30)
