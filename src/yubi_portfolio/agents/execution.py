from __future__ import annotations

import math

from ..models import Asset, Portfolio, Trade


class ExecutionAgent:
    """Applies a simulated fill atomically after defensive execution-time checks."""

    def execute(self, portfolio: Portfolio, trade: Trade) -> None:
        if trade.client_id != portfolio.client_id:
            raise ValueError("client/portfolio identity mismatch")
        if not isinstance(trade.asset, Asset) or trade.asset == Asset.CASH:
            raise ValueError("unsupported execution asset")
        if not all(math.isfinite(value) for value in (trade.units, trade.price)):
            raise ValueError("non-finite trade values")
        if trade.units <= 0 or trade.price <= 0 or trade.side not in {"BUY", "SELL"}:
            raise ValueError("invalid trade")
        notional = trade.units * trade.price
        if not math.isfinite(notional):
            raise ValueError("invalid trade notional")

        current_units = portfolio.units.get(trade.asset, 0.0)
        if trade.side == "BUY":
            if portfolio.cash + 1e-8 < notional:
                raise ValueError("insufficient cash")
            new_cash = portfolio.cash - notional
            new_units = current_units + trade.units
        else:
            if current_units + 1e-10 < trade.units:
                raise ValueError("insufficient units")
            new_cash = portfolio.cash + notional
            new_units = current_units - trade.units

        if not math.isfinite(new_cash) or not math.isfinite(new_units):
            raise ValueError("execution would produce non-finite portfolio state")
        portfolio.cash = new_cash
        portfolio.units[trade.asset] = new_units
