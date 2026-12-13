"""Compare Ferriq's final states with Qiskit's on the same QASMBench circuits.

Usage: python compare.py <QASMBench set dir> <Ferriq state dir>

For each <name>.txt that ferriq-qasmbench wrote, loads <set dir>/*/<name>.qasm
in Qiskit, drops the final measurements, and compares the two state vectors up to
a global phase. Both use qubit 0 as the least significant bit. Exits with status 1
if any circuit differs by more than the tolerance.
"""

import glob
import os
import sys

import numpy as np
from qiskit import qasm2
from qiskit.quantum_info import Statevector

TOLERANCE = 1e-8


def max_diff_up_to_phase(ref, got):
    k = np.argmax(abs(ref))
    if abs(got[k]) < 1e-12:
        return np.inf
    return np.max(abs(ref - got * (ref[k] / got[k])))


def main():
    set_dir, state_dir = sys.argv[1], sys.argv[2]
    matched, differed = 0, []
    for txt in sorted(glob.glob(os.path.join(state_dir, "*.txt"))):
        name = os.path.basename(txt)[:-4]
        (path,) = glob.glob(os.path.join(set_dir, "*", name + ".qasm"))
        qc = qasm2.load(path, custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)
        qc.remove_final_measurements(inplace=True)
        ref = Statevector(qc).data
        f = np.loadtxt(txt, ndmin=2)
        got = f[:, 0] + 1j * f[:, 1]
        diff = max_diff_up_to_phase(ref, got) if len(got) == len(ref) else np.inf
        ok = diff < TOLERANCE
        print(f"{name}\t{qc.num_qubits}q\t{'MATCH' if ok else 'DIFF'}\tmax|diff| {diff:.2e}", flush=True)
        if ok:
            matched += 1
        else:
            differed.append(name)
    print(f"matched {matched}, differed {len(differed)}")
    if differed:
        print("differed: " + ", ".join(differed))
        sys.exit(1)


if __name__ == "__main__":
    main()
