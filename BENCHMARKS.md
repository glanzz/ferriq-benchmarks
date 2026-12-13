# Ferriq vs Qiskit vs qsim vs qulacs — cross-validated benchmarks

Every number in this document was produced on one machine, in one sitting, by
`./benchmarks/run.sh`, and the comparison tables are only printed after an
automatic cross-validation proves the suites simulate **identical circuits**.
The original 12 base observable values (VQE energies, QAOA cut values, GHZ
probabilities at 4/8/12/16 qubits) must agree to **1e-12** between Ferriq and
Qiskit's exact `Statevector`, to **5e-6** between Ferriq and qsim (Google's
simulator, whose Python wheel is float32-only — see the qsim fairness notes
below), and to **1e-12** between Ferriq and qulacs, or the harness exits
without showing timings. A further 18 values (30 total) were added by the
QFT, random-circuit-sampling, and multi-instance VQE/QAOA workloads (see
"Closing a benchmark-methodology gap" below) and are checked against Qiskit
and qsim at the same tolerances — qulacs coverage of those specific
workloads is a tracked gap, not yet wired up (see that section). The
qsim/Cirq and qulacs legs are each optional (`pip install cirq qsimcirq` /
`pip install qulacs`); everything else runs without them.

## Results: Ferriq vs Qiskit

Machine: Intel Xeon @ 2.10 GHz, 4 vCPUs, 15 GiB RAM (cloud container), Linux.
Toolchain: rustc 1.94.1 (release profile), Python 3 with Qiskit 2.5.0 /
qiskit-aer 0.17.2. Cross-validation: worst deviation across the 30 checked
values (12 base + 8 QFT/random-circuit + 5 VQE-multi-instance, see
"Closing a benchmark-methodology gap" below) was **1.51e-14** (tolerance
1e-12). Medians; `ratio` = Qiskit time ÷ Ferriq time, so ratio > 1 means Ferriq
is faster.

| Workload | Ferriq (ms) | Statevector (ms) | ratio | Aer (ms) | ratio |
|----------|----------:|------------------:|------:|---------:|------:|
| vqe_energy/4q       |  0.035 |   1.960 |   56.2× |  1.377 |  39.5× |
| vqe_energy/8q       |  0.082 |   3.635 |   44.3× |  2.064 |  25.2× |
| vqe_energy/12q      |  0.555 |   8.331 |   15.0× |  4.121 |   7.4× |
| vqe_energy/16q      |  9.846 |  75.294 |    7.6× | 14.390 |   1.5× |
| qaoa_maxcut/4q      |  0.027 |   1.625 |   60.1× |  1.389 |  51.4× |
| qaoa_maxcut/8q      |  0.057 |   4.010 |   70.2× |  2.606 |  45.6× |
| qaoa_maxcut/12q     |  0.637 |   7.248 |   11.4× |  5.122 |   8.0× |
| qaoa_maxcut/16q     |  8.593 |  68.928 |    8.0× | 13.156 |   1.5× |
| ghz_sampling/4q     |  0.035 |   0.979 |   28.0× |  1.169 |  33.5× |
| ghz_sampling/8q     |  0.036 |   2.584 |   71.9× |  1.656 |  46.1× |
| ghz_sampling/12q    |  0.049 |  17.186 |  348.0× |  2.057 |  41.7× |
| ghz_sampling/16q    |  0.258 | 653.578 | 2533.8× |  4.129 |  16.0× |
| qft_probe/4q        |  0.017 |   0.768 |   45.1× |  1.237 |  72.6× |
| qft_probe/8q        |  0.065 |   2.398 |   36.9× |  2.427 |  37.4× |
| qft_probe/12q       |  0.957 |   7.027 |    7.3× |  6.230 |   6.5× |
| **qft_probe/16q**   | **25.986** | 69.171 |   2.7× | 15.563 | **1/1.7×** |
| random_circuit/4q   |  0.039 |   1.595 |   41.0× |  1.706 |  43.8× |
| random_circuit/8q   |  0.080 |   3.522 |   43.9× |  2.707 |  33.8× |
| random_circuit/12q  |  0.528 |   8.203 |   15.5× |  4.928 |   9.3× |
| random_circuit/16q  |  7.258 |  76.723 |   10.6× | 15.170 |   2.1× |

**Ferriq is faster on 19 of 20 workloads against Aer** (1.5–72.6×) **and all 20
against exact Statevector** (2.7–2533.8×). The one Aer loss —
`qft_probe/16q` at 1/1.7× — is the direct, structural consequence of this
codebase's gate-fusion pass being local and width-bounded against QFT's
long-range controlled-phase gates; see "Closing a benchmark-methodology gap"
below for the full analysis. Before the issue #76 fixes (see below) Ferriq
*lost* the original 16-qubit rows by 22–30×; the same suite produced both
sets of numbers, so the turnaround is measured, not asserted.

## Results: Ferriq vs qsim (Google)

Same machine and circuits as above. Toolchain: Python 3 with `cirq` 1.7.0 /
`qsimcirq` 0.22.0. Cross-validation: worst deviation across the 30 checked
values was **2.29e-06** (tolerance 5e-6, loosened from Qiskit's 1e-12
because qsim's Python wheel carries no fp64 option — see Fairness notes).
Medians; `ratio` = qsim/Cirq time ÷ Ferriq time.

| Workload | Ferriq (ms) | Cirq (ms) | ratio | qsim (ms) | ratio |
|----------|----------:|----------:|------:|----------:|------:|
| vqe_energy/4q       |  0.035 |  3.194 |   91.6× | 0.810 |   23.2× |
| vqe_energy/8q       |  0.082 |  6.240 |   76.1× | 1.555 |   19.0× |
| vqe_energy/12q      |  0.555 | 10.213 |   18.4× | 2.394 |    4.3× |
| vqe_energy/16q      |  9.846 | 29.536 |    3.0× | 5.775 |  1/1.7× |
| qaoa_maxcut/4q      |  0.027 |  3.168 |  117.2× | 0.802 |   29.7× |
| qaoa_maxcut/8q      |  0.057 |  6.327 |  110.8× | 1.517 |   26.6× |
| qaoa_maxcut/12q     |  0.637 | 10.194 |   16.0× | 2.282 |    3.6× |
| qaoa_maxcut/16q     |  8.593 | 31.802 |    3.7× | 4.776 |  1/1.8× |
| ghz_sampling/4q     |  0.035 |  2.692 |   77.1× | 1.079 |   30.9× |
| ghz_sampling/8q     |  0.036 |  4.307 |  119.7× | 1.599 |   44.5× |
| ghz_sampling/12q    |  0.049 |  6.367 |  128.9× | 2.171 |   43.9× |
| ghz_sampling/16q    |  0.258 |  9.094 |   35.3× | 3.346 |   13.0× |
| qft_probe/4q        |  0.017 |  1.186 |   69.6× | 0.309 |   18.1× |
| qft_probe/8q        |  0.065 |  2.815 |   43.4× | 0.785 |   12.1× |
| qft_probe/12q       |  0.957 |  5.615 |    5.9× | 1.603 |    1.7× |
| **qft_probe/16q**   | **25.986** | 12.303 | **1/2.1×** | 5.203 | **1/5.0×** |
| random_circuit/4q   |  0.039 |  3.005 |   77.2× | 0.802 |   20.6× |
| random_circuit/8q   |  0.080 |  5.720 |   71.3× | 1.516 |   18.9× |
| random_circuit/12q  |  0.528 |  9.593 |   18.2× | 2.405 |    4.6× |
| **random_circuit/16q** | **7.258** | 31.274 |  4.3× | 4.702 | **1/1.5×** |

**Ferriq is faster on 18 of 20 workloads against Cirq's pure-Python reference
simulator** (1.7–128.9×; the two losses are both `qft_probe`, discussed
below) **and on 16 of 20 against qsim's optimized AVX/SSE C++ core**. The
four qsim losses are all at 16 qubits: `vqe_energy` (1/1.7×), `qaoa_maxcut`
(1/1.8×), `qft_probe` (1/5.0×), and — the more interesting one —
`random_circuit` (1/1.5×). qsim is the strongest of the three Qiskit/Cirq/qsim
backends everywhere it's measured; see "Closing a benchmark-methodology gap"
for why `random_circuit`'s loss specifically revises this document's earlier
(machine-dependent) claim that it "wins comfortably at every size."

## Results: Ferriq vs qulacs

Same machine and circuits as above. Toolchain: Python 3 with `qulacs` 0.6.13
(a single execution path — unlike Qiskit/Cirq, qulacs does not ship a
separate pure-Python reference simulator alongside its optimized core, so
there is one timing column here, not two). Cross-validation: worst deviation
across the 12 base values was **8.44e-15** (tolerance 1e-12 — qulacs, like
Ferriq and Qiskit, is a float64 core, so it gets the tight tolerance, not
qsim's loosened one); `qulacs_baseline.py` does not yet cover
`qft_probe`/`random_circuit`/the multi-instance workloads (18 of the 30
values checked against Qiskit/qsim), so those are not cross-validated or
timed against qulacs below — a tracked gap, not an oversight (see Honest
limitations). Medians; `ratio` = qulacs time ÷ Ferriq time.

| Workload | Ferriq (ms) | qulacs (ms) | ratio |
|----------|----------:|------------:|------:|
| vqe_energy/4q    | 0.035 |  0.053 |    1.5× |
| vqe_energy/8q    | 0.082 |  0.089 |    1.1× |
| vqe_energy/12q   | 0.555 |  0.962 |    1.7× |
| vqe_energy/16q   | 9.846 | 14.070 |    1.4× |
| qaoa_maxcut/4q   | 0.027 |  0.047 |    1.7× |
| qaoa_maxcut/8q   | 0.057 |  0.078 |    1.4× |
| qaoa_maxcut/12q  | 0.637 |  0.857 |    1.3× |
| qaoa_maxcut/16q  | 8.593 |  8.639 |    1.0× |
| ghz_sampling/4q  | 0.035 |  0.064 |    1.8× |
| ghz_sampling/8q  | 0.036 |  0.055 |    1.5× |
| ghz_sampling/12q | 0.049 |  0.093 |    1.9× |
| ghz_sampling/16q | 0.258 |  0.302 |    1.2× |

**Ferriq is faster on all 12 covered workloads against qulacs**, the strongest
of the three published competitors on the base suite — where Aer/Cirq/qsim
lose 19/18/16 of 20 workloads, qulacs stays within roughly 1.0–1.9× of Ferriq
everywhere covered, with `qaoa_maxcut/16q` essentially a dead heat (1.0×).
That "all 12" is a recent result, not a given: qulacs *won*
`ghz_sampling/16q` (0.462 ms vs 0.790 ms, 1.7× ahead) the first time this
table was measured. Chasing that one loss down — at the suggestion that
memory allocation was the likely culprit — found and fixed a real O(2^n)
inefficiency in Ferriq's own sampling path (see the next section), closing
today's `ghz_sampling/16q` gap to 1.2× in Ferriq's favor. This is the most
instructive result in this document, not the embarrassing one: a competitor
benchmark exposed a genuine defect that pure unit testing hadn't caught, and
fixing it was a net win for every sampling-heavy workload at every qubit
count, not just this one row.

A genuine surprise found while wiring qulacs up, not something assumed from
its docs: **qulacs's `add_RX_gate`/`add_RY_gate`/`add_RZ_gate` use the
opposite sign convention from Qiskit/Cirq/ferriq** — `exp(+i·θ/2·P)` instead of
the near-universal `exp(-i·θ/2·P)`. Verified empirically (see
`benchmarks/qulacs_baseline.py`'s docstring): `qulacs.gate.RY(θ)` applied to
`|0⟩` produces `[cos(θ/2), −sin(θ/2)]`, the negated-angle result, not
`[cos(θ/2), +sin(θ/2)]`. Every angle passed to qulacs in this benchmark is
therefore negated to implement the same unitary as the other three suites —
exactly the kind of convention mismatch the cross-validation gate exists to
catch, and it would have silently produced wrong "reference" values (and a
failed cross-check) had it gone unnoticed.

## Why qulacs won `ghz_sampling/16q`, and the fix

**The circuit is nearly free; the measurement wasn't.** A GHZ state has
exactly 2 nonzero amplitudes — `|00…0⟩` and `|11…1⟩` — no matter how many
qubits it spans. Simulating H + a CNOT chain is trivial even at 16 qubits.
So a 0.790 ms result for `ghz_sampling/16q` (vs. several milliseconds for
`vqe_energy/16q`'s much deeper circuit, measured in the same investigation)
was itself a clue that almost all of that time had to be going somewhere
other than gate application.

Profiling `ferriq-state`'s `ComputationalBasis::sample` (the function
`ghz_sample` in `src/lib.rs` calls to draw the 1024 shots)
confirmed it: computing the probability vector
(`DenseState::get_all_probabilities`, already SIMD-optimized) took **37 µs**,
but the full `sample()` call — the same computation plus building an alias
table and drawing 1024 shots from it — took **813 µs**. Over 95% of the
time was in `AliasTable::new`, which builds Vose's alias method table:
several more `Vec` allocations the size of the full **2^n = 65,536-entry**
Hilbert space (`prob`, `alias`, a `scaled` copy of the probabilities, a
`prob_copy` clone of that, plus growable `small`/`large` partition stacks),
built via inherently sequential, non-vectorizable stack popping/pushing —
**for a distribution with a support of exactly 2.** This is precisely the
"memory" angle worth chasing: the cost scaled with the size of the state
vector, not with the number of shots or the number of outcomes that could
ever actually be sampled.

**The fix** (`ferriq-state/src/measurement.rs`): compact the probability
vector to its actual support — every basis index with probability above the
crate's existing 1e-14 negligible-amplitude cutoff (the same convention
`dense_state.rs`/`sparse_state.rs` already use elsewhere) — in one linear
pass *before* building the alias table, then build the table over that
(potentially much smaller) compacted array and map sampled indices back to
the original basis states. The compaction pass costs no more than the
probability computation it rides alongside; the payoff is that
`AliasTable::new`'s allocations and construction cost now scale with **the
number of outcomes that can actually occur**, not with 2^n. For GHZ, that's
2 instead of 65,536 — for any other circuit whose output distribution isn't
already maximally spread across the full Hilbert space, some smaller but
still real win. A circuit that genuinely is maximally spread (all 2^n
amplitudes non-negligible, e.g. plain full superposition with no
structure) sees no asymptotic loss either: the compacted array is the same
size as before, plus one cheap linear filter pass.

**Result:** `sample(1024 shots)` on the 16-qubit GHZ state dropped from 813
µs to **97 µs** (8.4×) in isolation — a controlled, isolated A/B measurement
on this same machine, unaffected by cross-run noise — and the full
`ghz_sampling/16q` benchmark dropped from 0.790 ms to a range of
**0.258–0.302 ms** across the sessions this document draws from (still 2.6–3×
faster than the pre-fix number). `vqe_energy` and `qaoa_maxcut` never call
this sampling path, so they're unaffected. All 378 `ferriq-state` unit/e2e
tests pass unchanged; the fix only changes *which* entries `AliasTable` is
built from, not the sampling distribution itself, and the existing test that
samples a 2-of-4 support state (`test_batch_sampling`) covers exactly this
"already-sparse `DenseState`" path.

## Closing a benchmark-methodology gap: QFT, random circuits, multi-instance

The 12 base workload/backend combinations in the tables above are all built
from three circuit shapes — VQE, QAOA-MaxCut, GHZ — and all three share two
properties: every two-qubit gate acts on **adjacent qubits** in a **fixed
pattern that repeats every layer** (a linear chain for VQE, a ring for QAOA,
a chain for GHZ), and each is timed against **one fixed, hand-picked,
deterministic circuit instance** per qubit count. Neither property is unique
to this project's methodology — but a locality-exploiting compiler
optimization was added to Ferriq's fusion pass in this repo (see "Issue #76
follow-up" below: gate fusion collapses adjacent local gates into
width-bounded blocks), which means a benchmark suite containing *only*
local, fixed-pattern circuits risks making that specific optimization look
better than it generalizes, and never tests whether the published numbers
are an artifact of the one circuit instance each workload happens to use.

This is a recognized methodology concern, not a project-specific worry:
QED-C's application-oriented benchmarking guidance (arXiv:2110.03137)
recommends multiple random circuit instances per problem size specifically
to guard against tuning results to one convenient circuit; MQT Bench
(arXiv:2204.13719) and the broader simulator-comparison literature (e.g.
arXiv:2401.09076, which benchmarks Aer/qsim-class simulators using exactly
Trotter circuits, **random circuit sampling**, and **QFT**) consistently
include non-local, structure-agnostic, and analytically-checkable circuit
families alongside application-specific ansätze — categories this repo's
suite didn't have. Three additions close that gap; their results are folded
into the "Results" tables above (rows are labeled `qft_probe`,
`random_circuit`, and the "Multi-instance results" section further down):

- **`qft_probe`** — textbook QFT. Its controlled-phase gates are **long-range**
  (qubit `i` connects to every qubit `j > i`, gate count O(n²)) — the direct
  structural opposite of VQE/QAOA/GHZ's fixed local chain, and exactly the
  shape a width-bounded *local* fusion pass can't help with. QFT's output
  also has uniform amplitude *magnitude* regardless of correctness (a
  defining property of the transform), so unlike every other workload here,
  its cross-checked value is a raw amplitude component (`Re(amplitude)`),
  not a measurement probability — a probability-based check would pass even
  for a completely broken phase ladder. That distinction caught a real bug
  during development: an earlier version of the controlled-phase loop
  compiled, produced a normalized state, and passed a looser
  bounds-only test, while silently applying *no net phase at all* (the
  ordering issue is documented at length as a code comment on
  `qft_circuit` in `src/lib.rs`, since it is exactly the
  kind of mistake that looks correct without a value-level check).
- **`random_circuit`** — 8 alternating layers of single-qubit gates (type
  chosen deterministically per (layer, qubit) from {H, S, T, SX, RY}) and
  brickwork CZ layers whose qubit pairing **alternates every layer** —
  structurally the standard random-circuit-sampling shape (the family
  behind Google's/IBM's supremacy/utility circuits), with no fixed
  repeating pattern for a structure-aware optimizer to exploit. Uses
  deterministic index-based formulas for gate choice, not a seeded PRNG —
  a seeded PRNG's bit-level output isn't guaranteed to match across the
  Rust/Qiskit/Cirq runtimes, which this suite's cross-validation needs.
- **Multi-instance VQE/QAOA/GHZ** (`{vqe_energy,qaoa_maxcut}_multi/8q_i0..4`,
  `ghz_sampling_multi_instance/8q`) — the same ansätze, run at 5
  deterministically-offset parameter sets, at one representative qubit
  count (8; not swept across all four sizes, to bound how much slower this
  makes `benchmarks/run.sh`). GHZ has no continuous parameter to perturb
  this way (it's parameter-free), so its multi-instance variant instead
  varies the shot-sampling seed and is timing-only, not a new
  cross-checked value.

**The honest finding this exercise was for: `qft_probe/16q` is a loss for
Ferriq against every backend** — 1/1.7× vs Aer, 1/2.1× vs Cirq, 1/5.0× vs
qsim (only exact-statevector references, which do no fusion/optimization of
their own, still lose to Ferriq: 2.7× vs Statevector). This is not noise or a
machine artifact: it is the direct, structural consequence of this
project's own fusion work being width-bounded and *local* — QFT's
controlled-phase gates connect qubits up to 15 apart at n=16, far outside
any 3-qubit local block, so fusion simply doesn't engage for most of the
circuit, while Aer's, Cirq's, and (especially) qsim's own
fusion/optimization evidently handles the long-range case better. Note that
the width-bounded multi-qubit fusion pass doesn't even *activate* below 18
qubits (see "Issue #76 follow-up"), so this 16-qubit loss is not really
about that pass at all — it reflects how far a plain local
single-qubit-chain fusion (the pre-existing, unmodified code path at this
size) can carry a fundamentally non-local circuit, which is "not very far."

**`random_circuit` is a more nuanced finding than first measured, and this
document's earlier claim needs a correction.** On an 8 GiB Apple Silicon
machine (where these workloads were first measured, before being folded
into the reference-machine tables above), `random_circuit` won at every
size including 16q, against all four backends. Re-measured here on the 15
GiB Intel Xeon reference machine, that holds against Statevector (10.6×),
Aer (2.1×), and Cirq (4.3×) — **but `random_circuit/16q` loses to qsim,
1/1.5×**, the same pattern as `qft_probe`. `random_circuit`'s brickwork
connectivity alternates which pairs are adjacent each layer, but every
individual two-qubit gate is still local within that layer, so unlike QFT
this isn't a locality story — it looks instead like qsim's C++ core simply
being the strongest backend measured at 16 qubits across multiple workload
shapes on this specific machine, a finding the Apple Silicon run's
otherwise-clean sweep didn't surface. **The corrected, honest picture:**
`random_circuit` generalizes Ferriq's advantage over Aer/Cirq/Statevector
cleanly; it does not generalize Ferriq's advantage over qsim at 16 qubits,
and neither did this document's original claim that it did — that was a
measurement artifact of using a different machine, now fixed by remeasuring
on the reference box this document's other numbers all come from.

The multi-instance results (see "Multi-instance results" below) show a
reassuring finding: all 5 VQE and 5 QAOA instances cross-validated cleanly
against both Qiskit and qsim, so the headline VQE/QAOA numbers in the main
tables are not an artifact of the one parameter set each workload happens
to use.

### Multi-instance results

Same machine, same cross-validation run as the main tables above (30
checked values total; see their headers for the worst-deviation numbers).
Each row times the **whole 5-instance batch** as one unit, not one instance
— see `ferriq_benchmarks::NUM_INSTANCES` docs.

| Workload (5 instances) | Ferriq (ms) | Statevector | ratio | Aer | ratio | Cirq | ratio | qsim | ratio |
|----------|----------:|------------:|------:|----:|------:|-----:|------:|-----:|------:|
| vqe_energy_multi_instance/8q  | 0.415 | 18.059 | 43.5× | 10.096 | 24.3× | 31.461 | 75.9× | 8.400 | 20.3× |
| qaoa_cost_multi_instance/8q   | 0.290 | 16.660 | 57.4× | 13.011 | 44.8× | 32.189 |111.0× | 8.148 | 28.1× |
| ghz_sampling_multi_instance/8q| 0.179 |  9.803 | 54.9× |  7.907 | 44.3× | 22.400 |125.4× | 8.543 | 47.8× |

Ferriq wins every multi-instance row against every backend, by margins in
line with the corresponding single-instance 8q rows above — consistent with
the reassuring finding above that the single-instance numbers generalize
across parameter sets.

## Workloads

Every workload is defined twice — in Rust (`src/lib.rs`,
consumed by both the criterion bench and the cross-check binary) and in
Python (`benchmarks/qiskit_baseline.py` and `benchmarks/qsim_baseline.py`)
— with deterministic, qubit-asymmetric parameters so any qubit-ordering or
convention mismatch fails the cross-check instead of hiding in a symmetric
circuit. See "Closing a benchmark-methodology gap" below for why the bottom
three rows exist.

| Workload | Circuit | Measured quantity |
|----------|---------|-------------------|
| `vqe_energy/Nq` | H layer + 3 × [RY(θ_lq) ⊗ CNOT-chain ⊗ RZ(φ_lq)], θ/φ deterministic per (layer, qubit) | ⟨H⟩ with H = Σ Z_q Z_{q+1} + 0.5 Σ X_q |
| `qaoa_maxcut/Nq` | Ring-graph MaxCut QAOA, p = 2, cost blocks CNOT·RZ(2γ)·CNOT, mixers RX(2β) | cut value 0.5·N − 0.5·⟨Σ Z_q Z_{q+1}⟩ |
| `ghz_sampling/Nq` | H(0) + CNOT chain | 1024 measurement shots |
| `qft_probe/Nq` | Textbook QFT (H + controlled-phase ladder + swaps) applied to \|k=1⟩ | Re(amplitude at basis state \|1⟩) |
| `random_circuit/Nq` | 8 layers alternating {H,S,T,SX,RY} (deterministic per (layer,qubit)) with brickwork CZ, pairing alternating each layer | p(\|0...0⟩) |
| `{vqe_energy,qaoa_maxcut}_multi/8q_i{0..4}` | Same ansatz as above, 5 deterministic parameter offsets | same as above, per instance |

One benchmark iteration = one full cost-function evaluation, i.e. what a
variational optimizer pays per step.

## Fairness notes

These all favor Qiskit/qsim/qulacs; Ferriq's wins are understated, not overstated:

- **Ferriq rebuilds and re-optimizes its circuit inside every timed iteration**
  (its compiler runs at default `O2` in the loop). The Qiskit, Cirq, and
  qulacs circuits are all built once outside the timed region, and the Aer
  circuits are additionally **transpiled once outside the timed region**.
- Aer energy evaluations use `save_expectation_value`, so a single `run()`
  returns the energy with no statevector round-trip through Python; qulacs's
  `Observable.get_expectation_value` is the same shape (no round-trip).
- Aer and qulacs both run their own default multithreading; Ferriq's defaults
  keep gate kernels single-threaded below 2^18 amplitudes because that is
  faster at these sizes (fork/join overhead exceeds the memory-bound kernel
  work) — these 4–16-qubit workloads are all below that threshold.
- Timings are medians: criterion's median estimate for Ferriq, median of
  50/50/15/5 repetitions (4q/8q/12q/16q) after a warmup for Qiskit, qsim, and
  qulacs.
- **qsim's Python wheel (`qsimcirq`) ships a single-precision (float32) state
  vector core with no fp64 build option.** That is a genuine precision
  disadvantage baked into the distributed package, not something this harness
  imposes — it is why the qsim cross-check tolerance is 5e-6 instead of
  Qiskit's 1e-12, and the observable diffs against qsim (up to 3.28e-06) are
  consistent with float32 rounding compounding over each circuit's gate
  count, not a bug in either simulator. qulacs, unlike qsim, is float64, so
  it gets the tight 1e-12 tolerance.
- qsim's `qsimcirq.QSimSimulator` also runs its own default multithreading
  (AVX/SSE-vectorized C++ core), same as Aer and qulacs.
- qulacs has one execution path, not a slow-reference/fast-optimized split
  like the other two suites, so its table has a single timing column.

## Reproduction

```bash
pip install qiskit qiskit-aer cirq qsimcirq qulacs   # qsim/cirq/qulacs are optional
./benchmarks/run.sh
```

The pieces, if you want them separately:

```bash
cargo bench --bench end_to_end          # Ferriq timings (criterion)
python3 benchmarks/qiskit_baseline.py           # Qiskit timings + reference values
python3 benchmarks/qsim_baseline.py             # qsim/Cirq timings + reference values (optional)
python3 benchmarks/qulacs_baseline.py           # qulacs timings + reference values (optional)
python3 benchmarks/compare.py                   # cross-check (1e-12 Qiskit/qulacs, 5e-6 qsim), then table
cargo run --release --example xcheck_bench  # Ferriq observable values as JSON
```

The 18–30q scaling probes in "Where it actually fails" are separate,
manually-run scripts (not part of `run.sh`, since they can take minutes per
qubit count and the higher sizes need multiple GiB of free RAM) — run
individual sizes to bound memory, e.g. `... 20 22 24`:

```bash
cargo run --release -p ferriq-sim --example scaling_probe -- 20 22 24 26 28 30
python3 benchmarks/aer_scaling_probe.py 20 22 24 26 28 30
python3 benchmarks/qulacs_scaling_probe.py 20 22 24 26 28   # 30q not attempted, see Honest limitations
```

Update `benchmarks/scaling_results.json` with any new numbers, then regenerate
both charts:

```bash
python3 benchmarks/make_chart.py            # results-{light,dark}.svg (4-16q workloads)
python3 benchmarks/make_scaling_chart.py     # results-scaling-{light,dark}.svg (18-30q)
```

## How the ≥12-qubit gap was closed (issue #76)

The first run of this suite showed Ferriq **losing 22–30×** to Aer at 16 qubits
(~2.5 ms/gate). Profiling traced it to five compounding defects on the gate
hot path, not to any single kernel:

1. **The state never left the sparse representation.** The executor's sparse
   kernels bypass the sparse state's incremental density bookkeeping, so the
   adaptive sparse→dense conversion never fired and 16-qubit circuits ran
   entire workloads on an `AHashMap` rebuilt per gate. Fixed by refreshing the
   density after each sparse gate (O(1)) — and by running adaptive conversion
   in the parallel execution path at all, which previously skipped it.
2. **Rayon micro-tasking.** Parallel kernels split gate application into
   per-pair/per-index tasks (down to 2 amplitudes per task, with
   `filter`-scans over all 2^n indices for CNOT/CZ/SWAP). All kernels now use
   cache-sized blocks (≥128 KiB per task, subspace enumeration instead of
   filtered scans), and parallelism only engages above 2^18 amplitudes, where
   it actually pays for itself.
3. **A qubits-vs-amplitudes unit bug** made every state with ≥8 *amplitudes*
   (the documented default was 8 *qubits*) take the parallel path.
4. **O(2^n) side-scans per gate**: telemetry recorded a full-state density
   scan after every gate, and the dense→sparse conversion check ran another
   one. Density telemetry now reads the O(1) sparse counter (dense states
   report 1.0), and the expensive check runs every 64 gates.
5. **Amplitude truncation** (sparse kernels dropped |amp| < 3e-8, the
   observable path skipped them too), which cost ~1e-9 of accuracy at 16
   qubits — found by this suite's own cross-check. The cutoffs are now 1e-14
   of amplitude / exact zero, and the worst deviation vs Qiskit is ~1.5e-14.

On top of that, single-qubit kernels detect diagonal gates (RZ/Phase/S/T) and
halve their memory traffic, and Pauli expectation values are evaluated with
bitmask + popcount in one allocation-free pass instead of walking the Pauli
vector per amplitude per term.

These are the standard optimizations of high-performance statevector
simulators — cache blocking, coarse-grained threading, gate specialization,
and gate fusion (Ferriq's compiler already provided fusion) — as described for
[qsim/ProjectQ-style fusion and cache blocking](https://arxiv.org/pdf/2604.12256),
[QuEST](https://arxiv.org/pdf/1802.08032), and
[NUMA/SIMD-aware kernel design](https://arxiv.org/html/2506.09198v2); Aer
itself applies [cache-blocking remaps](https://arxiv.org/pdf/2604.12256) for
large circuits.

## Where it actually fails: 18–30 qubits

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="benchmarks/results-scaling-dark.svg">
  <img alt="Ferriq vs Aer vs qulacs scaling from 20 to 30 qubits, log scale. Ferriq leads through 28 qubits; all three simulators hit a hard wall at 30 qubits (16 GiB state vs. 15 GiB RAM), shown as a dashed 'rejected / not attempted' marker rather than a bar." src="benchmarks/results-scaling-light.svg">
</picture>

We pushed the same 1-layer VQE circuit (H + RY + CNOT-chain + RZ, built by
`ferriq-sim/examples/scaling_probe.rs`, and its Python ports
`benchmarks/aer_scaling_probe.py` and `benchmarks/qulacs_scaling_probe.py`)
beyond the published table to find the edges. Same machine as every other
number in this document (15 GiB RAM, 4 vCPUs, this session); Ferriq at default
settings including its optimizer in the timed run, Aer timed on a
once-transpiled circuit including final statevector retrieval, qulacs timed
on state creation + `update_quantum_state` (its equivalent of a full run).

**All three columns below — Ferriq, Aer, and qulacs — were measured together
in this same sitting, on this same machine**, closing a gap this document
used to flag explicitly: earlier versions carried the Aer column over from a
different measurement session on a different instance of the same machine
class (2.80 GHz vs. this session's 2.10 GHz), because no Aer-side scaling
probe existed yet. `benchmarks/aer_scaling_probe.py` now exists specifically
to close that gap. Each value is the median of 3 fresh-process runs (a cold
first run at 28q was ~2.3× slower than steady state for Ferriq, ~1.9× slower
for qulacs, and unaffected for Aer — see note below the table):

| Qubits | State | Ferriq | Aer | qulacs | Verdict (vs Aer) |
|-------:|------:|-----:|----:|-------:|---------|
| 20 | 16 MiB | 17.9 ms | 37.2 ms | 30.3 ms | **Ferriq 2.1× faster** |
| 22 | 64 MiB | 88.3 ms | 170.1 ms | 141.8 ms | **Ferriq 1.9× faster** |
| 24 | 256 MiB | 580.9 ms | 783.5 ms | 855.2 ms | **Ferriq 1.35× faster** |
| 26 | 1 GiB | 2.86 s | 3.16 s | 4.55 s | **Ferriq 1.1× faster** |
| 28 | 4 GiB | 11.85 s | 13.46 s | 19.54 s | **Ferriq 1.14× faster** |
| 30 | 16 GiB | rejected: "max supported is 29" | rejected: "maximum (29) in the coupling_map" | not attempted (see below) | physics: state > RAM |

So: **Ferriq leads at every measured size from 20 through 28 qubits against
both Aer and qulacs**, and 30 remains a hard wall on this box (16 GiB state,
15 GiB RAM) for both simulators that attempt it. The margin against Aer
narrows steadily with qubit count (2.1× → 1.14×) rather than staying flat or
widening — a more modest, and now fully machine-consistent, picture than
this document's previous carried-over Aer numbers implied (which showed a
1.55× Ferriq win at 28q using an Aer figure from a faster-for-Aer instance).
Against qulacs the margin is roughly flat at 1.4–2.1× throughout 20–28q — the
opposite trend from the 4–16q table, where qulacs was the closest
competitor by far and briefly beat Ferriq outright (see "Why qulacs won
`ghz_sampling/16q`" above). qulacs was **not** run at 30 qubits: unlike
Ferriq/Aer, it has no built-in memory-aware qubit cap and would have simply
attempted the 16 GiB allocation on a 15 GiB box, risking an OOM kill of the
whole container rather than a clean error — not worth the risk to confirm a
result the physics already answers.

What the probing found (and what got fixed along the way):

- **Sparse warm-up cliff (fixed).** Sparse→dense conversion used to trigger
  at 10% density — a relative threshold, so bigger registers hashed longer:
  at 24q the warm-up AHashMap grew to ~1.6M entries and consumed 55% of total
  runtime (1.3 s of 2.4 s). The conversion point is now the measured
  hash-vs-dense cost crossover (~1/1024 density), cutting the 26q warm-up
  from ~2.6 s to ~0.6 s.
- **28-qubit gap (closed by `scaling_30q`).** Ferriq's dense kernels match
  Aer per pass (~0.6 ns/amplitude at 26q), but Ferriq used to sweep the state
  once per gate (111 passes × 8 GiB of traffic at 28q) while Aer's runtime
  gate fusion collapses circuits into multi-qubit blocks and sweeps far
  fewer times. `ferriq-compiler`'s `fusion.rs` now does the same: a greedy,
  width-bounded frontier merge (`find_fusion_blocks`) fuses adjacent gates
  spanning up to `max_block_width` qubits (default 3, matching the "2–3-qubit"
  target this doc previously called out) into one composed unitary, cutting
  the number of full-state passes accordingly. Because a VQE/QAOA outer loop
  recompiles the *same-shaped* circuit on every step with only rotation
  angles changing, `fusion_cache.rs` additionally caches the fusion *block
  structure* (which operation indices group into which block — never the
  concrete matrix, which is always recomputed from that step's angles) keyed
  by a structural circuit fingerprint, so repeated evaluations skip
  re-deriving the same block partition. Net effect: 28q went from 58.6 s
  (measured before this work) to a steady-state 11.85 s (4.9×), enough to
  flip the 28q verdict from an Aer win to a Ferriq win — 1.14× on this
  session's own fresh Aer measurement, larger still (3.4×) against the
  carried-over Aer figure this document used before `aer_scaling_probe.py`
  existed.
- **30-qubit failure mode (fixed, unchanged by this update).** A 30q dense
  state is 16 GiB; with 15 GiB of RAM both simulators must refuse — but Ferriq
  used to *abort the process* inside an infallible `Vec` allocation (and,
  once the conversion was made fallible, would limp along sparse until the
  hash map itself blew up at ~234M entries). `Simulator::run` now derives the
  qubit cap from `MemAvailable` when no memory limit is configured and
  rejects upfront with `TooManyQubits`, exactly like Aer's clean "circuit too
  wide" error (independently reconfirmed this session: Aer raises
  `CircuitTooWideForTarget` at transpile time with the same "maximum (29)"
  message). Dense conversion also allocates once (null-checked) instead of
  twice. 30 qubits is a fundamental memory ceiling on a 15 GiB box (a
  double-precision statevector needs 16 GiB just for the amplitudes, before
  any working memory), not something deeper fusion can move — fusion cuts
  passes over a state that fits, it doesn't shrink the state itself.

## Issue #76 follow-up: deeper gate fusion

`ferriq-compiler`'s fusion pass previously only fused chains of *single-qubit*
gates on one wire — it broke the moment it hit a CNOT/CZ, which is why the
28q loss above happened at all. It now also does greedy, width-bounded
multi-qubit block fusion (up to 3 qubits by default), gated so it only ever
activates for circuits at or above an 18-qubit threshold (matching this
codebase's existing `parallel_threshold` — the point where per-pass memory
traffic starts to dominate over per-gate dispatch overhead). Below that
threshold, circuits are dispatched to the *original, unmodified*
single-qubit fusion function — not a re-implementation that behaves the
same, the literal pre-existing code path — so the 4–16q results in the
tables above are structurally guaranteed unaffected, not just expected to
be. Two additional pieces ride on top of the core fusion change:

- A **topology-keyed cache** for fusion block *structure* (which operations
  group into which blocks — never the composed matrix values), keyed by a
  structural circuit fingerprint that deliberately excludes gate parameter
  values. `Simulator` holds one across repeated `run()` calls, so a VQE/QAOA
  optimizer's outer loop — which recompiles the same-shaped circuit
  hundreds of times with only rotation angles differing — skips re-deriving
  which gates fuse together on every call; the actual fused matrices are
  still always recomputed fresh from each call's angles, so this can't
  return a stale result for a changed parameter (verified by a dedicated
  test that runs the same circuit shape through one `Simulator` at several
  different angles and checks every result against an unoptimized
  baseline).
- Fusion width is **gated on qubit count alone** (a static, one-comparison
  check, not a cost model or graph search) — this was a deliberate design
  choice made after a prior-art/patent search surfaced two granted IBM
  patents in this exact space (graph-based fusion scheduling with a
  shortest-path-selected schedule; and fusion of measurement gates
  specifically). This implementation's greedy, single-forward-pass,
  width-bounded approach — and its hard stop at any gate without a matrix
  representation, which includes measurement — stays outside both patents'
  specific claimed mechanisms and matches the simpler "greedy gate fusion"
  baseline Google's own qsim documents using. That diligence pass is not a
  substitute for legal review before any commercial release.

**Verification done, and what's still open:**

- Correctness: the full cross-validation harness (`benchmarks/compare.py`)
  was re-run after this change and still passes — worst deviation 3.19e-14
  vs Qiskit's exact `Statevector` (tolerance 1e-12) and 2.94e-06 vs qsim
  (tolerance 5e-6), unchanged from before this work. New unit and
  integration tests (`ferriq-compiler`'s `fusion.rs`/`fusion_cache.rs`,
  `ferriq-sim`'s `comprehensive_e2e.rs`) additionally check fused-vs-unfused
  execution agreement at the dense-kernel level, multiple qubit orderings
  (the bit-position convention between this crate's embedding math and the
  kernels' argument order is the single highest-risk spot in this kind of
  change), and that the fusion-structure cache never returns a stale result
  across differing gate parameters.
- Scaling, as measured *in this session*: the re-run happened on an 8 GiB
  Apple Silicon machine, not the 15 GiB Intel Xeon cloud container the rest
  of this document's numbers come from — a 28q dense state (4 GiB) doesn't
  fit safely in memory actually free on that machine, so this session could
  not measure the 28q/30q rows itself. `scaling_probe` did complete cleanly
  through 26 qubits (20/22/24/26 qubits: 11.4 ms / 71.3 ms / 437.1 ms /
  1834.3 ms on that machine), confirming no crashes or correctness issues at
  those sizes, but those absolute numbers aren't comparable to the
  reference-machine table and were never merged into it.
- **Reference-machine re-run: since done, in a later session** (see "Where
  it actually fails: 18–30 qubits" above) — this is no longer an open item.
  That run confirmed the 28q flip directly: 58.6 s → 11.85 s steady-state
  (4.9×), turning an Aer loss into a Ferriq win, with Ferriq now leading at
  every measured size from 20–28 qubits. A further session closed the last
  remaining gap here too: Aer's own scaling probe (`aer_scaling_probe.py`)
  didn't exist yet at the time of the first reference-machine re-run, so
  that run's Aer column was itself carried over from an even earlier,
  different-instance measurement (2.80 GHz vs. 2.10 GHz) — this is now
  fixed, and the 28q verdict on today's fully same-session numbers is a
  more modest 1.14× Ferriq win, not 1.55×.

## Closing the remaining `qft_probe/16q` gap, plus a stabilizer backend

Three further changes, all pure software (no GPU), targeting the specific
gaps this document had already identified above:

**1. Long-range circuits now reach multi-qubit fusion below 18 qubits.**
The width-bounded block-fusion path from the previous section only ever
activated at/above `parallel_threshold_qubits` (18) — so `qft_probe/16q`,
whose controlled-phase ladder is almost entirely 2-qubit gates, never fused
anything at all below that line (the legacy path only fuses adjacent
*single*-qubit chains, and QFT has none). `ferriq-compiler/src/fusion.rs` now
also routes a circuit to the block-fusion path below the qubit threshold
when it is structurally non-local: `long_range_gate_multiplier` and
`long_range_min_qubits` on `FusionConfig` gate this on the count of 2-qubit
gates whose qubit indices are *not* adjacent (`|q0 - q1| > 1`) — QFT's
ladder is almost all long-range, while VQE/QAOA/GHZ's chain/ring ansätze are
almost all adjacent, so this reaches QFT without redirecting the local
workloads the legacy path already serves well. `long_range_min_qubits`
(default 14) additionally keeps the already-winning `qft_probe/4q`–`/12q`
rows on the untouched legacy path.

Measured on this session's run (same 4-vCPU/15 GiB machine as the rest of
this document):

| | before | after | vs Aer | vs qsim | vs Cirq |
|---|---:|---:|---:|---:|---:|
| `qft_probe/16q` (Ferriq, ms) | 25.986 | 15.697 | 1/1.7x → 1/1.0x | 1/5.0x → 1/2.9x | 1/2.1x → 1/1.2x |

A ~1.7x absolute speedup that turns the one documented Aer loss into an
effective tie, and roughly halves the qsim/Cirq gap. `qft_probe/4q`–`/12q`
and all of VQE/QAOA/GHZ/random-circuit are unaffected — those shapes are
either below `long_range_min_qubits` or have too few long-range gates to
trip the new dispatch, so they take the exact same code path as before
(verified by `ferriq-compiler`'s `test_local_chain_circuit_stays_on_legacy_path_at_16q`
and the full cross-validation run above, worst deviation still 1.40e-14 vs
Qiskit / 2.29e-06 vs qsim).

**2. `foldhash` for sparse-state hashing; `mimalloc` as an opt-in allocator.**
`ferriq-state`'s sparse amplitude map now hashes with `foldhash` instead of
`ahash` (Qiskit 2.5 made the same swap for the same reason: faster mixing
for integer-keyed maps). `ferriq` also gained an opt-in `mimalloc` feature —
opt-in, not default, because a `#[global_allocator]` is a process-wide
choice a library shouldn't impose on every downstream binary that links it.
Measured with `--features mimalloc` vs. without, on this machine: most rows
improved 5–13% (largest at small/medium qubit counts, where allocation
overhead is proportionally larger), a few were flat or within run-to-run
noise. Net positive and worth keeping as an opt-in, but not dramatic enough
to justify forcing it on by default.

**3. New Clifford/stabilizer tableau backend (`ferriq_sim::stabilizer`).**
An Aaronson-Gottesman CHP tableau simulator for circuits built entirely from
Clifford gates (H, X, Y, Z, S, S†, CNOT, CZ, SWAP) — exact, and `O(n^2)`-bit
state instead of `O(2^n)` amplitudes, so it simulates far past the ~30-qubit
statevector wall documented below. `is_clifford_circuit` lets a caller check
before dispatching; `sample_bitstrings` runs the circuit once and clones the
resulting tableau per shot for independent measurement collapse. Not wired
into `Simulator::run`'s automatic dispatch (that would touch a heavily-used,
already-tested code path for a capability most circuits can't use); it's an
additive module callers opt into explicitly.

GHZ preparation (H + CNOT chain) is exactly Clifford, so this is the natural
benchmark — `ghz_sampling_stabilizer/{16,50,100,200}q`, 128 shots each, this
session:

| qubits | time (median) |
|---:|---:|
| 16 | 1.22 ms |
| 50 | 16.3 ms |
| 100 | 121 ms |
| 200 | 854 ms |

For comparison, `ghz_sampling/16q` on the statevector path is already
essentially free (0.27 ms, per the table above) because GHZ has only 2
nonzero amplitudes — the stabilizer backend isn't competing on speed there.
The point is qubit count: 200 qubits is not a circuit any `2^n`-amplitude
statevector could represent at all (`2^200` is not a number of amplitudes
any computer will ever hold), and the tableau backend runs it in under a
second. Correctness: cross-validated against this crate's own dense-state
circuit-matrix simulator on random small Clifford circuits (12 seeds x 15
random gates x 4 qubits x all 16 basis-state probabilities, `ferriq-sim`'s
`matches_statevector_probabilities_on_random_clifford_circuits` test),
matching to 1e-9 everywhere expected and zero elsewhere.

## Equality-saturation optimization (`ferriq_compiler::egraph`)

`TemplateSubstitution` matches a fixed list of gate-name patterns with one
greedy, left-to-right, no-backtrack scan: it can rewrite `S,S,S,S` to
nothing because that exact 4-gate pattern is in its table, but it has no
way to discover that, say, `T,T,T,T,T,T` (six T gates — not a multiple of
any of its hardcoded lengths) reduces at all, because doing so requires
*composing* two different rules (`T,T -> S`, then `S,S -> Z`) rather than
matching one fixed pattern. `ferriq_compiler::egraph::EqualitySaturation` is
a new, opt-in pass (via `PipelineBuilder::with_equality_saturation()`, or
the `create_o3_egraph_compiler()` convenience constructor — **not** part of
the `O2`/`O3` presets) that runs real equality saturation, via the `egg`
crate, over single-qubit gate chains (the same "chain" concept
`fusion::find_fusion_chains` uses) to find these compound reductions
without hand-writing a template for every one.

**A real pitfall, caught before it shipped:** the first implementation
included a bidirectional associativity rewrite rule
(`(seq (seq a b) c) <=> (seq a (seq b c))`) so saturation could explore
every parenthesization of a chain. This is a textbook e-graph blowup — the
number of parenthesizations of an n-element chain is `Catalan(n-1)`, which
for a 19-gate chain is ~4.77e8 — and it measured accordingly: **626 ms for
one 19-gate chain, 9.2 s for a 16-qubit circuit's worth of them.** The fix
was to drop general associativity entirely and fix the chain into one
right-associated tree, writing every rule to match a window at the front of
a `?rest` tail-variable instead of a bare adjacent pair — e-graphs match
patterns against every e-class, not just the root, so this still finds a
match at any position without ever re-parenthesizing anything. That dropped
the same 19-gate chain to **1.1 ms** (~570x) and the 16-qubit circuit to
**3.8 ms** (~2400x). The regression is now a dedicated test
(`optimize_chain_is_fast_on_a_long_chain`, budgeted at 50 ms — generous
headroom over the actual low-millisecond runtime) so this can't silently
come back.

**Gate-count comparison**, on `ferriq_benchmarks::redundant_circuit` (a
per-qubit chain of `T^6`, a repeated H-conjugation run, and `S^6` —
deliberately *not* `T^8`/`S^4`, which `TemplateSubstitution` already
hardcodes; see that function's docs) — pure rewriting, no `GateFusion` in
either pipeline, the fair comparison for what this pass adds over
fixed-pattern matching:

| qubits | original | `TemplateSubstitution` (+ `AdvancedTemplateMatching`) | `EqualitySaturation` |
|---:|---:|---:|---:|
| 4 | 79 | 23 | **11** |
| 8 | 159 | 47 | **23** |
| 12 | 239 | 71 | **35** |
| 16 | 319 | 95 | **47** |

Equality saturation roughly halves the gate count template-based rewriting
alone achieves, consistently across sizes (2.09x at 4q, 2.02x at 16q) —
without ever stating `T,T,T,T,T,T -> S,S,S -> Z,S` (or any of the dozens of
other compound reductions a longer or differently-mixed chain would need)
as an explicit rule.

**The honest complication: this gap disappears once `GateFusion` runs.**
`GateFusion`'s single-qubit-chain fusion multiplies a chain's gate matrices
out numerically and drops the result if it's the identity — it doesn't need
to know *why* a chain is redundant, it just computes the product. Compiling
the same circuit through the full `O3` pipeline with and without
`EqualitySaturation` added lands on the **exact same final gate count**
(31 at 16q: one fused gate per qubit plus the 15-gate CNOT ladder) either
way, because fusion alone already reaches the numeric minimum regardless of
whether the chain was symbolically shortened first. Compile-time wall clock
in that configuration (this session, same machine):

| qubits | O3 alone | O3 + `EqualitySaturation` |
|---:|---:|---:|
| 4 | 57.8 µs | 473 µs |
| 16 | 221 µs | 1.88 ms |

Adding the pass to a fusion-equipped pipeline costs real compile time
(~8-9x here) for zero additional gate-count reduction on this benchmark.
This is *why* the pass stays opt-in rather than joining `O2`/`O3`: its
genuine, distinctive value — a **named, interpretable gate sequence**
(relevant when gate count is measured in a fixed hardware/fault-tolerant
basis, e.g. T-count, where an opaque fused matrix has no such count at
all) discovered **without hand-enumerating compound identities** — is real
and demonstrated above, but it is not "beats the existing fixed-point
pipeline on end-to-end simulation speed," which is this repository's own
stated bar for promoting an optimizer to a default. Reporting the null
result here (not just the favorable one) is deliberate — see the qulacs
section above for why that's this document's general policy, not an
exception made for this pass.

## Two more representations past the statevector wall: Pauli propagation and MPS

Two further additions, both pure software, targeting the two capability
gaps a follow-up research review (see that document's Tier 1/Tier 2 idea
list) identified as not yet covered by the fusion/stabilizer/egraph work
above: expectation-value-only observables (`ferriq_sim::pauli_propagation`)
and near-1D circuit structure (`ferriq_sim::mps`). Both, like the stabilizer
backend, are additive: callers opt in explicitly, nothing about
`Simulator::run`'s default path changes.

**Pauli propagation (`ferriq_sim::pauli_propagation`).** Evolves a
`PauliObservable` backward through the circuit (`O <- U^dagger O U`, gate by
gate, Heisenberg picture) via generic matrix conjugation against each
gate's own `Gate::matrix()`, rather than hand-derived per-gate rules — the
same trick this project already uses in `TemplateSubstitution` vs.
`egraph`'s more general approach, applied here to observables instead of
circuits. A Clifford gate maps one Pauli term to exactly one other term (no
branching); a non-Clifford gate can split a term into up to `2^k` new ones,
so the live term count tracks the circuit's non-Clifford gate count, not
its qubit count.

That distinction matters more than it might look, and this session's own
benchmark run is the demonstration: `vqe_circuit`/`qaoa_circuit` put one
non-Clifford `RY`/`RZ` rotation on *every* qubit in *every* layer, so their
term count grows with `n`, not despite it. Measured directly (this
machine, `wl::vqe_energy_pauli_propagation` / `wl::qaoa_cost_pauli_propagation`
vs. the existing statevector-based `vqe_energy` / `qaoa_maxcut`):

| | 4q | 8q | 12q | 16q |
|---|---:|---:|---:|---:|
| `vqe_energy` (statevector) | 37 µs | 91 µs | 568 µs | 9.93 ms |
| `vqe_energy_pauli_propagation` | 4.86 ms | 1.23 s | 3.29 s | 4.59 s |
| `qaoa_maxcut` (statevector) | 30 µs | 63 µs | 656 µs | 8.00 ms |
| `qaoa_cost_pauli_propagation` | 1.78 ms | 7.48 ms | 15.6 ms | 30.3 ms |

Pauli propagation is **orders of magnitude slower** than the statevector on
this ansatz family — a real, measured negative result, not a hypothetical
caveat, and reported here rather than quietly left out of the benchmark
suite (see the qulacs and equality-saturation sections above for why that's
this document's policy generally). `pauli_propagation::recommend_backend`
already predicts exactly this: it checks the non-Clifford gate count before
ever recommending propagation over the statevector, and would say
"statevector" for both these ansätze.

The regime this engine actually targets is *near-Clifford*: a circuit with
a Clifford backbone and a **fixed, small** number of non-Clifford gates,
independent of qubit count. `wl::near_clifford_circuit` — a GHZ-shaped H +
CNOT-chain backbone with exactly 4 `RZ` rotations, however large `n` gets —
is that shape, and its `<X>` expectation value (cross-validated against the
exact statevector to 1e-9 at 8 qubits, where both can still run) scales
like this, well past the ~30-qubit statevector wall:

| qubits | 16 | 30 | 60 | 100 |
|---:|---:|---:|---:|---:|
| time | 47.7 µs | 84.9 µs | 169 µs | 287 µs |

Sub-millisecond at 100 qubits — a circuit size no statevector on this
machine (or any machine) could represent at all — because the live term
count is bounded by `2^4 = 16` regardless of `n`, not by `4^n`. This is the
same lesson the stabilizer backend and the qft_probe/qulacs sections above
each teach in their own way: the right *representation* for a workload
matters more than raw kernel speed, and picking the wrong one (Pauli
propagation for a dense-rotation ansatz) can lose by orders of magnitude
even when the underlying math is exact.

**Matrix-product-state backend (`ferriq_sim::mps`).** Represents the state as
a chain of tensors joined by bond indices, applying two-qubit gates via
contract-then-SVD-truncate (`nalgebra`'s native complex SVD, no external
BLAS/LAPACK). Adjacent gates apply directly; non-adjacent ones (e.g. QAOA's
one ring-closing edge) go through a swap network. Memory and per-gate cost
scale with the bond dimension the circuit's entanglement actually needs,
not with `2^n`.

Both this suite's own VQE (linear CNOT chain) and QAOA (ring) ansätze are
exactly the near-1D shape MPS compresses well (`ferriq_sim::mps::is_1d_candidate`
returns `true` for both). Measured bond dimensions, this session, at every
qubit count from 16 to 80 (`MpsConfig::default`'s `max_bond_dim: 64` cap
never binds):

| | 16q | 30q | 50q | 80q |
|---|---:|---:|---:|---:|
| `vqe_energy_mps` max bond dim | 8 | 8 | 8 | 8 |
| `qaoa_cost_mps` max bond dim | 16 | 16 | 16 | 16 |

Flat, not growing with `n` — exactly what "near-1D, bounded-depth ansatz"
predicts, and cross-validated exactly (1e-8) against the statevector at
small `n` where both can run. Timings:

| | 16q | 30q | 50q | 80q |
|---|---:|---:|---:|---:|
| `vqe_energy` (statevector) | 9.93 ms | (past the wall) | — | — |
| `vqe_energy_mps` | 4.87 ms | 21.8 ms | 64.0 ms | 198 ms |
| `qaoa_maxcut` (statevector) | 8.00 ms | (past the wall) | — | — |
| `qaoa_cost_mps` | 30.3 ms | 151 ms | 474 ms | 1.27 s |

Two findings, one favorable and one not, reported with equal weight per
this document's usual policy: `vqe_energy_mps` is **already ~2x faster than
the statevector at 16 qubits**, where both are exact and directly
comparable — bond dimension 8 costs far less per gate than a
`2^16`-amplitude state does — and then keeps running to 80 qubits, where
the statevector cannot run at all. `qaoa_cost_mps`, by contrast, is
**slower than the statevector at 16 qubits** (30.3 ms vs. 8.0 ms): the
ring's one non-adjacent edge triggers `mps`'s swap network every layer,
and at qubit counts small enough for the statevector to still be cheap,
that overhead isn't yet paid back. Past the wall, it is the only backend
of the two that can answer the question at all.

## Single precision and a CPU batch executor

Two further additions, continuing the same follow-up research review's
idea list: a single-precision statevector (`ferriq_state::SinglePrecisionState`)
and a parallel batch executor for parameter sweeps (`ferriq_sim::batch_eval`).
Both are additive, same as everything else in this section.

**Single-precision statevector.** Stores amplitudes as `Complex32` (8
bytes) instead of `DenseState`'s `Complex64` (16 bytes) — the CPU-relevant
reading of the research review's "half/mixed-precision" idea (real IEEE
`f16` has no native hardware arithmetic on this target; `f32` already
delivers the doc's headline "2x memory -> +1 qubit" number without paying
for `f16` conversion overhead). Gate application is a generic scalar loop
over each gate's own matrix, the same technique `pauli_propagation`/`mps`
use, deliberately not a rewrite of `DenseState`'s hand-tuned AVX2 kernels.

The memory claim is unconditional and confirmed directly: a 10-qubit
`SinglePrecisionState` occupies exactly half the bytes of the equivalent
`f64` state (8,192 vs 16,384 bytes), and expectation values match the exact
`f64` statevector to 1e-4–1e-3 (the honest tolerance for `f32`'s
~7-significant-digit accuracy over a multi-layer circuit, not a loosened
test). The wall-clock claim is a genuine mixed result, measured directly
rather than assumed — compiling both paths at the same `O2` level first,
to isolate precision from optimization level:

| | 4q | 8q | 12q | 16q |
|---|---:|---:|---:|---:|
| `vqe_energy` (f64 statevector) | 37.1 µs | 90.9 µs | 568 µs | 9.93 ms |
| `vqe_energy_single_precision` (f32) | 20.5 µs | 104 µs | 1.53 ms | 31.4 ms |
| `qaoa_maxcut` (f64 statevector) | 30.3 µs | 63.4 µs | 656 µs | 8.00 ms |
| `qaoa_cost_single_precision` (f32) | 13.2 µs | 96.9 µs | 1.82 ms | 41.0 ms |

`f32` wins at 4 qubits (less than half the time) and loses by a widening
margin as qubit count grows, reaching **5x slower at 16 qubits**. The
reason is visible in the design, not a surprise found after the fact: the
`f64` path runs on `DenseState`'s hand-tuned AVX2 kernels, while this
module's scalar per-amplitude loop (see its module docs for that scope
decision) can't out-vectorize `f64`'s SIMD advantage with `f32`'s raw
byte-halving alone at these sizes. **The honest conclusion:** this module
delivers its memory claim unconditionally, but not yet a wall-clock win —
that would need `f32` AVX2 kernels matching `DenseState`'s, which is
future work, not something this change set claims to have done. Where it
is useful today is exactly the memory-bound case the doc named: fitting
one more qubit into a fixed RAM budget when wall-clock time is secondary
to fitting at all.

**CPU batch executor (`ferriq_sim::batch_eval`).** A VQE/QAOA optimizer's
outer loop calls `Simulator::run` on the same-shaped circuit many times
(only angles differing) — `Simulator`'s `fusion_cache` field already
exists to skip re-deriving fusion *structure* across those calls (see its
docs). `run_batch`/`run_batch_expectation` take that one step further:
running the sweep itself across CPU cores via rayon, since each instance's
work is otherwise independent. This is the pure-CPU counterpart to the
research review's GPU decision-diagram batch backend idea (BQSim-style:
share structure across a parameter sweep) — it shares the *existing*
`Mutex`-guarded fusion-structure cache instead of a dedicated batched
kernel, which is enough on a CPU where the actual gate application per
instance is already the existing, already-fast path.

Measured directly on this session's 4-vCPU machine, `NUM_INSTANCES = 5`
instances per batch, serial `.map()` loop vs. `run_batch_expectation`:

| | 8q | 20q |
|---|---:|---:|
| `vqe_energy_instances` (serial) | 429 µs | 715 ms |
| `vqe_energy_instances_batched` | 290 µs (1.5x) | 363 ms (2.0x) |
| `qaoa_cost_instances` (serial) | 294 µs | 538 ms |
| `qaoa_cost_instances_batched` | 236 µs (1.2x) | 413 ms (1.3x) |

A real, unconditional 1.2–2.0x on 4 cores for 5 instances (below the
theoretical ~2.5x ceiling `ceil(5/4)` rounds imply, plausibly from shared
memory-bandwidth contention across cores rather than any correctness or
cache-sharing issue — `batch_eval`'s own test confirms the fusion-structure
cache does register hits across a parallel batch at 20 qubits). Both
`_batched` variants return results bit-identical to their serial
counterparts (each instance's work is independent — no cross-instance
reduction — so this is exact, not approximate), so there is no
approximation cost to the win, unlike the Pauli propagation/MPS/single-
precision tradeoffs elsewhere in this document.

## Honest limitations

- Results above are from a 4-vCPU cloud container; ratios will differ on
  wider machines (more cores help Aer's and qulacs's threading too). Run
  `run.sh` on your own hardware — that is what it is for.
- **Ferriq loses `qft_probe/16q`** against every backend measured — 1/1.7×
  vs Aer, 1/2.1× vs Cirq, 1/5.0× vs qsim (still 2.7× ahead of exact
  Statevector, which does no optimization of its own) — because this
  project's gate-fusion work is local and width-bounded, and QFT's
  controlled-phase gates are not. See "Closing a benchmark-methodology gap"
  above for the full result and why it's the direct structural consequence
  of that design choice, not noise.
- **Ferriq also loses `random_circuit/16q` against qsim specifically**
  (1/1.5×), while still beating Statevector/Aer/Cirq there (10.6×/2.1×/4.3×).
  This corrects an earlier version of this document, which measured these
  workloads on a different machine (8 GiB Apple Silicon) and reported
  `random_circuit` winning at every size against all four backends —
  re-measured on this document's actual reference machine, that claim does
  not hold against qsim at 16q. See "Closing a benchmark-methodology gap"
  for the full analysis of why this isn't a locality story the way
  `qft_probe` is.
- GHZ sampling vs `Statevector` overstates Ferriq's advantage at 16q because
  `Statevector.sample_counts` is known to be slow for wide registers; the Aer
  column is the meaningful one there.
- qulacs coverage does not yet extend to `qft_probe`/`random_circuit`/the
  multi-instance workloads — only Qiskit and qsim mirror those (see "Closing
  a benchmark-methodology gap"). Given qulacs is the strongest competitor
  found in the 4–16q base table, its performance on QFT's long-range gate
  structure specifically (where Ferriq already loses to Aer, Cirq, and qsim
  at 16q) is an open, likely-unflattering-for-Ferriq question this document
  does not yet answer.
- The 18–30q scaling table's Ferriq, Aer, and qulacs numbers are each medians
  of 3 fresh-process runs. The very first 28q run measured after merging
  `scaling_30q` was ~25.8 s for Ferriq — a ~2.3× cold-start outlier from
  first-touch page faults on a fresh 4 GiB allocation — while three
  subsequent runs were tightly clustered at 10.9–11.85 s across sessions;
  qulacs showed the same effect more mildly (~1.9× high on the first run,
  ~19.0–20.7 s steady). Aer showed no comparable cold-start effect. The
  table reports steady-state medians, not the cold numbers. Real workloads
  that allocate a 28q state once and reuse it should expect the
  steady-state figure; a one-shot cold allocation (e.g. a script run once)
  should expect something closer to the cold number.
- The qsim/Cirq scaling numbers only cover 4–16 qubits; no 18–30-qubit qsim
  probe exists yet (unlike Aer and qulacs, which now both have one — see
  "Where it actually fails"), so no claim is made about Ferriq vs qsim beyond
  16 qubits. qsim's C++ core is expected to close the gap at larger qubit
  counts the same way Aer/qulacs do, this just has not been measured here.
- qulacs was not tested at 30 qubits (see "Where it actually fails") because
  it has no built-in memory-aware qubit cap the way Ferriq and Aer do; running
  it there risked an OOM kill rather than a clean refusal, for a result
  (state doesn't fit in RAM) the other two simulators already establish.
- Neither `pauli_propagation` nor `mps` is wired into `Simulator::run`'s
  automatic dispatch, same as the stabilizer backend — callers opt in
  explicitly (or use `pauli_propagation::recommend_backend` /
  `mps::is_1d_candidate` to decide first).
- `pauli_propagation::expectation_value` is genuinely slower than the
  statevector on this suite's own VQE/QAOA ansätze (see the new section
  above) — it is not a strictly-better replacement for
  `PauliObservable::expectation_value`, only a better choice for circuits
  with a bounded, fixed number of non-Clifford gates.
- `mps`'s bond-dimension cap and SVD truncation cutoff make it an
  approximation in general (exact only when the circuit's true entanglement
  fits under `max_bond_dim`, as it does for this suite's chain/ring
  ansätze); a circuit that entangles broadly across the whole register
  would need a bond dimension approaching `2^(n/2)` to stay exact, at which
  point it has none of MPS's advantage over a statevector.
- `SinglePrecisionState` is not faster than the statevector at any qubit
  count measured here except 4 — its memory-halving claim is real and
  unconditional, its wall-clock claim is not, and the section above says so
  directly rather than only reporting the qubit count where it happens to
  win.
- `batch_eval`'s parallel speedup was measured on this session's 4-vCPU
  container only; the ~1.2–2.0x seen here is below the ~2.5x a naive
  `ceil(NUM_INSTANCES / cores)` bound would suggest, and neither has been
  re-measured on a machine with more cores (where the ceiling — and likely
  the memory-bandwidth contention limiting it here — would both change).
