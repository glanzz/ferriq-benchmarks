# Comparison with other simulators

This page times Ferriq against seven other state-vector simulators on the
same machine and the same circuits, and checks that each one returns the
right state. Ferriq is not the fastest. Among the seven double-precision
simulators it usually comes third, behind PRISM-Q and panta-sim. On the
quantum Fourier transform it is the slowest correct one from 16 qubits up.

The numbers come from `compare_simulators.py` in this folder. The raw
results, with every error value, are in `results.json`.

## Summary

- PRISM-Q and panta-sim were the fastest double-precision simulators on
  every circuit except GHZ. Ferriq was 1.5 to 5.8 times slower than the
  faster of the two on the random, VQE and QAOA circuits.
- On the quantum Fourier transform Ferriq was 10 to 30 times slower than
  PRISM-Q, and slower than Qiskit Aer from 16 qubits up. The QFT applies
  controlled-phase gates between qubits far apart, and Ferriq's fusion pass
  only combines gates on nearby qubits.
- Ferriq was faster than Qiskit Aer on the other four circuits at every
  size (1.1 to 22.7 times), and faster than Qulacs, PennyLane Lightning
  and Spinoza from 20 qubits up on those four. Qulacs was faster than
  Ferriq on the QFT at every size and on the VQE and QAOA circuits at 16
  qubits.
- Ferriq was the fastest on GHZ at 16 and 20 qubits, and within 4% of
  panta-sim at 24 qubits. GHZ keeps only two non-zero amplitudes, and
  Ferriq stores the state sparsely until it fills.
- qsim was close to PRISM-Q on most circuits, but its Python package
  computes in single precision, so its times are not directly comparable.
  Its state differed from the reference by up to 1.2e-3 (one minus
  fidelity) at 24 qubits.
- Spinoza 0.5.1 returned a wrong state on the QFT at 16 qubits and above.
  The cause is in its multi-threaded Hadamard gate, which uses the real
  part of the paired amplitude where it should use the imaginary part.
  That code path runs only from 15 qubits up on more than one thread, and
  the error shows when a Hadamard acts on a qubit that is not in state 0.
  The other circuits here apply Hadamards only to fresh qubits, so they
  were not affected.

## What was measured

Each simulator gets the same circuit, built once in Qiskit 2.6.3 and
converted to the library's own type before timing starts. The timed part
is one call that runs the prepared circuit and returns the final state
vector. Conversion and copying the state into NumPy are not timed. Each
case runs once to warm up and then three more times, and the table shows
the median in milliseconds.

The circuits use only H, X, RX, RY, RZ, CX, CZ and controlled-phase gates,
which every simulator here supports directly:

- Quantum Fourier transform on a non-trivial input, without the final
  swaps.
- Random layers: RX and RZ with random angles on every qubit, then a
  brickwork of CX gates, 20 times.
- VQE ansatz: RY and RZ on every qubit, then a chain of CZ gates, 6 times.
- QAOA for MaxCut on a ring, 4 rounds, with each ZZ term written as CX,
  RZ, CX.
- GHZ state: one H and a chain of CX gates.

Before timing, the script runs X on qubit 0 through each simulator to find
its qubit order, and converts every result to Qiskit's order.

## How correctness was checked

The reference state comes from Qiskit Aer in double precision. For each
result the script computes one minus the fidelity with the reference. A
double-precision result counts as correct below 1e-6, and the largest error
among the correct ones was 2.4e-14. Single-precision qsim counts as correct
below 1e-2. A time is only reported for a correct state; the tables show
"wrong state" otherwise.

## Machine and versions

| Item | Value |
|---|---|
| CPU | Intel Xeon, 2.3 GHz, 4 vCPUs, AVX-512 |
| Memory | 15 GiB |
| OS | Linux 6.18, x86_64 |
| Python | 3.12.3, NumPy 2.5.5 |
| Ferriq | 0.1.0, built from commit 0c13dec |
| Qiskit Aer | 0.18.4 |
| qsim | qsimcirq 0.22.1, Cirq 1.7.0 |
| Qulacs | 0.6.14 |
| PennyLane Lightning | 0.45.0, PennyLane 0.45.1 |
| Spinoza | spynoza 0.5.1, built from commit f900971 |
| panta-sim | 1.10.0 |
| PRISM-Q | 0.39.0 |

Every simulator ran with its default thread count on the 4 vCPUs. Other
settings:

- Ferriq: `Simulator()` with its default configuration, given the circuit
  from `ferriq.qiskit.to_ferriq`. The time includes its compiler passes.
- Qiskit Aer: `AerSimulator(method="statevector", precision="double")`
  with `save_statevector`, one shot.
- qsim: `QSimSimulator` with `cpu_threads` set to the CPU count. Single
  precision is the only option in its Python package.
- Qulacs: `QuantumCircuit.update_quantum_state` on a fresh `QuantumState`.
  Controlled phase is a dense matrix gate with one control.
- PennyLane Lightning: `lightning.qubit` called through a QNode returning
  `qml.state()`, so the time includes PennyLane's own overhead.
- Spinoza: the circuit is rebuilt and run with `execute()` inside the
  timed call, because its Python package applies queued gates once. CZ is
  written as controlled phase with angle pi.
- panta-sim: `from_qiskit`, then `run(shots=0, method="statevector")`.
- PRISM-Q: `parse_qasm` on the circuit's OpenQASM 2 text, then
  `simulate(...).state_vector()`. It picks its own backend for each
  circuit.

A run of the same circuit twice in a row took the same time for Ferriq,
panta-sim and PRISM-Q, so no library is reusing a cached result.

## Results

Median time in milliseconds. Bold marks the fastest double-precision
result for each size.

### Quantum Fourier transform

Gate counts: 90, 152, 230 and 324 at 12, 16, 20 and 24 qubits.

| Simulator | 12 qubits | 16 qubits | 20 qubits | 24 qubits |
|---|--:|--:|--:|--:|
| Ferriq | 1.7 | 30.7 | 413 | 8,206 |
| Qiskit Aer | 4.8 | 18.6 | 166 | 3,197 |
| qsim (single precision) | 1.7 | 4.5 | 47.8 | 1,617 |
| Qulacs | 0.47 | 4.9 | 108 | 3,359 |
| PennyLane Lightning | 5.0 | 13.2 | 198 | 7,750 |
| Spinoza | 0.48 | wrong state | wrong state | wrong state |
| panta-sim | 0.25 | 4.7 | 20.4 | 485 |
| PRISM-Q | **0.17** | **2.0** | **13.9** | **291** |

### Random layers

Gate counts: 590, 790, 990 and 1190 at 12, 16, 20 and 24 qubits.

| Simulator | 12 qubits | 16 qubits | 20 qubits | 24 qubits |
|---|--:|--:|--:|--:|
| Ferriq | 1.9 | 21.5 | 345 | 7,904 |
| Qiskit Aer | 20.4 | 48.7 | 575 | 8,571 |
| qsim (single precision) | 7.2 | 10.9 | 55.7 | 1,369 |
| Qulacs | 6.7 | 41.0 | 513 | 18,733 |
| PennyLane Lightning | 15.7 | 37.4 | 724 | 25,306 |
| Spinoza | 6.3 | 141 | 1,830 | 32,234 |
| panta-sim | **0.66** | **5.0** | 97.7 | 2,574 |
| PRISM-Q | 1.0 | 5.7 | **78.1** | **1,365** |

### VQE ansatz

Gate counts: 210, 282, 354 and 426 at 12, 16, 20 and 24 qubits.

| Simulator | 12 qubits | 16 qubits | 20 qubits | 24 qubits |
|---|--:|--:|--:|--:|
| Ferriq | 0.77 | 8.5 | 84.2 | 1,405 |
| Qiskit Aer | 5.5 | 22.9 | 187 | 3,924 |
| qsim (single precision) | 5.3 | 5.9 | 31.6 | 1,076 |
| Qulacs | 2.5 | 7.4 | 123 | 5,942 |
| PennyLane Lightning | 7.4 | 15.5 | 240 | 8,806 |
| Spinoza | 2.3 | 48.3 | 584 | 10,583 |
| panta-sim | **0.35** | 11.4 | 51.0 | 1,144 |
| PRISM-Q | 0.61 | **3.8** | **37.2** | **906** |

### QAOA on a ring

Gate counts: 204, 272, 340 and 408 at 12, 16, 20 and 24 qubits.

| Simulator | 12 qubits | 16 qubits | 20 qubits | 24 qubits |
|---|--:|--:|--:|--:|
| Ferriq | 1.5 | 10.4 | 94.6 | 1,889 |
| Qiskit Aer | 8.4 | 15.9 | 135 | 3,268 |
| qsim (single precision) | 3.4 | 6.0 | 34.5 | 1,013 |
| Qulacs | 1.7 | 7.6 | 160 | 5,038 |
| PennyLane Lightning | 7.4 | 14.8 | 248 | 8,528 |
| Spinoza | 1.5 | 32.6 | 434 | 8,234 |
| panta-sim | **0.35** | 5.3 | 40.3 | 1,096 |
| PRISM-Q | 0.71 | **3.4** | **34.9** | **698** |

### GHZ state

Gate counts: 12, 16, 20 and 24 at 12, 16, 20 and 24 qubits.

| Simulator | 12 qubits | 16 qubits | 20 qubits | 24 qubits |
|---|--:|--:|--:|--:|
| Ferriq | 0.15 | **0.29** | **2.2** | 111 |
| Qiskit Aer | 1.5 | 6.5 | 43.5 | 754 |
| qsim (single precision) | 0.82 | 1.8 | 21.1 | 792 |
| Qulacs | 0.14 | 0.56 | 9.1 | 294 |
| PennyLane Lightning | 1.9 | 3.7 | 35.8 | 1,060 |
| Spinoza | **0.11** | 2.0 | 13.4 | 663 |
| panta-sim | 0.15 | 1.1 | 5.1 | **106** |
| PRISM-Q | 0.16 | 2.1 | 38.0 | 953 |
## What this means for Ferriq

Three things stand out.

- Long-range two-qubit gates are Ferriq's weakest case. Fusing gates
  across distant qubits, or reordering qubits so they sit close together,
  would help the QFT most.
- On the other circuits the gap to PRISM-Q and panta-sim is 1.5 to 5.8
  times. It is widest on the random circuit, which has the most gates, and
  narrowest on the VQE ansatz at 24 qubits.
- Sparse storage pays off on GHZ, where Ferriq is fastest or close to it
  at 16 qubits and above.

The main suite in [BENCHMARKS.md](../BENCHMARKS.md) times different work: full energy evaluations and sampling runs, against
Qiskit, qsim and Qulacs. There Ferriq is ahead of Qulacs on every covered
workload. Here Qulacs is faster on the QFT and on two circuits at 16
qubits. Both sets of numbers are correct for what they measure, and a
reader choosing a simulator should time their own circuits.

## Running it yourself

Install the simulators you want to include; the script skips any that are
missing.

```bash
pip install ferriq qiskit qiskit-aer cirq-core qsimcirq qulacs \
    panta-sim prism-q pennylane-lightning
pip install "git+https://github.com/QuState/spinoza#subdirectory=spynoza"

python comparison/compare_simulators.py --qubits 12 16 20 24 --repeats 3 \
    --json comparison/results.json
```

`--only ferriq aer` limits the run to some simulators, and `--circuits qft
ghz` to some circuits. Results vary with the CPU, the thread count and the
library versions, so compare numbers from the same machine only.
