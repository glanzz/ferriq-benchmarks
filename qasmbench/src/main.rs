//! Reads QASMBench circuits with Ferriq's OpenQASM 2 importer, simulates each
//! one with the default settings and writes its final state to `<out>/<name>.txt`
//! (one amplitude per line, real then imaginary part), for `compare.py` to check
//! against Qiskit.
//!
//! Usage: `ferriq-qasmbench <out dir> <max qubits> <file.qasm>...`
//!
//! Prints one tab-separated line per file: name, status, details. Status is
//! OK, REJECTED (the importer refused the file), SKIPPED (too many qubits) or
//! SIM_ERROR. Exits with status 1 if any file hit SIM_ERROR.

use ferriq::qasm::parse_qasm2_file;
use ferriq::{Simulator, SimulatorConfig};
use std::io::{BufWriter, Write};
use std::path::Path;

fn main() {
    let mut args = std::env::args().skip(1);
    let usage = "usage: ferriq-qasmbench <out dir> <max qubits> <file.qasm>...";
    let out_dir = args.next().expect(usage);
    let max_qubits: usize = args.next().expect(usage).parse().expect(usage);
    std::fs::create_dir_all(&out_dir).expect("could not create the output directory");

    let mut failed = false;
    for path in args {
        let name = Path::new(&path)
            .file_stem()
            .expect("file name")
            .to_string_lossy()
            .to_string();
        let program = match parse_qasm2_file(&path) {
            Ok(p) => p,
            Err(e) => {
                println!("{name}\tREJECTED\t{e}");
                continue;
            }
        };
        let n = program.circuit.num_qubits();
        if n > max_qubits {
            println!("{name}\tSKIPPED\t{n} qubits");
            continue;
        }
        match Simulator::new(SimulatorConfig::default()).run(&program.circuit) {
            Err(e) => {
                failed = true;
                println!("{name}\tSIM_ERROR\t{e}");
            }
            Ok(result) => {
                let file = std::fs::File::create(Path::new(&out_dir).join(format!("{name}.txt")))
                    .expect("could not write the state file");
                let mut w = BufWriter::new(file);
                for a in result.state.to_dense_vec() {
                    writeln!(w, "{:.17e} {:.17e}", a.re, a.im).expect("write");
                }
                println!("{name}\tOK\t{n} qubits, {} gates", program.circuit.len());
            }
        }
    }
    if failed {
        std::process::exit(1);
    }
}
