#!/bin/sh
set -eu

python /app/scripts/external/normalize_ir_corpus.py "$@"
