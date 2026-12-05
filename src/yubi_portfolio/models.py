from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping


class Asset(str, Enum):
    EQUITY = "equity"
    BONDS = "bonds"
    CASH = "cash"
    GOLD = "gold"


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
        if not self.client_id:
            raise ValueError("client_id is required")
        if self.risk_profile not in {"conservative", "balanced", "growth"}:
            raise ValueError("unsupported risk profile")
        if any(w < 0 for w in self.target_weights.values()):
            raise ValueError("target weights cannot be negative")
        if abs(sum(self.target_weights.values()) - 1.0) > 1e-9:
            raise ValueError("target weights must sum to 1")
        if not 0 <= self.min_cash_weight <= 1:
            raise ValueError("min_cash_weight must be between 0 and 1")
        if not 0 < self.max_single_asset_weight <= 1:
            raise ValueError("max_single_asset_weight must be in (0, 1]")
        if not 0 < self.max_monthly_turnover <= 1:
            raise ValueError("max_monthly_turnover must be in (0, 1]")
        if not 0 < self.max_drawdown <= 1:
            raise ValueError("max_drawdown must be in (0, 1]")


@dataclass
class Portfolio:
    client_id: str
    cash: float
    units: dict[Asset, float] = field(default_factory=lambda: {a: 0.0 for a in Asset})
    peak_value: float = 0.0

    def market_value(self, prices: Mapping[Asset, float]) -> float:
        return self.cash + sum(self.units.get(a, 0.0) * prices[a] for a in Asset)

    def weights(self, prices: Mapping[Asset, float]) -> dict[Asset, float]:
        total = self.market_value(prices)
        if total <= 0:
            return {a: 0.0 for a in Asset}
        return {a: self.units.get(a, 0.0) * prices[a] / total for a in Asset if a != Asset.CASH} | {Asset.CASH: self.cash / total}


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
    audit_log: list[dict] = field(default_factory=list)
