<script setup>
import { nextTick, onMounted, ref } from 'vue'
import { tanya as minta } from '../tanya.js'

const CONTOH = ['Kota mana yang simpanannya paling besar?', 'Bagaimana uang masuk dan keluar kemarin?', 'Simpanan kita naik atau turun sebulan ini?', 'Orang lebih banyak menarik uang lewat apa?']
const model = ref(null), isian = ref(''), sibuk = ref(false), riwayat = ref([])
onMounted(async () => { model.value = await minta('/asisten-api/model').catch(() => ({ siap: false })) })

const KATA = { daftar: 'Melihat grafik apa saja yang boleh dibuka', pilih: 'Memilih grafik yang bisa menjawab', hitung: 'Mengambil datanya lewat MCP, lalu menghitungnya', buang: 'Ada angka yang tidak berasal dari data, jadi jawabannya dibuang' }

async function kirim(teks) {
  const t = (teks ?? isian.value).trim()
  if (!t || sibuk.value) return
  isian.value = ''
  sibuk.value = true
  riwayat.value.unshift({ tanya: t, langkah: [], jawab: null, galat: null, rinci: false })
  const r = riwayat.value[0]
  try {
    const jawab = await fetch('/asisten-api/tanya', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ tanya: t }) })
    if (!jawab.ok) throw new Error((await jawab.json().catch(() => ({}))).pesan ?? 'Asistennya belum menjawab.')
    const baca = jawab.body.pipeThrough(new TextDecoderStream()).getReader()
    let sisa = ''
    for (;;) {
      const { value, done } = await baca.read()
      if (done) break
      sisa += value
      const baris = sisa.split('\n')
      sisa = baris.pop()
      for (const b of baris.filter(Boolean)) {
        const l = JSON.parse(b)
        if (l.langkah === 'gagal') r.galat = l.pesan
        else if (l.langkah === 'jawab' || l.langkah === 'polos') r.jawab = l
        else r.langkah.push(l)
      }
      await nextTick()
    }
  } catch (e) { r.galat = e.message } finally { sibuk.value = false }
}
</script>

<template>
  <section class="isi tanya">
    <h1>Tanya isi dashboard</h1>
    <p class="redup">Tulis pertanyaan seperti bertanya ke teman kantor. Jawabannya diambil dari Superset dengan hak akses Anda, jadi yang tidak boleh Anda lihat tidak akan ikut terjawab.</p>
    <p v-if="model?.siap" class="redup">{{ model.luar ? `Yang menjawab ${model.nama}, lewat internet. Yang dikirim ke sana cuma pertanyaan Anda dan ringkasan angkanya.` : `Yang menjawab ${model.nama}, jalan di komputer ini sendiri, jadi datanya tidak dikirim ke mana-mana.` }}</p>
    <p v-if="!model" class="redup">Memeriksa apakah asistennya sudah menyala.</p>
    <p v-if="model && !model.siap" class="salah">Asistennya belum dinyalakan. Di terminal, ketik <code>./jalan.sh ai</code>, lalu muat ulang halaman ini. Pertama kali agak lama, karena mengambil modelnya dulu (4,6 GB).</p>
    <form @submit.prevent="kirim()"><label class="sembunyi" for="t">Pertanyaan</label><input id="t" v-model="isian" maxlength="300" placeholder="Tulis pertanyaan" autocomplete="off" :disabled="!model?.siap"><button class="utama" :disabled="sibuk || !model?.siap || !isian.trim()">Tanya</button></form>
    <p class="contoh"><button v-for="c in CONTOH" :key="c" type="button" :disabled="sibuk || !model?.siap" @click="kirim(c)">{{ c }}</button></p>

    <article v-for="(r, i) in riwayat" :key="riwayat.length - i">
      <h2>{{ r.tanya }}</h2>
      <p v-if="r.galat" class="salah">{{ r.galat }}</p>
      <template v-if="r.jawab">
        <p v-if="r.jawab.langkah === 'jawab'" class="jawaban">{{ r.jawab.isi }}</p>
        <template v-else><p class="jawaban">Jawabannya dua kali menyebut angka yang tidak ada di data, jadi yang ditampilkan cuma angka aslinya.</p><ul><li v-for="f in r.jawab.isi" :key="f">{{ f }}</li></ul></template>
        <p v-if="r.jawab.langkah === 'jawab'" class="redup cocok"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8.5l3.2 3.2L13 4.8" /></svg>Semua angkanya cocok dengan data. {{ String(r.jawab.detik).replace('.', ',') }} detik.</p>
      </template>
      <p v-else-if="!r.galat" class="redup" aria-live="polite">{{ KATA[r.langkah.at(-1)?.langkah] ?? 'Membuka Superset' }}{{ r.langkah.at(-1)?.langkah === 'hitung' ? '. Sekarang menulis jawabannya' : '' }}</p>
      <button v-if="r.langkah.length" type="button" class="tautkan" :aria-expanded="r.rinci" @click="r.rinci = !r.rinci">{{ r.rinci ? 'Tutup cara kerjanya' : 'Lihat cara kerjanya' }}</button>
      <ol v-if="r.rinci" class="kerjanya">
        <li v-for="(l, j) in r.langkah" :key="j"><b>{{ KATA[l.langkah] }}</b><small>{{ String(l.detik).replace('.', ',') }} detik</small>
          <ul v-if="Array.isArray(l.isi)"><li v-for="x in l.isi" :key="x">{{ x }}</li></ul><span v-else>{{ l.isi }}</span>
          <span v-if="l.asing">Yang tidak dikenal: {{ l.asing.join(', ') }}</span></li>
      </ol>
    </article>
  </section>
</template>
