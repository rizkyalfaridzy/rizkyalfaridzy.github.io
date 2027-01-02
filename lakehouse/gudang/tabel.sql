-- Rak kosongnya disiapkan dulu sebelum ada yang menulis.
--
-- author: Rizky Alfaridzy

CREATE SCHEMA IF NOT EXISTS rumah.perunggu;
CREATE SCHEMA IF NOT EXISTS rumah.perak;
CREATE SCHEMA IF NOT EXISTS rumah.emas;
CREATE SCHEMA IF NOT EXISTS rumah.ramalan;
CREATE SCHEMA IF NOT EXISTS rumah.kamera;
CREATE SCHEMA IF NOT EXISTS rumah.coba;

CREATE TABLE IF NOT EXISTS rumah.perunggu.pembayaran (
  id varchar NOT NULL,
  waktu timestamp(6) with time zone NOT NULL,
  nasabah varchar NOT NULL,
  kota varchar,
  kanal varchar NOT NULL,
  arah varchar NOT NULL,
  nominal bigint NOT NULL,
  keterangan varchar,
  asal varchar,
  partisi integer,
  urutan bigint,
  diterima timestamp(6) with time zone
)
WITH (
  partitioning = ARRAY['day(waktu)'],
  delete_after_commit_enabled = true,
  max_previous_versions = 50,
  extra_properties = MAP(ARRAY['write.wap.enabled'], ARRAY['true'])
);

CREATE TABLE IF NOT EXISTS rumah.perunggu.karantina (
  alasan varchar NOT NULL,
  isi varchar,
  partisi integer,
  urutan bigint,
  diterima timestamp(6) with time zone
)
WITH (partitioning = ARRAY['day(diterima)']);

CREATE TABLE IF NOT EXISTS rumah.perunggu.nasabah (
  nomor varchar NOT NULL,
  nama varchar,
  kota varchar,
  dibuka date,
  saldo_awal bigint,
  berkas varchar
);

CREATE TABLE IF NOT EXISTS rumah.perunggu.berkas_masuk (
  berkas varchar NOT NULL,
  jenis varchar NOT NULL,
  baris bigint,
  total bigint,
  hasil varchar NOT NULL,
  selesai timestamp(6) with time zone NOT NULL
);
