<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { tanya } from '../tanya.js'
import Ditolak from './Ditolak.vue'

const pilih = ref('kebun'), kebun = ref(null), antrean = ref(null), galat = ref(null), sorot = ref(null), kini = ref(0), pemutar = ref(null)
async function buka(apa) {
  pilih.value = apa; sorot.value = null; galat.value = null; kini.value = 0
  const isi = apa === 'kebun' ? kebun : antrean
  if (!isi.value) try { isi.value = await tanya(`/api/${apa}`) } catch (e) { galat.value = e }
}
onMounted(() => buka('kebun'))

// dari satu baris di tabel, kembali ke detiknya di video
async function ke(detik, titik = null) {
  sorot.value = titik; await nextTick()
  const v = pemutar.value; v.pause(); v.currentTime = detik; v.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
}
const satu = n => n.toLocaleString('id-ID', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
const pukul = m => `${String(Math.floor(m / 60)).padStart(2, '0')}.${String(m % 60).padStart(2, '0')}`
const L = 900, T = 190
const puncak = computed(() => Math.max(1, ...(antrean.value?.menit ?? []).map(m => m.orang)) + 1)
const X = i => i / Math.max(1, antrean.value.menit.length - 1) * L
const luas = computed(() => antrean.value ? `M0 ${T}L${antrean.value.menit.map((m, i) => `${X(i).toFixed(1)} ${(T - m.orang / puncak.value * T).toFixed(1)}`).join('L')}L${L} ${T}Z` : '')
const sekarang = computed(() => { const m = antrean.value?.menit ?? []; let i = m.findIndex(x => x.detik > kini.value); i = i < 0 ? m.length - 1 : Math.max(0, i - 1); return m[i] && { ...m[i], x: X(i) } })
function tunjuk(e) { const r = e.currentTarget.getBoundingClientRect(), m = antrean.value.menit; ke(m[Math.round(Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)) * (m.length - 1))].detik + 0.02) }
</script>

<template>
  <section class="isi">
    <h1>Video</h1>
    <p class="redup">Videonya ada di NAS. Yang terlihat di dalamnya dicatat di tabel Iceberg, jadi setiap angkanya bisa dibuka lagi videonya.</p>
    <div class="pilih-video" role="tablist" aria-label="Pilih video">
      <button role="tab" :aria-selected="pilih === 'kebun'" @click="buka('kebun')">Kebun sawit</button>
      <button role="tab" :aria-selected="pilih === 'antrean'" @click="buka('antrean')">Antrean bank</button>
    </div>
    <Ditolak v-if="galat" :galat="galat" />
    <div v-else-if="pilih === 'kebun' ? kebun : antrean" :key="pilih" class="video">
      <div>
        <div class="pemutar">
          <video ref="pemutar" :src="`/api/video/${pilih}.mp4`" controls muted playsinline preload="metadata" @timeupdate="kini = $event.target.currentTime" @play="sorot = null"></video>
          <i v-if="sorot" :style="{ left: sorot.u * 100 + '%', top: sorot.v * 100 + '%' }"></i>
        </div>
        <template v-if="pilih === 'antrean'">
          <p class="sorot">{{ sekarang ? `Jam ${pukul(sekarang.menit)}, ${sekarang.orang} orang antre` : '' }}</p>
          <svg class="antri" :viewBox="`0 0 ${L} ${T + 42}`" role="img" aria-label="Jumlah orang yang antre sepanjang hari" @click="tunjuk">
            <path :d="luas" /><line v-if="sekarang" :x1="sekarang.x" :x2="sekarang.x" y1="0" :y2="T" />
            <text v-for="j in antrean.jam" :key="j.jam" :x="(j.jam * 60 - antrean.menit[0].menit) / antrean.menit.length * L + 2" :y="T + 34">{{ pukul(j.jam * 60) }}</text>
          </svg>
        </template>
      </div>
      <div v-if="pilih === 'kebun'">
        <h2>{{ kebun.terlihat }} dari {{ kebun.tercatat }} pohon terlihat.</h2>
        <p>{{ kebun.hilang.length }} titik tidak ada pohonnya. Klik untuk membuka videonya.</p>
        <table><thead><tr><th>Letak</th><th class="kanan">Detik</th></tr></thead><tbody>
          <tr v-for="h in kebun.hilang" :key="`${h.baris}-${h.nomor}`" :class="{ terbuka: h === sorot }"><td><button @click="ke(h.detik, h)">Baris {{ h.baris }}, pohon ke-{{ h.nomor }}</button></td><td class="kanan">{{ satu(h.detik) }}</td></tr>
        </tbody></table>
      </div>
      <div v-else>
        <h2>Ringkasan tiap jam</h2>
        <p>Klik jamnya untuk melihat waktu antreannya paling panjang.</p>
        <table><thead><tr><th>Jam</th><th class="kanan">Rata-rata</th><th class="kanan">Paling panjang</th></tr></thead><tbody>
          <tr v-for="j in antrean.jam" :key="j.jam"><td><button @click="ke(j.detik + 0.02)">{{ pukul(j.jam * 60) }}</button></td><td class="kanan">{{ satu(j.rata) }} orang</td><td class="kanan">{{ j.paling_panjang }} orang, jam {{ pukul(j.jam * 60 + j.menit) }}</td></tr>
        </tbody></table>
      </div>
    </div>
    <p v-else class="redup">Sedang mengambil datanya.</p>
  </section>
</template>
