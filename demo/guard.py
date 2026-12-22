"""Checks a language model's work in code instead of trusting the prompt.

Before a lookup: the contract ID the model asks for must have appeared in the
conversation. After the answer: every figure and ID must trace back to data the
model was given. Anything else is reported to the user.
"""
import re
from dataclasses import dataclass, field
from decimal import Decimal

ID = re.compile(r"\b[A-Z]{2}-\d{4}\b")
NUMBER = re.compile(r"(?<![\w.-])(-?\d+(?:,\d{3})*(?:\.\d+)?)(?:\s?(k|million)\b)?", re.IGNORECASE)
SCALE = {"k": Decimal(1000), "million": Decimal(1_000_000)}


@dataclass
class Evidence:
    """Everything the model has legitimately seen in this conversation."""

    ids: set[str] = field(default_factory=set)
    numbers: set[Decimal] = field(default_factory=set)

    def add_text(self, text: str) -> None:
        self.ids |= set(ID.findall(text))
        self.numbers |= {value for _, value, _ in _numbers(text)}

    def add_result(self, value) -> None:
        """Record a tool result: nested dicts and lists of values."""
        if isinstance(value, dict):
            for item in value.values():
                self.add_result(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                self.add_result(item)
        elif isinstance(value, (int, Decimal)):
            self.numbers.add(Decimal(value))
        elif isinstance(value, str):
            self.add_text(value)


def _numbers(text: str):
    """Yield (as written, value, size of the last written digit)."""
    for match in NUMBER.finditer(ID.sub(" ", text)):
        digits = match[1].replace(",", "")
        scale = SCALE[match[2].lower()] if match[2] else Decimal(1)
        decimals = len(digits.partition(".")[2])
        yield match[0], Decimal(digits) * scale, scale.scaleb(-decimals)


def allow_lookup(contract_id: str, evidence: Evidence) -> str | None:
    """Return a reason to refuse the lookup, or None if it may run."""
    if contract_id in evidence.ids:
        return None
    return f"{contract_id} does not appear in the conversation. Use the ID exactly as the user wrote it."


def unsupported(answer: str, evidence: Evidence) -> list[str]:
    """Figures and IDs in the answer that no data supports.

    Rounding is fine: "17.6k" matches 17,600.00 or 17,559.50. The sign is
    ignored because "a loss of 500" is a fair way to report -500.
    """
    problems = [i for i in dict.fromkeys(ID.findall(answer)) if i not in evidence.ids]
    for written, value, unit in _numbers(answer):
        if not any(abs(abs(value) - abs(known)) <= unit / 2 for known in evidence.numbers):
            problems.append(written)
    return problems
