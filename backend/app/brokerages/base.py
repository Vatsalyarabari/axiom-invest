"""Real brokerage sync adapters — currently IBKR and Questrade, the two
brokers from your original list with genuine free public APIs. Wealthsimple,
Robinhood (stocks), Schwab, and Fidelity are NOT implemented here: three have
no public API at all (only reachable via a paid aggregator like SnapTrade or
an unofficial/ToS-violating client), and Schwab requires you to personally
register a developer app at developer.schwab.com before any code can call
it. Those four use manual holdings entry (already fully working) instead.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class SyncedPosition:
    ticker: str
    quantity: float
    avg_price: float


class BrokerageAdapter(ABC):
    @abstractmethod
    async def get_positions(self) -> list[SyncedPosition]: ...
