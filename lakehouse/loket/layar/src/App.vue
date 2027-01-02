<script setup>
import { computed, onMounted, ref, shallowRef } from 'vue'
import { tanya } from './tanya.js'
import Depan from './ruang/Depan.vue'
import Loket from './ruang/Loket.vue'
import Total from './ruang/Total.vue'
import Coba from './ruang/Coba.vue'
import Catatan from './ruang/Catatan.vue'
import Tanya from './ruang/Tanya.vue'
import Video from './ruang/Video.vue'

const RUANG = [
  { kode: 'depan', nama: 'Beranda', isi: Depan, untuk: null },
  { kode: 'loket', nama: 'Loket', isi: Loket, untuk: ['teller', 'admin-data'] },
  { kode: 'total', nama: 'Total', isi: Total, untuk: ['analis', 'admin-data'] },
  { kode: 'video', nama: 'Video', isi: Video, untuk: ['analis', 'admin-data'] },
  { kode: 'tanya', nama: 'Tanya AI', isi: Tanya, untuk: null },
  { kode: 'coba', nama: 'Uji coba', isi: Coba, untuk: ['admin-data'] },
  { kode: 'catatan', nama: 'Riwayat akses', isi: Catatan, untuk: ['admin-data'] }
]
const PERAN = { teller: 'teller', analis: 'analis', 'admin-data': 'admin data' }
const orang = shallowRef(null)
const kode = ref(location.hash.slice(1) || 'depan')
const ruang = computed(() => RUANG.find(r => r.kode === kode.value) ?? RUANG[0])
const punyaKunci = r => !r.untuk || r.untuk.some(p => orang.value?.peran.includes(p))

addEventListener('hashchange', () => { kode.value = location.hash.slice(1) || 'depan'; scrollTo(0, 0) })
onMounted(async () => { orang.value = await tanya('/api/saya') })
</script>

<template>
  <header class="atas">
    <a class="merek" href="#depan">Rumah data</a>
    <nav aria-label="Halaman">
      <a v-for="r in RUANG" :key="r.kode" :href="'#' + r.kode" :aria-current="r.kode === ruang.kode ? 'page' : null">
        {{ r.nama }}<svg v-if="orang && !punyaKunci(r)" viewBox="0 0 12 14" aria-label="terkunci"><path d="M3 6V4a3 3 0 0 1 6 0v2M1.5 6h9v7h-9z" /></svg>
      </a>
    </nav>
    <div v-if="orang" class="orang">
      <span>{{ orang.nama }}, {{ orang.peran.map(p => PERAN[p]).join(', ') }}</span>
      <a href="/oauth2/sign_out?rd=%2F">Ganti akun</a>
    </div>
  </header>
  <main v-if="orang">
    <component :is="ruang.isi" :key="ruang.kode" :orang="orang" :kunci="punyaKunci(ruang)" />
  </main>
</template>
