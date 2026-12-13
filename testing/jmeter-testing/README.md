# Panduan Testing JMeter — Ticket App

Folder ini berisi 5 test plan JMeter untuk menguji API ticket-app, plus script untuk menjalankannya.

## Isi folder

| File | Fungsi |
|---|---|
| `test-plans/baseline.jmx` | Skenario A: 10 user, ramp-up 30 dtk, 5 menit |
| `test-plans/moderate-load.jmx` | Skenario B: 50 user, ramp-up 60 dtk, 10 menit |
| `test-plans/high-concurrency.jmx` | Skenario C: 100 user, ramp-up 60 dtk, 10 menit |
| `test-plans/recovery.jmx` | Skenario D: 10 user, ramp-up 10 dtk, 5 menit (langsung setelah C) |
| `test-plans/spike-war-tiket.jmx` | Skenario E (tambahan): 100 user dalam 5 dtk, rebutan 1 event berkuota kecil |
| `run-test.bat` | Menjalankan tes di Windows (mode non-GUI), membuat laporan HTML, mencatat waktu UTC |
| `run-test.sh` | Sama seperti `run-test.bat`, untuk Linux / server lewat SSH |
| `cek-overselling.sql` | Query untuk memastikan tidak ada tiket terjual melebihi kuota |

## Alur setiap pengguna virtual

1. `GET /api/events?search=<PREFIX>&status=published` lalu ambil satu `id` event secara acak.
2. `POST /api/reservations` memesan 1 tiket dengan nama dan email unik.
3. Jeda acak (think time) 0,5–1,5 detik (spike: 0,2–0,7 detik), lalu ulangi sampai durasi habis.

Status `201` (berhasil) dan `409` (kuota habis) dianggap **wajar**. Yang dihitung sebagai error adalah selain itu, misalnya `500`, timeout, atau koneksi gagal.

## 1. Persiapan (sekali saja)

1. Pastikan Java terpasang: `java -version` (Java 17 aman).
2. Unduh Apache JMeter (binaries `.zip`) dari jmeter.apache.org, ekstrak ke `D:\apache-jmeter-5.6.3`.
3. Kalau lokasinya berbeda, ubah baris `set "JMETER=..."` di atas `run-test.bat`.
4. Taruh folder ini di repo, misalnya `D:\simulasi-db-degradation\testing\`.
5. Pastikan ticket-app jalan (`docker compose ps`) dan `http://localhost:8000/api/health` sehat.

## 2. Siapkan event tes per skenario

Setiap skenario memakai event sendiri (berdasarkan prefix), supaya hasil dan pengecekan overselling tidak tercampur.
Buat lewat Swagger `http://localhost:8000/docs` → **POST `/api/testing/generate-events`**:

| Skenario | Body |
|---|---|
| Baseline | `{"count": 5, "prefix": "TST-BASE", "capacity": 5000}` |
| Moderate | `{"count": 5, "prefix": "TST-MOD", "capacity": 50000}` |
| High Concurrency | `{"count": 5, "prefix": "TST-HIGH", "capacity": 50000}` |
| Recovery | `{"count": 5, "prefix": "TST-REC", "capacity": 5000}` |
| Spike / War Tiket | `{"count": 1, "prefix": "TST-WAR", "capacity": 300}` |

Kuota skenario A–D dibuat besar supaya tiket tidak cepat habis, jadi database tetap menerima transaksi tulis selama tes.
Kuota skenario E sengaja kecil supaya terjadi rebutan dan tiket habis.

## 3. Uji coba dulu (smoke test)

Di terminal, masuk ke folder ini, lalu:

```
run-test.bat baseline -Jusers=2 -Jduration=30
```

Buka laporan HTML yang dibuat di folder `reports\`. Pastikan `POST Reservation` ada dan hampir semuanya sukses.
Kalau `GET Events` gagal dengan pesan event tidak ditemukan, berarti event untuk prefix itu belum dibuat (langkah 2).

Kalau mau melihat test plan di GUI, buka `D:\apache-jmeter-5.6.3\bin\jmeter.bat` lalu **File > Open**.
GUI hanya untuk melihat dan mengedit; tes sungguhan jalankan lewat `run-test.bat`.

## 4. Jalankan skenario

**Kabari tim dulu** (Tata dan yang pegang monitoring) sebelum skenario berat, karena database Neon dipakai bersama.

```
run-test.bat baseline
run-test.bat moderate-load
run-test.bat high-concurrency
run-test.bat recovery            (langsung setelah high-concurrency)
run-test.bat spike-war-tiket
```

Setiap kali selesai:
- Laporan HTML ada di `reports\<skenario>_<waktu>\index.html`.
- File mentah ada di `results\<skenario>_<waktu>.jtl`.
- Waktu mulai/selesai (UTC) otomatis tercatat di `results\test-log.csv`. Kirim file ini ke tim monitoring.

Semua angka bisa diganti tanpa mengedit file, contoh:

```
run-test.bat high-concurrency -Jusers=150 -Jduration=300
run-test.bat baseline -Jprefix=JMETER
```

Opsi yang tersedia: `-Jusers`, `-Jrampup`, `-Jduration` (detik), `-Jprefix`, `-Jhost`, `-Jport`, `-Jthink_min`, `-Jthink_range` (milidetik).

## 5. Cek overselling

Setelah setiap tes, minta Tata menjalankan `cek-overselling.sql` di Neon SQL Editor.
Query pertama harus menghasilkan **0 baris**. Query kedua memberi ringkasan kuota, terjual, dan sisa per skenario untuk laporan.

## 6. Yang dicatat di laporan

Dari laporan HTML (tab **Statistics**) per skenario:
- Average, Median, P90, P95, P99 response time
- Throughput (request/detik)
- Error %
- Jumlah 201 vs 409 (grafik **Response Codes per Second**)

Ditambah: waktu mulai/selesai UTC, screenshot dashboard monitoring saat tes, apakah alert email muncul, dan hasil cek overselling.

## Menjalankan di server Linux lewat SSH

Pakai `run-test.sh` (bukan `.bat`). Aplikasi tiket sebaiknya juga dijalankan di server yang sama, supaya JMeter cukup menembak `localhost`.

1. Salin folder ini ke server (dari laptop, di folder yang berisi `jmeter-testing`):
   ```
   scp -P 2024 -r jmeter-testing USER@IP_SERVER:~/
   ```
2. Pasang JMeter di server (tanpa hak admin):
   ```
   cd ~
   wget https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz
   tar xzf apache-jmeter-5.6.3.tgz
   ~/apache-jmeter-5.6.3/bin/jmeter -v
   ```
3. Jalankan tes di dalam `tmux` supaya tidak berhenti kalau SSH terputus:
   ```
   tmux new -s jmeter
   cd ~/jmeter-testing
   chmod +x run-test.sh
   ./run-test.sh baseline -Jusers=2 -Jduration=30
   ```
   Keluar dari tmux tanpa menghentikan tes: tekan `Ctrl+B` lalu `D`. Masuk lagi: `tmux attach -t jmeter`.
4. Ambil laporan ke laptop untuk dibuka di browser (dari laptop):
   ```
   scp -P 2024 -r USER@IP_SERVER:~/jmeter-testing/reports .
   scp -P 2024 USER@IP_SERVER:~/jmeter-testing/results/test-log.csv .
   ```

## Catatan

- Jangan jalankan `DELETE /api/testing/cleanup` saat tes sedang berjalan.
- Backend hanya punya maksimal 10 koneksi database (`pool_size=5`, `max_overflow=5`, `pool_timeout=30`).
  Di skenario berat, request bisa menunggu koneksi lalu gagal `500` setelah 30 detik.
  Saat menganalisis, bedakan bottleneck di pool koneksi aplikasi dengan bottleneck di PostgreSQL.
- Folder `results\` dan `reports\` bisa besar; simpan yang penting saja di repo.
