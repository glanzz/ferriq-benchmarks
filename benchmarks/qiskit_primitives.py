#!/usr/bin/env python3
"""Time Ferriq's Qiskit primitives against Qiskit's own.

Compares ``ferriq.qiskit.FerriqEstimator`` and ``FerriqSampler`` with
Qiskit's ``StatevectorEstimator`` and ``StatevectorSampler`` and, when
qiskit-aer is installed, Aer's ``EstimatorV2`` and ``SamplerV2``. Every
implementation gets the same PUB, so the times include everything a user
waits for: binding parameters, simulation, and turning the state into
expectation values or shots.

Workload: a hardware-efficient ansatz (RY and RZ on every qubit, then a CX
chain, repeated three times, then a final RY and RZ layer) at 8, 12, 16
and 20 qubits, with 8 parameter sets per PUB. The estimator measures
H = sum_q Z_q Z_{q+1} + 0.5 * sum_q X_q. The sampler measures every qubit,
1024 shots per parameter set.

Before timing, each estimator's values are checked against
``qiskit.quantum_info.Statevector`` to 1e-10. A run that fails the check
stops with an error, so a fast wrong answer never shows up as a time.

Usage::

    pip install "ferriq[qiskit]" qiskit-aer
    python benchmarks/qiskit_primitives.py            # prints a table
    python benchmarks/qiskit_primitives.py --json out.json
"""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import time

import numpy as np
import qiskit
from ferriq.qiskit import FerriqEstimator, FerriqSampler
from qiskit import QuantumCircuit
from qiskit.circuit import Parameter
from qiskit.primitives import StatevectorEstimator, StatevectorSampler
from qiskit.quantum_info import SparsePauliOp, Statevector

import ferriq

try:
    import qiskit_aer
    from qiskit_aer.primitives import EstimatorV2 as AerEstimator
    from qiskit_aer.primitives import SamplerV2 as AerSampler
except ImportError:  # Aer is optional
    qiskit_aer = None

QUBITS = (8, 12, 16, 20)
LAYERS = 3
PARAMETER_SETS = 8
SHOTS = 1024
REPEATS = 5
TOLERANCE = 1e-10


def ansatz(num_qubits: int, measure: bool = False) -> QuantumCircuit:
    qc = QuantumCircuit(num_qubits)
    for layer in range(LAYERS + 1):
        for q in range(num_qubits):
            qc.ry(Parameter(f"y{layer:02d}_{q:02d}"), q)
            qc.rz(Parameter(f"z{layer:02d}_{q:02d}"), q)
        if layer < LAYERS:
            for q in range(num_qubits - 1):
                qc.cx(q, q + 1)
    if measure:
        qc.measure_all()
    return qc


def hamiltonian(num_qubits: int) -> SparsePauliOp:
    terms = []
    for q in range(num_qubits - 1):
        label = ["I"] * num_qubits
        label[q] = label[q + 1] = "Z"
        terms.append(("".join(reversed(label)), 1.0))
    for q in range(num_qubits):
        label = ["I"] * num_qubits
        label[q] = "X"
        terms.append(("".join(reversed(label)), 0.5))
    return SparsePauliOp.from_list(terms)


def parameter_values(circuit: QuantumCircuit) -> np.ndarray:
    rng = np.random.default_rng(1234)
    return rng.uniform(-np.pi, np.pi, (PARAMETER_SETS, circuit.num_parameters))


def median_time(run) -> float:
    run()  # warm up: imports, caches, thread pools
    times = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        run()
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def estimators():
    found = {
        "ferriq": FerriqEstimator(),
        "qiskit_statevector": StatevectorEstimator(),
    }
    if qiskit_aer is not None:
        # Aer's EstimatorV2 computes exact expectation values when the
        # precision is 0, the default.
        found["aer"] = AerEstimator(
            options={"backend_options": {"method": "statevector"}}
        )
    return found


def samplers():
    found = {
        "ferriq": FerriqSampler(seed=1),
        "qiskit_statevector": StatevectorSampler(seed=1),
    }
    if qiskit_aer is not None:
        found["aer"] = AerSampler(seed=1)
    return found


def check_estimator(name, values, circuit, observable, params) -> None:
    for i, row in enumerate(params):
        exact = Statevector(circuit.assign_parameters(row)).expectation_value(
            observable
        )
        if abs(values[i] - exact.real) > TOLERANCE:
            raise SystemExit(
                f"{name} gave {values[i]!r} for parameter set {i}, expected {exact.real!r}"
            )


def run() -> dict:
    results = {"estimator": {}, "sampler": {}}
    for n in QUBITS:
        circuit = ansatz(n)
        observable = hamiltonian(n)
        params = parameter_values(circuit)
        pub = (circuit, observable, params)
        for name, estimator in estimators().items():
            values = estimator.run([pub]).result()[0].data.evs
            check_estimator(name, values, circuit, observable, params)
            seconds = median_time(lambda e=estimator, p=pub: e.run([p]).result())
            results["estimator"].setdefault(name, {})[n] = seconds

        measured = ansatz(n, measure=True)
        sample_pub = (measured, params)
        for name, sampler in samplers().items():
            seconds = median_time(
                lambda s=sampler, p=sample_pub: s.run([p], shots=SHOTS).result()
            )
            results["sampler"].setdefault(name, {})[n] = seconds
    return results


def print_table(results: dict) -> None:
    for kind, rows in results.items():
        names = list(rows)
        print(f"\n{kind}: median seconds per run() of {PARAMETER_SETS} parameter sets")
        print(
            "qubits  " + "  ".join(f"{name:>20}" for name in names) + "  ferriq speedup"
        )
        for n in QUBITS:
            cells = [rows[name][n] for name in names]
            others = [rows[name][n] for name in names if name != "ferriq"]
            ratio = ", ".join(f"{o / rows['ferriq'][n]:.1f}x" for o in others)
            print(f"{n:>6}  " + "  ".join(f"{c:>20.4f}" for c in cells) + f"  {ratio}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", help="write the results to this file")
    args = parser.parse_args()

    results = run()
    print_table(results)
    if args.json:
        environment = {
            "python": platform.python_version(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "ferriq": ferriq.__version__,
            "qiskit": qiskit.__version__,
            "qiskit_aer": qiskit_aer.__version__ if qiskit_aer else None,
            "parameter_sets": PARAMETER_SETS,
            "shots": SHOTS,
            "repeats": REPEATS,
        }
        with open(args.json, "w") as f:
            json.dump({"environment": environment, "results": results}, f, indent=2)


if __name__ == "__main__":
    main()
