"""Made-up trading data. Every name, price and quantity here is fictional."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal as D


@dataclass(frozen=True)
class Contract:
    id: str
    strategy: str
    department: str
    side: str  # "buy" or "sell"
    grade: str
    quantity: D  # tonnes
    price: D  # per tonne
    signed: date
    source: str  # where the record came from


@dataclass(frozen=True)
class Amount:
    """A dated amount that belongs to a strategy: a futures result or a fee."""

    strategy: str
    day: date
    value: D
    source: str


@dataclass(frozen=True)
class Quote:
    grade: str
    day: date
    price: D
    source: str


@dataclass(frozen=True)
class Book:
    contracts: tuple[Contract, ...]
    futures: tuple[Amount, ...]
    fees: tuple[Amount, ...]
    quotes: tuple[Quote, ...]


SAMPLE = Book(
    contracts=(
        Contract("CU-1001", "Copper basis", "Metals", "buy", "Copper A", D(200), D(8900), date(2030, 3, 4), "contracts.xlsx row 2"),
        Contract("CU-1002", "Copper basis", "Metals", "sell", "Copper A", D(120), D(9060), date(2030, 3, 11), "contracts.xlsx row 3"),
        Contract("WH-2001", "Wheat carry", "Grains", "buy", "Wheat 1", D(5000), D(245), date(2030, 3, 5), "contracts.xlsx row 4"),
        Contract("WH-2002", "Wheat carry", "Metals", "sell", "Wheat 1", D(3000), D(252), date(2030, 3, 12), "contracts.xlsx row 5"),
        Contract("RB-3001", "Rubber spread", "Grains", "buy", "Rubber X", D(80), D(1710), date(2030, 3, 8), "contracts.xlsx row 6"),
        # Signed after the reporting date used in the demo, so it must not count yet.
        Contract("CU-1003", "Copper basis", "Metals", "sell", "Copper A", D(80), D(9120), date(2030, 3, 25), "contracts.xlsx row 7"),
    ),
    futures=(
        Amount("Copper basis", date(2030, 3, 14), D(-6200), "futures.xlsx row 2"),
        Amount("Wheat carry", date(2030, 3, 14), D(4100), "futures.xlsx row 3"),
        Amount("Rubber spread", date(2030, 3, 14), D(950), "futures.xlsx row 4"),
    ),
    fees=(
        Amount("Copper basis", date(2030, 3, 13), D("1840.50"), "fees.xlsx row 2"),
        Amount("Wheat carry", date(2030, 3, 13), D(7300), "fees.xlsx row 3"),
    ),
    quotes=(
        Quote("Copper A", date(2030, 3, 14), D(9010), "prices.xlsx row 2"),
        Quote("Wheat 1", date(2030, 3, 14), D(249), "prices.xlsx row 3"),
        # Rubber X has no quote on purpose.
    ),
)
AS_OF = date(2030, 3, 15)
