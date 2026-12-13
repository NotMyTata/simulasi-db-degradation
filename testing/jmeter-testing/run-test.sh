#!/usr/bin/env bash
# Menjalankan satu skenario JMeter (mode non-GUI) di Linux / lewat SSH.
# Pemakaian : ./run-test.sh NAMA_SKENARIO [opsi -J tambahan]
# Contoh    : ./run-test.sh baseline
# Uji coba  : ./run-test.sh baseline -Jusers=2 -Jduration=30
set -euo pipefail

# Lokasi JMeter. Bisa diganti: JMETER=/path/ke/jmeter ./run-test.sh baseline
JMETER="${JMETER:-$HOME/apache-jmeter-5.6.3/bin/jmeter}"

cd "$(dirname "$0")"

if [ $# -lt 1 ]; then
  echo "Pemakaian : ./run-test.sh NAMA_SKENARIO [opsi -J tambahan]"
  echo "Contoh    : ./run-test.sh baseline"
  echo "Uji coba  : ./run-test.sh baseline -Jusers=2 -Jduration=30"
  echo "Skenario  : baseline, moderate-load, high-concurrency, recovery, spike-war-tiket"
  exit 1
fi

SCEN="$1"
shift

if [ ! -f "test-plans/$SCEN.jmx" ]; then
  echo "File test-plans/$SCEN.jmx tidak ditemukan."
  exit 1
fi
if [ ! -x "$JMETER" ]; then
  echo "JMeter tidak ditemukan di $JMETER"
  echo "Atur lokasinya: JMETER=/path/ke/bin/jmeter ./run-test.sh $SCEN"
  exit 1
fi

STAMP="$(date -u +%Y%m%d-%H%M%S)"
START_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
NAME="${SCEN}_${STAMP}"

mkdir -p results reports
[ -f results/test-log.csv ] || \
  echo "skenario,mulai_utc,selesai_utc,file_jtl,laporan_html,opsi" > results/test-log.csv

echo
echo "=== Mulai $SCEN pada $START_UTC (UTC) ==="
echo

"$JMETER" -n -t "test-plans/$SCEN.jmx" \
  -l "results/$NAME.jtl" \
  -j "results/$NAME.log" \
  -e -o "reports/$NAME" \
  "$@"

END_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "$SCEN,$START_UTC,$END_UTC,results/$NAME.jtl,reports/$NAME/index.html,$*" >> results/test-log.csv

echo
echo "=== Selesai $SCEN pada $END_UTC (UTC) ==="
echo "Laporan HTML : reports/$NAME/index.html"
echo "Waktu tes dicatat di results/test-log.csv (kirim ke tim monitoring)"
