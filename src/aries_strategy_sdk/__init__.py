"""ARIES Strategy SDK — the contract every interchangeable strategy implements.

A strategy package depends on this SDK (NOT on the ARIES backend), implements the
:class:`StrategyAdapter` contract, and exposes its adapter via an ``aries.strategies``
entry point. The ARIES backend depends on the same SDK and discovers installed adapters
through that entry-point group, so a new strategy is added by *installing its package* —
no backend edits.

Everything an adapter hands back is a neutral DTO defined here, so the backend never
touches a strategy's internal types.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional, Protocol, runtime_checkable

__version__ = "0.1.0"

__all__ = [
    "StrategyParam",
    "StrategySpec",
    "NeutralPlannedAction",
    "NeutralCycleReport",
    "NeutralBacktestTrade",
    "NeutralBacktestReport",
    "StrategyAdapter",
]


# --- Strategy description (drives the UI / seeding) ---------------------------
@dataclass
class StrategyParam:
    """One UI-editable parameter a strategy exposes (for the deploy picker)."""

    key: str
    label: str
    type: str = "number"          # "number" | "text" | "bool"
    default: Any = None


@dataclass
class StrategySpec:
    """Static description of a strategy: identity + the params the UI can edit."""

    id: str
    name: str
    market: str                   # "Stocks" | "Polymarket" | "Forex"
    strategy: str = ""            # human label for the underlying method
    llm_provider: str = "Anthropic"
    params: list[StrategyParam] = field(default_factory=list)


# --- Neutral cycle DTOs -------------------------------------------------------
@dataclass
class NeutralPlannedAction:
    symbol: str
    action: str                   # "ENTER" | "EXIT"
    reason: str
    price: float
    rsi: float
    notional: float = 0.0


@dataclass
class NeutralCycleReport:
    as_of: str                    # ISO timestamp
    actions: list[NeutralPlannedAction]
    submitted: bool
    order_ids: dict[str, str] = field(default_factory=dict)
    equity: Optional[float] = None  # account equity at cycle time, if known


# --- Neutral backtest DTOs ----------------------------------------------------
@dataclass
class NeutralBacktestTrade:
    symbol: str
    entry_date: str
    exit_date: str
    pnl: float


@dataclass
class NeutralBacktestReport:
    cagr: float                   # percent
    sharpe: float
    max_drawdown: float           # percent (negative)
    win_rate: float               # percent
    total_trades: int
    equity_curve: list[dict]      # [{time, value}], downsampled for charting
    trades: list[NeutralBacktestTrade]


# --- The contract -------------------------------------------------------------
@runtime_checkable
class StrategyAdapter(Protocol):
    """Every strategy implements this. The backend loads adapters via the registry
    and calls them uniformly."""

    def describe(self) -> StrategySpec: ...

    def load_config(self, overrides: Optional[dict[str, Any]] = None) -> Any:
        """Return the strategy's native config object with UI overrides applied."""
        ...

    def run_cycle(
        self, cfg: Any, *, submit: bool, overrides: Optional[dict[str, Any]] = None
    ) -> NeutralCycleReport:
        """One live decision pass. ``submit=False`` is a dry-run preview.

        ``cfg`` may be ``None``, in which case the adapter (re)builds it from
        ``overrides`` so the live provider/broker stay paired with the config.
        """
        ...

    def run_backtest(self, cfg: Any = None) -> NeutralBacktestReport:
        """Historical simulation over the strategy's configured window."""
        ...
