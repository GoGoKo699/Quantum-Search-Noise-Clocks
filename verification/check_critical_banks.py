#!/usr/bin/env python3
"""Finite channel and scheduling checks for critical multiscale search.

The exhaustive histories are short, synthetic schedules. They test the charged
query policy and its quantum operations, not the asymptotic complexity theorem.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import itertools
import json
import math
from pathlib import Path
import platform

import numpy as np

from check_models import (TOLERANCE, assert_close, conjugate, pinch_register,
                          pure_density, swap_registers, trace_distance, xor_oracle)


@dataclass(frozen=True)
class Call:
    number: int
    age: int
    flag: int
    kind: str
    bank: int | None = None
    trial: int | None = None
    completed: bool = False
    clean: bool = True


class BankSchedule:
    """Causal policy: select an action before reading that call's flag."""

    def __init__(self, starts=(4, 8), lengths=(3, 3), initial_age=0):
        if (len(starts) != len(lengths) or not starts
                or any(a < 4 or a % 2 for a in starts)
                or any(m < 1 for m in lengths)
                or any(2 * a > b for a, b in zip(starts, starts[1:]))):
            raise ValueError("Use disjoint even windows above age zero and positive trials.")
        self.starts, self.lengths = tuple(starts), tuple(lengths)
        self.age = initial_age
        self.partial = [0] * len(starts)
        self.verified = [0] * len(starts)
        self.clean = [True] * len(starts)
        self.pending = None
        self.calls: list[Call] = []

    def active_bank(self, age):
        matches = [j for j, a in enumerate(self.starts)
                   if age % 2 == 0 and a <= age < 2 * a]
        if len(matches) > 1:
            raise AssertionError("Two banks share a physical slot.")
        return matches[0] if matches else None

    def step(self, flag):
        if flag not in (0, 1):
            raise ValueError("A flag is a bit.")
        age, number = self.age, len(self.calls) + 1
        if self.pending is not None:
            bank, trial, clean = self.pending
            call = Call(number, age, flag, "verify", bank, trial, clean=clean)
            self.pending = None
            self.partial[bank] = 0
            self.verified[bank] += 1
            self.clean[bank] = True
        else:
            bank = self.active_bank(age)
            if bank is None:
                call = Call(number, age, flag, "dummy")
            else:
                self.partial[bank] += 1
                self.clean[bank] &= not bool(flag)
                completed = self.partial[bank] == self.lengths[bank]
                call = Call(number, age, flag, "active", bank,
                            self.verified[bank], completed, self.clean[bank])
                if completed:
                    self.pending = (bank, call.trial, call.clean)
        self.calls.append(call)
        self.age = 0 if flag else age + 1
        return call


def schedule_checks():
    histories = prefixes = flagged_completions = pending_caps = 0
    verification_ages = set()
    cross_cycle_trials = 0
    predictable_actions = {}
    for initial_age in (0, 4, 8):
        for flags in itertools.product((0, 1), repeat=10):
            schedule = BankSchedule(initial_age=initial_age)
            active_counts = [0, 0]
            trial_ages: dict[tuple[int, int], list[int]] = {}
            for position, flag in enumerate(flags):
                previous = schedule.calls[-1] if schedule.calls else None
                call = schedule.step(flag)
                key = (initial_age, flags[:position])
                action = (call.kind, call.bank, call.trial)
                # Histories sharing the same past but opposite current flags
                # must issue the same physical query before either flag arrives.
                assert predictable_actions.setdefault(key, action) == action
                prefixes += 1
                assert call.number == len(schedule.calls)
                assert len(schedule.calls) == sum(
                    c.kind in ("active", "verify", "dummy") for c in schedule.calls)
                if call.kind == "verify":
                    assert previous is not None and previous.completed
                    assert call.age == (0 if previous.flag else previous.age + 1)
                    assert call.age == 0 or call.age % 2 == 1
                    assert schedule.active_bank(call.age) is None
                    verification_ages.add(call.age)
                elif call.kind == "active":
                    active_counts[call.bank] += 1
                    ages = trial_ages.setdefault((call.bank, call.trial), [])
                    if ages and call.age <= ages[-1]:
                        cross_cycle_trials += 1
                    ages.append(call.age)
                    if call.completed and call.flag:
                        flagged_completions += 1
                else:
                    assert schedule.active_bank(call.age) is None
                for bank, m in enumerate(schedule.lengths):
                    assert active_counts[bank] == (
                        schedule.verified[bank] * m + schedule.partial[bank])
                if schedule.pending is not None:
                    pending_caps += 1
                    # A hard cap retains this pending trial; it never silently
                    # adds its verification query beyond the last supplied flag.
                    assert call.completed and len(schedule.calls) == call.number
            histories += 1
    assert flagged_completions and pending_caps and cross_cycle_trials
    assert 0 in verification_ages and any(age % 2 for age in verification_ages)
    return {"status": "passed", "flag_histories": histories,
            "checked_hard_cap_prefixes": prefixes,
            "initial_ages": [0, 4, 8], "history_length": 10,
            "flagged_trial_completions": flagged_completions,
            "prefixes_with_pending_unverified_trial": pending_caps,
            "cross_cycle_trial_continuations": cross_cycle_trials,
            "distinct_predictable_action_histories": len(predictable_actions),
            "observed_verification_ages": sorted(verification_ages)}


def reduced_state(rho, dimensions, keep):
    remaining = list(dimensions)
    tensor = rho.reshape(tuple(remaining + remaining))
    for register in reversed(range(len(dimensions))):
        if register not in keep:
            tensor = np.trace(tensor, axis1=register,
                              axis2=register + len(remaining))
            remaining.pop(register)
    return tensor.reshape(math.prod(remaining), math.prod(remaining))


def local_operator(operator, dimensions, register):
    result = np.ones((1, 1), dtype=complex)
    for j, d in enumerate(dimensions):
        result = np.kron(result, operator if j == register else np.eye(d))
    return result


def reset_register(rho, dimensions, register, vector):
    result = np.zeros_like(rho)
    for basis in np.eye(dimensions[register]):
        kraus = local_operator(np.outer(vector, basis), dimensions, register)
        result += conjugate(kraus, rho)
    return result


def quantum_primitives(n, marked):
    dimensions = (n, n, n, 2)  # bank zero, bank one, query index, answer
    uniform = np.ones(n, dtype=complex) / math.sqrt(n)
    basis = np.eye(n, dtype=complex)[0]
    plus = np.array([1, 1], dtype=complex) / math.sqrt(2)
    diffusion = 2 * pure_density(uniform) - np.eye(n)
    oracle = np.kron(np.eye(n * n), xor_oracle(n, marked))
    toggle = local_operator(np.diag([1, -1]), dimensions, 3)
    query_diffusion = local_operator(diffusion, dimensions, 2)
    swaps = [swap_registers(dimensions, bank, 2) for bank in (0, 1)]
    return dimensions, uniform, basis, plus, diffusion, oracle, toggle, query_diffusion, swaps


def active_channel(rho, bank, flag, primitives):
    dimensions, _, _, _, _, oracle, toggle, diffusion, swaps = primitives
    rho = conjugate(toggle, rho)  # protected dummy answer |+> -> |->
    rho = conjugate(swaps[bank], rho)
    rho = conjugate(oracle, rho)
    if flag:
        rho = pinch_register(rho, dimensions, 2)
    rho = conjugate(diffusion, rho)
    rho = conjugate(swaps[bank], rho)
    return conjugate(toggle, rho)


def isolated_bank_channels():
    n = 3
    dimensions = (n, n, n, 2)
    phase = np.exp(2j * math.pi / n)
    entangled = np.diag([phase ** j for j in range(n)]).reshape(-1) / math.sqrt(n)
    logical_initial = pure_density(entangled)
    maximum_distance = maximum_parked_change = active_fault_control = 0.0
    histories = calls = 0
    for marked in (-1, 0, 1, 2):
        primitives = quantum_primitives(n, marked)
        _, _, basis, plus, diffusion, oracle, _, _, _ = primitives
        dummy = pure_density(np.kron(basis, plus))
        phase_oracle = np.eye(n)
        if marked >= 0:
            phase_oracle[marked, marked] = -1
        for flags in itertools.product((0, 1), repeat=6):
            schedule = BankSchedule(lengths=(10, 10), initial_age=4)
            actual, logical = np.kron(logical_initial, dummy), logical_initial.copy()
            for flag in flags:
                call = schedule.step(flag)
                if call.kind == "active":
                    parked = 1 - call.bank
                    parked_before = reduced_state(actual, dimensions, (parked,))
                    actual = active_channel(actual, call.bank, flag, primitives)
                    parked_after = reduced_state(actual, dimensions, (parked,))
                    maximum_parked_change = max(maximum_parked_change,
                                               trace_distance(parked_before, parked_after))
                    logical = conjugate(local_operator(phase_oracle, (n, n), call.bank), logical)
                    clean_comparison = conjugate(
                        local_operator(diffusion, (n, n), call.bank), logical)
                    if flag:
                        logical = pinch_register(logical, (n, n), call.bank)
                    logical = conjugate(local_operator(diffusion, (n, n), call.bank), logical)
                    if flag and marked >= 0:
                        active_fault_control = max(active_fault_control,
                                                   trace_distance(logical, clean_comparison))
                else:
                    assert call.kind == "dummy"
                    actual = conjugate(oracle, actual)
                    if flag:
                        actual = pinch_register(actual, dimensions, 2)
                maximum_distance = max(maximum_distance,
                                       trace_distance(actual, np.kron(logical, dummy)))
                calls += 1
            histories += 1
    assert_close(maximum_distance, "Two-bank full channel")
    assert_close(maximum_parked_change, "Parked bank marginal")
    if active_fault_control < 0.1:
        raise AssertionError("The active-event control failed to detect damaged coherence.")
    return {"status": "passed", "dimension_N": n,
            "logical_input": "entangled two-bank state with nontrivial phases",
            "marked_cases": ["none", 0, 1, 2],
            "exhaustive_flag_histories": histories, "full_channel_calls": calls,
            "maximum_joint_trace_distance": maximum_distance,
            "maximum_parked_marginal_change": maximum_parked_change,
            "active_event_trace_distance_control": active_fault_control}


def flags_from_gaps(gaps):
    return tuple(bit for length in gaps for bit in ([0] * (length - 1) + [1]))


def completed_trial_channels():
    gap_patterns = ((8, 16, 8, 16), (7, 5, 16, 16),
                    (16, 16, 16), (10, 12, 8, 16))
    n = 3
    maximum_state_error = maximum_probability_error = maximum_zero_acceptance = 0.0
    clean_trials = dirty_trials = verifications = flagged_completion_verifications = 0
    for marked in (-1, 0, 1, 2):
        primitives = quantum_primitives(n, marked)
        dimensions, uniform, basis, plus, diffusion, oracle, _, _, swaps = primitives
        answer_hadamard = local_operator(
            np.array([[1, 1], [1, -1]]) / math.sqrt(2), dimensions, 3)
        phase_oracle = np.eye(n)
        if marked >= 0:
            phase_oracle[marked, marked] = -1
        for gaps in gap_patterns:
            schedule = BankSchedule()
            actual = pure_density(np.kron(np.kron(uniform, uniform),
                                          np.kron(basis, plus)))
            pending_probabilities = None
            # One final physical call verifies a possible last completed trial;
            # it is explicitly present in the charged finite horizon.
            flags = flags_from_gaps(gaps) + (0,)
            for flag in flags:
                call = schedule.step(flag)
                if call.kind == "active":
                    actual = active_channel(actual, call.bank, flag, primitives)
                    if call.completed:
                        bank_state = reduced_state(actual, dimensions, (call.bank,))
                        pending_probabilities = np.diag(bank_state).real.copy()
                        if call.clean:
                            vector = np.linalg.matrix_power(
                                diffusion @ phase_oracle, schedule.lengths[call.bank]) @ uniform
                            error = trace_distance(bank_state, pure_density(vector))
                            maximum_state_error = max(maximum_state_error, error)
                            if marked >= 0:
                                angle = (2 * schedule.lengths[call.bank] + 1) * math.asin(1 / math.sqrt(n))
                                maximum_probability_error = max(
                                    maximum_probability_error,
                                    abs(pending_probabilities[marked] - math.sin(angle) ** 2))
                            clean_trials += 1
                        else:
                            dirty_trials += 1
                        # Retain the measured classical candidate in this bank.
                        actual = pinch_register(actual, dimensions, call.bank)
                elif call.kind == "verify":
                    assert pending_probabilities is not None
                    actual = conjugate(answer_hadamard, actual)  # |+> -> |0>
                    actual = conjugate(swaps[call.bank], actual)  # measured index -> query
                    actual = conjugate(oracle, actual)
                    if flag:
                        actual = pinch_register(actual, dimensions, 2)
                    answer = reduced_state(actual, dimensions, (3,))
                    accepted = float(answer[1, 1].real)
                    expected = 0.0 if marked < 0 else pending_probabilities[marked]
                    maximum_probability_error = max(maximum_probability_error,
                                                    abs(accepted - expected))
                    if marked < 0:
                        maximum_zero_acceptance = max(maximum_zero_acceptance, abs(accepted))
                    if call.age == 0:
                        flagged_completion_verifications += 1
                    for register, vector in ((2, basis), (3, plus), (call.bank, uniform)):
                        actual = reset_register(actual, dimensions, register, vector)
                    pending_probabilities = None
                    verifications += 1
                else:
                    actual = conjugate(oracle, actual)
                    if flag:
                        actual = pinch_register(actual, dimensions, 2)
                assert_close(abs(np.trace(actual) - 1), "Trial channel trace")
            assert len(schedule.calls) == sum(gaps) + 1
    assert clean_trials and dirty_trials and flagged_completion_verifications
    assert_close(maximum_state_error, "Completed clean Grover state")
    assert_close(maximum_probability_error, "Trial and verification probabilities")
    assert_close(maximum_zero_acceptance, "Zero-input verification soundness")
    return {"status": "passed", "dimension_N": n,
            "gap_sequences": [list(gaps) for gaps in gap_patterns],
            "marked_cases": ["none", 0, 1, 2],
            "clean_completed_trials": clean_trials, "dirty_completed_trials": dirty_trials,
            "charged_verifications": verifications,
            "age_zero_verifications_after_active_flags": flagged_completion_verifications,
            "maximum_clean_state_trace_distance": maximum_state_error,
            "maximum_probability_error": maximum_probability_error,
            "maximum_zero_input_acceptance": maximum_zero_acceptance}


def exact_cycle_checks():
    distribution = {2: Fraction(1, 4), 7: Fraction(1, 4),
                    11: Fraction(1, 4), 19: Fraction(1, 4)}
    cycles = 3
    histograms = [{k: Fraction(0) for k in range(cycles + 1)} for _ in range(2)]
    sequences = 0
    for gaps in itertools.product(distribution, repeat=cycles):
        probability = math.prod(distribution[gap] for gap in gaps)
        schedule = BankSchedule()
        for flag in flags_from_gaps(gaps) + (0,):
            schedule.step(flag)
        assert len(schedule.calls) == sum(gaps) + 1
        for bank, (start, length) in enumerate(zip(schedule.starts, schedule.lengths)):
            qualifying = sum(gap >= 2 * start for gap in gaps)
            histograms[bank][qualifying] += probability
            active = sum(call.kind == "active" and call.bank == bank for call in schedule.calls)
            assert active >= (start // 2) * qualifying
            assert schedule.verified[bank] >= ((start // 2) * qualifying) // length
        sequences += 1
    records = []
    for start, histogram in zip((4, 8), histograms):
        q = sum((p for gap, p in distribution.items() if gap >= 2 * start), Fraction(0))
        expected = {k: Fraction(math.comb(cycles, k)) * q ** k * (1 - q) ** (cycles - k)
                    for k in range(cycles + 1)}
        assert histogram == expected
        assert sum((k * probability for k, probability in histogram.items()), Fraction(0)) == cycles * q
        records.append({"window_start": start, "qualifying_probability": str(q),
                        "exact_count_distribution": {str(k): str(p) for k, p in histogram.items()}})
    return {"status": "passed_exact_rational_arithmetic",
            "finite_gap_distribution": {str(k): str(p) for k, p in distribution.items()},
            "cycles_per_sequence": cycles, "exhaustive_gap_sequences": sequences,
            "count_distributions": records,
            "scope": "finite occupation, completed-verification, and binomial identities only"}


def basis_verification_checks():
    cases = 0
    for n in (2, 3, 5):
        for marked in range(-1, n):
            oracle = xor_oracle(n, marked)
            for candidate in range(n):
                initial = np.eye(2 * n, dtype=complex)[2 * candidate]
                output = oracle @ initial
                expected = np.eye(2 * n, dtype=complex)[
                    2 * candidate + int(candidate == marked)]
                # All entries are exactly zero or one here; no approximate
                # state preparation or floating-point tolerance is invoked.
                assert np.array_equal(output, expected)
                for flag in (0, 1):
                    state = pure_density(output)
                    if flag:
                        state = pinch_register(state, (n, 2), 0)
                    assert np.array_equal(state, pure_density(expected))
                    accepted = state.diagonal()[1::2].sum()
                    assert accepted == int(candidate == marked)
                    cases += 1
    return {"status": "passed_exact_basis_algebra", "cases": cases,
            "dimensions_N": [2, 3, 5],
            "zero_input_acceptance_exactly_zero": True,
            "flagged_and_unflagged_verification_checked": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).resolve().with_name("critical-bank-results.json"))
    arguments = parser.parse_args()
    results = {"schema_version": 1, "status": "passed",
               "generated_at_utc": datetime.now(timezone.utc).isoformat(),
               "environment": {"python": platform.python_version(), "numpy": np.__version__},
               "floating_point_tolerance": TOLERANCE,
               "check_critical_banks_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "shared_channel_primitives_sha256": hashlib.sha256(
                   Path(__file__).with_name("check_models.py").read_bytes()).hexdigest(),
               "causal_schedule": schedule_checks(),
               "two_bank_channels": isolated_bank_channels(),
               "completed_trial_channels": completed_trial_channels(),
               "finite_cycle_arithmetic": exact_cycle_checks(),
               "basis_verification": basis_verification_checks(),
               "limitation": "Finite checks do not establish concentration, asymptotic rates, or all-algorithm lower bounds."}
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(results, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(f"All critical-bank checks passed. Results: {arguments.output}")
    print("Exhaustive flag histories:", results["causal_schedule"]["flag_histories"])
    print("Maximum joint channel distance:", results["two_bank_channels"]["maximum_joint_trace_distance"])
    print("Maximum clean-trial distance:", results["completed_trial_channels"]["maximum_clean_state_trace_distance"])


if __name__ == "__main__":
    main()
