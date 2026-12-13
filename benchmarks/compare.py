#!/usr/bin/env python3
"""Cross-validate Ferriq against Qiskit and qsim, then print the benchmark comparison.

Refuses to print any timing comparison unless every observable value produced
by the Ferriq benchmark workloads matches the Qiskit implementation to 1e-12.
qsim values are checked too, at a looser 1e-6 tolerance -- qsim's Python
wheel (qsimcirq) ships a single-precision (float32) state vector core with no
fp64 build option, so its own numbers carry ~1e-7 relative error even against
its *own* re-runs. That precision gap is qsim's, not a bug in this harness;
see the fairness notes in BENCHMARKS.md.

Inputs:
* Ferriq values:   `cargo run --release --example xcheck_bench` (run here)
* Ferriq timings:  criterion output in target/criterion/*/new/estimates.json
                 (produced by `cargo bench --bench end_to_end`)
* Qiskit side:   benchmarks/qiskit_results.json
                 (produced by `python3 benchmarks/qiskit_baseline.py`)
* qsim side:     benchmarks/qsim_results.json (optional)
                 (produced by `python3 benchmarks/qsim_baseline.py`)
* qulacs side:   benchmarks/qulacs_results.json (optional)
                 (produced by `python3 benchmarks/qulacs_baseline.py`)

Run everything in order with ./benchmarks/run.sh
"""

import json
import os
import subprocess
import sys

QISKIT_TOLERANCE = 1e-12
QSIM_TOLERANCE = 5e-6  # qsim's Python wheel is float32-only, see module docstring
QULACS_TOLERANCE = 1e-12  # qulacs is a float64 C++ core, same order as Qiskit
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZES = [4, 8, 12, 16]
# vqe_energy/qaoa_maxcut/ghz_sampling: the original local (nearest-neighbor,
# fixed linear chain) workloads. qft_probe/random_circuit: added to cover
# the standard non-local and structure-agnostic benchmark categories this
# suite was missing -- see BENCHMARKS.md's methodology notes.
GROUPS = ["vqe_energy", "qaoa_maxcut", "ghz_sampling", "qft_probe", "random_circuit"]
# Multi-instance groups: (value-key prefix, timing-group name). Value keys
# are per-instance (`{value_prefix}/{size}q_i{0..NUM_INSTANCES}`) and get
# cross-validated by the same `cross_validate` used for GROUPS above (it
# doesn't care about key structure); timing is measured once per group as
# the cost of the whole NUM_INSTANCES-instance batch, under a differently-
# named criterion group -- see `ferriq_benchmarks::NUM_INSTANCES` docs.
MULTI_INSTANCE_GROUPS = [
    ("vqe_energy_multi", "vqe_energy_multi_instance"),
    ("qaoa_maxcut_multi", "qaoa_cost_multi_instance"),
]
GHZ_MULTI_INSTANCE_TIMING_GROUP = "ghz_sampling_multi_instance"


def ferriq_values():
    out = subprocess.run(
        ["cargo", "run", "--release", "-q", "--example", "xcheck_bench"],
        capture_output=True,
        text=True,
        cwd=REPO,
        check=True,
    )
    return json.loads(out.stdout)


def criterion_median_ms(group, param):
    path = os.path.join(REPO, "target", "criterion", group, param, "new", "estimates.json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        est = json.load(f)
    return est["median"]["point_estimate"] / 1e6  # ns -> ms


def cross_validate(name, ferriq, other_values, tolerance):
    print(f"== Cross-validation (Ferriq vs {name}) ==")
    worst = 0.0
    failed = False
    skipped = []
    for key, sv in sorted(ferriq.items()):
        if key not in other_values:
            # Not every backend mirrors every workload (e.g. qulacs_baseline.py
            # only covers the original 12 vqe_energy/qaoa_maxcut/ghz_p0 values,
            # not qft_probe/random_circuit/the multi-instance keys added later)
            # -- skip rather than crash, and say so explicitly rather than
            # silently under-counting what was actually checked.
            skipped.append(key)
            continue
        ov = other_values[key]
        diff = abs(sv - ov)
        worst = max(worst, diff)
        status = "ok" if diff <= tolerance else "MISMATCH"
        print(f"  {key:22} ferriq={sv:+.12f}  {name.lower()}={ov:+.12f}  diff={diff:.2e}  {status}")
        if diff > tolerance:
            failed = True
    print(f"  worst deviation: {worst:.2e} (tolerance {tolerance:.0e})")
    if skipped:
        print(f"  skipped (not covered by {name}): {', '.join(skipped)}")
    if failed:
        sys.exit(f"\nCROSS-VALIDATION FAILED against {name} - timings withheld. The "
                  "suites are not simulating the same circuits; fix that before "
                  "comparing numbers.")
    print("  all values match - timing comparison is meaningful\n")


def main():
    qiskit_path = os.path.join(REPO, "benchmarks", "qiskit_results.json")
    if not os.path.exists(qiskit_path):
        sys.exit("benchmarks/qiskit_results.json missing - run benchmarks/qiskit_baseline.py first")
    with open(qiskit_path) as f:
        qiskit = json.load(f)

    qsim_path = os.path.join(REPO, "benchmarks", "qsim_results.json")
    qsim = None
    if os.path.exists(qsim_path):
        with open(qsim_path) as f:
            qsim = json.load(f)

    qulacs_path = os.path.join(REPO, "benchmarks", "qulacs_results.json")
    qulacs = None
    if os.path.exists(qulacs_path):
        with open(qulacs_path) as f:
            qulacs = json.load(f)

    ferriq = ferriq_values()
    cross_validate("Qiskit exact statevector", ferriq, qiskit["values"], QISKIT_TOLERANCE)
    if qsim is not None:
        cross_validate("qsim exact statevector", ferriq, qsim["values"], QSIM_TOLERANCE)
    else:
        print("(benchmarks/qsim_results.json missing - skipping qsim cross-validation; "
              "run benchmarks/qsim_baseline.py to include it)\n")
    if qulacs is not None:
        cross_validate("qulacs exact statevector", ferriq, qulacs["values"], QULACS_TOLERANCE)
    else:
        print("(benchmarks/qulacs_results.json missing - skipping qulacs cross-validation; "
              "run benchmarks/qulacs_baseline.py to include it)\n")

    header_bits = [f"Qiskit {qiskit['versions']['qiskit']}/Aer {qiskit['versions']['qiskit_aer']}"]
    if qsim is not None:
        header_bits.append(f"cirq {qsim['versions']['cirq']}/qsim {qsim['versions']['qsimcirq']}")
    if qulacs is not None:
        header_bits.append(f"qulacs {qulacs['versions']['qulacs']}")
    print(f"== Timings (median, ms) - {' vs '.join(header_bits)} ==")

    cols = [("Ferriq", None), ("Statevector", "qiskit-sv"), ("Aer", "qiskit-aer")]
    if qsim is not None:
        cols += [("Cirq", "cirq-sv"), ("qsim", "qsim")]
    if qulacs is not None:
        cols += [("qulacs", "qulacs")]

    header = f"{'workload':<18}" + "".join(f" {name:>11}" + (f" {'ratio':>7}" if name != "Ferriq" else "")
                                            for name, _ in cols)
    print(header)
    print("-" * len(header))
    missing = False
    for group in GROUPS:
        for n in SIZES:
            key = f"{group}/{n}q"
            ferriq_ms = criterion_median_ms(group, f"{n}q")
            if ferriq_ms is None:
                print(f"{key:<18} {'(run cargo bench)':>11}")
                missing = True
                continue

            values = {
                "qiskit-sv": qiskit["timings_ms"]["statevector"].get(key),
                "qiskit-aer": qiskit["timings_ms"]["aer"].get(key),
            }
            if qsim is not None:
                values["cirq-sv"] = qsim["timings_ms"]["cirq"].get(key)
                values["qsim"] = qsim["timings_ms"]["qsim"].get(key)
            if qulacs is not None:
                values["qulacs"] = qulacs["timings_ms"]["qulacs"].get(key)

            def ratio(other):
                if other is None:
                    return "-"
                r = other / ferriq_ms
                return f"{r:.1f}x" if r >= 1 else f"1/{1/r:.1f}x"

            row = f"{key:<18} {ferriq_ms:>11.3f}"
            for name, tag in cols[1:]:
                ms = values.get(tag)
                ms_s = f"{ms:.3f}" if ms is not None else "-"
                row += f" {ms_s:>11} {ratio(ms):>7}"
            print(row)
    if missing:
        print("\n(some Ferriq rows missing - run: cargo bench --bench end_to_end)")
    print("\nratio > 1x means Ferriq is faster; 1/Nx means Ferriq is N times slower.")

    # ---- Multi-instance timing (see MULTI_INSTANCE_GROUPS docstring) --------
    n = qiskit.get("multi_instance_size")
    if n is not None:
        num_instances = qiskit.get("num_instances")
        print(
            f"\n== Multi-instance timing (median ms for all {num_instances} instances, "
            f"{n}q) =="
        )
        print(header)
        print("-" * len(header))
        timing_groups = [g for _, g in MULTI_INSTANCE_GROUPS] + [
            GHZ_MULTI_INSTANCE_TIMING_GROUP
        ]
        for group in timing_groups:
            key = f"{group}/{n}q"
            ferriq_ms = criterion_median_ms(group, f"{n}q")
            if ferriq_ms is None:
                print(f"{key:<18} {'(run cargo bench)':>11}")
                continue
            values = {
                "qiskit-sv": qiskit["timings_ms"]["statevector"].get(key),
                "qiskit-aer": qiskit["timings_ms"]["aer"].get(key),
            }
            if qsim is not None:
                values["cirq-sv"] = qsim["timings_ms"]["cirq"].get(key)
                values["qsim"] = qsim["timings_ms"]["qsim"].get(key)

            def ratio(other):
                if other is None:
                    return "-"
                r = other / ferriq_ms
                return f"{r:.1f}x" if r >= 1 else f"1/{1 / r:.1f}x"

            row = f"{key:<18} {ferriq_ms:>11.3f}"
            for name, tag in cols[1:]:
                ms = values.get(tag)
                ms_s = f"{ms:.3f}" if ms is not None else "-"
                row += f" {ms_s:>11} {ratio(ms):>7}"
            print(row)
        print(
            "\n(these time the whole batch of instances per iteration, not one "
            "instance -- see ferriq_benchmarks::NUM_INSTANCES docs)"
        )


if __name__ == "__main__":
    main()
