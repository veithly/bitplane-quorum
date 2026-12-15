"""Exact weighted counts and threshold queries on streams of bit masks.

>>> tally = BitTally(5)
>>> tally.add(0b10101, 3)
>>> tally.add(0b01101, 2)
>>> [tally.value(i) for i in range(tally.width)]
[5, 0, 5, 2, 3]
>>> bin(tally.at_least(3))
'0b10101'
>>> tally.peak()
(5, 5)
"""
from __future__ import annotations

__all__ = ["BitTally"]


def _natural(x: int, name: str) -> None:
    if type(x) is not int:
        raise TypeError(f"{name} must be an int")
    if x < 0:
        raise ValueError(f"{name} must be nonnegative")


class BitTally:
    """Count per-bit weights, least significant bit at position zero.

    All arguments are plain Python integers. Empty-width tallies are valid.
    Negative weights and masks with bits beyond the declared width are errors.
    """

    __slots__ = ("_width", "_all", "_planes")

    def __init__(self, width: int):
        _natural(width, "width")
        self._width = width
        self._all = (1 << width) - 1
        self._planes: list[int] = []

    @property
    def width(self) -> int:
        return self._width

    def _accumulate(self, rhs: list[int]) -> None:
        # Each plane carries one binary digit of all independent counters.
        # Carries propagate to the next plane, never to an adjacent position.
        carry = 0
        i = 0
        while i < len(rhs) or carry:
            a = self._planes[i] if i < len(self._planes) else 0
            b = rhs[i] if i < len(rhs) else 0
            ab = a ^ b
            digit, carry = ab ^ carry, (a & b) | (ab & carry)
            if i == len(self._planes):
                self._planes.append(digit)
            else:
                self._planes[i] = digit
            i += 1

    def add(self, mask: int, weight: int = 1) -> None:
        """Increase each selected count by weight; zero weight is a no-op."""
        _natural(mask, "mask")
        _natural(weight, "weight")
        if mask.bit_length() > self._width:
            raise ValueError("mask exceeds width")
        if mask and weight:
            self._accumulate([mask if weight >> j & 1 else 0
                              for j in range(weight.bit_length())])

    def merge(self, other: BitTally) -> None:
        """Add a same-width tally in place. Self-merge doubles all counts."""
        if not isinstance(other, BitTally):
            raise TypeError("other must be a BitTally")
        if self.width != other.width:
            raise ValueError("widths differ")
        self._accumulate(other._planes.copy() if self is other else other._planes)

    def value(self, position: int) -> int:
        """Read a single count."""
        _natural(position, "position")
        if position >= self._width:
            raise IndexError("position outside tally")
        return sum(((p >> position) & 1) << j for j, p in enumerate(self._planes))

    def at_least(self, threshold: int) -> int:
        """Return a mask of all positions with count >= threshold."""
        _natural(threshold, "threshold")
        if threshold.bit_length() > len(self._planes):
            return 0
        # Compare the low j bits to the low j bits of the threshold;
        # the next most significant digit can override that comparison.
        keep = self._all
        for j, p in enumerate(self._planes):
            keep = keep & p if threshold >> j & 1 else keep | p
        return keep

    def between(self, low: int, high: int) -> int:
        """Return a mask of all positions with count in the closed interval."""
        _natural(low, "low")
        _natural(high, "high")
        if low > high:
            raise ValueError("low exceeds high")
        return self.at_least(low) ^ self.at_least(high + 1)

    def peak(self) -> tuple[int, int]:
        """Return maximum and mask of all maximizers, or (0, 0) if width=0."""
        winners, best = self._all, 0
        for p in reversed(self._planes):
            best <<= 1
            if next_winners := winners & p:
                winners = next_winners
                best |= 1
        return best, winners
