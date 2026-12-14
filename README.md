# Ferriq benchmarks

Cross-validated speed comparisons of [Ferriq](https://github.com/glanzz/simq)
against Qiskit (exact Statevector and Aer), qsim and qulacs.

Before any timing is shown, the harness checks that every simulator computes
the same answers on the same circuits: to 1e-12 against Qiskit and qulacs, and
to 5e-6 against qsim, whose Python wheel is single precision. If any value
disagrees, no table is printed.

The full results, methodology and the one documented loss are in
[BENCHMARKS.md](BENCHMARKS.md).

## Which Ferriq is measured

`Cargo.toml` pins Ferriq to one commit (currently `c6efe00`), so every
published number maps to exact code. To measure another version, change the
`rev` there and rerun.

## Running it

Requirements: a Rust toolchain and Python 3 with

```bash
pip install qiskit qiskit-aer           # required
pip install cirq qsimcirq qulacs        # optional: qsim and qulacs legs
```

Then:

```bash
./benchmarks/run.sh
```

That times the Ferriq workloads with Criterion, runs the same circuits in each
Python simulator, cross-validates the results and prints the comparison.

The 20 to 30 qubit scaling probe uses an example that lives in the Ferriq
repository (`cargo run --release -p ferriq-sim --example scaling_probe`), so
run that part from a Ferriq checkout.

## Layout

- `src/lib.rs`: the workload circuits (VQE, QAOA, GHZ sampling, QFT, random
  circuits), shared by the timing and the cross-check
- `benches/end_to_end.rs`: Criterion timings
- `examples/xcheck_bench.rs`: prints Ferriq's values for cross-validation
- `benchmarks/`: the Qiskit, qsim and qulacs baselines, the comparison script,
  the Qiskit primitives timing (`qiskit_primitives.py`)
  and the chart generators
- `qasmbench/`: the QASMBench correctness check against Qiskit
- `comparison/`: Ferriq against seven other state-vector simulators on five
  circuits at 12 to 24 qubits, with the results and a write-up

## Correctness on QASMBench

`qasmbench/` checks Ferriq's answers on a standard circuit set,
[QASMBench](https://github.com/pnnl/QASMBench). It reads each circuit with
Ferriq's OpenQASM 2 importer, simulates it with the default settings, and
compares the final state with Qiskit's, up to a global phase, to 1e-8.

```bash
./qasmbench/run.sh small    # or medium, or all; a second argument caps the qubit count (default 22)
```

It needs a Rust toolchain, git and Python 3 with `qiskit`. The script clones
QASMBench at a pinned commit into `qasmbench/target/` and exits with an error
if any circuit differs. This check pins its own Ferriq commit (in
`qasmbench/Cargo.toml`), because the importer landed after the commit the
timings were measured at.

Last run, at Ferriq `a1d4077`:

| Set | Matched Qiskit | Rejected by the importer |
| --- | --- | --- |
| small | 67 of 67 | 18 |
| medium (the 26 of up to 22 qubits that it reads) | 26 of 26 | 9 |

The rejected files either use features the importer doesn't support yet
(`reset`, `if`, or gates after a measurement) or are malformed in ways Qiskit
also rejects.

## Planned

Timings on standard circuit sets alongside the custom workloads, so results
can be compared with numbers others publish: QASMBench (small and medium sets)
and [MQT Bench](https://github.com/munich-quantum-toolkit/bench) (qubit-scaling
sweeps).

## Adding a simulator

Add a `benchmarks/<name>_baseline.py` that builds the same circuits as
`src/lib.rs` and writes `benchmarks/<name>_results.json` in the same shape
as `qiskit_results.json`, then wire it into `compare.py` and `run.sh`.
Pull requests from other simulator authors are welcome.

## License

MIT or Apache-2.0, at your option.
