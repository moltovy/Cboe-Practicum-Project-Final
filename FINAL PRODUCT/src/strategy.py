"""
Option strategies with optional weekday gating and corridor clamps.
"""

from __future__ import annotations

import pandas as pd

from . import config
from .pricing import get_market_price


def clamp_days(days: int) -> int:
    return int(min(max(days, config.MIN_DTE), config.MAX_DTE))


def clamp_strike(spot: float, target_mult: float) -> float:
    lower = spot * config.MIN_MONEYNESS
    upper = spot * config.MAX_MONEYNESS
    return min(max(spot * target_mult, lower), upper)


class BaseStrategy:
    def __init__(self, name: str, capital: float, dte: int = config.DEFAULT_DTE, allowed_entry_weekdays=None):
        self.name = name
        self.cash = capital
        self.underlying = 0.0
        self.positions = []
        self.history = []
        self.dte = clamp_days(dte)
        self.allowed_entry_weekdays = set(allowed_entry_weekdays) if allowed_entry_weekdays else None

    def _can_trade(self, date: pd.Timestamp) -> bool:
        if self.allowed_entry_weekdays is None:
            return True
        return date.weekday() in self.allowed_entry_weekdays

    def _process_expiry(self, date: pd.Timestamp, spot: float):
        remain = []
        for pos in self.positions:
            if date >= pos["expiry"]:
                intrinsic = max(0.0, spot - pos["strike"]) if pos["type"] == "call" else max(0.0, pos["strike"] - spot)
                if pos["side"] == "short":
                    self.cash -= intrinsic * pos["size"]
                    if pos.get("physical") and pos["type"] == "call" and spot > pos["strike"] and self.underlying >= pos["size"]:
                        self.underlying -= pos["size"]
                        self.cash += pos["strike"] * pos["size"]
                    if pos.get("physical") and pos["type"] == "put" and spot < pos["strike"]:
                        cost = pos["strike"] * pos["size"]
                        if self.cash >= cost:
                            self.cash -= cost
                            self.underlying += pos["size"]
                else:
                    self.cash += intrinsic * pos["size"]
            else:
                remain.append(pos)
        self.positions = remain

    def _mark(self, row: pd.Series):
        spot = row["price"]
        r = row.get("r", 0.0)
        dvol = row.get("dvol")
        opt_val = 0.0
        for pos in self.positions:
            days_left = max((pos["expiry"] - row["date"]).days, 0)
            res = get_market_price(spot, pos["strike"], days_left, r, dvol, pos["type"], action="sell")
            mid = res["mid_price"]
            opt_val += (-mid if pos["side"] == "short" else mid) * pos["size"]
        equity = self.cash + self.underlying * spot + opt_val
        self.history.append({"date": row["date"], "equity": equity, "spot": spot, "vol_gap": row.get("vol_gap", 0.0)})

    def _buy_spot(self, price: float, pct: float = 1.0):
        if self.cash <= 0 or pct <= 0:
            return
        amt = self.cash * pct
        qty = amt / price
        self.underlying += qty
        self.cash -= amt

    def _sell_option(self, row, strike_mult, opt_type, size, physical=False):
        spot = row["price"]
        strike = clamp_strike(spot, strike_mult)
        res = get_market_price(spot, strike, self.dte, row.get("r", 0.0), row.get("dvol"), opt_type, action="sell")
        prem = res["price"]
        self.cash += prem * size
        expiry = row["date"] + pd.Timedelta(days=self.dte)
        self.positions.append({"type": opt_type, "side": "short", "strike": strike, "expiry": expiry, "size": size, "physical": physical})

    def _buy_option(self, row, strike_mult, opt_type, size):
        spot = row["price"]
        strike = clamp_strike(spot, strike_mult)
        res = get_market_price(spot, strike, self.dte, row.get("r", 0.0), row.get("dvol"), opt_type, action="buy")
        cost = res["price"] * size
        if cost <= 0 or self.cash < cost:
            return
        self.cash -= cost
        expiry = row["date"] + pd.Timedelta(days=self.dte)
        self.positions.append({"type": opt_type, "side": "long", "strike": strike, "expiry": expiry, "size": size})

    def next_signal(self, row: pd.Series):
        raise NotImplementedError

    def run(self, market: pd.DataFrame):
        for _, row in market.iterrows():
            self._process_expiry(row["date"], row["price"])
            self.next_signal(row)
            self._mark(row)


class BuyHoldStrategy(BaseStrategy):
    def __init__(self, capital: float, allowed_entry_weekdays=None):
        super().__init__("Buy & Hold", capital, allowed_entry_weekdays=allowed_entry_weekdays)

    def next_signal(self, row: pd.Series):
        if self.underlying <= 0 and self.cash > 0 and self._can_trade(row["date"]):
            self._buy_spot(row["price"], pct=1.0)


class CoveredCallStrategy(BaseStrategy):
    def __init__(self, capital: float, dte=config.DEFAULT_DTE, call_otm: float = 1.05, allowed_entry_weekdays=None):
        super().__init__("Covered Call", capital, dte=dte, allowed_entry_weekdays=allowed_entry_weekdays)
        self.call_otm = call_otm

    def next_signal(self, row: pd.Series):
        if not self._can_trade(row["date"]):
            return
        if self.underlying <= 0 and self.cash > 0:
            self._buy_spot(row["price"], pct=1.0)
        if self.underlying > 0 and not self.positions:
            self._sell_option(row, self.call_otm, "call", size=self.underlying)


class CashSecuredPutStrategy(BaseStrategy):
    def __init__(self, capital: float, dte=config.DEFAULT_DTE, put_otm: float = 0.90, allowed_entry_weekdays=None):
        super().__init__("Cash-Secured Put", capital, dte=dte, allowed_entry_weekdays=allowed_entry_weekdays)
        self.put_otm = put_otm

    def next_signal(self, row: pd.Series):
        if not self._can_trade(row["date"]):
            return
        if self.positions:
            return
        spot = row["price"]
        strike = clamp_strike(spot, self.put_otm)
        size = self.cash / strike if strike > 0 else 0.0
        if size <= 0:
            return
        self._sell_option(row, self.put_otm, "put", size=size)


class CollarStrategy(BaseStrategy):
    def __init__(self, capital: float, dte=config.DEFAULT_DTE, protect: float = 0.95, cap: float = 1.05, allowed_entry_weekdays=None):
        super().__init__("Collar", capital, dte=dte, allowed_entry_weekdays=allowed_entry_weekdays)
        self.protect = protect
        self.cap = cap

    def next_signal(self, row: pd.Series):
        if not self._can_trade(row["date"]):
            return
        if self.positions:
            return
        if self.underlying <= 0 and self.cash > 0:
            self._buy_spot(row["price"], pct=0.95)
        if self.underlying <= 0:
            return
        self._buy_option(row, self.protect, "put", size=self.underlying)
        self._sell_option(row, self.cap, "call", size=self.underlying)


class WheelStrategy(BaseStrategy):
    def __init__(self, capital: float, dte=config.DEFAULT_DTE, put_otm: float = 0.90, call_otm: float = 1.10, allowed_entry_weekdays=None):
        super().__init__("Wheel", capital, dte=dte, allowed_entry_weekdays=allowed_entry_weekdays)
        self.stage = "CSP"
        self.put_otm = put_otm
        self.call_otm = call_otm

    def next_signal(self, row: pd.Series):
        if not self._can_trade(row["date"]):
            return
        if self.positions:
            return
        price = row["price"]
        if self.stage == "CSP":
            strike = clamp_strike(price, self.put_otm)
            size = self.cash / strike if strike > 0 else 0.0
            if size > 0:
                self._sell_option(row, self.put_otm, "put", size=size, physical=True)
        else:
            if self.underlying <= 0:
                self.stage = "CSP"
                return
            self._sell_option(row, self.call_otm, "call", size=self.underlying, physical=True)

    def _process_expiry(self, date: pd.Timestamp, spot: float):
        super()._process_expiry(date, spot)
        # adjust stage based on holdings
        self.stage = "CC" if self.underlying > 0 else "CSP"


class ChameleonStrategy(BaseStrategy):
    def __init__(self, capital: float, dte=config.DEFAULT_DTE, allowed_entry_weekdays=None):
        super().__init__("Chameleon", capital, dte=dte, allowed_entry_weekdays=allowed_entry_weekdays)

    def next_signal(self, row: pd.Series):
        if not self._can_trade(row["date"]):
            return
        gap = row.get("vol_gap", 0.0)
        if self.positions:
            return
        if gap < 0:
            if self.underlying <= 0 and self.cash > 0:
                self._buy_spot(row["price"], pct=0.95)
            if self.underlying > 0:
                self._buy_option(row, 0.95, "put", size=self.underlying)
                self._sell_option(row, 1.10, "call", size=self.underlying)
        else:
            if self.underlying > 0:
                self.cash += self.underlying * row["price"]
                self.underlying = 0
            strike = clamp_strike(row["price"], 0.90)
            size = self.cash / strike if strike > 0 else 0.0
            if size > 0:
                self._sell_option(row, 0.90, "put", size=size)
