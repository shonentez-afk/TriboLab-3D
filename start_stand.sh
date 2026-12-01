#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/engine"
export PYTHONUTF8=1
exec python -m tribolab.local_app "$@"
