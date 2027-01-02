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
  ['Masuk sebagai budi, lalu buka Loket.', 'Ambil contoh nomor, setor uang, dan lihat uangnya berjalan dari database sampai laporan.'],
  ['Matikan satu alat.', 'Di terminal, ketik docker compose stop kafka. Setor lagi: uangnya tetap diterima, lalu menyusul begitu Kafka dinyalakan.'],
  ['Masuk sebagai sari, lalu buka Loket.', 'Ditolak, karena perannya analis. Ia boleh membuka Total dan dashboard, tapi nama nasabah tampil sebagai bintang.'],
  ['Masuk sebagai dewi, lalu buka Ruang coba.', 'Hapus data, kembalikan ke versi lama, buat cabang, tambah kolom. Semuanya dikerjakan Trino dan Spark yang asli.']
]
</script>

<template>
  <div class="danau"><h1>Selamat datang, {{ orang.nama.split(' ')[0] }}.</h1><p>Semua alat di bawah ini asli dan sedang jalan di komputer yang Anda pinjam. Silakan dirusak.</p></div>
  <section class="isi">
    <h2>Alatnya</h2>
    <p v-if="!alat.length" class="redup">Menanyai tiap alat.</p>
    <ul v-else class="alat">
      <li v-for="a in alat" :key="a.nama" :class="{ mati: !a.hidup }">
        <i :aria-label="a.hidup ? 'menyala' : 'mati'"></i>
        <b>{{ a.nama }}</b>
        <span>{{ a.keterangan }}</span>
        <a v-if="a.tautan && a.hidup" :href="a.tautan" target="_blank" rel="noopener">Buka</a>
      </li>
    </ul>
    <p v-if="!admin" class="redup">Flink, Spark, dan Trino cuma terbuka untuk admin data. Coba saja dibuka.</p>
    <h2>Yang bisa dicoba</h2>
    <ol class="urutan">
      <li v-for="([judul, isi], i) in LANGKAH" :key="i"><b>{{ judul }}</b><span>{{ isi }}</span></li>
    </ol>
  </section>
</template>
