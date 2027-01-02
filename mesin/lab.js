/*
 * lab.js - tujuh percobaan di dermaga. Tiap percobaan dikerjakan dua kali pada data yang sama:
 * sekali di folder biasa, sekali di tabel Iceberg. Semua angka di layar hasil hitungan, bukan tulisan.
 *
 * author: Rizky Alfaridzy
 */
const Lab = (() => {
  const { Tabel, Folder, parquetReadObjects, compressors, potong } = Gudang, JENIS = { nomor: 'INT64', nama: 'STRING', kota: 'STRING', saldo: 'INT64' };
  const SAYA = 220001; let awal, hari, orang = { nama: 'Anda', uang: 1000000 };
  const jam = (j, m = 0) => hari + (j * 60 + m) * 60e3, tunggu = ms => new Promise(r => setTimeout(r, ms));
  const rp = n => 'Rp' + Math.round(n).toLocaleString('id-ID'), ribu = n => Math.round(n).toLocaleString('id-ID'), kb = b => b < 1024 ? `${b} B` : b < 1048576 ? `${(b / 1024).toLocaleString('id-ID', { maximumFractionDigits: b < 10240 ? 1 : 0 })} KB` : `${(b / 1048576).toLocaleString('id-ID', { maximumFractionDigits: 1 })} MB`;
  const pukul = ms => { const d = new Date(ms + 7 * 3600e3); return String(d.getUTCHours()).padStart(2, '0') + '.' + String(d.getUTCMinutes()).padStart(2, '0'); };
  const baris = (t, p) => parquetReadObjects({ file: potong(t.berkas.get(p)), compressors });

  async function siapkan(alamat = 'mesin/benih/') {
    const [I, B] = await Promise.all([fetch(alamat + 'benih.json').then(r => r.json()), fetch(alamat + 'benih.bin').then(r => r.arrayBuffer())]), ambil = p => new Map(Object.entries(p).map(([n, [a, l]]) => [n, new Uint8Array(B, a, l).slice()]));
    const kini = new Date(Date.now() + 7 * 3600e3), hariIni = Date.UTC(kini.getUTCFullYear(), kini.getUTCMonth(), kini.getUTCDate()) - 7 * 3600e3; hari = hariIni;
    const t = await Tabel.buka(I.alamat, ambil(I.tabel), hariIni - I.hari); awal = { t, f: new Folder(ambil(I.folder)), cadangan: null, I }; await t.hitung(); await awal.f.hitung(); return awal;
  }
  // tiap percobaan mulai dari keadaan yang sama: data awal ditambah titipan pengunjung
  function salin(a) { const t = new Tabel(a.t.alamat, new Map(a.t.berkas)); t.metadata = structuredClone(a.t.metadata); t.simpanan = new Map(a.t.simpanan); const f = a.f.salin(); f.simpanan = new Map(a.f.simpanan); return { t, f }; }
  let dasar = null;
  async function titip(nama, uang) {
    orang = { nama: nama || 'Anda', uang }; const a = salin(awal), b = { nomor: BigInt(SAYA), nama: orang.nama, kota: 'Jakarta', saldo: BigInt(uang) };
    const mulai = performance.now(); await a.t.catat({ tambah: [await a.t.tulis([b], { kota: 'Jakarta' })], jam: jam(18, 31) }); a.f.tulis('Titipan.parquet', [b], JENIS); dasar = a; const h = await a.t.hitung();
    return { ms: performance.now() - mulai, baris: h.baris, versi: a.t.versi.length, id: a.t.kini, ukuran: a.t.ukuran((await a.t.isi()).data.at(-1).file_path) };
  }
  const mulaiDari = () => salin(dasar);
  const saldoSaya = async a => { const l = await a.t.cari(SAYA), f = a.f.berkas.has('Titipan.parquet') ? (await a.f.baca('Titipan.parquet')).find(r => Number(r.nomor) === SAYA) : null; return { lake: l.baris ? Number(l.baris.saldo) : 0, folder: f ? Number(f.saldo) : 0 }; };
  const kotaDari = p => decodeURIComponent((p.match(/kota=([^/]+)/) || [])[1] || '');

  /* 1. listrik mati di tengah jalan */
  function bonus(BONUS = 50000) {
    const a = mulaiDari(); let daftar, tulisan = [], ke = 0, putaran = 0;
    return {
      a, async daftarKota() { daftar ||= (await a.t.isi()).data.map(d => ({ d, kota: Number(d.record_count) === 1 ? 'Titipan Anda' : kotaDari(d.file_path) })); return daftar.map(x => x.kota); },
      async satu(i) { await this.daftarKota(); const { d, kota } = daftar[i], r = await baris(a.t, d.file_path); r.forEach(x => { x.saldo += BigInt(BONUS); }); tulisan.push(await a.t.tulis(r, d.partition));
        const n = kota === 'Titipan Anda' ? 'Titipan.parquet' : kota + '.parquet', g = await a.f.baca(n); g.forEach(x => { x.saldo += BigInt(BONUS); }); a.f.tulis(n, g, JENIS); ke = i + 1; },
      // baru di sini Iceberg menganggapnya terjadi: satu catatan untuk semua berkas sekaligus
      async catat() { await a.t.catat({ tambah: tulisan, ganti: daftar.map(x => x.d.file_path), cara: 'overwrite', jam: jam(19, 10 + putaran) }); tulisan = []; },
      ulang() { putaran++; tulisan = []; ke = 0; }, get yatim() { return tulisan.length; }, saldo: () => saldoSaya(a), total: async () => ({ lake: await a.t.hitung(), folder: await a.f.hitung() }), BONUS
    };
  }
  /* 2. melihat masa lalu */
  function masaLalu() { const a = mulaiDari(); return { a, jam, versi: a.t.versi, async pada(ms) { const id = a.t.pada(ms); if (id == null) return null; const t0 = performance.now(), h = await a.t.hitung(id); return { id, ke: a.t.versi.findIndex(v => v.id === id) + 1, ...h, ms: performance.now() - t0 }; }, folder: () => a.f.hitung() }; }
  /* 3. semua terhapus, lalu dikembalikan */
  function terhapus() {
    const a = mulaiDari(), sebelum = a.t.kini, cadangan = awal.cadangan; return {
      a, sebelum, async hapus() { const d = (await a.t.isi()).data; await a.t.catat({ ganti: d.map(x => x.file_path), cara: 'delete', jam: jam(21, 4) }); a.f.berkas.clear(); a.f.simpanan.clear(); },
      async kembali() { const t0 = performance.now(); await a.t.arahkan(sebelum, jam(21, 6)); return performance.now() - t0; },
      // cadangan folder diambil tadi pagi jam 8, jadi yang masuk sesudahnya tidak ikut
      async pulihkan() { const pagi = a.t.versi[0].id, d = (await a.t.isi(pagi)).data; for (const x of d) a.f.tulis(kotaDari(x.file_path) + '.parquet', await baris(a.t, x.file_path), JENIS); }, saldo: () => saldoSaya(a), total: async () => ({ lake: await a.t.hitung(), folder: await a.f.hitung() })
    };
  }
  /* 4. mencoba di cabang: biaya admin dipotong di sana, saldo aslinya tidak disentuh */
  function cabang() {
    const a = mulaiDari(); return { a, MINIMUM: 50000, async coba(potong) { if (!a.t.cabang.uji) await a.t.arahkan(a.t.kini, jam(19, 40), 'uji'); else await a.t.arahkan(a.t.kini, jam(19, 41), 'uji'); const d = (await a.t.isi()).data, baru = []; let kurang = 0, orang = 0; for (const x of d) { const r = await baris(a.t, x.file_path); r.forEach(y => { y.saldo -= BigInt(potong); if (y.saldo < BigInt(this.MINIMUM)) kurang++; }); orang += r.length; baru.push(await a.t.tulis(r, x.partition)); } await a.t.catat({ tambah: baru, ganti: d.map(x => x.file_path), cara: 'overwrite', cabang: 'uji', jam: jam(19, 42) }); return { utama: await a.t.hitung(), uji: await a.t.hitung(a.t.cabang.uji['snapshot-id']), kurang, orang }; },
      async gabung() { await a.t.arahkan(a.t.cabang.uji['snapshot-id'], jam(19, 50)); return a.t.hitung(); }, async salinFolder() { let b = 0; for (const x of a.f.berkas.values()) b += x.byteLength; return b; }, saldo: () => saldoSaya(a) };
  }
  /* 5. satu baris dibetulkan */
  function satuBaris() {
    const a = mulaiDari(), NO = 150123; return { a, NO, async lama() { return (await a.t.cari(NO)).baris; }, async betulkan(saldo) { const l = await this.lama(), dulu = new Set(a.t.berkas.keys()); await a.t.betulkan([{ ...l, saldo: BigInt(saldo) }], ['nomor'], { nomor: { $eq: BigInt(NO) } }, jam(20, 2)); const baru = [...a.t.berkas].filter(([p]) => !dulu.has(p) && p.includes('/data/')); const n = l.kota + '.parquet', r = await a.f.baca(n); r.find(x => Number(x.nomor) === NO).saldo = BigInt(saldo); const byte = a.f.tulis(n, r, JENIS); return { lake: { berkas: baru.length, byte: baru.reduce((s, [, b]) => s + b.byteLength, 0), baris: 1 }, folder: { berkas: 1, byte, baris: r.length }, hasil: (await this.lama()) }; } };
  }
  /* 6. kolom baru */
  function kolomBaru() {
    const a = mulaiDari(); return { a, async tambah() { const n = a.t.berkas.size, sebelum = [...a.t.berkas.keys()]; await a.t.tambahKolom('perangkat', 'string', jam(20, 15)); return { ditulisUlang: [...a.t.berkas.keys()].filter(p => !sebelum.includes(p) && p.includes('/data/')).length, catatan: a.t.berkas.size - n, kolom: a.t.skema.fields.map(f => f.name) }; },
      async setor(uang, perangkat) { const b = { nomor: 220002n, nama: orang.nama, kota: 'Jakarta', saldo: BigInt(uang), perangkat }; await a.t.catat({ tambah: [await a.t.tulis([b], { kota: 'Jakarta' })], jam: jam(20, 16) }); a.f.tulis('Setoran baru.parquet', [b], { ...JENIS, perangkat: 'STRING' }); const k = [...a.f.berkas.keys()].map(n => a.f.kolomnya(n).length); return { lama: (await a.t.cari(SAYA)).baris, baru: (await a.t.cari(220002)).baris, beda: [k.filter(x => x === 4).length, k.filter(x => x === 5).length], byte: [...a.f.berkas.values()].reduce((s, x) => s + x.byteLength, 0) }; } };
  }
  /* 7. satu data, banyak pembaca */
  function banyakAlat() { const a = mulaiDari(); return { a, async salinan() { const v = a.t.versi, h = []; for (const i of [0, 2]) h.push([pukul(v[i].jam), (await a.t.hitung(v[i].id)).total]); h.push(['sekarang', (await a.f.hitung()).total]); return h; }, hitung: () => a.t.hitung(), berkas: async () => (await a.t.isi()).data.map(d => [d.file_path, a.t.berkas.get(d.file_path)]) }; }
  return { siapkan, titip, bonus, masaLalu, terhapus, cabang, satuBaris, kolomBaru, banyakAlat, rp, ribu, kb, pukul, tunggu, SAYA, get orang() { return orang; }, get awal() { return awal; } };
})();
