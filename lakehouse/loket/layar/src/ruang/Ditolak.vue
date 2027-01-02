<script setup>
defineProps({ galat: { type: Error, required: true } })
</script>

<template>
  <section class="ditolak" role="alert">
    <h2>{{ galat.kode === 403 ? 'Pintunya terkunci.' : 'Belum bisa dibuka.' }}</h2>
    <p>{{ galat.message }}</p>
    <p v-if="galat.kode === 403" class="redup">
      Yang menolak server, bukan halaman ini. Token dari Keycloak menyebut peran Anda, lalu FastAPI mencocokkannya sebelum bertanya ke database.
      <a href="/oauth2/sign_out?rd=%2F">Masuk dengan akun lain</a>
    </p>
  </section>
</template>
