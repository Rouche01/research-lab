#!/usr/bin/env bash
# Fill contract.dfy and write solution.dfy in a scratch subfolder.
#
# From that subfolder:
#   ../run.sh
# From scratch/, name the subfolder:
#   ./run.sh symbolic-translation
#
# Needs OPENAI_API_KEY and `dafny` on PATH. Uses dafny-explore/.venv.
set -euo pipefail
scratch="$(cd "$(dirname "$0")" && pwd)"
explore="$scratch/dafny-explore"

if [[ $# -gt 1 ]]; then
  echo "usage: run.sh [subfolder]" >&2
  exit 2
fi

if [[ $# -eq 1 ]]; then
  target="$(cd "$1" && pwd)"
else
  target="$(pwd)"
fi

if [[ ! -f "$target/contract.dfy" ]]; then
  echo "no contract.dfy in $target" >&2
  echo "from a subfolder: ../run.sh" >&2
  echo "from scratch/:    ./run.sh <subfolder>" >&2
  exit 1
fi

cd "$target"
exec "$explore/.venv/bin/python" "$explore/dafny_runner.py"
