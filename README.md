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
- `benchmarks/`: the Qiskit, qsim and qulacs baselines, the comparison script
  and the chart generators

## Planned

Standard circuit sets alongside the custom workloads, so results can be
compared with numbers others publish: [QASMBench](https://github.com/pnnl/QASMBench)
(small and medium sets) and [MQT Bench](https://github.com/munich-quantum-toolkit/bench)
(qubit-scaling sweeps). Ferriq needs an OpenQASM 2 importer first.

## Adding a simulator

Add a `benchmarks/<name>_baseline.py` that builds the same circuits as
`src/lib.rs` and writes `benchmarks/<name>_results.json` in the same shape
as `qiskit_results.json`, then wire it into `compare.py` and `run.sh`.
Pull requests from other simulator authors are welcome.

## License

MIT or Apache-2.0, at your option.
