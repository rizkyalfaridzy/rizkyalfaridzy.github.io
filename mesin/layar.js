/*
 * layar.js - layar asli tiap alat, dipotret dari versi lengkapnya waktu sedang jalan.
 *
 * author: Rizky Alfaridzy
 */
window.Layar = (() => {
  'use strict';
  const ISI = {
    flink: [['flink_pekerjaan', 'Pekerjaan yang sedang mengolah pembayaran. Tiap kotak satu langkah: baca, periksa, buang yang dobel, lalu tulis.'], ['flink_checkpoint', 'Posisi terakhirnya disimpan tiap sepuluh detik.']],
    spark: [['spark', 'Daftar pekerjaan Spark yang sudah selesai, misalnya mengambil berkas dari NAS dan merapikan tabel.']],
    airflow: [['airflow_tutup_buku', 'Tutup buku jalan tiap 15 menit, atau begitu ada berkas baru.'], ['airflow_daftar', 'Daftar semua jadwalnya.']],
    trino: [['trino', 'Setiap pertanyaan tercatat: siapa yang bertanya, berapa lama, dan berapa banyak data yang dibaca.']],
    clickhouse: [['superset_langsung', 'Dashboard ini mengambil datanya dari ClickHouse dan diperbarui tiap sepuluh detik.']],
    superset: [['superset_ringkasan', 'Ringkasan untuk direksi. Tampilannya sederhana, tapi rinciannya tetap bisa dibuka.']],
    loket: [['loket', 'Satu setoran diikuti dari loket sampai tersimpan di Iceberg.']],
    ml: [['superset_ramalan', 'Perkiraan uang tunai dibandingkan dengan yang benar-benar terjadi.'], ['mlflow_model', 'Semua versi model, dan mana yang sedang dipakai.']],
    video: [['video_kebun', 'Klik satu baris, lalu videonya terbuka di detik itu.'], ['video_antrean', 'Jumlah orang yang antre tiap menit, dihitung dari kamera di kantor cabang.']],
    asisten: [['tanya', 'Jawabannya disusun dari isi dashboard, lalu semua angkanya dicocokkan lagi dengan datanya.']],
    keycloak: [['keycloak', 'Satu halaman login untuk semua aplikasi.']],
    rbac: [['catatan', 'Catatan siapa mencari data siapa, dan jam berapa.']],
    iceberg: [['coba', 'Di sini tabelnya boleh dihapus, lalu dikembalikan. SQL-nya benar-benar dijalankan.']],
    jenkins: [['jenkins_1_tahap', 'Kode yang benar melewati semua pemeriksaan.'], ['jenkins_2_tahap', 'Rumus saldonya dibuat salah, dan berhenti di uji data.']]
  };
  const ukuran = { tanya: [1440, 1060], loket: [1440, 1100], coba: [1440, 1100], video_kebun: [1440, 995], video_antrean: [1440, 1100] };
  return {
    isi: ISI, ada: k => !!ISI[k],
    pasang(k, el) { el.innerHTML = ISI[k].map(([f, t]) => `<figure class="layarnya"><img src="gambar/layar/${f}.webp"${(([l, t]) => ` width="${l}" height="${t}"`)(ukuran[f] || [1440, 900])} alt="" loading="lazy"><figcaption>${t}</figcaption></figure>`).join(''); }
  };
})();
