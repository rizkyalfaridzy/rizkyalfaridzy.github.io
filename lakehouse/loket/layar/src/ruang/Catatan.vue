<script setup>
import { onMounted, ref } from 'vue'
import { tanya } from '../tanya.js'
import Ditolak from './Ditolak.vue'

const baris = ref(null), galat = ref(null)
onMounted(async () => { try { baris.value = await tanya('/api/catatan-akses') } catch (e) { galat.value = e } })
</script>

<template>
  <section class="isi">
    <Ditolak v-if="galat" :galat="galat" />
    <template v-else-if="baris">
      <h1>Siapa melihat apa</h1>
      <p class="redup">Setiap pencarian dicatat. Catatannya cuma bisa ditambah: database menolak kalau ada yang mengubah atau menghapusnya, termasuk aplikasinya sendiri.</p>
      <table>
        <thead><tr><th>Nomor</th><th>Waktu</th><th>Akun</th><th>Peran</th><th>Tindakan</th><th>Sasaran</th></tr></thead>
        <tbody><tr v-for="b in baris" :key="b.nomor"><td>{{ b.nomor }}</td><td>{{ b.waktu }}</td><td>{{ b.akun }}</td><td>{{ b.peran }}</td><td>{{ b.tindakan }}</td><td>{{ b.sasaran }}</td></tr></tbody>
      </table>
      <p v-if="!baris.length" class="redup">Belum ada catatan. Buka Loket sebagai budi, lalu kembali ke sini.</p>
    </template>
  </section>
</template>
