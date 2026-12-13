-- Jalankan di Neon SQL Editor setelah setiap tes.
-- Hasil yang benar: 0 baris (tidak ada overselling / selisih kuota).

SELECT e.id,
       e.name,
       e.capacity,
       e.available_tickets,
       COALESCE(SUM(r.ticket_quantity) FILTER (WHERE r.status = 'confirmed'), 0) AS tiket_terjual
FROM events e
LEFT JOIN reservations r ON r.event_id = e.id
WHERE e.is_test_data
GROUP BY e.id
HAVING e.capacity - e.available_tickets
       <> COALESCE(SUM(r.ticket_quantity) FILTER (WHERE r.status = 'confirmed'), 0)
    OR e.available_tickets < 0;

-- Ringkasan per skenario (untuk laporan): kuota, terjual, sisa.
SELECT regexp_replace(e.name, '-[0-9]+$', '')    AS skenario,
       COUNT(*)                                     AS jumlah_event,
       MAX(e.capacity)                              AS kuota_per_event,
       SUM(e.capacity - e.available_tickets)        AS total_terjual,
       SUM(e.available_tickets)                     AS total_sisa
FROM events e
WHERE e.is_test_data
GROUP BY 1
ORDER BY 1;
