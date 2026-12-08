"""Chain of Responsibility: each tray hands out what it can and passes the rest to the next tray."""

from __future__ import annotations


class AtmError(Exception):
    pass


class InsufficientFundsError(AtmError):
    """The ATM holds less money than requested."""


class CannotDispenseError(AtmError):
    """There is enough money, but the amount cannot be made from the notes left."""


class Tray:
    """One handler of the chain: notes of a single denomination."""

    def __init__(self, denomination: int, count: int):
        if denomination <= 0 or count < 0:
            raise ValueError("denomination must be positive and count non-negative")
        self.denomination = denomination
        self.count = count
        self.next: Tray | None = None

    def set_next(self, tray: Tray) -> Tray:
        """Link the next handler and return it (so that a.set_next(b).set_next(c) works)."""
        self.next = tray
        return tray

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Take what you can from this tray and pass the rest to ``self.next``.
        Raise CannotDispenseError if the chain cannot make the amount.
        """
        if amount < 0:
            raise ValueError("amount must be non-negative")
        if amount == 0:
            return {}

        max_take = min(self.count, amount // self.denomination)
        for take in range(max_take, -1, -1):
            rest = amount - take * self.denomination
            if rest == 0:
                return {self.denomination: take} if take > 0 else {}
            if self.next is None:
                continue
            try:
                sub_plan = self.next.plan(rest)
            except CannotDispenseError:
                continue
            return {self.denomination: take, **sub_plan} if take > 0 else sub_plan

        raise CannotDispenseError(f"cannot dispense {amount}")


class ATM:
    """Builds the chain of trays, largest denomination first."""

    def __init__(self, cash: dict[int, int]):
        self._trays: dict[int, Tray] = {}
        self._head: Tray | None = None
        prev: Tray | None = None
        for denom in sorted(cash, reverse=True):
            tray = Tray(denom, cash[denom])
            self._trays[denom] = tray
            if self._head is None:
                self._head = tray
            else:
                assert prev is not None
                prev.set_next(tray)
            prev = tray

    @property
    def balance(self) -> int:
        return sum(tray.denomination * tray.count for tray in self._trays.values())

    def notes(self) -> dict[int, int]:
        return {denom: tray.count for denom, tray in self._trays.items()}

    def withdraw(self, amount: int) -> dict[int, int]:
        if amount <= 0:
            raise ValueError("amount must be positive")
        if amount > self.balance:
            raise InsufficientFundsError(
                f"requested {amount}, available {self.balance}"
            )
        if self._head is None:
            raise CannotDispenseError(f"cannot dispense {amount}")

        dispense = self._head.plan(amount)
        for denom, count in dispense.items():
            self._trays[denom].count -= count
        return dispense
