#!/usr/bin/env bash
# Käyttö: ./tila.sh <tulostin-numero> <vapaa|tulostaa|hairio|valmis> [tiedostonimi]
# Esim.:  ./tila.sh 2 hairio    |    ./tila.sh 1 tulostaa Anturikotelo.stl
# Vaatii: sudo apt install mosquitto-clients
# Osoite: MQTT_HOST=100.x.y.z ./tila.sh 2 hairio
set -euo pipefail
if [ $# -lt 2 ] || [ $# -gt 3 ]; then
  echo "Käyttö: $0 <tulostin-numero> <vapaa|tulostaa|hairio|valmis> [tiedostonimi]" >&2
  exit 1
fi
case "$2" in
  vapaa|tulostaa|hairio|valmis) ;;
  *) echo "Tuntematon tila '$2'. Käytä: vapaa, tulostaa, hairio tai valmis" >&2; exit 1 ;;
esac
export XDG_CONFIG_HOME="${PURSOTIN_CLIENT_CONFIG:-/etc/pursotin/client}"
MQTT_HOST="${MQTT_HOST:-localhost}"
# -r = retain: taulu saa viimeisimmän tilan heti kun se käynnistyy
if [ $# -eq 3 ]; then
  mosquitto_pub -h "$MQTT_HOST" -p "${MQTT_PORT:-1886}" -t "tulostin/$1/tiedosto" -m "$3" -r
fi
mosquitto_pub -h "$MQTT_HOST" -p "${MQTT_PORT:-1886}" -t "tulostin/$1/tila" -m "$2" -r
echo "Tulostin $1 -> $2"
