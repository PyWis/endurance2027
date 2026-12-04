#!/bin/sh
# Attività notturne: backup del database (sempre) e, solo in DEMO_MODE, ripristino della demo.
# Orario da NIGHTLY_AT (HH:MM, fuso TZ), default 03:15.
set -u
AT="${NIGHTLY_AT:-03:15}"
echo "scheduler: attività notturne alle $AT ($TZ)"
while true; do
  now=$(date +%s)
  next=$(date -d "today $AT" +%s)
  [ "$next" -le "$now" ] && next=$(date -d "tomorrow $AT" +%s)
  sleep $((next - now))
  echo "scheduler: backup $(date '+%F %T')"
  flask --app run backup || echo "scheduler: backup fallito"
  case "${DEMO_MODE:-0}" in
    1|true|yes|on)
      echo "scheduler: ripristino demo"
      flask --app run demo-reset || echo "scheduler: demo-reset fallito" ;;
  esac
done
