-- Etalase: salinan tujuh hari terakhir yang harus bisa dijawab dalam hitungan milidetik.
-- Kalau hilang semua pun tidak apa-apa, isinya bisa dibuat ulang dari rak (Iceberg).
--
-- author: Rizky Alfaridzy

CREATE DATABASE IF NOT EXISTS etalase;

CREATE TABLE IF NOT EXISTS etalase.pembayaran
(
    id String,
    waktu DateTime64(3, 'Asia/Jakarta'),
    nasabah String,
    kota LowCardinality(String),
    kanal LowCardinality(String),
    arah LowCardinality(String),
    nominal Int64,
    keterangan String,
    asal LowCardinality(String),
    tiba DateTime64(3, 'Asia/Jakarta') DEFAULT now64(3)
)
ENGINE = ReplacingMergeTree(tiba)
PARTITION BY toDate(waktu)
ORDER BY (nasabah, waktu, id)
TTL toDate(waktu) + INTERVAL 7 DAY;

-- pintu masuknya: ClickHouse sendiri yang membaca topik etalase dari Kafka
CREATE TABLE IF NOT EXISTS etalase.antrean
(
    id String,
    waktu String,
    nasabah String,
    kota String,
    kanal String,
    arah String,
    nominal Int64,
    keterangan String,
    asal String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'etalase',
    kafka_group_name = 'clickhouse',
    kafka_format = 'JSONEachRow',
    kafka_flush_interval_ms = 500,
    kafka_skip_broken_messages = 10;

CREATE MATERIALIZED VIEW IF NOT EXISTS etalase.isi_pembayaran TO etalase.pembayaran AS
SELECT
    id,
    parseDateTime64BestEffort(waktu, 3, 'Asia/Jakarta') AS waktu,
    nasabah, kota, kanal, arah, nominal, keterangan, asal
FROM etalase.antrean;

-- ringkasannya dihitung waktu data masuk, bukan waktu ditanya
CREATE TABLE IF NOT EXISTS etalase.per_menit
(
    menit DateTime('Asia/Jakarta'),
    kota LowCardinality(String),
    kanal LowCardinality(String),
    arah LowCardinality(String),
    jumlah UInt64,
    nominal Int64
)
ENGINE = SummingMergeTree((jumlah, nominal))
PARTITION BY toDate(menit)
ORDER BY (menit, kota, kanal, arah)
TTL toDate(menit) + INTERVAL 7 DAY;

CREATE MATERIALIZED VIEW IF NOT EXISTS etalase.isi_per_menit TO etalase.per_menit AS
SELECT toStartOfMinute(waktu) AS menit, kota, kanal, arah, count() AS jumlah, sum(nominal) AS nominal
FROM etalase.pembayaran
GROUP BY menit, kota, kanal, arah;

-- Superset menggambar jam apa adanya, jadi yang diberikan jam dinding di Jakarta
CREATE VIEW IF NOT EXISTS etalase.langsung AS
SELECT toDateTime(formatDateTime(menit, '%F %T'), 'UTC') AS jam, kota, kanal, arah, jumlah, nominal
FROM etalase.per_menit;

-- Trino belum mengenal jam dengan pecahan detik dari ClickHouse, jadi dibulatkan ke detik
CREATE VIEW IF NOT EXISTS etalase.untuk_trino AS
SELECT id, toDateTime(waktu, 'Asia/Jakarta') AS waktu, nasabah, kota, kanal, arah, nominal
FROM etalase.pembayaran FINAL;
