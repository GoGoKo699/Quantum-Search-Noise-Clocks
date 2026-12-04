# Renewal search with address-bank measurements

[Scientific guide](README.md) · [Joint proof in Coarse-Dephasing-Quantum-Search](https://github.com/GoGoKo699/Coarse-Dephasing-Quantum-Search/blob/main/science/renewal-bank-search.md)

The usual renewal model measures the query address when a clock event occurs. Here a known partition defines address banks $`B_b`$, and an event measures only the bank projectors $`P_b`$ after the ordinary XOR query. The oracle returns the exogenous flag $`Z_t`$ and the bank outcome $`Y_t`$ as separate classical values after the call. At a quiet call $`Y_t=\bot`$. The bank outcome can depend on the marked address and the query state. The flag process is independent of both. The algorithm receives the stationary initial age, may use protected memory, and pays for every active, parked, and verification call. The task is to find the unique mark with fixed error below $`1/2`$.

## Alternating clock and charged schedule

Take $`\alpha=3`$ and $`\beta=4`$ in the alternating family. The even-age hazard is $`c_L(a+2)^{-4}`$ with $`0\lt c_L\lt1/2`$. The odd-age hazard is $`\min\{1/2,6/(a+2)\}`$. The stationary age probabilities satisfy $`\pi(a)\asymp(a+1)^{-3}`$. [Alternating clock and survival calculation](predictable-queries.md#survival-asymptotics)

Pool the $`M=\Theta(N^{9/10})`$ addresses in banks of size $`\Theta(N^{1/5})`$. A rounded Grover schedule uses $`K=\Theta(\sqrt M)`$ active calls at even ages at least $`u=\Theta(K^{1/4})`$. The constant in $`u`$ sets the hazard budget for all active calls. The search register stays protected during the other calls. After the first event, a fresh cycle contains $`\Omega(u)`$ active slots in $`[u,2u]`$ with probability $`\Theta(u^{-3})`$. Charging every intervening call yields a fixed-error cap of $`O(Ku^2+u^3)=O(M^{3/4})`$. The revealed age also lets the algorithm use the initial straddling cycle. Basis verification is an exact one-call test.

There are $`\Theta(N^{1/4})`$ remaining banks of size $`\Theta(N^{3/4})`$. A Grover search inside one bank preserves its coherent state on every bank-measurement branch that can occur. Searching these banks in succession, with basis verification in each, costs $`O(N^{5/8})`$. The combined cost is $`O(N^{27/40})`$.

## Adaptive converse

Use a hypothetical zero-input comparator after appending one exact basis verification. In the comparison proof, condition only on the exogenous clock prefix, including the initial age, and keep the classical bank outcomes in a separate record. Apply damping only to comparison-state branches whose bank contains the candidate mark. This allows the actual controller to use the full bank record and arbitrary protected memory. For a set of $`M`$ candidate addresses with at most $`d`$ in any bank, the comparison proof gives a lower bound of order

```math
\frac{M}{\sqrt d+\mathbb E_{A\sim\pi}\!\left[\min\{\sqrt M,h(A)^{-1}\}\right]}.
```

The even-age contribution in the expectation has order $`M^{1/4}`$ by splitting the sum at $`M^{1/8}`$. The odd-age sum is bounded. With $`d=O(N^{1/5})`$, the small-bank pool alone forces $`\Omega(N^{27/40})`$. The joint proof also derives an optimal split threshold for arbitrary known partitions under this same clock. [Adaptive proof and threshold rule](https://github.com/GoGoKo699/Coarse-Dephasing-Quantum-Search/blob/main/science/renewal-bank-search.md)

The finite verifier checks the weighted comparison-state drift against explicit XOR and bank measurement, evaluates the capped inverse-hazard expectation, and tests the split threshold on finite partitions. [Verification](../verification/README.md#renewal-address-bank-checks)
