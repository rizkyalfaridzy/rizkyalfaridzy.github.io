<script setup>
defineProps({ h: { type: Object, required: true }, isi: { type: Function, required: true } })
</script>

<template>
  <div class="hasil" aria-live="polite">
    <p v-if="h.galat" class="salah">{{ h.galat }}</p>
    <template v-else>
      <p v-if="h.artinya" class="artinya">{{ h.artinya }}</p>
      <table v-if="h.baris.length">
        <thead><tr><th v-for="(k, j) in h.kolom" :key="k" :class="{ kanan: typeof h.baris[0][j] === 'number' }">{{ k }}</th></tr></thead>
        <tbody><tr v-for="(b, i) in h.baris" :key="i"><td v-for="(v, j) in b" :key="j" :class="{ kanan: typeof v === 'number' }">{{ isi(v) }}</td></tr></tbody>
      </table>
      <p class="redup">{{ h.ms }} milidetik<template v-if="h.terpotong">, ditampilkan 50 baris pertama</template></p>
    </template>
  </div>
</template>
