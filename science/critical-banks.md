# Pooling critical renewal ages

[Science guide](README.md) · [Predictable queries](predictable-queries.md) · [Repository](../README.md)

At the boundary where one selected age window gives only linear search cost, many disjoint windows are equally useful. Storing a separate partial Grover computation for each window adds their contributions. This gives a matching logarithmic advantage with the original oracle and noise interface.

## Critical theorem

Use the [common model](model.md). Fix

```math
\beta>1,\qquad \alpha=\beta+1,\qquad 0\lt c_L\lt \tfrac12.
```

The pre-query age $`a`$ has hazard

```math
h(a)=
\begin{cases}
c_L(a+2)^{-\beta},&a\text{ even},\\
\min\{\tfrac12,2\alpha/(a+2)\},&a\text{ odd}.
\end{cases}
```

The law is fixed and known as $`N`$ grows. Its survival probability satisfies $`S(\ell)\sim C\ell^{-\alpha}`$, by the [same tail calculation](predictable-queries.md#survival-asymptotics) used for the supercritical family. In particular, its gap length $`L`$ has finite mean $`\mu`$ and finite variance because $`\alpha>2`$.

**Theorem 3.** For every fixed $`0\lt \epsilon\lt 1/2`$,

```math
Q_\epsilon(N;L)=\Theta_{\beta,c_L,\epsilon}(N/\log N).
```

A causal bank of $`O(\log N)`$ protected search registers attains the upper bound with $`O(\log^2N)`$ protected qubits. Its deterministic cap includes startup, active, dummy and verification calls. The lower bound permits arbitrary protected memory. The task still has zero or one marked index, the starting age is hidden, and flags arrive after their affected queries.

## The harmonic lower bound

The [stationary hazard bound](progress-bound.md#stationary-hazard-bound) gives

```math
Q_\epsilon(N;L)\ge
\frac{\gamma_\epsilon N}{30B_N},
\qquad
B_N=\sum_{a\ge0}\frac{S(a+1)}\mu
\min\{\sqrt N,h(a)^{-1}\}.
```

Let $`U=N^{1/(2\beta)}`$. At even ages below $`U`$, the summand has order $`a^{\beta-\alpha}=a^{-1}`$, apart from a fixed prefix. These ages contribute $`\Theta(\log N)`$. The remaining even-age tail has order at most

```math
\sqrt N\sum_{a>U}a^{-\alpha}
=O(\sqrt N U^{1-\alpha})=O(1).
```

The odd-age contribution is bounded by a convergent sum of order $`\sum_a a^{1-\alpha}=\sum_a a^{-\beta}`$. Thus $`B_N=\Theta(\log N)`$, giving $`\Omega(N/\log N)`$ queries. The quantum potential and its terminal separation are inherited from [Agarwal–Rao–Song](../references/related-work.md#the-quantum-lower-bound-machinery-is-inherited); this calculation uses their inequality through the established stationary mapping.

## Prepare one partial computation per age window

Choose $`\eta=1/16`$ and a fixed power of two $`A_0\ge4`$, large enough that the tail estimates hold and $`\eta A_0^\beta/c_L\ge2`$. Set

```math
\delta=\frac1{4\alpha},\qquad
A_i=2^i A_0\le N^\delta,\qquad
m_i=\left\lfloor\frac{\eta A_i^\beta}{c_L}\right\rfloor.
```

The number $`k_N`$ of such scales is $`\Theta(\log N)`$. Their half-open age windows $`[A_i,2A_i)`$ are disjoint.

Each bank register starts in the known uniform state on the $`N`$ valid indices. It runs a fresh trial of exactly $`m_i`$ Grover iterations. One physical XOR query supplies each phase query by using answer state $`|-\rangle`$. Only even pre-query ages in $`[A_i,2A_i)`$ advance that bank. A trial can therefore remain stored across many renewal cycles.

Use the following complete schedule.

1. **Synchronize.** Issue charged basis dummy calls until the first observed flag, with a fixed timeout $`T_0`$. Choose this law-dependent residual quantile so that timeout probability is at most $`\epsilon/4`$. After a flag, future complete gaps are iid copies of $`L`$.
2. **Select a bank from the known age.** At an even age in its window, swap that bank into the physical query-index register, set the answer to $`|-\rangle`$, query, perform the known diffusion reflection and swap the bank back. A flag on this active call is retained; the trial still runs its prescribed number of active calls. Other banks remain protected.
3. **Measure, verify and reset a completed trial.** After the bank's $`m_i`$th active call, measure its index. On the very next physical call, query this candidate in the computational basis with answer $`|0\rangle`$. Retain the first candidate whose returned bit is one, and prepare that bank's next uniform state. Continue the schedule even after finding a mark.
4. **Fill other slots and finish the cap.** Use a fixed basis index and answer $`|+\rangle`$ for every remaining call. At the deterministic cap, return the retained verified index, or `none` if no candidate was verified.

The physical index returns to its fixed basis state after each active swap. For verification, known basis changes load the classical candidate and restore the fixed index afterward. Index pinching cannot alter a basis query's bit value, so verification has no false positives and never misses a true candidate.

Verification uses no active bank slot. Its preceding active call had an even age. The next age is odd if no flag occurred, and zero if a flag occurred. Neither belongs to an active window, since $`A_0\ge4`$. Every verification still advances the physical clock and is counted.

## A deterministic horizon contains many trials at every scale

Analyze the infinite version of this schedule after successful startup. It keeps running regardless of the quantum measurement outcomes, retaining the first verified index. Constants below may depend on the fixed law and error target; $`C_\epsilon`$ suppresses the law parameters. Let

```math
T=\left\lceil C_\epsilon N/\log N\right\rceil,
\qquad J=\lfloor T/(4\mu)\rfloor.
```

For sufficiently large $`N`$, $`J=\Theta(T)`$. Since complete cycle lengths are iid and have finite variance,

```math
\Pr\!\left(\sum_{j=1}^J L_j>T/2\right)
\le
\frac{J\mathrm{Var}(L)}
{(T/2-J\mu)^2}
=O(1/T).
```

Thus these fixed $`J`$ cycles finish by $`T/2`$ with high probability. The unused half of the budget leaves room for every immediate verification of a trial completed in those cycles.

For bank $`i`$, call a cycle qualifying when $`L_j\ge2A_i`$. Such a cycle includes all $`A_i/2`$ even ages of its window. The qualification probability is

```math
q_i=S(2A_i)\asymp A_i^{-\alpha}.
```

Among the first $`J`$ cycles, the qualifying count $`C_i`$ is binomial. Counts at different scales may be correlated; no independence between scales is needed. For each scale,

```math
\Pr(C_i\lt Jq_i/2)\le e^{-Jq_i/8}.
```

On the complementary event bank $`i`$ receives at least $`c_1T A_i^{1-\alpha}=c_1T A_i^{-\beta}`$ active calls, for a positive law-dependent constant $`c_1`$. Dividing by $`m_i\asymp A_i^\beta`$ and allowing for one unfinished trial gives a deterministic integer

```math
R_i=\lfloor c_r T A_i^{-2\beta}\rfloor
```

such that its first $`R_i`$ trials are completed and verified within $`T`$, whenever the cycle and qualifying-count events hold. Choose $`c_r>0`$ sufficiently small, depending only on the fixed law.

All relevant counts grow polynomially. Uniformly over $`A_i\le N^{1/(4\alpha)}`$,

```math
Jq_i=\Omega(N^{3/4}/\log N),\qquad
R_i=\Omega\!\left(
N^{1-\beta/(2\alpha)}/\log N
\right).
```

The exponent in the second expression is greater than $`1/2`$. A union bound over $`O(\log N)`$ scales therefore makes all occupancy failures $`o(1)`$.

## Many completed trials are clean

A trial is clean when none of its active calls is flagged. At every active call of bank $`i`$, conditional on the complete available past,

```math
h(A_t)\le c_L A_i^{-\beta}.
```

The active times are selected from information available before their calls. Every fixed trial eventually receives its $`m_i`$ active calls in the infinite schedule, since qualifying iid cycles recur almost surely. Summing the conditional flag probabilities at those predictable times gives, conditional on the history at the trial's start,

```math
\Pr(\text{trial is not clean}\mid\text{past})
\le m_i c_L A_i^{-\beta}\le\eta.
```

Let $`X_{i,r}`$ indicate cleanliness of trial $`r`$ at scale $`i`$. At successive trial boundaries, $`\mathbb E[X_{i,r}\mid\text{past}]\ge1-\eta`$. For any fixed $`s>0`$,

```math
\mathbb E[e^{-sX_{i,r}}\mid\text{past}]
\le\eta+(1-\eta)e^{-s}.
```

Iterating this bound over the deterministic first $`R_i`$ trials, and using the exponential Markov inequality, gives

```math
\Pr\!\left(\sum_{r=1}^{R_i}X_{i,r}\lt R_i/2\right)
\le e^{-cR_i}
```

for an absolute $`c>0`$. For example, $`s=\log2`$ gives a factor $`\sqrt2(1+\eta)/2\lt 1`$ per trial.

These cleanliness events are defined on the infinite schedule before restricting to the hard cap. Intersect them with the occupancy event that ensures the first $`R_i`$ trials fit. Conditioning first on a trial fitting the horizon would not justify the same cleanliness estimate. A union bound over all banks is sufficient; the occupancy and cleanliness events need not be independent.

## Fresh quantum trials add their success probabilities

For all scales,

```math
m_i=O(N^{\beta/(4\alpha)})=o(\sqrt N).
```

A clean trial is exactly $`m_i`$ ideal Grover iterations, even when many charged calls intervene while the bank is stored. With $`\vartheta_N=\arcsin(N^{-1/2})`$, its success probability is

```math
p_i=\sin^2((2m_i+1)\vartheta_N)
\ge c_g m_i^2/N
```

for a fixed $`c_g>0`$ and all sufficiently large $`N`$. The inequality follows from $`\sin x\ge2x/\pi`$ on $`[0,\pi/2]`$, since these angles tend uniformly to zero.

Condition on the complete exogenous flag history. The schedule, trial boundaries and clean-trial list are fixed because the schedule does not stop or change bank selection after a measurement outcome. Each trial starts in a fresh state. For a fixed oracle input, distinct banks and trials have independent quantum measurement outcomes conditional on this clock history: swaps merely select one bank, the physical index returns to a basis state, and no operation entangles banks. A dirty trial can be ignored without changing another bank's protected state.

On the simultaneous good event there are at least $`R_i/2`$ clean verified trials at each scale. Hence the conditional probability of finding no marked index is at most

```math
\prod_i(1-p_i)^{R_i/2}
\le
\exp\!\left(-\frac{c_g}{2N}\sum_iR_i m_i^2\right)
\le
\exp(-c_*k_NT/N).
```

The last step uses $`R_i m_i^2\ge c'T`$ uniformly for large $`N`$. Since $`k_N=\Theta(\log N)`$, choosing the fixed constant $`C_\epsilon`$ sufficiently large makes this at most $`\epsilon/4`$. The cycle, occupancy and cleanliness failures total $`o(1)`$, and so are at most $`\epsilon/4`$ for sufficiently large $`N`$. Together with startup, total error is below $`\epsilon`$.

On the zero input every basis verification returns zero, so the output is always `none`. A classical scan handles the finitely many smaller sizes with a fixed law- and error-dependent adjustment to the query constant. This proves the upper bound for the original hidden-age, worst-case-input task.

## Circuit and resource account

The complete deterministic cap is $`T_0+T=O(N/\log N)`$. It charges every physical call; gates and passive waiting do not advance the supplied clock.

| Resource | Construction |
|---|---|
| Supplied unknown operation | Ordinary XOR query on one index and answer register, followed by the specified flagged index noise. |
| Prepared states | One known uniform state per bank; a fixed basis query index; answer states $`\lvert+\rangle`$, $`\lvert-\rangle`$ and $`\lvert0\rangle`$ as prescribed. |
| Quantum memory | $`k_N`$ search registers, one physical query register, an answer qubit and shared known-control ancillas: $`O(\log^2N)`$ protected qubits. |
| Known controls | Bank swaps, answer-state changes, diffusion, basis loading, measurements and resets. For power-of-two $`N`$, standard implementations use $`O(\log N)`$ elementary known gates per physical call, with reusable reflection workspace. |
| Classical storage | One trial counter per bank plus age, horizon and candidate registers: $`O(\log^2N)`$ bits. Saturating the age above the largest active window suffices until the next flag. |
| Measurements and output | A measured trial index, one exact candidate bit query, and the first verified index or `none`. |
| Reset cost | Each completed trial reinitializes one $`O(\log N)`$-qubit bank. No unknown data state or bath state is reset. |

For general $`N`$, the known uniform preparation and its inverse enter the diffusion block, as in the [existing construction](predictable-queries.md#other-resources-and-scope). Their gate and precision costs are separate from the query theorem. For a finite universal gate set, choose total known-control approximation error below a fixed portion of $`\epsilon`$ and charge synthesis accordingly. If a concrete realization of the supplied oracle costs $`C_f`$ gates per physical call, that implementation cost is paid at every call as well. The theorem supplies no efficient unknown-data loading or QRAM circuit, and no laboratory wall-clock optimum.

Using any $`k\le k_N`$ of these windows instead gives an upper bound $`O(N/k)`$ with $`O(k\log N)`$ protected qubits. The same proof uses $`T=C_\epsilon N/k`$. This is an attainable query–memory tradeoff, without a converse for restricted memory.

## The complete alternating-hazard phase diagram

For the same family with arbitrary fixed $`\alpha>1`$ and $`\beta>1`$,

| Hazard exponents | Optimal fixed-error charged queries | Proof |
|---|---|---|
| $`\beta\lt \alpha-1`$ | $`\Theta(N)`$ | The stationary inverse-hazard sum is bounded; a basis scan attains the bound. |
| $`\beta=\alpha-1`$ | $`\Theta(N/\log N)`$ | Theorem 3 above. |
| $`\beta>\alpha-1`$ | $`\Theta(N^{1/2+(\alpha-1)/(2\beta)})`$ | [Theorem 2](predictable-queries.md#alternating-hazard-theorem). |

In the first row, $`\alpha>2`$, so both the even sum $`\sum a^{\beta-\alpha}`$ and the odd sum $`\sum a^{1-\alpha}`$ converge; the [stationary hazard bound](progress-bound.md#stationary-hazard-bound) gives the converse. The table is scoped to $`\beta>1`$.

At criticality, each fixed age scale contributes only a constant-order search reward per $`N`$ calls. The bank retains all these partial computations at once and adds $`\Theta(\log N)`$ scale contributions. This explains the logarithm and the additional protected memory in the attaining construction. The lower bound does not assert that this amount of memory is necessary.

