<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { tanya } from '../tanya.js'

const props = defineProps({ orang: { type: Object, required: true } })
const alat = ref([])
let jam
const lihat = async () => { alat.value = await tanya('/api/alat').catch(() => alat.value) }
onMounted(() => { lihat(); jam = setInterval(lihat, 5000) })
onBeforeUnmount(() => clearInterval(jam))

const admin = props.orang.peran.includes('admin-data')
const LANGKAH = [
  ['Masuk sebagai budi, lalu buka Loket.', 'Klik "Ambil contoh nomor", lalu setor uang. Di sebelah kanan terlihat uangnya berpindah dari database sampai masuk laporan.'],
  ['Matikan satu alat.', 'Di terminal, ketik ./jalan.sh matikan kafka, lalu setor lagi. Uangnya tetap diterima, dan diteruskan begitu Anda mengetik ./jalan.sh hidupkan kafka.'],
  ['Masuk sebagai sari, lalu buka Loket.', 'Halamannya ditolak, karena Sari analis. Ia boleh membuka Total dan dashboard, tapi nama nasabahnya disamarkan.'],
  ['Masuk sebagai dewi, lalu buka Uji coba.', 'Hapus datanya, kembalikan lagi, atau tambah kolom baru. Semua SQL-nya benar-benar dijalankan Trino dan Spark.'],
  ['Ketik ./jalan.sh video di terminal, lalu buka Video sebagai sari.', 'AI menghitung pohon sawit dan orang yang antre dari dua video di NAS. Klik salah satu barisnya, videonya langsung lompat ke detik itu.']
]
</script>

<template>
  <div class="danau"><h1>Selamat datang, {{ orang.nama.split(' ')[0] }}.</h1><p>Semua alat di bawah ini asli dan sedang jalan. Anda bebas mencoba apa saja, karena semua datanya cuma contoh.</p></div>
  <section class="isi">
    <h2>Yang sedang jalan</h2>
    <p v-if="!alat.length" class="redup">Sedang memeriksa tiap alat.</p>
    <ul v-else class="alat">
      <li v-for="a in alat" :key="a.nama" :class="{ mati: !a.hidup }">
        <i :aria-label="a.hidup ? 'menyala' : 'mati'"></i>
        <b>{{ a.nama }}</b>
        <span>{{ a.keterangan }}</span>
        <a v-if="a.tautan && a.hidup" :href="a.tautan" target="_blank" rel="noopener">Buka</a>
      </li>
    </ul>
    <p v-if="!admin" class="redup">Flink, Spark, dan Trino cuma bisa dibuka admin data. Dengan akun lain, halamannya akan ditolak.</p>
    <h2>Yang bisa dicoba</h2>
    <ol class="urutan">
      <li v-for="([judul, isi], i) in LANGKAH" :key="i"><b>{{ judul }}</b><span>{{ isi }}</span></li>
    </ol>
  </section>
</template>
