/*
 * mesin.js - mesin pembaca yang berbeda-beda untuk satu tabel yang sama.
 *
 * author: Rizky Alfaridzy
 */
const Mesin = (() => {
  // masing-masing membaca berkas tabelnya sendiri dari awal, tidak saling menyontek
  async function totalSaldo(t, lapor) {
    const hasil = [], ukur = async (nama, f) => { const a = performance.now(), v = await f(); hasil.push(v); lapor(nama, v, Math.max(1, Math.round(performance.now() - a))); };
    await ukur('SQL', async () => { const r = await t.tanyaTotal(); return r; });
    await ukur('Parquet', async () => { let n = 0; for (const d of (await t.isi()).data) for (const r of await Gudang.parquetReadObjects({ file: Gudang.potong(t.berkas.get(d.file_path)), compressors: Gudang.compressors, columns: ['saldo'] })) n += Number(r.saldo); return n; });
    if (window.Duck) await ukur('DuckDB', () => Duck.total(t));
    return hasil;
  }
  return { totalSaldo };
})();
