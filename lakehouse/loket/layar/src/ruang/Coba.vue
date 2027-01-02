<script setup>
import { onMounted, reactive, ref } from 'vue'
import { angka, tanya } from '../tanya.js'
import Ditolak from './Ditolak.vue'

const daftar = ref([]), galat = ref(null), pilih = ref(0), hasil = reactive({}), sibuk = ref('')
const sqlBebas = ref('SELECT kota, count(*) AS nasabah, sum(saldo) AS saldo\nFROM emas.saldo_nasabah\nGROUP BY kota\nORDER BY saldo DESC'), jawaban = ref(null)
onMounted(async () => { try { daftar.value = await tanya('/coba-api/percobaan') } catch (e) { galat.value = e } })

async function jalankan(p, i) {
  const k = p.kode + i
  sibuk.value = k
  try { hasil[k] = await tanya(`/coba-api/percobaan/${p.kode}/${i}`, {}) } catch (e) { hasil[k] = { galat: e.message } } finally { sibuk.value = '' }
}
async function bebas() {
  sibuk.value = 'bebas'
  try { jawaban.value = await tanya('/coba-api/sql', { sql: sqlBebas.value }) } catch (e) { jawaban.value = { galat: e.message } } finally { sibuk.value = '' }
}
// yang di dalam kurung kurawal diisi server waktu dijalankan. Sesudahnya yang ditampilkan SQL yang benar-benar dikirim
const PENGGANTI = { '{tadi}': "TIMESTAMP 'tiga menit yang lalu'", '{versi}': 'nomor versi sebelumnya', '{lokasi}': 'folder tabelnya' }
const sqlnya = (p, i) => hasil[p.kode + i]?.sql ?? p.langkah[i].sql.replace(/\{\w+\}/g, x => PENGGANTI[x] ?? x)
const isi = v => typeof v === 'number' ? angka(v) : v === null ? 'kosong' : String(v)
</script>

<template>
  <section class="isi">
    <Ditolak v-if="galat" :galat="galat" />
    <template v-else>
      <h1>Uji coba</h1>
      <p class="redup">Semua percobaan di sini memakai tabel salinan, jadi tidak apa-apa kalau datanya terhapus. Setiap tombol menjalankan SQL yang tertulis di atasnya.</p>
      <div class="coba">
        <div class="pilihan" role="tablist" aria-label="Percobaan">
          <button v-for="(p, i) in daftar" :key="p.kode" role="tab" :aria-selected="i === pilih" @click="pilih = i"><b>{{ p.judul }}</b><small>{{ p.istilah }}</small></button>
          <button role="tab" :aria-selected="pilih === -1" @click="pilih = -1"><b>Tulis SQL sendiri</b><small>Trino</small></button>
        </div>
        <div v-if="daftar[pilih]" :key="daftar[pilih].kode">
          <p class="cerita">{{ daftar[pilih].cerita }}</p>
          <ol class="langkah">
            <li v-for="(l, i) in daftar[pilih].langkah" :key="i">
              <div class="kepala"><h3>{{ l.judul }}</h3><span>{{ l.alat }}</span></div>
              <pre><code>{{ sqlnya(daftar[pilih], i) }}</code></pre>
              <button class="utama" :disabled="!!sibuk" @click="jalankan(daftar[pilih], i)">{{ sibuk === daftar[pilih].kode + i ? 'Sedang dikerjakan' : 'Jalankan' }}</button>
              <Hasil v-if="hasil[daftar[pilih].kode + i]" :h="hasil[daftar[pilih].kode + i]" :isi="isi" />
            </li>
          </ol>
        </div>
        <div v-else-if="pilih === -1">
          <p class="cerita">SQL di bawah dijalankan Trino dengan hak admin data. Coba juga <code>DROP TABLE emas.saldo_nasabah</code>. Perintah itu akan ditolak, karena tidak ada peran yang boleh menghapus tabel laporan.</p>
          <form class="bebas" @submit.prevent="bebas"><label class="sembunyi" for="sql">SQL</label><textarea id="sql" v-model="sqlBebas" rows="7" spellcheck="false"></textarea><button class="utama" :disabled="!!sibuk">{{ sibuk === 'bebas' ? 'Sedang dikerjakan' : 'Jalankan' }}</button></form>
          <Hasil v-if="jawaban" :h="jawaban" :isi="isi" />
        </div>
      </div>
    </template>
  </section>
</template>

<script>
import Hasil from './Hasil.vue'
export default { components: { Hasil } }
</script>
