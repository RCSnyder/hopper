#!/usr/bin/env bash
# Run the sample-app test suite.
# Pass criteria for course/test scenarios: this script exits 0.

set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here/sample-app"

python3 -m unittest test_todo.py -v
