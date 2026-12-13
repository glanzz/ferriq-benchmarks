#!/usr/bin/env bash
# Check Ferriq against Qiskit on QASMBench's small and medium circuit sets.
#
# Usage: ./qasmbench/run.sh [small|medium|all] [max qubits]
# Needs a Rust toolchain, git, and Python 3 with qiskit installed.
set -euo pipefail

SET="${1:-all}"
MAX_QUBITS="${2:-22}"
# QASMBench is pinned so the circuit list doesn't change under us.
QASMBENCH_REV=357b942396d5c2b7cbc1c229c585a6ef5ccaebac

HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$HERE/target/qasmbench-run"
SRC="$HERE/target/QASMBench"
PYTHON="${PYTHON:-python3}"

if [ ! -d "$SRC/.git" ]; then
  git clone --quiet https://github.com/pnnl/QASMBench.git "$SRC"
fi
git -C "$SRC" fetch --quiet origin "$QASMBENCH_REV" 2>/dev/null || true
git -C "$SRC" checkout --quiet "$QASMBENCH_REV"

cargo build --release --quiet --manifest-path "$HERE/Cargo.toml"
BIN="$HERE/target/release/ferriq-qasmbench"

case "$SET" in
  small) SETS=(small) ;;
  medium) SETS=(medium) ;;
  all) SETS=(small medium) ;;
  *) echo "unknown set: $SET (use small, medium or all)" >&2; exit 2 ;;
esac

status=0
for s in "${SETS[@]}"; do
  out="$WORK/$s"
  rm -rf "$out"
  mkdir -p "$out"
  echo "== QASMBench $s (up to $MAX_QUBITS qubits)"
  "$BIN" "$out" "$MAX_QUBITS" "$SRC/$s"/*/*.qasm > "$out/ferriq.log" || status=1
  for kind in OK REJECTED SKIPPED SIM_ERROR; do
    printf '%-10s %s\n' "$kind" "$(grep -c $'\t'"$kind"$'\t' "$out/ferriq.log" || true)"
  done
  grep $'\tSIM_ERROR\t' "$out/ferriq.log" || true
  "$PYTHON" -u "$HERE/compare.py" "$SRC/$s" "$out" | tail -2 || status=1
done
exit $status
