from __future__ import annotations

import math
import random

from .models import Asset, MarketSnapshot


class MarketSimulator:
    """Seeded geometric-return market path; deterministic for a given seed."""

    def __init__(self, seed: int = 41) -> None:
        self.random = random.Random(seed)
        self.prices = {Asset.EQUITY: 100.0, Asset.BONDS: 100.0, Asset.GOLD: 100.0, Asset.CASH: 1.0}

    def next(self, month: int) -> MarketSnapshot:
        annualized = {Asset.EQUITY: (0.075, 0.18), Asset.BONDS: (0.035, 0.06), Asset.GOLD: (0.045, 0.14)}
        for asset, (mu, sigma) in annualized.items():
            monthly_mu, monthly_sigma = mu / 12, sigma / math.sqrt(12)
            shock = self.random.gauss(0.0, monthly_sigma)
            self.prices[asset] *= math.exp(monthly_mu - 0.5 * monthly_sigma**2 + shock)
        return MarketSnapshot(month=month, prices=dict(self.prices))
