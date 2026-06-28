# aries-strategy-sdk

The small, dependency-free contract that makes ARIES trading strategies interchangeable.

A strategy package depends on this SDK, implements the `StrategyAdapter` contract
(`describe` / `load_config` / `run_cycle` / `run_backtest`), and exposes its adapter via an
`aries.strategies` entry point. The ARIES backend depends on the same SDK and discovers
installed strategies through that entry-point group — so adding a strategy is just installing
its package, with no backend edits.

## Contract

```python
from aries_strategy_sdk import (
    StrategyAdapter, StrategySpec, StrategyParam,
    NeutralCycleReport, NeutralPlannedAction,
    NeutralBacktestReport, NeutralBacktestTrade,
)
```

Everything an adapter returns is a neutral DTO defined here, so the backend never touches a
strategy's internal types.

## Declaring an adapter (in a strategy package's `pyproject.toml`)

```toml
[project.entry-points."aries.strategies"]
my-strategy = "mypkg.aries_adapter:adapter"
```
