#!/usr/bin/env bash
# Simuloi tulostusta: tulostaa -> edistyminen 0..100 % -> valmis
# Käyttö: ./simuloi.sh <tulostin-numero> <sekuntia> [tiedostonimi]
# Esim.:  ./simuloi.sh 1 20 Anturikotelo.stl
set -euo pipefail
if [ $# -lt 2 ]; then
  echo "Käyttö: $0 <tulostin-numero> <sekuntia> [tiedostonimi]" >&2
  exit 1
fi
NUM="$1"; KESTO="$2"; TIEDOSTO="${3:-Esimerkki.stl}"
export XDG_CONFIG_HOME="${PURSOTIN_CLIENT_CONFIG:-/etc/pursotin/client}"
MQTT_HOST="${MQTT_HOST:-localhost}"
pub() { mosquitto_pub -h "$MQTT_HOST" -p "${MQTT_PORT:-1886}" -t "tulostin/$NUM/$1" -m "$2" -r; }

# Optional desktop simulator settings. Command-line callers may omit these.
if [[ "${PURSOTIN_GUI_JOB:-}" == 1 ]]; then
  trap 'pub tila hairio; exit 130' TERM INT
  pub nimi "$PURSOTIN_NAME"
  pub filamentti "$PURSOTIN_MATERIAL"
  pub grammat "$PURSOTIN_GRAMS"
  pub suutin "$PURSOTIN_NOZZLE"
  pub alusta "$PURSOTIN_BED"
fi
pub tiedosto "$TIEDOSTO"
pub edistyminen 0
pub jaljella "$KESTO"
pub tila tulostaa
for ((s = 1; s <= KESTO; s++)); do
  sleep 1
  pub edistyminen $((s * 100 / KESTO))
  pub jaljella $((KESTO - s))
done
pub tila valmis
