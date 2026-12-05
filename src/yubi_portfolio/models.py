from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping


class Asset(str, Enum):
    EQUITY = "equity"
    BONDS = "bonds"
    CASH = "cash"
    GOLD = "gold"


def _finite(value: float) -> bool:
    return isinstance(value, (int, float)) and math.isfinite(value)


@dataclass(frozen=True)
class ClientMandate:
    client_id: str
    risk_profile: str
    target_weights: Mapping[Asset, float]
    max_single_asset_weight: float = 0.70
    max_monthly_turnover: float = 0.35
    min_cash_weight: float = 0.03
    max_drawdown: float = 0.25

    def __post_init__(self) -> None:
        if not isinstance(self.client_id, str) or not self.client_id.strip():
            raise ValueError("client_id is required")
        if self.risk_profile not in {"conservative", "balanced", "growth"}:
            raise ValueError("unsupported risk profile")
        if not self.target_weights:
            raise ValueError("target_weights cannot be empty")
        if any(not isinstance(asset, Asset) for asset in self.target_weights):
            raise ValueError("target_weights contains an unsupported asset")
        if any(not _finite(weight) or weight < 0 or weight > 1 for weight in self.target_weights.values()):
            raise ValueError("target weights must be finite values between 0 and 1")
        if abs(sum(self.target_weights.values()) - 1.0) > 1e-9:
            raise ValueError("target weights must sum to 1")
        limits = {
            "min_cash_weight": self.min_cash_weight,
            "max_single_asset_weight": self.max_single_asset_weight,
            "max_monthly_turnover": self.max_monthly_turnover,
            "max_drawdown": self.max_drawdown,
        }
        if any(not _finite(value) for value in limits.values()):
            raise ValueError("mandate limits must be finite")
        if not 0 <= self.min_cash_weight <= 1:
            raise ValueError("min_cash_weight must be between 0 and 1")
        if not 0 < self.max_single_asset_weight <= 1:
            raise ValueError("max_single_asset_weight must be in (0, 1]")
        if not 0 < self.max_monthly_turnover <= 1:
            raise ValueError("max_monthly_turnover must be in (0, 1]")
        if not 0 < self.max_drawdown <= 1:
            raise ValueError("max_drawdown must be in (0, 1]")
        if self.target_weights.get(Asset.CASH, 0.0) + 1e-9 < self.min_cash_weight:
            raise ValueError("cash target cannot be below the mandate cash floor")
        if any(
            weight > self.max_single_asset_weight + 1e-9
            for asset, weight in self.target_weights.items()
            if asset != Asset.CASH
        ):
            raise ValueError("target allocation exceeds the single-asset concentration limit")


@dataclass
class Portfolio:
    client_id: str
    cash: float
    units: dict[Asset, float] = field(default_factory=lambda: {a: 0.0 for a in Asset})
    peak_value: float = 0.0

    def market_value(self, prices: Mapping[Asset, float]) -> float:
        return self.cash + sum(self.units.get(a, 0.0) * prices[a] for a in Asset if a != Asset.CASH)

    def weights(self, prices: Mapping[Asset, float]) -> dict[Asset, float]:
        total = self.market_value(prices)
        if total <= 0:
            return {a: 0.0 for a in Asset}
        return {
            a: (self.units.get(a, 0.0) * prices[a] / total if a != Asset.CASH else self.cash / total)
            for a in Asset
        }


@dataclass(frozen=True)
class MarketSnapshot:
    month: int
    prices: Mapping[Asset, float]


@dataclass(frozen=True)
class Trade:
    client_id: str
    asset: Asset
    side: str
    units: float
    price: float
    reason: str

    @property
    def notional(self) -> float:
        return self.units * self.price


@dataclass(frozen=True)
class ComplianceDecision:
    approved: bool
    reason: str


@dataclass
class SimulationReport:
    months: int
    clients: int
    initial_aum: float
    final_aum: float
    approved_trades: int
    rejected_trades: int
    compliance_breaches: int
    unsuitable_trades: int
    max_observed_drawdown: float
    client_values: dict[str, float]
    final_portfolios: dict[str, Portfolio] = field(default_factory=dict)
    final_prices: dict[Asset, float] = field(default_factory=dict)
    compliance_preventions: int = 0
    audit_log: list[dict] = field(default_factory=list)
    monthly_aum: list[float] = field(default_factory=list)
    total_traded_notional: float = 0.0
