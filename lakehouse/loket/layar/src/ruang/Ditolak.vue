<script setup>
defineProps({ galat: { type: Error, required: true } })
</script>

<template>
  <section class="ditolak" role="alert">
    <h2>{{ galat.kode === 403 ? 'Anda tidak punya akses ke halaman ini.' : 'Belum bisa dibuka.' }}</h2>
    <p v-if="galat.kode !== 403">{{ galat.message }}</p>
    <p v-if="galat.kode === 403" class="redup">
      Yang menolak server, bukan cuma tampilannya. FastAPI memeriksa peran Anda dulu sebelum mengambil data apa pun.
      <a href="/oauth2/sign_out?rd=%2F">Masuk dengan akun lain</a>
    </p>
  </section>
</template>
