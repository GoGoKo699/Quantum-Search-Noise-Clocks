# Scientific model checks

[Repository](../README.md) · [Scientific account](../science/README.md)

These checks address concrete implementation and indexing risks in the mathematical model. They support the analytical arguments; they are not proofs of asymptotic query complexity or all-algorithm lower bounds.

## Run

From the repository root, using Python 3.12 or a compatible environment:

```sh
python -m pip install -r verification/requirements.txt
python verification/check_models.py
python verification/check_critical_banks.py
python verification/check_renewal_bank_search.py
```

The original model script writes `verification/results.json`; the critical-bank script writes `verification/critical-bank-results.json`. Each accepts `--output PATH`. NumPy is the only third-party dependency. The outputs record the actual interpreter and NumPy versions, numerical tolerance, and SHA-256 hashes of the executed sources. The original script also records its deterministic seed; the critical-bank checks use exhaustive histories and fixed channel inputs. Timestamps and floating-point roundoff can differ on a rerun.

## What is checked

**Flag timing in full density matrices.** The index and answer registers evolve under an explicit XOR permutation, diffusion, and the pinching channel. The check covers each possible mark in small power-of-two and non-power-of-two dimensions through a full Grover oscillation. A terminal event on query $`\ell`$, followed immediately by measurement, gives $`\sin^2((2\ell-1)\theta_N)`$. A clean cap after $`K`$ complete iterations gives $`\sin^2((2K+1)\theta_N)`$. The complete density matrices, not only the marked probabilities, are compared. A control calculation applies diffusion after pinching and demonstrates why the measurement order matters.

**Protected-memory parking.** The reference, logical memory, query index, and answer registers are all retained. A seeded local unitary rotates one half of a maximally entangled reference-memory state. The logical state is swapped into the query register only for useful Grover calls; dummy queries use a basis index and the answer state $`|+\rangle`$. Every flag pattern on the inactive calls is checked against the ideal logical channel. The reference tests preservation of entanglement, not merely one unentangled state. A deliberately dephased useful query produces a nonzero trace-distance control, showing that the check does not silently treat every event as harmless.

**Exact renewal identities and the initial straddling interval.** Rational arithmetic verifies the stationary age distribution, truncated-second-moment identity, and age-crossing bound for a distribution positive on each gap length 1, 2, 3, and 4. All thresholds through one beyond its maximum gap and horizons through twice that gap are enumerated. An explicit two-call case shows that counting only fresh intervals would miss a positive crossing probability from the initially straddling interval.

**Finite-size moment illustrations.** Deterministic sums show the behavior of $`M_R`$ for three Pareto tails and the logarithmic finite-mean boundary example. These are labeled illustrations in the output. They neither simulate a full large quantum algorithm nor establish the asymptotic theorem.

The channel checks use complex128 arithmetic with tolerance $`2\times10^{-12}`$; the finite-support renewal checks use exact fractions. No Monte Carlo success estimate is used.

## Critical multiscale-bank checks

The [critical-boundary construction](../science/critical-banks.md) assigns disjoint even-age windows to protected Grover registers. Its finite verifier checks the causal policy and the complete channels underlying it.

**Causal schedules and hard caps.** All 1,024 binary flag histories of length ten are enumerated from each of initial ages zero, four, and eight. Every prefix is treated as a possible hard cap. Histories sharing the same available past issue the same query before the next flag is revealed. The checks count active, dummy, and verification calls, including trials carried across renewal cycles. If the cap arrives immediately after a completed trial, the pending verification remains unperformed. A completing active flag resets the next age to zero; otherwise immediate verification occurs at an odd age. Neither verification case consumes another bank's active slot.

**Two-bank quantum channels.** For $`N=3`$, two protected banks begin in an entangled state with nontrivial phases. Explicit swaps, XOR queries, pinching, and diffusion evolve both banks, the physical query index, and the answer. Every six-call flag pattern is checked for each possible marked position and for the zero input. The full joint state agrees with independently applying the corresponding local logical channel; the parked bank's marginal stays unchanged. Deliberately dephasing an active query gives a trace-distance control of approximately $`2/3`$, so active errors are not silently treated as harmless parking events.

**Completed trials and verified outputs.** Four finite gap sequences exercise clean trials, corrupted trials, trials spanning cycles, and immediate age-zero verification. Before measuring each clean trial, its full output density matrix is compared with ideal Grover evolution and its marked probability with $`\sin^2((2m+1)\theta_N)`$. The candidate is measured, transferred into the physical query index, and verified by an explicit XOR query. Every verification is included in the physical query count; the measured bank and physical query/answer registers are explicitly reinitialized. Separate basis-state checks in dimensions two, three, and five establish exactly, using only zero-one amplitudes, that verification accepts precisely the marked candidate and always rejects the zero input, with either flag. Small residuals in the complete floating-point channel simulation are recorded separately from this exact basis identity.

**Finite renewal arithmetic.** Exact rational enumeration of all 64 sequences of three iid gaps from $`\{2,7,11,19\}`$ checks the qualifying-cycle count distributions against their binomial probabilities. It also checks the lower bound on active-slot occupation and on completed, verified trials, with the final verification call explicitly included. This finite-support distribution tests the bookkeeping; it is not the heavy-tailed critical law.

The small trial lengths in these checks are synthetic scheduling parameters. The asymptotic $`N/\log N`$ theorem, concentration estimates, and all-algorithm converse remain analytical results; none follows from these finite tests.

The recorded critical-bank run used CPython 3.12.14 and NumPy 2.3.5:

| Quantity | Observed result |
| --- | ---: |
| Exhaustive ten-call flag histories | 3,072 |
| Checked hard-cap prefixes | 30,720 |
| Full two-bank channel comparisons | 1,536 calls |
| Maximum joint-channel trace distance | $`1.88\times10^{-16}`$ |
| Clean completed trial states checked | 68 |
| Maximum clean-trial trace distance | $`7.91\times10^{-15}`$ |
| Charged trial verifications | 72 |
| Exact basis verification cases | 96 |

## Renewal address-bank checks

The [joint result](../science/renewal-bank-search.md) uses a stationary exogenous clock and reports bank outcomes separately. The finite verifier applies an explicit XOR swap to the marked address and sums the squared distances across orthogonal bank outcomes. Seeded complex states, bank shapes, and event probabilities cover 480 one-call drift checks. A finite sum over two million ages gives 0.497557 for the last log slope of the capped inverse-hazard expectation, approaching the analytic value $`1/2`$ for this cutoff convention. The threshold check covers 301 partitions and verifies the exponent arithmetic with exact fractions.

The renewal address-bank verifier prints its results to standard output. The drift estimate and asymptotic scaling follow from the analytical proof. [Joint proof](https://github.com/GoGoKo699/Coarse-Dephasing-Quantum-Search/blob/main/science/renewal-bank-search.md)

## Recorded run

The committed run used CPython 3.12.14 and NumPy 2.3.5, with seed 20261031.

| Quantity | Observed result |
| --- | ---: |
| Maximum Grover probability error | $`1.89\times10^{-15}`$ |
| Maximum full Grover density-matrix error, Frobenius norm | $`2.41\times10^{-15}`$ |
| Maximum parked-channel trace distance from the ideal joint state | $`2.05\times10^{-16}`$ |
| Trace distance after deliberately dephasing a useful query | $`0.6666666666666683`$, agreeing with $`2/3`$ |

The flag-timing control is substantial: at $`N=3`$, an event on the second query gives marked probability $`25/27`$ when the index is measured immediately, but approximately 0.135802 when diffusion is applied after pinching first.

For gap probabilities $`(1/2,1/6,1/6,1/6)`$, threshold $`R=2`$, and horizon $`T=2`$, exact enumeration gives crossing probability $`5/12`$. Its components are the initial old-age probability $`1/4`$ and an initially straddling contribution $`1/6`$. The corrected upward-crossing bound equals $`5/12`$ in this case.
