/*
 * meja.js - meja kerja: dbt, PySpark, dan DuckDB sungguhan di browser pengunjung. Mesinnya ada di folder meja.
 *
 * author: Rizky Alfaridzy
 */
(() => {
  'use strict';
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)], esc = t => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;'), ribu = n => Number(n).toLocaleString('id-ID'), rp = n => 'Rp' + ribu(n), dtk = ms => (ms / 1000).toLocaleString('id-ID', { maximumFractionDigits: 1 }) + ' detik';
  const wadah = $('#meja-isi'), GUDANG = window.GUDANG_MEJA || 'https://cdn.jsdelivr.net/npm/'; let W = null, siap = null, no = 0, sibuk = false, alat = 'dbt', jagaLama = 0; const tunggu = new Map();
  const TAHAP = [['duckdb', 'DuckDB'], ['python', 'Python'], ['dbt', 'dbt dan PySpark'], ['data', '20.000 nasabah, 8.000 transaksi'], ['impor', 'Menyiapkan semuanya']];

  /* ---------- isi awal tiap alat ---------- */
  const RUMUS = 'dbt/models/perak/transaksi.sql', BERKAS = [[RUMUS, 'transaksi.sql'], ['dbt/models/emas/saldo_nasabah.sql', 'saldo_nasabah.sql'], ['dbt/models/emas/saldo_harian.sql', 'saldo_harian.sql'], ['dbt/models/rumus.yml', 'rumus.yml'], ['dbt/tests/saldo_sama_dengan_sumber.sql', 'tes']];
  const BENAR = "else -p.nominal end as perubahan", SALAH = "else p.nominal end as perubahan";
  const SPARK = `from pyspark.sql import Window, functions as F

transaksi = spark.table("perak.transaksi")

# kota mana yang simpanannya paling sedikit bertambah?
(
    transaksi
    .groupBy("kota")
    .agg(F.sum("perubahan").cast("bigint").alias("bersih"),
         F.count("*").alias("transaksi"))
    .orderBy("bersih")
    .show(5)
)

# dua transaksi terbesar di tiap kota
urutan = Window.partitionBy("kota").orderBy(F.desc("nominal"))
(
    transaksi
    .withColumn("ke", F.row_number().over(urutan))
    .where("ke <= 2")
    .select("kota", "ke", "kanal", "nominal", "keterangan")
    .orderBy("kota", "ke")
    .show(8)
)
`;
  const SQL = [['Saldo tiap kota', `SELECT kota, saldo, nasabah\nFROM emas.saldo_harian\nWHERE terakhir\nORDER BY saldo DESC`], ['Jam paling ramai', `SELECT hour(jam) AS pukul, sum(transaksi)::INT AS transaksi, sum(keluar)::BIGINT AS uang_keluar\nFROM emas.arus_kanal\nGROUP BY pukul\nORDER BY transaksi DESC\nLIMIT 8`], ['Orang paling aktif', `SELECT nama, kota, transaksi, masuk, keluar, saldo\nFROM emas.saldo_nasabah\nORDER BY transaksi DESC, saldo DESC\nLIMIT 8`], ['Uang lewat mana', `SELECT kanal, sum(transaksi)::INT AS transaksi, sum(masuk)::BIGINT AS masuk, sum(keluar)::BIGINT AS keluar\nFROM emas.arus_kanal\nGROUP BY kanal\nORDER BY keluar DESC`]];
  let isi = { dbt: {}, spark: SPARK, sql: SQL[0][1] }, buka = RUMUS, asli = {};

  /* ---------- bicara dengan mesinnya ---------- */
  function nyalakan() {
    W = new Worker('meja/pekerja.js', { type: 'module' });
    W.onmessage = ({ data: d }) => { if (d.jenis === 'tahap') tahap(d.tahap); else if (d.jenis === 'baris') tulis(d.teks, d.kelas); else { const t = tunggu.get(d.id); tunggu.delete(d.id); d.galat ? t.gagal(new Error(d.galat)) : t.jadi(d); } };
    W.onerror = e => { e.preventDefault?.(); gagalMuat(e.message || 'mesinnya tidak bisa dimuat'); };
    return suruh({ apa: 'mulai', gudang: GUDANG });
  }
  const suruh = isi => new Promise((jadi, gagal) => { const id = ++no; tunggu.set(id, { jadi, gagal }); W.postMessage({ id, ...isi }); });
  function matikan() { W?.terminate(); W = null; siap = null; tunggu.clear(); clearTimeout(jagaLama); sibuk = false; }

  /* ---------- sebelum menyala ---------- */
  function depan(pesan) {
    wadah.innerHTML = `<div class="meja-mati"><button type="button" class="utama" id="meja-nyala">Mulai</button><p>${pesan || 'Sekitar 25 MB, diunduh sekali saja. Semuanya dihitung di browser Anda, tidak ada yang dikirim ke server.'}</p></div>`;
    $('#meja-nyala').onclick = async () => {
      wadah.innerHTML = `<ol class="meja-muat" id="meja-muat" aria-live="polite">${TAHAP.map(([k, t]) => `<li data-k="${k}"><i></i>${t}</li>`).join('')}</ol>`; const mulai = performance.now();
      try { const h = await nyalakan(); siap = h.hasil; asli = { ...siap.proyek }; for (const [f] of BERKAS) isi.dbt[f] = asli[f]; gambar(); tulis(`DuckDB ${siap.versi.duckdb.replace(/^v/, '')}, Python ${siap.versi.python}, dan dbt ${siap.versi.dbt} menyala dalam ${dtk(performance.now() - mulai)}.`, 'redup'); } catch (e) { gagalMuat(e.message); }
    };
  }
  function tahap(k) { const i = TAHAP.findIndex(t => t[0] === k); $$('#meja-muat li').forEach((l, j) => { l.className = k === 'siap' || j < i ? 'sudah' : j === i ? 'sedang' : ''; }); }
  function gagalMuat(t) { matikan(); depan(`Belum bisa dijalankan: ${esc(t)}. Biasanya karena jaringannya memblokir cdn.jsdelivr.net, atau memorinya kurang. Coba sekali lagi, atau buka dari laptop.`); }

  /* ---------- meja yang sudah menyala ---------- */
  function gambar() {
    wadah.innerHTML = `<div class="pilihan" id="meja-alat" role="tablist" aria-label="Pilih alat">${[['dbt', 'dbt'], ['spark', 'PySpark'], ['sql', 'SQL']].map(([k, t]) => `<button type="button" role="tab" data-k="${k}">${t}</button>`).join('')}</div>
      <div class="meja"><div class="tulis"><div class="lidah" id="meja-berkas"></div><textarea id="meja-kode" spellcheck="false" autocapitalize="off" autocomplete="off" aria-label="Kode"></textarea><div class="aksi" id="meja-aksi"></div></div><div class="keluar"><div class="layar-hitam" id="meja-layar" aria-live="polite" tabindex="0"></div></div></div><div id="meja-hasil" aria-live="polite"></div>`;
    $$('#meja-alat button').forEach(b => { b.onclick = () => pilih(b.dataset.k); }); const k = $('#meja-kode');
    k.oninput = () => { if (alat === 'dbt') isi.dbt[buka] = k.value; else isi[alat] = k.value; if (alat === 'dbt') tombol(); };
    k.onkeydown = e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); jalankan(); } else if (e.key === 'Tab' && !e.shiftKey && !e.altKey) { e.preventDefault(); k.setRangeText('    ', k.selectionStart, k.selectionEnd, 'end'); k.oninput(); } };
    pilih('dbt');
  }
  function pilih(k) {
    alat = k; $$('#meja-alat button').forEach(b => b.setAttribute('aria-selected', b.dataset.k === k)); const l = $('#meja-berkas');
    l.innerHTML = k === 'dbt' ? BERKAS.map(([f, n]) => `<button type="button" data-f="${f}" aria-pressed="${f === buka}">${n}</button>`).join('') : k === 'sql' ? SQL.map(([n], i) => `<button type="button" data-i="${i}" aria-pressed="${isi.sql === SQL[i][1]}">${n}</button>`).join('') : '<span>perak.py</span>';
    l.querySelectorAll('button').forEach(b => { b.onclick = () => { if (k === 'dbt') buka = b.dataset.f; else isi.sql = SQL[+b.dataset.i][1]; pilih(k); if (k === 'sql') jalankan(); }; });
    const e = $('#meja-kode'); e.value = k === 'dbt' ? isi.dbt[buka] : isi[k]; e.scrollTop = 0; $('#meja-hasil').innerHTML = k === 'spark' ? '<p class="meja-catatan">Kodenya PySpark, tapi di browser yang menghitung DuckDB. Di sistem lengkapnya, kode seperti ini dijalankan Spark.</p>' : ''; tombol();
  }
  const rusak = () => !isi.dbt[RUMUS].includes(BENAR), berubah = () => BERKAS.some(([f]) => isi.dbt[f] !== asli[f]);
  function tombol() {
    const a = $('#meja-aksi'); a.innerHTML = `<button type="button" class="utama" id="meja-jalan"${sibuk ? ' disabled' : ''}>${alat === 'dbt' ? 'Jalankan dbt build' : 'Jalankan'}</button>` + (alat !== 'dbt' ? '' : berubah() ? '<button type="button" class="kedua" id="meja-balik">Kembalikan seperti semula</button>' : '<button type="button" class="kedua" id="meja-rusak">Buat rumusnya salah</button>');
    $('#meja-jalan').onclick = jalankan; const r = $('#meja-rusak'), b = $('#meja-balik');
    if (r) r.onclick = () => { isi.dbt[RUMUS] = asli[RUMUS].replace(BENAR, SALAH); buka = RUMUS; pilih('dbt'); const k = $('#meja-kode'), p = k.value.indexOf(SALAH); k.focus({ preventScroll: true }); k.setSelectionRange(p, p + SALAH.length); k.scrollTop = Math.max(0, k.value.slice(0, p).split('\n').length - 6) * 22; $('#meja-hasil').innerHTML = '<p class="meja-catatan">Sekarang uang keluar ikut ditambahkan, padahal seharusnya dikurangi. Kesalahan seperti ini tidak memunculkan error, cuma angkanya jadi salah. Jalankan, lalu lihat apakah ketahuan.</p>'; };
    if (b) b.onclick = () => { for (const [f] of BERKAS) isi.dbt[f] = asli[f]; pilih('dbt'); };
  }
  function tulis(t, kelas = '') { const l = $('#meja-layar'); if (!l) return; const x = t.replace(/^\d\d:\d\d:\d\d {2}/, ''); const k = kelas === 'redup' || kelas === 'tik' ? kelas : /\b(ERROR|FAIL)\b|Error\b/.test(x) && !/ERROR=0/.test(x) || kelas === 'salah' ? 'galat' : /\b(PASS|OK)\b/.test(x) ? 'baik' : /START|SKIP|Concurrency|Registered|Found/.test(x) ? 'redup' : /^[+|]/.test(x) ? 'rapat' : ''; if (/\[RUN\]$/.test(x)) return; l.insertAdjacentHTML('beforeend', `<div class="${k}">${esc(x) || '&nbsp;'}</div>`); l.scrollTop = l.scrollHeight; }

  async function jalankan() {
    if (sibuk || !siap) return; sibuk = true; tombol(); const hasil = $('#meja-hasil'), l = $('#meja-layar'); l.innerHTML = ''; hasil.innerHTML = '';
    jagaLama = setTimeout(() => { hasil.innerHTML = '<p class="meja-catatan">Belum selesai juga? <button type="button" class="kedua" id="meja-henti">Hentikan dan mulai lagi</button></p>'; $('#meja-henti').onclick = () => { matikan(); depan('Sudah dihentikan. Kalau dimulai lagi akan lebih cepat, karena berkasnya sudah tersimpan.'); }; }, 25000);
    try {
      if (alat === 'dbt') { tulis('$ dbt build --full-refresh', 'tik'); const r = await suruh({ apa: 'dbt', perintah: 'build --full-refresh', berkas: isi.dbt }); await sesudahDbt(r.hasil, r.ms); }
      else if (alat === 'spark') { tulis('$ python perak.py', 'tik'); const r = await suruh({ apa: 'spark', kode: isi.spark }); tulis(r.hasil ? `Selesai dalam ${dtk(r.ms)}.` : 'Berhenti karena error di atas.', 'redup'); }
      else { tulis(isi.sql.trim(), 'tik'); const r = await suruh({ apa: 'sql', sql: isi.sql }); if (r.hasil.galat) tulis(r.hasil.galat, 'salah'); else { tulis(`${ribu(r.hasil.baris.length)} baris dalam ${Math.max(1, Math.round(r.ms))} ms.`, 'redup'); hasil.innerHTML = r.hasil.baris.length ? tabel(r.hasil) : '<p class="meja-catatan">Tidak ada baris yang cocok.</p>'; } }
    } catch (e) { tulis(e.message, 'salah'); } clearTimeout(jagaLama); sibuk = false; if ($('#meja-aksi')) tombol();
  }
  const satu = async sql => (await suruh({ apa: 'sql', sql })).hasil;
  async function sesudahDbt(lulus, ms) {
    const h = $('#meja-hasil'), t = await satu("SELECT (SELECT sum(saldo_awal) FROM perunggu.nasabah) + (SELECT sum(CASE WHEN arah = 'masuk' THEN nominal ELSE -nominal END) FROM perunggu.pembayaran) AS sumber, (SELECT sum(saldo_awal) FROM perunggu.nasabah) + (SELECT sum(perubahan) FROM perak.transaksi) AS hasil"), [sumber, kini] = t.baris ? t.baris[0].map(Number) : [];
    const tampil = await satu('SELECT kota, nasabah, masuk, keluar, saldo FROM emas.saldo_harian WHERE terakhir ORDER BY saldo DESC LIMIT 5');
    if (lulus) h.innerHTML = `<p class="meja-catatan"><strong>Semua tes lulus dalam ${dtk(ms)}.</strong> Total simpanannya ${rp(sumber)}, sama persis dengan data mentah, jadi laporannya dibuat.</p>` + tabel(tampil);
    else if (sumber !== kini && Number.isFinite(kini)) h.innerHTML = `<p class="meja-catatan"><strong>Ketahuan.</strong> Menurut data mentah totalnya ${rp(sumber)}, tapi menurut rumus ini ${rp(kini)}. Selisihnya ${rp(Math.abs(kini - sumber))}. ${tampil.baris ? 'Laporan di bawah tidak diubah, jadi dashboard tetap memakai angka lama yang benar.' : 'Laporannya tidak jadi dibuat.'}</p>` + (tampil.baris ? tabel(tampil) : '');
    else h.innerHTML = '<p class="meja-catatan"><strong>Berhenti.</strong> Sebabnya ada di layar hitam di atas. Betulkan, lalu jalankan lagi.</p>';
  }
  const angka = (j, n, v) => v == null ? '' : /INT|DECIMAL|DOUBLE/.test(j) ? (/saldo|masuk|keluar|nominal|uang|total/.test(n) ? rp(Math.round(v)) : ribu(v)) : esc(v);
  const tabel = h => !h.baris ? '' : `<div class="meja-tabel"><table><thead><tr>${h.kolom.map((k, i) => `<th scope="col" class="${/INT|DECIMAL|DOUBLE/.test(h.jenis[i]) ? 'kanan' : ''}">${esc(k.replace(/_/g, ' '))}</th>`).join('')}</tr></thead><tbody>${h.baris.slice(0, 200).map(b => `<tr>${b.map((v, i) => `<td class="${/INT|DECIMAL|DOUBLE/.test(h.jenis[i]) ? 'kanan' : ''}">${angka(h.jenis[i], h.kolom[i], v)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;

  depan(); window.Meja = { get siap() { return !!siap; }, pilih, jalankan, isi };
})();
