#!/usr/bin/env bash
# Simuloi tulostusta: tulostaa -> edistyminen 0..100 % -> valmis
# Käyttö: ./simuloi.sh <tulostin-numero> <sekuntia> [tiedostonimi]
# Esim.:  ./simuloi.sh 1 20 Anturikotelo.stl
set -euo pipefail
if [ $# -lt 2 ]; then
  echo "Käyttö: $0 <tulostin-numero> <sekuntia> [tiedostonimi]" >&2
  exit 1
fi
exec /usr/bin/python3 "$(dirname "$0")/simulator_guard.py" "$@"
