from __future__ import annotations

from ..models import Portfolio, Trade


class ExecutionAgent:
    """Applies a simulated fill atomically after all pre-trade gates pass."""

    def execute(self, portfolio: Portfolio, trade: Trade) -> None:
        if trade.units <= 0 or trade.price <= 0 or trade.side not in {"BUY", "SELL"}:
            raise ValueError("invalid trade")
        notional = trade.units * trade.price
        if trade.side == "BUY":
            if portfolio.cash + 1e-8 < notional:
                raise ValueError("insufficient cash")
            new_cash = portfolio.cash - notional
            new_units = portfolio.units.get(trade.asset, 0.0) + trade.units
        else:
            held = portfolio.units.get(trade.asset, 0.0)
            if held + 1e-10 < trade.units:
                raise ValueError("insufficient units")
            new_cash = portfolio.cash + notional
            new_units = held - trade.units
        portfolio.cash = new_cash
        portfolio.units[trade.asset] = new_units
