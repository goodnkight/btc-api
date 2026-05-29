import logging
from binance.client import Client
from binance.enums import (
    SIDE_BUY, SIDE_SELL, ORDER_TYPE_MARKET, FUTURE_ORDER_TYPE_STOP_MARKET
)
from binance.exceptions import BinanceAPIException

logger = logging.getLogger(__name__)


class BinanceClient:
    def __init__(self, api_key: str, api_secret: str, testnet: bool = False):
        self.client = Client(api_key, api_secret, testnet=testnet)
        if testnet:
            self.client.FUTURES_URL = "https://testnet.binancefuture.com/fapi"

    # ── 账户 ──────────────────────────────────────────────────────────────────
    def get_balance(self) -> float:
        for b in self.client.futures_account_balance():
            if b["asset"] == "USDT":
                return float(b["availableBalance"])
        return 0.0

    # ── 行情 ──────────────────────────────────────────────────────────────────
    def get_klines(self, symbol: str, interval: str, limit: int = 100) -> list:
        raw = self.client.futures_klines(symbol=symbol, interval=interval, limit=limit)
        return [
            {
                "open_time": k[0],
                "open":  float(k[1]),
                "high":  float(k[2]),
                "low":   float(k[3]),
                "close": float(k[4]),
            }
            for k in raw
        ]

    # ── 持仓 ──────────────────────────────────────────────────────────────────
    def get_position(self, symbol: str) -> dict:
        for pos in self.client.futures_position_information(symbol=symbol):
            if pos["symbol"] == symbol:
                amt = float(pos["positionAmt"])
                if amt > 0:
                    return {"side": "LONG",  "qty": amt,      "entry": float(pos["entryPrice"])}
                if amt < 0:
                    return {"side": "SHORT", "qty": abs(amt), "entry": float(pos["entryPrice"])}
                return {"side": "NONE", "qty": 0.0, "entry": 0.0}
        return {"side": "NONE", "qty": 0.0, "entry": 0.0}

    # ── 下单 ──────────────────────────────────────────────────────────────────
    def _cancel_all(self, symbol: str):
        try:
            self.client.futures_cancel_all_open_orders(symbol=symbol)
        except BinanceAPIException as e:
            if e.code != -2011:  # -2011 = no open orders，忽略
                raise

    def _set_leverage(self, symbol: str, leverage: int):
        self.client.futures_change_leverage(symbol=symbol, leverage=leverage)

    def open_long(self, symbol: str, qty: float, leverage: int):
        self._set_leverage(symbol, leverage)
        self._cancel_all(symbol)
        self.client.futures_create_order(
            symbol=symbol, side=SIDE_BUY,
            type=ORDER_TYPE_MARKET, quantity=round(qty, 3),
        )

    def open_short(self, symbol: str, qty: float, leverage: int):
        self._set_leverage(symbol, leverage)
        self._cancel_all(symbol)
        self.client.futures_create_order(
            symbol=symbol, side=SIDE_SELL,
            type=ORDER_TYPE_MARKET, quantity=round(qty, 3),
        )

    def close_position(self, symbol: str, position: dict):
        self._cancel_all(symbol)
        if position["side"] == "NONE":
            return
        close_side = SIDE_SELL if position["side"] == "LONG" else SIDE_BUY
        self.client.futures_create_order(
            symbol=symbol, side=close_side,
            type=ORDER_TYPE_MARKET,
            quantity=round(position["qty"], 3),
            reduceOnly=True,
        )

    def set_stop_loss(self, symbol: str, side: str, stop_price: float):
        sl_side = SIDE_SELL if side == "LONG" else SIDE_BUY
        self.client.futures_create_order(
            symbol=symbol, side=sl_side,
            type=FUTURE_ORDER_TYPE_STOP_MARKET,
            stopPrice=round(stop_price, 1),
            closePosition=True,
        )
        logger.info(f"StopLoss set: side={side} price={stop_price:.1f}")
