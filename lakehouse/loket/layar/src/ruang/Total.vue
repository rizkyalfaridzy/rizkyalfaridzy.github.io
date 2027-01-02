<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { angka, ringkas, rupiah, tanya } from '../tanya.js'
import Ditolak from './Ditolak.vue'

const data = ref(null), langsung = ref([]), galat = ref(null), pilih = ref(null)
let jam
onMounted(async () => {
  try { data.value = await tanya('/api/total') } catch (e) { galat.value = e; return }
  const lihat = async () => { langsung.value = await tanya('/api/langsung').catch(() => langsung.value) }
  lihat(); jam = setInterval(lihat, 3000)
})
onBeforeUnmount(() => clearInterval(jam))

const terbesar = computed(() => Math.max(1, ...(data.value?.kota ?? []).map(k => k.saldo)))
const puncak = computed(() => Math.max(1, ...langsung.value.flatMap(m => [m.masuk, m.keluar])))
const totalnya = computed(() => (data.value?.kota ?? []).reduce((n, k) => n + k.saldo, 0))
const L = 720, T = 190
const batang = computed(() => {
  const n = langsung.value.length, w = L / Math.max(n, 1)
  return langsung.value.map((m, i) => ({ ...m, x: i * w, w, a: m.masuk / puncak.value * (T - 30), b: m.keluar / puncak.value * (T - 30) }))
})
</script>

<template>
  <section class="isi">
    <Ditolak v-if="galat" :galat="galat" />
    <template v-else-if="data">
      <h1>Total simpanan {{ ringkas(totalnya) }}</h1>
      <p class="redup">Tutup buku terakhir dari Iceberg, dibaca lewat Trino sebagai pengguna analis.</p>
      <table class="kota">
        <thead><tr><th>Kota</th><th><span class="sembunyi">Perbandingan</span></th><th class="kanan">Saldo</th><th class="kanan">Masuk hari ini</th><th class="kanan">Keluar hari ini</th><th class="kanan">Nasabah</th></tr></thead>
        <tbody>
          <tr v-for="k in data.kota" :key="k.kota">
            <th scope="row">{{ k.kota }}</th>
            <td class="batang"><i :style="{ width: k.saldo / terbesar * 100 + '%' }"></i></td>
            <td class="kanan">{{ ringkas(k.saldo) }}</td><td class="kanan">{{ ringkas(k.masuk) }}</td><td class="kanan">{{ ringkas(k.keluar) }}</td><td class="kanan">{{ angka(k.nasabah) }}</td>
          </tr>
        </tbody>
      </table>

      <h2>Lima belas menit terakhir</h2>
      <p class="legenda"><span><i class="masuk"></i>Uang masuk</span><span><i class="keluar"></i>Uang keluar</span><span class="redup">langsung dari ClickHouse, diperbarui tiap 3 detik</span></p>
      <svg v-if="batang.length" class="menit" :viewBox="`0 0 ${L} ${T + 26}`" role="img" aria-label="Uang masuk dan keluar tiap menit">
        <line x1="0" :x2="L" :y1="T" :y2="T" />
        <g v-for="b in batang" :key="b.jam" @mouseenter="pilih = b" @mouseleave="pilih = null">
          <rect class="sasaran" :x="b.x" y="0" :width="b.w" :height="T" />
          <rect class="masuk" :x="b.x + b.w * .16" :y="T - b.a" :width="b.w * .31" :height="b.a" rx="2" />
          <rect class="keluar" :x="b.x + b.w * .53" :y="T - b.b" :width="b.w * .31" :height="b.b" rx="2" />
          <text :x="b.x + b.w / 2" :y="T + 18" text-anchor="middle">{{ b.jam }}</text>
        </g>
      </svg>
      <p class="sorot" aria-live="polite">{{ pilih ? `Pukul ${pilih.jam}: ${angka(pilih.transaksi)} transaksi, masuk ${rupiah(pilih.masuk)}, keluar ${rupiah(pilih.keluar)}` : 'Arahkan ke satu menit untuk melihat angkanya.' }}</p>
      <p><a class="kedua" href="/dasbor/" target="_blank" rel="noopener">Buka dashboard lengkap di Superset</a></p>
    </template>
  </section>
</template>
