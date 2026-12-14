# Hasil Pengujian Performa — Ticket App

Dokumen ini merangkum hasil load test dan stress test aplikasi tiket menggunakan Apache JMeter.
Data mentah (`.jtl`) ada di folder `results/`, laporan HTML lengkap di folder `reports/`, dan waktu setiap tes (UTC) di `results/test-log.csv`.

## 1. Ringkasan

- Pada beban normal (10 user), aplikasi stabil: rata-rata 159 ms, error 0%.
- Kapasitas maksimal aplikasi sekitar **53 request/detik**, tercapai di sekitar **75 user** bersamaan.
- Di **100 user**, aplikasi ambruk: rata-rata waktu respons naik menjadi sekitar 12,9 detik, throughput turun ke 6,2 request/detik, dan 25% request gagal.
- Bottleneck utama: **pool koneksi database di aplikasi habis** (maksimal 10 koneksi, timeout 30 detik), dibuktikan oleh log backend.
- Saat sistem jenuh, ditemukan **10 reservasi "hantu"**: tiket terpotong di database, padahal pengguna menerima respons gagal (timeout).
- Kuota tiket tidak pernah terlampaui (tidak ada overselling) di semua tes.

## 2. Lingkungan Pengujian

| Komponen | Keterangan |
|---|---|
| Load generator | Apache JMeter 5.6.3 (mode non-GUI), Java 17 (Temurin) |
| Mesin penguji | Server lab `alpro`: Ubuntu 24.04, 20 core CPU, RAM 31 GB |
| Aplikasi | Backend FastAPI (1 proses uvicorn) di Docker, port 18080, di server yang sama dengan JMeter |
| Pool koneksi aplikasi | SQLAlchemy `pool_size=5`, `max_overflow=5` (maksimal 10 koneksi), `pool_timeout=30` detik |
| Database | Neon PostgreSQL (region `ap-southeast-1`, Singapura) |
| Batas tunggu JMeter | Connect timeout 10 detik, response timeout 60 detik |

## 3. Metode

Setiap pengguna virtual melakukan alur yang sama secara berulang sampai durasi tes habis:

1. `GET /api/events?search=<PREFIX>&status=published` lalu memilih satu event secara acak.
2. `POST /api/reservations` memesan 1 tiket dengan nama dan email unik.
3. Jeda acak 0,5–1,5 detik (think time).

Setiap tes memakai event tes sendiri (prefix berbeda), sehingga jumlah tiket terjual per tes bisa divalidasi terpisah.
Status `201` (berhasil) dan `409` (kuota habis) dianggap wajar; selain itu dihitung error.

| Tes | Test plan | User | Ramp-up | Durasi | Prefix event | Waktu (UTC) |
|---|---|---|---|---|---|---|
| Baseline | `baseline.jmx` | 10 | 30 dtk | 5 menit | `TST-BASE` | 2026-12-13 22:29:08 – 22:34:10 |
| Stress 50 | `high-concurrency.jmx` | 50 | 30 dtk | 3 menit | `TST-S50` | 2026-12-14 05:09:28 – 05:12:30 |
| Stress 75 | `high-concurrency.jmx` | 75 | 30 dtk | 3 menit | `TST-S75` | 2026-12-14 05:17:33 – 05:20:41 |
| Stress 100 | `high-concurrency.jmx` | 100 | 30 dtk | 3 menit | `TST-HIGH` | 2026-12-14 04:59:17 – 05:02:52 |

Stress test dijalankan dengan `high-concurrency.jmx` dan jumlah user yang diganti lewat opsi `-Jusers`.

## 4. Hasil

### 4.1 Perbandingan semua tes

| Tes | Total request | Throughput | Rata-rata | Max | Error | Kondisi |
|---|---|---|---|---|---|---|
| Baseline (10 user) | 2.485 | 8,3 req/s | 159 ms | 1.377 ms | 0% | Normal |
| Stress 50 | 6.901 | 38,3 req/s (stabil ±42) | 200 ms | 1.865 ms | 0% | Sehat, mulai ada antrean kecil |
| Stress 75 | 7.583 | 40,9 req/s (stabil ±53) | 682 ms | 30.496 ms | 0,25% | Jenuh, mulai ambruk di akhir tes |
| Stress 100 | 1.326 | 6,2 req/s | 12.886 ms | 60.062 ms | 25,04% | Ambruk |

Throughput "stabil" adalah nilai saat semua user sudah aktif (dari baris `summary +` per 30 detik).

### 4.2 Baseline (10 user)

| Request | Jumlah | Error | Avg | Median | P90 | P95 | P99 | Max | Throughput |
|---|---|---|---|---|---|---|---|---|---|
| Total | 2.485 | 0% | 159 ms | 213 ms | 231 ms | 234 ms | 274 ms | 1.377 ms | 8,30/s |
| GET Events | 1.245 | 0% | 90 ms | 88 ms | 91 ms | 92 ms | 109 ms | 1.377 ms | 4,16/s |
| POST Reservation | 1.240 | 0% | 229 ms | 226 ms | 233 ms | 243 ms | 286 ms | 394 ms | 4,17/s |

APDEX 1.000. Waktu respons sangat konsisten (P95 dekat dengan median).

### 4.3 Stress 50 user

| Periode | Throughput | Rata-rata | Max | Error |
|---|---|---|---|---|
| Ramp-up (0–31 dtk) | 21,9 req/s | 176 ms | 440 ms | 0% |
| 50 user aktif | 41–42 req/s | 188–224 ms | 495–1.865 ms | 0% |

### 4.4 Stress 75 user

| Periode | Throughput | Rata-rata | Max | Error |
|---|---|---|---|---|
| Ramp-up (0–26 dtk) | 26,5 req/s | 181 ms | 728 ms | 0% |
| 75 user aktif (26 dtk – 2 mnt 26 dtk) | 52–53 req/s | 390–432 ms | 1,5–2,1 dtk | 0% |
| Akhir tes (2 mnt 26 dtk – selesai) | 13,5 req/s | 4.593 ms | 30.496 ms | 3,57% |

Rincian error: 19 × `500 Internal Server Error` (6 GET, 13 POST).

### 4.5 Stress 100 user

| Periode | Throughput | Rata-rata | Max | Error |
|---|---|---|---|---|
| 13 detik pertama (42 user) | 16,1 req/s | 165 ms | 449 ms | 0% |
| Sisa tes (sampai 100 user) | 5,6 req/s | 15.173 ms | 60.062 ms | 29,54% |

Rincian error:

| Jenis error | GET | POST | Total | Arti |
|---|---|---|---|---|
| `500 Internal Server Error` | 85 | 30 | 115 | Server membuang request setelah 30 detik tidak kebagian koneksi database |
| `SocketTimeoutException: Read timed out` | 155 | 12 | 167 | JMeter berhenti menunggu setelah 60 detik |
| `NoHttpResponseException` | 50 | 0 | 50 | Server memutus koneksi tanpa mengirim jawaban |
| **Total** | **290** | **42** | **332** | |

Log backend pada periode ini berisi:

```
sqlalchemy.exc.TimeoutError: QueuePool limit of size 5 overflow 5 reached, connection timed out, timeout 30.00
```

## 5. Validasi Konsistensi Data

Jumlah reservasi berhasil menurut JMeter (status 201) dibandingkan dengan jumlah tiket yang berkurang di database (`capacity - available_tickets` pada event tes):

| Tes | POST berhasil (JMeter) | Tiket terpotong (database) | Selisih |
|---|---|---|---|
| Baseline | 1.258* | 1.258 | 0 |
| Stress 50 | 3.436 | 3.436 | 0 |
| Stress 75 | 3.761 | 3.761 | 0 |
| Stress 100 | 476 | 486 | **10** |

\*Termasuk 18 reservasi dari uji coba singkat sebelum Baseline yang memakai event yang sama.

Di semua tes, jumlah tiket terjual tidak melebihi kuota (tidak ada overselling).

## 6. Temuan

**T1. Di beban rendah, waktu respons didominasi latensi jaringan ke database cloud.**
POST (229 ms) sekitar 2,5 kali lebih lambat dari GET (90 ms). Berdasarkan kode, GET melakukan sekitar 2 kali bolak-balik ke database, sedangkan POST sekitar 5 kali (cek koneksi, kurangi kuota, simpan reservasi, commit, baca ulang). Keduanya cocok dengan perkiraan sekitar 44 ms per bolak-balik ke Neon di Singapura. Ini estimasi dari kode dan angka hasil tes, belum diukur langsung.

**T2. Bottleneck utama adalah pool koneksi database aplikasi (connection pool exhaustion).**
Aplikasi hanya punya maksimal 10 koneksi. Throughput naik sebanding jumlah user sampai sekitar 50 user, lalu mentok di sekitar 53 req/s pada 75 user. Di 100 user, request antre melebihi 30 detik dan ditolak dengan error 500. Log backend mengonfirmasi `QueuePool limit ... reached`.

**T3. Reservasi "hantu" saat sistem jenuh.**
Di 100 user, 12 POST timeout di sisi pengguna (60 detik), tetapi 10 di antaranya tetap diproses server. Pengguna melihat "gagal", padahal tiketnya sudah tercatat. Di situasi nyata, pengguna bisa mengulang pemesanan dan mendapat tiket ganda. Hal ini tidak terjadi selama sistem belum jenuh (50 dan 75 user, selisih 0).

**T4. Sistem jenuh bisa terlihat stabil, lalu ambruk tiba-tiba.**
Di 75 user, throughput stabil sekitar 53 req/s selama sekitar 2 menit, lalu di menit terakhir anjlok ke 13,5 req/s dengan waktu respons maksimal 30,5 detik (batas tunggu pool). Antrean yang menumpuk sedikit demi sedikit akhirnya melewati batas.

**T5. Halaman daftar event paling terdampak.**
Di 100 user, 290 dari 332 error terjadi di GET Events. Karena setiap pengguna harus melihat daftar event sebelum memesan, sebagian besar pengguna gagal sebelum sempat mencoba membeli tiket.

**T6. Koneksi diputus tanpa jawaban (dugaan).**
Di 100 user muncul 50 error `NoHttpResponseException`. Dugaan: backend yang hanya berjalan dengan 1 proses kewalahan menampung koneksi yang antre, sehingga sebagian koneksi ditutup tanpa jawaban. Penyebab pastinya belum dibuktikan.

**T7. Efek warm-up di awal tes.**
Waktu respons maksimal Baseline (1.377 ms) hanya terjadi di 21 detik pertama, saat koneksi ke database baru dibuka. Setelah itu waktu maksimal per 30 detik tidak pernah melebihi 391 ms.

## 7. Pengalaman dan Kendala Pengujian

- **Laptop kurang kuat** untuk menjalankan Docker dan JMeter dengan banyak user, sehingga pengujian dipindahkan ke server lab lewat SSH.
- **Server dipakai bersama.** Port 8000 sudah dipakai aplikasi lain, sehingga backend dijalankan di port 18080. Container milik proyek lain tidak boleh disentuh.
- **Tanpa akses `sudo`.** Java dan JMeter dipasang di folder home pengguna. `tmux` tidak tersedia, sehingga tes panjang dijalankan dengan `nohup` agar tidak berhenti saat koneksi SSH terputus.
- **Database dipakai bersama tim**, sehingga tes beban tinggi dikoordinasikan terlebih dahulu dan beban dinaikkan bertahap (50, 75, 100 user) alih-alih langsung ke ribuan user.
- **Menentukan titik jenuh** lebih informatif daripada beban sangat besar: di atas 100 user hasilnya hanya "semua gagal" tanpa informasi tambahan.

## 8. Rekomendasi dan Langkah Berikutnya

1. **Eksperimen pool koneksi:** naikkan `pool_size`/`max_overflow` (misalnya 20 dan 10), lalu ulangi Stress 100 untuk membuktikan penyebab dan dampak perbaikannya. Perhatikan batas koneksi Neon.
2. **Tambah proses backend** (misalnya `uvicorn --workers 2` atau lebih) dan bandingkan hasilnya.
3. **Selaraskan batas waktu:** batas tunggu klien (60 detik) lebih lama dari batas pool (30 detik), sehingga ada request yang diproses setelah pengguna menyerah. Pertimbangkan idempotency key pada reservasi untuk mencegah pemesanan ganda.
4. **Jalankan skenario tersisa** (Recovery dan Spike / War Tiket) saat monitoring-app sudah aktif, dan korelasikan hasil JMeter dengan metrik database menggunakan waktu di `results/test-log.csv`.
5. **Tambah skenario pemicu masalah spesifik** (slow query, lock, deadlock, missing index) agar variasi instabilitas yang bisa dideteksi monitoring dan agen lebih banyak.
