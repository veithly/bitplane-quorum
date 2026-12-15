# Bitplane quorum

Aggregate weighted bit masks without a Python counter loop per item. Use one
bit per feature, sensor or test case. Each incoming mask votes for its set bits.
Queries return standard Python integer masks: bit zero is the rightmost bit.

Python 3.10+; standard library only. Copy `bitplane_quorum.py` into your project.

    >>> from bitplane_quorum import BitTally
    >>> a, b = BitTally(4), BitTally(4)
    >>> a.add(0b0101, 2)
    >>> b.add(0b0011)
    >>> a.merge(b)
    >>> [a.value(i) for i in range(4)]
    [3, 1, 2, 0]
    >>> bin(a.at_least(2))
    '0b101'
    >>> bin(a.between(1, 2))
    '0b110'
    >>> a.peak()  # maximum count, mask of all tied positions
    (3, 1)

All inputs are plain nonnegative integers. The width is fixed, but counts
have no fixed bit limit. A mask outside the declared width raises ValueError,
even if its weight is zero. Merging mutates only the receiver; merging a tally
into itself doubles it. Empty-width peak is `(0, 0)`. A quorum of zero matches
all positions, including those that never received votes.

## Approach

Digit j of every count lives in plane j. XOR writes the sum digit and ANDs
detect carries into plane j+1. Each operation acts on a whole batch by using
Python's arbitrary-precision integer operations. Threshold queries compare
digits from low to high; maximum queries narrow down ties from high to low.
For width W and largest count C, store O(W log(C+2)) bits plus object overhead.
Merging and threshold queries use O(log(C+2)) whole-plane operations, where
C bounds both inputs; constructing the planes of a weight also reads bits
of that weight. This representation suits dense masks and repeated queries.
Very sparse, huge universes may be better served by dictionaries.

## Verify

    python -B -m unittest -q
    python -B -m doctest bitplane_quorum.py README.md

Tests include all 4,096 four-mask streams of width three, randomized shard
merges against scalar counts, empty cases, and carries past 250 bits.
