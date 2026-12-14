# Panduan Instalasi, Konfigurasi, dan Operasional Tim Monitoring

Dokumen ini merupakan panduan resmi untuk tim **Database Monitoring** dalam membangun, mengonfigurasi, menjalankan, dan mengoperasikan aplikasi pemantauan **Neon PostgreSQL** di direktori `monitoring-app/` secara independen dari aplikasi **Ticket Reservation** (`ticket-app/`).

---

## 1. Arsitektur 6 Container Independen & Daftar Port

Aplikasi monitoring berjalan menggunakan file orkestrasi `monitoring-app/docker-compose.yml` di jaringan Docker terisolasi (`monitoring-net`) dengan volume penyimpanan terpisah (`metrics_db_data`), sehingga dapat hidup dan dimatikan tanpa memengaruhi `ticket-app/` (`localhost:5173` & `localhost:8000`).

```text
                       Neon PostgreSQL (Target DB)
                                   ▲
                                   │ Read-only polling tiap 10–15 detik (UTC)
                                   ▼
                         [5] monitoring-collector
                                   │ POST /api/metrics/ingest
                                   ▼
[2] monitoring-metrics-db ◄── [3] monitoring-backend ──► [4] monitoring-ai-agent (:8002)
    (postgres:16-alpine)       (FastAPI + Engine :8001)  └──► [6] monitoring-notifications (:8003)
                                   ▲
                                   │ HTTP /api/* (Nginx reverse proxy)
                                   ▼
                         [1] monitoring-frontend (:5174)
```

### Daftar Container & Port

| No | Service / Container | Teknologi | Port Host → Container | Akses / Peran |
|---|---|---|---|---|
| 1 | `frontend` (`monitoring-frontend`) | React + Vite + Nginx | `5174:80` | Dashboard monitoring: `http://localhost:5174` |
| 2 | `metrics-db` (`monitoring-metrics-db`) | PostgreSQL 16 Alpine | Internal `5432` (`monitoring-net`) | Penyimpanan historis snapshot, threshold, dan insiden |
| 3 | `backend` (`monitoring-backend`) | FastAPI + SQLAlchemy | `8001:8000` | REST API & Detection Engine (`http://localhost:8001/docs`) |
| 4 | `ai-agent` (`monitoring-ai-agent`) | FastAPI + `google-genai` / OpenAI | `8002:8002` | Analisis insiden AI read-only (fakta vs hipotesis) |
| 5 | `collector` (`monitoring-collector`) | Python 3.12 + `psycopg3` | *(tanpa port publik)* | Pengumpul 10 metrik wajib dari Neon PostgreSQL |
| 6 | `notifications` (`monitoring-notifications`) | FastAPI + `smtplib` | `8003:8003` | Pengirim email alert SMTP (`INFO`, `WARNING`, `CRITICAL`, `RECOVERY`) |

> **Isolasi Port:** Port `5174` dan `8001–8003` dipilih agar tidak bentrok dengan `ticket-app` (`5173` frontend, `8000` backend) maupun PostgreSQL lokal (`5432`).

---

## 2. Langkah Instalasi & Pengoperasian Docker Compose

Pastikan **Docker Engine** dan **Docker Compose v2** sudah terpasang dan berjalan. Seluruh perintah berikut dijalankan dari direktori `monitoring-app/`, terpisah dari `ticket-app/`.

### A. Persiapan Awal & Konfigurasi
1. Masuk ke folder `monitoring-app`:
   ```bash
   cd monitoring-app
   ```
2. Salin template environment menjadi `.env`:
   - **Linux / macOS / Git Bash:**
     ```bash
     cp .env.example .env
     ```
   - **Windows PowerShell:**
     ```powershell
     Copy-Item .env.example .env
     ```
3. Isi kredensial Neon PostgreSQL, SMTP Gmail, dan AI API Key di `monitoring-app/.env` (lihat Bagian 3). **Jangan pernah commit file `.env` ke Git.**

### B. Membangun & Menjalankan Stack
```bash
cd monitoring-app
docker compose up --build -d
```

Periksa status kesehatan seluruh 6 container:
```bash
docker compose ps
```
Pastikan status `metrics-db`, `backend`, `ai-agent`, dan `notifications` menunjukkan `(healthy)`, serta `collector` dan `frontend` berstatus `Up`.

### C. Memantau Log Operasional
```bash
# Log seluruh service secara real-time
docker compose logs -f

# Log khusus collector dan backend detection engine
docker compose logs -f collector backend
```

### D. Menghentikan / Mereset Stack
- **Menghentikan sementara (data historis di `metrics_db_data` tetap tersimpan):**
  ```bash
  docker compose stop
  ```
- **Menjalankan kembali setelah berhenti:**
  ```bash
  docker compose start
  ```
  *(Atau `docker compose up -d --build` jika ada perubahan kode/konfigurasi.)*
- **Menghapus container tetapi mempertahankan volume data:**
  ```bash
  docker compose down
  ```
- **Reset bersih (menghapus container sekaligus volume `metrics_db_data`):**
  ```bash
  docker compose down -v
  ```

---

## 3. Panduan Konfigurasi File `.env`

Salin struktur dari `monitoring-app/.env.example`. Berikut penjelasan setiap kelompok variabel:

### A. Koneksi Target Neon PostgreSQL
```env
DATABASE_URL=postgresql://MONITOR_USER:PASSWORD@HOST/DBNAME?sslmode=require
COLLECTION_INTERVAL_SECONDS=12
LONG_RUNNING_QUERY_THRESHOLD_SECONDS=3.0
```
- `DATABASE_URL`: String koneksi Neon PostgreSQL yang sama target databasenya dengan `ticket-app`. Format `postgresql://...` maupun `postgresql+psycopg://...` didukung otomatis oleh collector.
- **Praktik terbaik keamanan**: Gunakan akun PostgreSQL **read-only** khusus monitoring (misalnya dengan role `pg_monitor` atau `pg_read_all_stats` jika diizinkan pada database):
  ```sql
  CREATE ROLE monitor_ro WITH LOGIN PASSWORD 'PASSWORD_KUAT';
  GRANT CONNECT ON DATABASE neondb TO monitor_ro;
  GRANT pg_monitor TO monitor_ro;
  ```
- `COLLECTION_INTERVAL_SECONDS`: Interval polling collector (disarankan `10`–`15` detik, default `12`).
- `LONG_RUNNING_QUERY_THRESHOLD_SECONDS`: Batas durasi query aktif (detik) untuk dihitung sebagai *long-running query* (default `3.0`).

### B. Penyimpanan Metrik Internal (`metrics-db`)
```env
METRICS_DB_USER=monitor
METRICS_DB_PASSWORD=your_metrics_db_password
METRICS_DB_NAME=monitoring
```
Digunakan secara internal oleh container `metrics-db` dan `backend` di jaringan `monitoring-net`.

### C. Konfigurasi Email SMTP (Setup Gmail App Password)
```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_gmail_app_password
SMTP_FROM=your_email@gmail.com
SMTP_USE_TLS=true
ALERT_EMAIL=recipient1@example.com,recipient2@example.com
```
Langkah membuat **Gmail App Password**:
1. Buka Google Account (`myaccount.google.com`) → menu **Security**.
2. Aktifkan **2-Step Verification** (wajib aktif agar opsi App Passwords tersedia).
3. Cari **App passwords**, buat nama aplikasi (mis. `Neon DB Monitoring`), lalu salin 16 karakter sandi aplikasi tanpa spasi ke `SMTP_PASSWORD`.
4. Isi `SMTP_USER` dan `SMTP_FROM` dengan alamat Gmail pengirim, serta `ALERT_EMAIL` dengan satu atau beberapa alamat penerima (dipisahkan koma `,`).
5. Uji pengiriman email langsung dari dashboard melalui tombol **Thresholds & Alerts → Send Test Email Alert**, atau lewat API:
   ```bash
   curl -X POST http://localhost:8001/api/notifications/test
   ```
   *(Jika SMTP masih berisi placeholder atau kosong, service `notifications` tidak akan crash dan akan mencatat status `skipped_unconfigured`.)*

### D. Konfigurasi AI Analysis Agent (Setup API Key Gemini)
```env
AI_API_KEY=your_gemini_or_openai_api_key
AI_PROVIDER=auto
AI_MODEL=gemini-4-hydrogen
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
```
Langkah mendapatkan **API Key Gemini**:
1. Buka **Google AI Studio** (`aistudio.google.com`) dan login dengan akun Google Anda.
2. Masuk ke menu **Get API key** → **Create API key**, lalu salin key ke `AI_API_KEY`.
3. Biarkan `AI_PROVIDER=auto` dan `AI_MODEL=gemini-4-hydrogen`.
4. **Alternatif OpenAI-compatible**: Jika menggunakan key OpenAI (`sk-...`), `AI_PROVIDER=auto` otomatis memilih provider OpenAI (atau set `AI_PROVIDER=openai`) dengan `OPENAI_BASE_URL` dan `OPENAI_MODEL`.
5. **Fallback & Keamanan**: AI Agent memisahkan **Measured Facts** (fakta terukur dari telemetri) dengan **Potential Causes** (hipotesis) dan hanya menyarankan langkah investigasi read-only. Jika `AI_API_KEY` belum diisi atau panggilan LLM gagal/timeout, agent otomatis memakai analyzer rule-based deterministik.

### E. Konfigurasi Policy Engine & Default Threshold
```env
ALERT_COOLDOWN_SECONDS=180
BASELINE_WINDOW_SIZE=20
RECOVERY_CONSECUTIVE_SAMPLES=2
CORS_ORIGINS=http://localhost:5174,http://localhost:5173
```
Seluruh nilai threshold awal juga dapat diatur lewat variabel `THRESHOLD_*` di `.env` maupun diubah secara live melalui menu **Thresholds & Alerts** di dashboard (`PUT /api/thresholds`).

---

## 4. Daftar 10 Metrik Wajib, Ambang Batas, dan Alur Status `RECOVERY`

### A. 10 Metrik Wajib PostgreSQL

| No | Metrik | System View / Fungsi | Keterangan & Fallback |
|---|---|---|---|
| 1 | **Active Connections** | `pg_stat_activity` | Jumlah koneksi `state = 'active'` (+ `total`, `idle`, `idle in transaction`, `max_connections`) |
| 2 | **Transaction Commits** | `pg_stat_database` | Nilai kumulatif `xact_commit` dan laju interval `commits_per_sec` |
| 3 | **Transaction Rollbacks** | `pg_stat_database` | Nilai kumulatif `xact_rollback`, `rollbacks_per_sec`, dan `rollback_ratio_pct` |
| 4 | **Query Execution Time** | `pg_stat_statements` | Mean & max eksekusi interval (`ms`). **Fallback graceful** ke rata-rata query aktif `pg_stat_activity` + probe RTT `SELECT 1` jika ekstensi tidak tersedia/dibatasi di Neon |
| 5 | **Cache Hit Ratio** | `pg_stat_database` | Rasio `blks_hit * 100 / (blks_hit + blks_read)` (default `100%` bila belum ada I/O) |
| 6 | **Deadlocks** | `pg_stat_database` | Nilai kumulatif `deadlocks` dan selisih interval `deadlocks_delta` |
| 7 | **Lock Waits** | `pg_locks` + `pg_stat_activity` | Nilai maksimum antara lock `NOT granted` dan sesi dengan `wait_event_type = 'Lock'` |
| 8 | **Long-running Queries** | `pg_stat_activity` | Jumlah query aktif dengan durasi `>= LONG_RUNNING_QUERY_THRESHOLD_SECONDS` (+ durasi terlama) |
| 9 | **Database Size** | `pg_database_size(current_database())` | Ukuran penyimpanan database dalam byte dan MB |
| 10 | **Database Availability** | Probe `SELECT 1` | Status koneksi `true`/`false` beserta `probe_latency_ms`; kegagalan koneksi tetap menghasilkan snapshot & alert tanpa membuat collector crash |

### B. Tabel Ambang Batas (Threshold) Default

| Metrik | Variabel `.env` (`WARN` / `CRIT`) | Operator | WARNING | CRITICAL |
|---|---|---|---|---|
| Active Connections | `THRESHOLD_ACTIVE_CONNECTIONS_WARN` / `_CRIT` | `>=` | `15 conns` | `25 conns` |
| Query Execution Time | `THRESHOLD_QUERY_EXEC_TIME_WARN_MS` / `_CRIT_MS` | `>=` | `500 ms` | `1000 ms` |
| Probe Latency (`SELECT 1`) | `THRESHOLD_PROBE_LATENCY_WARN_MS` / `_CRIT_MS` | `>=` | `500 ms` | `1000 ms` |
| Transaction Rollback Ratio | `THRESHOLD_ROLLBACK_RATIO_WARN_PCT` / `_CRIT_PCT` | `>=` | `15 %` | `35 %` |
| Cache Hit Ratio | `THRESHOLD_CACHE_HIT_RATIO_WARN_PCT` / `_CRIT_PCT` | `<=` | `95 %` | `88 %` |
| Deadlocks (Interval) | `THRESHOLD_DEADLOCKS_WARN` / `_CRIT` | `>=` | `1` | `3` |
| Lock Waits | `THRESHOLD_LOCK_WAITS_WARN` / `_CRIT` | `>=` | `3 locks` | `8 locks` |
| Long-running Queries | `THRESHOLD_LONG_RUNNING_QUERIES_WARN` / `_CRIT` | `>=` | `2 queries` | `5 queries` |
| Database Size | `THRESHOLD_DATABASE_SIZE_WARN_MB` / `_CRIT_MB` | `>=` | `450 MB` | `490 MB` |
| Database Availability | *(otomatis)* | `== false` | — | Langsung `CRITICAL` |

> **Catatan Latency Neon:** Ambang batas default **Query Execution Time** dan **Probe Latency** diset ke **500 ms (WARNING)** dan **1000 ms (CRITICAL)** agar fluktuasi latensi koneksi remote/TLS Neon saat kondisi idle tidak memicu false-positive warning, dan insiden lama otomatis terdeteksi pulih ketika beban sudah normal.

### C. Korelasi, Deduplikasi, Cooldown, dan Alur Status `RECOVERY`

1. **Perbandingan Baseline & Korelasi:**
   - Engine menghitung rata-rata rolling dari `BASELINE_WINDOW_SIZE` (default `20`) snapshot sehat terakhir.
   - Jika minimal 5 sampel baseline tersedia: kenaikan `query_exec_time_ms >= max(300 ms, 2.5 × baseline)` memicu sinyal `INFO`; penurunan throughput `commits_per_sec < 40% baseline` saat `active_connections >= 5` atau `lock_waits > 0` memicu `WARNING`.
   - Jika `>= 2` metrik independen melanggar batas `WARNING` secara bersamaan, severity insiden otomatis dieskalasi menjadi `CRITICAL`.
2. **Deduplikasi & Cooldown:**
   - Insiden dikelompokkan per kategori (`AVAILABILITY_OUTAGE`, `LOCK_CONTENTION`, `QUERY_DEGRADATION`, `CONNECTION_SATURATION`, `TRANSACTION_FAILURE`, `THROUGHPUT_DEGRADATION`, `STORAGE_CAPACITY`, `COMPOSITE_DEGRADATION`).
   - Selama insiden masih berstatus `OPEN` atau `ACKNOWLEDGED`, anomali lanjutan pada kategori yang sama memperbarui record insiden yang ada (`last_seen_at_utc`) tanpa membuat duplikat.
   - Email tidak dikirim ulang selama periode `ALERT_COOLDOWN_SECONDS` (`180s`), **kecuali** terjadi eskalasi severity (mis. `WARNING` → `CRITICAL`).
3. **Alur Status `RECOVERY`:**
   - Ketika polling baru tidak menemukan metrik abnormal (seluruh metrik kembali di bawah threshold `WARNING`/`CRITICAL` serta `database_availability == true`), counter `healthy_streak` pada insiden aktif bertambah `+1`.
   - Begitu `healthy_streak >= RECOVERY_CONSECUTIVE_SAMPLES` (default `2` kali polling sehat berturut-turut, sekitar ~24 detik), engine otomatis:
     1. Mengubah status insiden menjadi **`RESOLVED`** dan mengisi **`resolved_at_utc`**.
     2. Memanggil `ai-agent` (`is_recovery=true`) untuk membuat ringkasan pemulihan dan durasi insiden.
     3. Mengirim notifikasi email dengan level **`RECOVERY`** (`[RECOVERY] ...`) melalui service `notifications`.

---

## 5. Panduan Sinkronisasi Waktu Berbasis UTC (Koordinasi Tim Pengujian)

Seluruh komponen monitoring menyimpan, mengevaluasi, dan menampilkan waktu dalam **UTC (ISO-8601)**:
- Collector merekam `collected_at_utc` menggunakan `datetime.now(timezone.utc)` setiap siklus polling.
- Backend & AI Agent mencatat `detected_at_utc`, `last_seen_at_utc`, dan `resolved_at_utc` dalam UTC.
- Dashboard menampilkan **UTC Clock** di header, label sumbu-X grafik berakhiran `Z` (UTC), serta tabel insiden dalam format `YYYY-MM-DD HH:MM:SS UTC`.
- Tim JMeter mencatat waktu mulai dan selesai skenario beban dalam UTC di `testing/jmeter-testing/results/test-log.csv` (kolom `mulai_utc`, `selesai_utc`).

### Prosedur Korelasi Saat Pengujian Beban (JMeter)
1. **Sebelum pengujian dimulai**: Pastikan `monitoring-app` sudah berjalan minimal 2–3 menit dalam kondisi idle agar `BASELINE_WINDOW_SIZE` memiliki sampel sehat awal dan status dashboard menunjukkan **`HEALTHY`**.
2. **Saat menjalankan skenario JMeter** (*Baseline*, *Moderate Load*, *High Concurrency*, *Recovery*):
   - Catat timestamp UTC tepat saat skenario dimulai dan diakhiri (sinkron dengan jam UTC di pojok kiri atas dashboard).
   - Jangan menjalankan endpoint cleanup data uji (`DELETE /api/testing/cleanup`) saat JMeter sedang aktif.
3. **Pasca-pengujian (Analisis & Ekspor Korelasi)**:
   - Cocokkan rentang `mulai_utc` – `selesai_utc` pada `test-log.csv` dengan grafik historis atau query REST API backend berdasarkan rentang UTC:
     ```bash
     curl "http://localhost:8001/api/metrics/history?from_utc=2026-12-14T04:59:00Z&to_utc=2026-12-14T05:05:00Z&limit=500"
     ```
   - Periksa daftar insiden pada rentang pengujian melalui `GET http://localhost:8001/api/incidents` dan bandingkan timestamp `detected_at_utc` / `resolved_at_utc` dengan lonjakan P95/P99 latency atau error rate pada laporan HTML JMeter.
