import itertools
import random
import unittest

from bitplane_quorum import BitTally


def select(values, pred):
    return sum(1 << i for i, v in enumerate(values) if pred(v))


class TallyTests(unittest.TestCase):
    def check(self, tally, values, thresholds):
        self.assertEqual(tally.width, len(values))
        self.assertEqual([tally.value(i) for i in range(tally.width)], values)
        peak = max(values, default=0)
        self.assertEqual(tally.peak(), (peak, select(values, lambda x: x == peak)))
        for t in thresholds:
            self.assertEqual(tally.at_least(t), select(values, lambda x: x >= t))
            self.assertEqual(tally.between(t, t+3), select(values, lambda x: t <= x <= t+3))
            self.assertEqual(tally.between(t, t), select(values, lambda x: x == t))

    def test_exhaustive(self):
        for masks in itertools.product(range(8), repeat=4):
            tally = BitTally(3)
            for m in masks:
                tally.add(m)
            values = [sum(m >> i & 1 for m in masks) for i in range(3)]
            self.check(tally, values, range(6))

    def test_weighted_shards(self):
        rnd = random.Random(91)
        for width in (0, 1, 7, 64, 65, 257, 2033):
            groups = [BitTally(width) for _ in range(3)]
            values = [0] * width
            for _ in range(100):
                mask = rnd.getrandbits(width)
                w = rnd.getrandbits(25)
                rnd.choice(groups).add(mask, w)
                for i in range(width):
                    if mask >> i & 1:
                        values[i] += w
            combined = BitTally(width)
            for g in groups:
                saved = g.peak()
                combined.merge(g)
                self.assertEqual(g.peak(), saved)
            self.check(combined, values, [0, 1, 2**50, *values[:20]])

    def test_overflow_and_alias(self):
        t = BitTally(4)
        t.add(0b1011, 2**250-1)
        t.add(0b1001)
        t.merge(t)
        self.check(t, [2**251, 2**251-2, 0, 2**251], [0, 2**251-1, 2**251, 2**252])

    def test_empty(self):
        for width in (0, 1, 80):
            t = BitTally(width)
            t.add(0, 2**50)
            t.add(2**width-1, 0)
            self.check(t, [0]*width, [0, 1, 10])

    def test_invalid(self):
        t = BitTally(3)
        for bad in (-1, -99):
            for f in (BitTally, t.add, t.at_least, t.value):
                with self.assertRaises(ValueError):
                    f(bad)
        for bad in (True, 1.0, "1", None):
            for f in (BitTally, t.add, t.at_least, t.value, t.merge):
                with self.assertRaises(TypeError):
                    f(bad)
        for f in (lambda: t.add(8), lambda: t.add(2, -1), lambda: t.merge(BitTally(2)),
                  lambda: t.between(5, 4)):
            with self.assertRaises(ValueError):
                f()
        with self.assertRaises(IndexError):
            t.value(3)
        self.check(t, [0] * 3, [0, 1])


if __name__ == "__main__":
    unittest.main()
