<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { rupiah, tanggalJam, tanya } from '../tanya.js'
import Ditolak from './Ditolak.vue'

const TEMPAT = [
  ['postgres', 'PostgreSQL', 'catatan loket'],
  ['kafka', 'Kafka', 'antrean'],
  ['clickhouse', 'ClickHouse', 'untuk dashboard langsung'],
  ['iceberg', 'Iceberg', 'tersimpan di NAS'],
  ['laporan', 'Laporan', 'dihitung dbt']
]
const nomor = ref(''), data = ref(null), galat = ref(null), sibuk = ref(false)
const arah = ref('masuk'), nominal = ref(250000), keterangan = ref('Setor tunai di cabang')
const jejak = ref(null), pesan = ref('')
const sampaiMana = computed(() => jejak.value ? TEMPAT.filter(([k]) => jejak.value.tempat[k]).length : 0)
let jam

async function cari() {
  sibuk.value = true; pesan.value = ''; galat.value = null
  try { data.value = await tanya('/api/nasabah/' + encodeURIComponent(nomor.value.trim())) } catch (e) {
    data.value = null
    if (e.kode === 403) galat.value = e; else pesan.value = e.message
  } finally { sibuk.value = false }
}
async function contoh() {
  try { nomor.value = (await tanya('/api/contoh-nomor')).nomor; await cari() } catch (e) { galat.value = e }
}
async function ikuti(kode) {
  clearTimeout(jam)
  try { jejak.value = await tanya(`/api/pembayaran/${kode}/jejak`) } catch { /* alatnya sedang mati, dicoba lagi */ }
  if (sampaiMana.value < TEMPAT.length) jam = setTimeout(ikuti, sampaiMana.value < 4 ? 900 : 5000, kode)
}
async function bayar() {
  sibuk.value = true; pesan.value = ''; jejak.value = null
  try {
    const { id } = await tanya('/api/pembayaran', { nasabah: data.value.nomor, arah: arah.value, nominal: Number(nominal.value), keterangan: keterangan.value })
    await ikuti(id)
    setTimeout(async () => { data.value = await tanya('/api/nasabah/' + data.value.nomor).catch(() => data.value) }, 2500)
  } catch (e) { pesan.value = e.message } finally { sibuk.value = false }
}
// pintunya dicek waktu dibuka, jadi yang tidak berhak langsung tahu
onMounted(() => tanya('/api/contoh-nomor').catch(e => { if (e.kode === 403) galat.value = e }))
const ganti = a => { arah.value = a; keterangan.value = a === 'masuk' ? 'Setor tunai di cabang' : 'Tarik tunai di cabang' }
onBeforeUnmount(() => clearTimeout(jam))
</script>

<template>
  <section class="isi">
    <Ditolak v-if="galat" :galat="galat" />
    <template v-else>
      <h1>Loket</h1>
      <form class="cari" @submit.prevent="cari">
        <label for="nomor">Nomor nasabah</label>
        <input id="nomor" v-model="nomor" inputmode="numeric" maxlength="7" placeholder="1000123" autocomplete="off">
        <button class="utama" :disabled="sibuk || nomor.length !== 7">Cari</button>
        <button type="button" class="kedua" :disabled="sibuk" @click="contoh">Ambil contoh nomor</button>
      </form>
      <p v-if="pesan" class="salah" role="alert">{{ pesan }}</p>

      <div v-if="data" class="dua">
        <div>
          <h2>{{ data.nama }}</h2>
          <p class="redup">{{ data.kota }}, nomor {{ data.nomor }}</p>
          <p class="besar">{{ rupiah(data.saldo_sekarang) }}</p>
          <p class="redup">
            {{ rupiah(data.saldo) }} dari tutup buku {{ tanggalJam(data.sampai) }} (Iceberg),
            ditambah {{ data.sesudahnya.jumlah }} transaksi sesudahnya (ClickHouse).
          </p>
          <table>
            <thead><tr><th>Waktu</th><th>Keterangan</th><th class="kanan">Nominal</th></tr></thead>
            <tbody>
              <tr v-for="t in data.terakhir" :key="t.id">
                <td>{{ t.waktu }}</td><td>{{ t.keterangan }} <span class="redup">{{ t.kanal }}</span></td>
                <td class="kanan">{{ t.arah === 'masuk' ? '+' : '-' }}{{ rupiah(t.nominal) }}</td>
              </tr>
            </tbody>
          </table>
          <p v-if="!data.terakhir.length" class="redup">Belum ada transaksi dalam tujuh hari terakhir.</p>
        </div>

        <div>
          <form class="setor" @submit.prevent="bayar">
            <fieldset>
              <legend>Jenis</legend>
              <label><input type="radio" name="arah" :checked="arah === 'masuk'" @change="ganti('masuk')"><span>Setor</span></label>
              <label><input type="radio" name="arah" :checked="arah === 'keluar'" @change="ganti('keluar')"><span>Tarik</span></label>
            </fieldset>
            <label>Nominal<input v-model="nominal" type="number" min="1000" max="50000000" step="1000" required></label>
            <label>Keterangan<input v-model="keterangan" maxlength="60" required></label>
            <button class="utama" :disabled="sibuk">{{ arah === 'masuk' ? 'Setor' : 'Tarik' }} {{ rupiah(nominal) }}</button>
          </form>

          <div v-if="jejak" class="jejak" aria-live="polite">
            <h3>Perjalanan uangnya</h3>
            <ol>
              <li v-for="([k, nama, peran], i) in TEMPAT" :key="k" :class="{ sampai: jejak.tempat[k], tunggu: i === sampaiMana }">
                <b>{{ nama }}</b><small>{{ peran }}</small>
                <span v-if="jejak.tempat[k]"><time>{{ jejak.tempat[k].jam }}</time> {{ jejak.tempat[k].isi }}<code v-if="jejak.tempat[k].berkas">{{ jejak.tempat[k].berkas }}</code></span>
                <span v-else-if="i === sampaiMana" class="redup">{{ k === 'laporan' ? 'menunggu tutup buku berikutnya, tiap 15 menit' : k === 'iceberg' ? 'menunggu Flink mencatat, tiap 10 detik' : 'menunggu' }}</span>
              </li>
            </ol>
          </div>
        </div>
      </div>
    </template>
  </section>
</template>
