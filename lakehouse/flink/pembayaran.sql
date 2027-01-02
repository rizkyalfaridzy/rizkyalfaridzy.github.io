-- Membaca antrean pembayaran, memeriksa satu per satu, lalu menulis ke tiga tempat:
-- rak (Iceberg), karantina (Iceberg), dan etalase (ClickHouse, lewat topik Kafka).
--
-- author: Rizky Alfaridzy

SET 'pipeline.name' = 'pembayaran';
SET 'table.local-time-zone' = 'Asia/Jakarta';
SET 'table.exec.state.ttl' = '1 d';

CREATE CATALOG rumah WITH (
  'type' = 'iceberg',
  'catalog-type' = 'rest',
  'uri' = 'http://katalog:8181'
);

-- Pesannya dibaca sebagai teks mentah. Yang rusak pun tetap punya jejak, tidak dibuang diam-diam.
CREATE TEMPORARY TABLE antrean (
  isi STRING,
  partisi INT METADATA FROM 'partition' VIRTUAL,
  urutan BIGINT METADATA FROM 'offset' VIRTUAL,
  diterima TIMESTAMP_LTZ(3) METADATA FROM 'timestamp' VIRTUAL,
  jam AS PROCTIME()
) WITH (
  'connector' = 'kafka',
  'topic' = 'pembayaran',
  'properties.bootstrap.servers' = 'kafka:9092',
  'properties.group.id' = 'flink-pembayaran',
  'scan.startup.mode' = 'earliest-offset',
  'format' = 'raw'
);

CREATE TEMPORARY TABLE ke_etalase (
  id STRING,
  waktu STRING,
  nasabah STRING,
  kota STRING,
  kanal STRING,
  arah STRING,
  nominal BIGINT,
  keterangan STRING,
  asal STRING
) WITH (
  'connector' = 'kafka',
  'topic' = 'etalase',
  'properties.bootstrap.servers' = 'kafka:9092',
  'sink.delivery-guarantee' = 'at-least-once',
  'format' = 'json'
);

CREATE TEMPORARY VIEW dibaca AS
SELECT
  JSON_VALUE(isi, '$.id') AS id,
  CAST(TRY_CAST(JSON_VALUE(isi, '$.waktu') AS TIMESTAMP(3)) AS TIMESTAMP_LTZ(3)) AS waktu,
  JSON_VALUE(isi, '$.nasabah') AS nasabah,
  JSON_VALUE(isi, '$.kota') AS kota,
  JSON_VALUE(isi, '$.kanal') AS kanal,
  JSON_VALUE(isi, '$.arah') AS arah,
  TRY_CAST(JSON_VALUE(isi, '$.nominal') AS BIGINT) AS nominal,
  JSON_VALUE(isi, '$.keterangan') AS keterangan,
  JSON_VALUE(isi, '$.asal') AS asal,
  isi, partisi, urutan, diterima, jam
FROM antrean;

CREATE TEMPORARY VIEW diperiksa AS
SELECT
  *,
  CASE
    WHEN id IS NULL THEN 'isinya tidak terbaca'
    WHEN waktu IS NULL THEN 'waktunya tidak jelas'
    WHEN nasabah IS NULL THEN 'tanpa nomor nasabah'
    WHEN nominal IS NULL OR nominal <= 0 THEN 'nominalnya tidak masuk akal'
    WHEN kanal IS NULL OR kanal NOT IN ('mobile', 'qris', 'atm', 'teller', 'transfer') THEN 'kanalnya tidak dikenal'
    WHEN arah IS NULL OR arah NOT IN ('masuk', 'keluar') THEN 'arahnya tidak jelas'
  END AS alasan
FROM dibaca;

-- Pengirim boleh mengirim ulang pesan yang sama. Yang tercatat cuma kedatangan pertama.
CREATE TEMPORARY VIEW sekali AS
SELECT * FROM (
  SELECT
    *,
    ROW_NUMBER() OVER (
      PARTITION BY COALESCE(id, CAST(partisi AS STRING) || '-' || CAST(urutan AS STRING))
      ORDER BY jam
    ) AS ke
  FROM diperiksa
)
WHERE ke = 1;

EXECUTE STATEMENT SET
BEGIN
  INSERT INTO rumah.perunggu.pembayaran
    (id, waktu, nasabah, kota, kanal, arah, nominal, keterangan, asal, partisi, urutan, diterima)
  SELECT id, waktu, nasabah, kota, kanal, arah, nominal, keterangan, asal, partisi, urutan, diterima
  FROM sekali
  WHERE alasan IS NULL;

  INSERT INTO rumah.perunggu.karantina (alasan, isi, partisi, urutan, diterima)
  SELECT alasan, isi, partisi, urutan, diterima
  FROM sekali
  WHERE alasan IS NOT NULL;

  INSERT INTO ke_etalase
  SELECT id, DATE_FORMAT(waktu, 'yyyy-MM-dd HH:mm:ss.SSS'), nasabah, kota, kanal, arah, nominal, keterangan, asal
  FROM sekali
  WHERE alasan IS NULL;
END;
