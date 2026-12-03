#!/bin/sh
project_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 1
cd "$project_root" || exit 1
python3 scripts/bootstrap.py "$@"
