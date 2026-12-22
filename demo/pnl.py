"""One function computes strategy profit and loss. Every view calls it.

Each result carries the steps that produced it, so any total can be traced to
the source rows. A missing price gives "unknown", never zero.
"""
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from .data import Book

CENT = Decimal("0.01")


@dataclass(frozen=True)
class Step:
    label: str
    value: Decimal | None
    sources: tuple[str, ...]


@dataclass(frozen=True)
class Result:
    strategy: str
    spot: Decimal | None
    futures: Decimal | None
    fees: Decimal | None
    total: Decimal | None
    steps: tuple[Step, ...]
    note: str = ""
    partial: bool = False  # some contracts are hidden from this viewer


def _cents(value: Decimal) -> Decimal:
    return value.quantize(CENT, ROUND_HALF_UP)


def _spot(book: Book, contracts, as_of: date) -> tuple[Decimal | None, list[Step]]:
    steps, total, known = [], Decimal(0), True
    for grade in sorted({c.grade for c in contracts}):
        rows = [c for c in contracts if c.grade == grade]
        # Buying adds stock and costs money. Selling does the opposite.
        sign = {"buy": 1, "sell": -1}
        open_qty = sum((sign[c.side] * c.quantity for c in rows), Decimal(0))
        cash = sum((-sign[c.side] * c.quantity * c.price for c in rows), Decimal(0))
        sources = tuple(c.source for c in rows)
        quotes = [q for q in book.quotes if q.grade == grade and q.day <= as_of]
        if open_qty == 0:
            value = cash
            label = f"{grade}: fully matched"
        elif quotes:
            quote = max(quotes, key=lambda q: q.day)
            value = cash + open_qty * quote.price
            label = f"{grade}: {open_qty:,} t open at {quote.price:,}"
            sources += (quote.source,)
        else:
            value, known = None, False
            label = f"{grade}: {open_qty:,} t open, no price"
        steps.append(Step(label, None if value is None else _cents(value), sources))
        total += value or 0
    return (_cents(total) if known else None), steps


def strategy_results(book: Book, as_of: date, departments: set[str] | None = None) -> list[Result]:
    """Profit and loss per strategy up to `as_of`.

    `departments=None` means full access. Otherwise only those departments'
    contracts are used. Futures and fees belong to a whole strategy and cannot
    be split, so a strategy shared with another department gets no total.
    """
    contracts = [c for c in book.contracts if c.signed <= as_of]
    results = []
    for name in sorted({c.strategy for c in contracts}):
        everyone = [c for c in contracts if c.strategy == name]
        visible = [c for c in everyone if departments is None or c.department in departments]
        if not visible:
            continue
        spot, steps = _spot(book, visible, as_of)
        if len(visible) < len(everyone):
            results.append(Result(name, spot, None, None, None, tuple(steps), "Shared with another department: own contracts only", partial=True))
            continue
        parts = {}
        for label, amounts in (("Futures", book.futures), ("Fees", book.fees)):
            rows = [a for a in amounts if a.strategy == name and a.day <= as_of]
            parts[label] = _cents(sum((a.value for a in rows), Decimal(0)))
            steps.append(Step(label, parts[label], tuple(a.source for a in rows)))
        total = None if spot is None else spot + parts["Futures"] - parts["Fees"]
        note = "Price missing: total unknown" if spot is None else ""
        results.append(Result(name, spot, parts["Futures"], parts["Fees"], total, tuple(steps), note))
    return results


def grand_total(results: list[Result]) -> tuple[Decimal, list[str]]:
    """Sum of the known totals, plus the strategies that were left out."""
    known = [r.total for r in results if r.total is not None]
    return sum(known, Decimal(0)), [r.strategy for r in results if r.total is None]
