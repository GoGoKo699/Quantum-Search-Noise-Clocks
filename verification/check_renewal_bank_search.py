#!/usr/bin/env python3
"""Finite checks for the stationary bank-measurement search proof."""

import math
from fractions import Fraction

import numpy as np


def check_weighted_drift():
    """Apply XOR and separate bank-record branches to finite query states."""
    rng = np.random.default_rng(427)
    checked = 0
    for bank_sizes in ((1, 1, 1, 1), (6,), (1, 2, 5), (2, 3, 7, 9)):
        n = sum(bank_sizes)
        bank_index = np.repeat(np.arange(len(bank_sizes)), bank_sizes)
        shape = (n, 2, 3)
        for p in (0.0, 1e-8, 0.02, 0.3, 0.75, 1.0):
            for _ in range(20):
                null = rng.normal(size=shape) + 1j * rng.normal(size=shape)
                null /= np.linalg.norm(null)
                weights = rng.uniform(0.1, 1.0, size=len(bank_sizes))
                exact_drift = 0.0
                for i, bank in enumerate(bank_index):
                    marked = rng.normal(size=shape) + 1j * rng.normal(size=shape)
                    marked /= np.linalg.norm(marked)
                    marked *= rng.uniform(0.0, 1.0)
                    damping = 0 if p == 0 else min(1, 1 / (p * math.sqrt(bank_sizes[bank])))

                    before = np.linalg.norm(null - marked) ** 2
                    after_xor = marked.copy()
                    # The ordinary XOR swaps the two target components at i.
                    after_xor[i] = marked[i, ::-1]
                    clean = np.linalg.norm(null - after_xor) ** 2
                    event = 0.0
                    for record in range(len(bank_sizes)):
                        mask = bank_index == record
                        factor = 1 - damping if record == bank else 1
                        event += np.linalg.norm(null[mask] - factor * after_xor[mask]) ** 2
                    exact_drift += weights[bank] * ((1 - p) * clean + p * event - before)

                bank_cap = max(w * math.sqrt(d) for w, d in zip(weights, bank_sizes))
                l2_cap = math.sqrt(sum(d * w * w for d, w in zip(bank_sizes, weights)))
                inverse_cap = max(weights) / p if p > 0 else math.inf
                bound = 11 * bank_cap + 8 * min(l2_cap, inverse_cap)
                assert exact_drift <= bound + 1e-12
                checked += 1
    return checked


def check_stationary_clock():
    """Check the tail envelope and the stationary truncated-hazard scaling."""
    ages = np.arange(2_000_000, dtype=float)
    hazard = np.where(ages % 2 == 0, 0.2 / (ages + 2)**4, np.minimum(0.5, 6 / (ages + 2)))
    survival = np.empty_like(ages)
    survival[0] = 1
    survival[1:] = np.exp(np.cumsum(np.log1p(-hazard[:-1])))
    mean = survival.sum()
    probability = survival / mean
    assert np.allclose(probability[1:], (1 - hazard[:-1]) * probability[:-1], atol=1e-15)
    assert abs(np.dot(probability, hazard) - probability[0]) < 1e-12
    for parity in (0, 1):
        tail = slice(-1000 + parity, None, 2)
        tail_prefactors = survival[tail] * (ages[tail] + 1)**3
        assert np.ptp(tail_prefactors) / tail_prefactors[0] < 1e-8
    cutoffs = np.asarray([2.0**power for power in (16, 24, 32, 40, 48)])
    moments = np.asarray([np.dot(probability, np.minimum(cap, 1/hazard)) for cap in cutoffs])
    slopes = np.diff(np.log(moments)) / np.diff(np.log(cutoffs))
    assert abs(slopes[-1] - 0.5) < 0.005
    return slopes[-1]


def check_partition_threshold():
    """Check the balance identity and split guarantee on finite partitions."""
    def balance(threshold, sizes):
        return sum(min(d / threshold, 1) for d in sizes) - threshold

    rng = np.random.default_rng(904)
    partitions = [(1,), (1048576,), (1,) * 200]
    partitions.extend(tuple(map(int, rng.integers(1, 32768, size=n))) for n in range(2, 300))
    for sizes in partitions:
        lo, hi = 1, sum(sizes)
        for _ in range(80):
            mid = (lo + hi) / 2
            if balance(mid, sizes) > 0:
                lo = mid
            else:
                hi = mid
        threshold = (lo + hi) / 2
        small = sum(d for d in sizes if d <= threshold)
        large = [d for d in sizes if d > threshold]
        assert math.isclose(small + threshold * len(large), threshold**2)
        enumerated = sum(math.sqrt(d) for d in large)
        weight = small / math.sqrt(threshold) + enumerated
        assert weight <= small**0.75 + enumerated + 1e-9
        assert small**0.75 + enumerated <= 3 * weight + 1e-9
    assert max(Fraction(9, 10) * Fraction(3, 4), 1 - Fraction(3, 8)) == Fraction(27, 40)
    return len(partitions)


if __name__ == "__main__":
    print(f"Recorded-channel drift: {check_weighted_drift()} finite checks")
    print(f"Truncated inverse-hazard log slope: {check_stationary_clock():.6f}")
    print(f"Partition threshold: {check_partition_threshold()} finite checks")
