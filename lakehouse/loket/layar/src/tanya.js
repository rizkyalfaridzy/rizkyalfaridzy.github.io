// Semua permintaan ke server lewat sini. Kalau waktunya habis, orangnya diantar login lagi.
export class Ditolak extends Error {
  constructor(kode, pesan) {
    super(pesan)
    this.kode = kode
  }
}

export async function tanya(alamat, isi) {
  const jawab = await fetch(alamat, isi === undefined
    ? { headers: { Accept: 'application/json' } }
    : { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(isi) })
  if (jawab.status === 401) {
    location.assign('/oauth2/start?rd=' + encodeURIComponent(location.pathname + location.hash))
    return new Promise(() => {})
  }
  const data = await jawab.json().catch(() => ({}))
  if (!jawab.ok) {
    const pesan = data.pesan ?? (Array.isArray(data.detail) ? 'Isiannya belum benar.' : 'Alatnya belum menjawab. Coba lagi sebentar.')
    throw new Ditolak(jawab.status, pesan)
  }
  return data
}

const bulat = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 0 })
const satu = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 1 })
export const angka = n => bulat.format(n ?? 0)
export const rupiah = n => (n < 0 ? '-' : '') + 'Rp' + bulat.format(Math.abs(n ?? 0))
export const ringkas = n => {
  const a = Math.abs(n ?? 0), t = n < 0 ? '-Rp' : 'Rp'
  return a >= 1e12 ? t + satu.format(a / 1e12) + ' triliun' : a >= 1e9 ? t + satu.format(a / 1e9) + ' miliar' : a >= 1e6 ? t + satu.format(a / 1e6) + ' juta' : t + bulat.format(a)
}
export const tanggalJam = t => t ? new Date(t).toLocaleString('id-ID', { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Jakarta' }) : '-'
