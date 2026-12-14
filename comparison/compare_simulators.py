#!/usr/bin/env python3
"""Time Ferriq against other state-vector simulators on the same circuits.

Every simulator gets the same circuits, built once in Qiskit and converted to
each library's own circuit type before any timing starts. The timed part is
one call that runs a prebuilt circuit and returns the full state vector (or,
for libraries that only expose probabilities, the probability vector).

Each result is checked against a reference state from Qiskit Aer in double
precision. A simulator's time is only reported if its answer matches.

Usage:
    python comparison/compare_simulators.py [--qubits 12 16 20 24] [--repeats 5]
        [--only ferriq aer ...] [--json out.json]

Simulators that are not installed are skipped. Install them with:
    pip install qiskit qiskit-aer cirq-core qsimcirq qulacs panta-sim prism-q \
        pennylane-lightning
    pip install "git+https://github.com/QuState/spinoza#subdirectory=spynoza"
"""

from __future__ import annotations

import argparse
import gc
import importlib.metadata as metadata
import json
import os
import platform
import statistics
import time
from typing import Callable

import numpy as np
from qiskit import QuantumCircuit

# ---------------------------------------------------------------------------
# Circuits. All use the gate set {h, x, rx, ry, rz, cx, cz, cp}, which every
# simulator here supports directly, so no library has to decompose anything.
# ---------------------------------------------------------------------------


def qft(n: int) -> QuantumCircuit:
    """Quantum Fourier transform on a non-trivial input state, without the
    final swaps."""
    qc = QuantumCircuit(n)
    for q in range(n):
        qc.x(q) if q % 3 == 0 else qc.h(q)
    for j in reversed(range(n)):
        qc.h(j)
        for k in reversed(range(j)):
            qc.cp(np.pi / 2 ** (j - k), k, j)
    return qc


def random_layers(n: int, depth: int = 20, seed: int = 7) -> QuantumCircuit:
    """Random single-qubit rotations followed by a brickwork of CX gates,
    repeated `depth` times. Similar to the circuits qsim and Qulacs use."""
    rng = np.random.default_rng(seed)
    qc = QuantumCircuit(n)
    for layer in range(depth):
        for q in range(n):
            qc.rx(rng.uniform(0, 2 * np.pi), q)
            qc.rz(rng.uniform(0, 2 * np.pi), q)
        for q in range(layer % 2, n - 1, 2):
            qc.cx(q, q + 1)
    return qc


def hardware_efficient(n: int, layers: int = 6, seed: int = 11) -> QuantumCircuit:
    """VQE-style ansatz: RY and RZ on every qubit, then a CZ ladder."""
    rng = np.random.default_rng(seed)
    qc = QuantumCircuit(n)
    for _ in range(layers):
        for q in range(n):
            qc.ry(rng.uniform(0, np.pi), q)
            qc.rz(rng.uniform(0, np.pi), q)
        for q in range(n - 1):
            qc.cz(q, q + 1)
    return qc


def qaoa_ring(n: int, p: int = 4, seed: int = 3) -> QuantumCircuit:
    """QAOA for MaxCut on a ring. ZZ terms are written as CX, RZ, CX."""
    rng = np.random.default_rng(seed)
    qc = QuantumCircuit(n)
    for q in range(n):
        qc.h(q)
    for _ in range(p):
        gamma, beta = rng.uniform(0, np.pi, 2)
        for q in range(n):
            a, b = q, (q + 1) % n
            qc.cx(a, b)
            qc.rz(2 * gamma, b)
            qc.cx(a, b)
        for q in range(n):
            qc.rx(2 * beta, q)
    return qc


def ghz(n: int) -> QuantumCircuit:
    """GHZ state. Only two amplitudes are non-zero, so simulators that keep a
    sparse state do well here."""
    qc = QuantumCircuit(n)
    qc.h(0)
    for q in range(n - 1):
        qc.cx(q, q + 1)
    return qc


CIRCUITS: dict[str, Callable[[int], QuantumCircuit]] = {
    "qft": qft,
    "random": random_layers,
    "vqe_ansatz": hardware_efficient,
    "qaoa": qaoa_ring,
    "ghz": ghz,
}


def gate_list(qc: QuantumCircuit):
    """(name, qubits, params) for every gate, with qubit indices as ints."""
    out = []
    for inst in qc.data:
        out.append(
            (
                inst.operation.name,
                [qc.find_bit(q).index for q in inst.qubits],
                [float(p) for p in inst.operation.params],
            )
        )
    return out


# ---------------------------------------------------------------------------
# Adapters. `prepare` builds the library's circuit object and is not timed.
# `run` is timed and returns a state vector (or probabilities) in Qiskit's
# qubit order: qubit 0 is the least significant bit of the index.
# ---------------------------------------------------------------------------


def reverse_bits(vec: np.ndarray, n: int) -> np.ndarray:
    """Reorder a vector whose index puts qubit 0 in the most significant bit."""
    return vec.reshape([2] * n).transpose(list(range(n))[::-1]).reshape(-1)


class Adapter:
    name = ""
    package = ""
    # "state" if run() returns amplitudes, "probs" if only probabilities.
    output = "state"
    precision = "double"
    note = ""

    def available(self) -> bool:
        try:
            self.setup()
            return True
        except Exception as e:  # noqa: BLE001
            self.unavailable_reason = f"{type(e).__name__}: {e}"
            return False

    def setup(self) -> None:
        raise NotImplementedError

    def version(self) -> str:
        try:
            return metadata.version(self.package)
        except metadata.PackageNotFoundError:
            return "unknown"

    def prepare(self, qc: QuantumCircuit):
        raise NotImplementedError

    def run(self, prepared):
        raise NotImplementedError

    def to_array(self, out) -> np.ndarray:
        """Turn what run() returned into a numpy vector, outside the timing."""
        return np.asarray(out)


class Ferriq(Adapter):
    name = "Ferriq"
    package = "ferriq"

    def setup(self):
        import ferriq
        from ferriq.qiskit import to_ferriq

        self.sim = ferriq.Simulator()
        self.to_ferriq = to_ferriq

    def prepare(self, qc):
        return self.to_ferriq(qc)

    def run(self, prepared):
        return np.asarray(self.sim.run(prepared).state_vector)


class Aer(Adapter):
    name = "Qiskit Aer"
    package = "qiskit-aer"

    def setup(self):
        from qiskit_aer import AerSimulator

        self.sim = AerSimulator(method="statevector", precision="double")

    def prepare(self, qc):
        c = qc.copy()
        c.save_statevector()
        return c

    def run(self, prepared):
        result = self.sim.run(prepared, shots=1).result()
        return np.asarray(result.get_statevector())


class Qsim(Adapter):
    name = "qsim"
    package = "qsimcirq"
    precision = "single"
    note = "Its Python package computes in single precision only."

    def setup(self):
        import cirq
        import qsimcirq

        self.cirq = cirq
        self.sim = qsimcirq.QSimSimulator(
            qsimcirq.QSimOptions(cpu_threads=os.cpu_count())
        )

    def prepare(self, qc):
        cirq = self.cirq
        n = qc.num_qubits
        qs = cirq.LineQubit.range(n)
        ops = []
        for name, q, p in gate_list(qc):
            if name == "h":
                ops.append(cirq.H(qs[q[0]]))
            elif name == "x":
                ops.append(cirq.X(qs[q[0]]))
            elif name == "rx":
                ops.append(cirq.rx(p[0])(qs[q[0]]))
            elif name == "ry":
                ops.append(cirq.ry(p[0])(qs[q[0]]))
            elif name == "rz":
                ops.append(cirq.rz(p[0])(qs[q[0]]))
            elif name == "cx":
                ops.append(cirq.CNOT(qs[q[0]], qs[q[1]]))
            elif name == "cz":
                ops.append(cirq.CZ(qs[q[0]], qs[q[1]]))
            elif name == "cp":
                ops.append(cirq.CZPowGate(exponent=p[0] / np.pi)(qs[q[0]], qs[q[1]]))
            else:
                raise ValueError(name)
        return cirq.Circuit(ops), qs

    def run(self, prepared):
        circuit, qs = prepared
        result = self.sim.simulate(circuit, qubit_order=qs)
        # Cirq puts the first qubit in the most significant bit.
        return reverse_bits(np.asarray(result.final_state_vector), len(qs))


class Qulacs(Adapter):
    name = "Qulacs"
    package = "qulacs"

    def setup(self):
        import qulacs

        self.qulacs = qulacs

    def prepare(self, qc):
        from qulacs import QuantumCircuit as QC
        from qulacs import gate

        c = QC(qc.num_qubits)
        for name, q, p in gate_list(qc):
            # Qulacs rotations use the opposite sign: RX(t) = exp(+i t X / 2).
            if name == "h":
                c.add_H_gate(q[0])
            elif name == "x":
                c.add_X_gate(q[0])
            elif name == "rx":
                c.add_RX_gate(q[0], -p[0])
            elif name == "ry":
                c.add_RY_gate(q[0], -p[0])
            elif name == "rz":
                c.add_RZ_gate(q[0], -p[0])
            elif name == "cx":
                c.add_CNOT_gate(q[0], q[1])
            elif name == "cz":
                c.add_CZ_gate(q[0], q[1])
            elif name == "cp":
                g = gate.DenseMatrix(q[1], np.diag([1, np.exp(1j * p[0])]))
                g.add_control_qubit(q[0], 1)
                c.add_gate(g)
            else:
                raise ValueError(name)
        return c, qc.num_qubits

    def run(self, prepared):
        circuit, n = prepared
        state = self.qulacs.QuantumState(n)
        circuit.update_quantum_state(state)
        return state.get_vector()


class Lightning(Adapter):
    name = "PennyLane Lightning"
    package = "pennylane-lightning"
    note = "Timed through a PennyLane QNode, so the time includes PennyLane's own overhead."

    def setup(self):
        import pennylane as qml

        self.qml = qml

    def prepare(self, qc):
        qml = self.qml
        n = qc.num_qubits
        gates = gate_list(qc)
        dev = qml.device("lightning.qubit", wires=n)

        @qml.qnode(dev)
        def circuit():
            for name, q, p in gates:
                if name == "h":
                    qml.Hadamard(q[0])
                elif name == "x":
                    qml.PauliX(q[0])
                elif name == "rx":
                    qml.RX(p[0], q[0])
                elif name == "ry":
                    qml.RY(p[0], q[0])
                elif name == "rz":
                    qml.RZ(p[0], q[0])
                elif name == "cx":
                    qml.CNOT([q[0], q[1]])
                elif name == "cz":
                    qml.CZ([q[0], q[1]])
                elif name == "cp":
                    qml.ControlledPhaseShift(p[0], [q[0], q[1]])
                else:
                    raise ValueError(name)
            return qml.state()

        return circuit, n

    def run(self, prepared):
        circuit, n = prepared
        # PennyLane puts wire 0 in the most significant bit.
        return reverse_bits(np.asarray(circuit()), n)


class Spinoza(Adapter):
    name = "Spinoza"
    package = "spynoza"
    note = (
        "Its Python package queues gates and applies them in execute(), so "
        "the time includes adding the gates from Python."
    )

    def setup(self):
        import spynoza

        self.spynoza = spynoza

    def prepare(self, qc):
        # Spinoza applies gates as they are added, so the whole build is the
        # simulation. Return the gate list and build inside run().
        return gate_list(qc), qc.num_qubits

    def run(self, prepared):
        gates, n = prepared
        sp = self.spynoza
        c = sp.QuantumCircuit(sp.QuantumRegister(n))
        for name, q, p in gates:
            if name == "h":
                c.h(q[0])
            elif name == "x":
                c.x(q[0])
            elif name == "rx":
                c.rx(p[0], q[0])
            elif name == "ry":
                c.ry(p[0], q[0])
            elif name == "rz":
                c.rz(p[0], q[0])
            elif name == "cx":
                c.cx(q[0], q[1])
            elif name == "cz":
                c.cp(np.pi, q[0], q[1])
            elif name == "cp":
                c.cp(p[0], q[0], q[1])
            else:
                raise ValueError(name)
        c.execute()
        return c.state_vector

    def to_array(self, out):
        # The state object only offers element access, so this copy is slow.
        # It happens after timing.
        n = len(out)
        vec = np.empty(n, dtype=complex)
        for i in range(n):
            re, im = out[i]
            vec[i] = complex(re, im)
        return vec


class PantaSim(Adapter):
    name = "panta-sim"
    package = "panta-sim"

    def setup(self):
        import panta_sim

        self.panta = panta_sim

    def prepare(self, qc):
        return self.panta.from_qiskit(qc)

    def run(self, prepared):
        result = prepared.run(shots=0, method="statevector")
        return np.asarray(result.statevector())


class PrismQ(Adapter):
    name = "PRISM-Q"
    package = "prism-q"
    note = "Chooses its own backend for each circuit unless told otherwise."

    def setup(self):
        import prism_q

        self.prism = prism_q

    def prepare(self, qc):
        from qiskit import qasm2

        return self.prism.parse_qasm(qasm2.dumps(qc))

    def run(self, prepared):
        return np.asarray(self.prism.simulate(prepared).state_vector())


ADAPTERS = [Ferriq, Aer, Qsim, Qulacs, Lightning, Spinoza, PantaSim, PrismQ]

# ---------------------------------------------------------------------------


def order_check(adapter: Adapter) -> np.ndarray:
    """Run X on qubit 0 of a 3-qubit circuit. In Qiskit order the result has
    its single non-zero entry at index 1."""
    qc = QuantumCircuit(3)
    qc.x(0)
    qc.h(2)
    qc.h(2)
    return np.abs(adapter.to_array(adapter.run(adapter.prepare(qc))))


def compare(ref: np.ndarray, got: np.ndarray, output: str) -> float:
    """Error against the reference: 1 - fidelity for states, total variation
    distance for probability vectors."""
    if output == "probs":
        p = np.abs(ref) ** 2
        return 0.5 * float(np.abs(p - got.real).sum())
    overlap = np.vdot(ref, got)
    norm = np.vdot(got, got).real
    return abs(float(1 - abs(overlap) ** 2 / norm))


def time_runs(adapter: Adapter, prepared, repeats: int) -> tuple[float, np.ndarray]:
    out = adapter.run(prepared)  # warm-up, also the answer we check
    times = []
    for _ in range(repeats):
        gc.collect()
        t0 = time.perf_counter()
        adapter.run(prepared)
        times.append(time.perf_counter() - t0)
    return statistics.median(times), adapter.to_array(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--qubits", type=int, nargs="+", default=[12, 16, 20, 24])
    ap.add_argument("--circuits", nargs="+", default=list(CIRCUITS))
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--only", nargs="+", default=None, help="adapter names, lower case")
    ap.add_argument("--json", default=None)
    ap.add_argument("--tolerance", type=float, default=1e-6)
    args = ap.parse_args()

    adapters = []
    for cls in ADAPTERS:
        a = cls()
        if args.only and a.name.lower().split()[0] not in args.only:
            continue
        if not a.available():
            print(f"skip {a.name}: {a.unavailable_reason}")
            continue
        got = order_check(a)
        if got.argmax() != 1:
            raise SystemExit(f"{a.name}: qubit order check failed, got {got}")
        adapters.append(a)

    reference = Aer()
    reference.setup()

    env = {
        "python": platform.python_version(),
        "machine": platform.processor() or platform.machine(),
        "cpus": os.cpu_count(),
        "versions": {a.name: a.version() for a in adapters},
        "repeats": args.repeats,
    }
    print(json.dumps(env, indent=2))

    rows = []
    for cname in args.circuits:
        for n in args.qubits:
            qc = CIRCUITS[cname](n)
            ref = reference.to_array(reference.run(reference.prepare(qc)))
            for a in adapters:
                try:
                    prepared = a.prepare(qc)
                    seconds, out = time_runs(a, prepared, args.repeats)
                    err = compare(ref, out, a.output)
                    tol = 1e-2 if a.precision == "single" else args.tolerance
                    ok = err < tol
                except Exception as e:  # noqa: BLE001
                    seconds, err, ok = float("nan"), float("nan"), False
                    print(f"  {a.name} failed on {cname}/{n}: {type(e).__name__}: {e}")
                row = {
                    "circuit": cname,
                    "qubits": n,
                    "gates": len(qc.data),
                    "simulator": a.name,
                    "ms": seconds * 1e3,
                    "error": err,
                    "correct": ok,
                }
                rows.append(row)
                print(
                    f"{cname:>10} {n:>3}q {a.name:>20}: {seconds*1e3:10.3f} ms"
                    f"  error {err:.1e}{'' if ok else '  WRONG'}",
                    flush=True,
                )
            del ref
            gc.collect()

    if args.json:
        with open(args.json, "w") as f:
            json.dump({"environment": env, "results": rows}, f, indent=2)


if __name__ == "__main__":
    main()
