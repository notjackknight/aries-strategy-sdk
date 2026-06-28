"""ARIES Agent SDK — the contract every interchangeable ARIES agent implements.

An agent package depends on this SDK (NOT on the ARIES backend), implements the
:class:`AgentAdapter` contract, and exposes its adapter via an ``aries.strategies`` entry
point. The ARIES backend depends on the same SDK and discovers installed adapters through
that entry-point group, so a new agent is added by *installing its package* — no backend
edits.

Agents come in **kinds** with different **capabilities**. A trading strategy can
``backtest`` and run a ``live_cycle`` (emit ENTER/EXIT actions); a future research agent
might only support a ``task`` capability instead. Each adapter declares its ``kind`` and
``capabilities`` so the backend and UI offer exactly the actions it supports — no contract
method is assumed present unless its capability is declared.

Everything an adapter hands back is a neutral DTO defined here, so the backend never
touches an agent's internal types.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional, Protocol, runtime_checkable

__version__ = "0.2.0"

# --- Agent kinds + capabilities ----------------------------------------------
# Kinds are extensible strings; the backend/UI treat unknown kinds generically.
KIND_TRADING_STRATEGY = "trading_strategy"
KIND_RESEARCH_AGENT = "research_agent"

# Capability tokens an adapter may declare. The UI shows an action only when its
# capability is present; the backend guards each call against the declared set.
CAP_BACKTEST = "backtest"      # implements run_backtest()  -> "Backtest" action
CAP_LIVE_CYCLE = "live_cycle"  # implements run_cycle()     -> "Simulate live" + Start
CAP_TASK = "task"              # implements run_task()      -> "Run task / Ask" (research)

__all__ = [
    "KIND_TRADING_STRATEGY",
    "KIND_RESEARCH_AGENT",
    "CAP_BACKTEST",
    "CAP_LIVE_CYCLE",
    "CAP_TASK",
    "StrategyParam",
    "StrategySpec",
    "NeutralPlannedAction",
    "NeutralCycleReport",
    "NeutralBacktestTrade",
    "NeutralBacktestReport",
    "NeutralTaskReport",
    "AgentAdapter",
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
    """Static description of an agent: identity, kind, capabilities + editable params.

    ``kind`` is one of the ``KIND_*`` constants (extensible). ``capabilities`` lists the
    ``CAP_*`` tokens the adapter supports — the UI renders only those actions and the
    backend rejects calls to capabilities not listed here. Defaults describe a classic
    trading strategy (backtest + live cycle), so existing adapters need no changes.
    """

    id: str
    name: str
    market: str                   # "Stocks" | "Polymarket" | "Forex"
    strategy: str = ""            # human label for the underlying method
    llm_provider: str = "Anthropic"
    params: list[StrategyParam] = field(default_factory=list)
    kind: str = KIND_TRADING_STRATEGY
    capabilities: list[str] = field(
        default_factory=lambda: [CAP_BACKTEST, CAP_LIVE_CYCLE]
    )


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


# --- Neutral research/task DTO (for CAP_TASK agents) --------------------------
@dataclass
class NeutralTaskReport:
    """Output of a research/analysis agent's ``run_task`` (a CAP_TASK agent).

    Deliberately open-ended: a human-readable ``summary`` plus optional structured
    ``findings`` and free-form ``data`` so the UI can render results without the backend
    knowing the agent's internals.
    """

    as_of: str                          # ISO timestamp
    summary: str
    findings: list[dict] = field(default_factory=list)
    data: dict = field(default_factory=dict)


# --- The contract -------------------------------------------------------------
@runtime_checkable
class AgentAdapter(Protocol):
    """Base contract every ARIES agent implements.

    Only ``describe()`` (which carries ``capabilities``) is required of all agents. The
    capability-specific methods below are present only when the matching capability is
    declared — the backend guards calls against the declared set, so an adapter need not
    implement methods for capabilities it doesn't advertise.
    """

    def describe(self) -> StrategySpec: ...

    def load_config(self, overrides: Optional[dict[str, Any]] = None) -> Any:
        """Return the agent's native config object with UI overrides applied."""
        ...

    # CAP_LIVE_CYCLE -------------------------------------------------------
    def run_cycle(
        self, cfg: Any, *, submit: bool, overrides: Optional[dict[str, Any]] = None
    ) -> NeutralCycleReport:
        """One live decision pass. ``submit=False`` is a dry-run preview ("simulate live").

        ``cfg`` may be ``None``, in which case the adapter (re)builds it from
        ``overrides`` so the live provider/broker stay paired with the config.
        """
        ...

    # CAP_BACKTEST --------------------------------------------------------
    def run_backtest(self, cfg: Any = None) -> NeutralBacktestReport:
        """Historical simulation over the agent's configured window."""
        ...

    # CAP_TASK (research agents) ------------------------------------------
    def run_task(
        self, prompt: str, *, overrides: Optional[dict[str, Any]] = None
    ) -> NeutralTaskReport:
        """Run a research/analysis task and return findings. Optional capability."""
        ...


# Backwards-compatible alias: trading strategies were written against this name.
StrategyAdapter = AgentAdapter
