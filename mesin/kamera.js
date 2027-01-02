/*
 * kamera.js - dua video yang dibaca AI: kebun sawit dari drone, dan antrean bank dari kamera di sudut atas.
 * Hasilnya masuk ke tabel Iceberg di memori browser, lalu ditanya dengan SQL. Tiap barisnya bisa dibuka lagi videonya.
 *
 * Hasil yang tampil pertama dihitung lebih dulu dengan model yang sama. Kalau tombolnya ditekan, modelnya dijalankan di browser ini.
 *
 * author: Rizky Alfaridzy
 */
(() => {
  'use strict';
  const $ = s => document.querySelector(s), hemat = matchMedia('(prefers-reduced-motion: reduce)').matches, jepit = (x, a, b) => Math.min(b, Math.max(a, x));
  const bulat = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 0 }), satu = new Intl.NumberFormat('id-ID', { minimumFractionDigits: 1, maximumFractionDigits: 1 }), persen = x => (x === 1 ? '100' : satu.format(x * 100)) + '%';
  const nada = n => typeof Suara !== 'undefined' && Suara.bunyi(n), ORT = 'https://cdn.jsdelivr.net/npm/onnxruntime-web@1.31.1/dist/';
  const simpan = {}, muat = k => simpan[k] ??= fetch(`kamera/${k}.json`).then(r => r.json());

  /* ---------- panggung: video, gambar di atasnya, dan tombolnya ---------- */
  let sekarang = null;
  function panggung(el, { video, sampul, lama, gambar, tulis }) {
    // di layar kecil dipakai video yang lebih ringan
    const sumber = innerWidth < 900 ? video.replace('.mp4', '-kecil.mp4') : `video/${video}`;
    el.innerHTML = `<div class="panggung"><div class="bidik"><video src="kamera/${sumber}" poster="kamera/${sampul}" width="1280" height="720" muted playsinline preload="none"></video><canvas width="1280" height="720"></canvas></div><div class="papan" aria-live="off"><span></span><b></b></div></div>
      <div class="periksa" hidden></div><div class="putar"><button type="button" class="gelapkan" data-a="putar">Putar</button><input type="range" min="0" max="${lama}" step="0.01" value="0" aria-label="Geser videonya"><output></output></div>`;
    const v = el.querySelector('video'), c = el.querySelector('canvas'), x = c.getContext('2d'), geser = el.querySelector('input'), tombol = el.querySelector('[data-a=putar]'), bidik = el.querySelector('.bidik'), P = { v, c, x, hidup: true, otomatis: !hemat };
    const papan = el.querySelectorAll('.papan span,.papan b'), ket = el.querySelector('output'); let terakhir = -1;
    P.lukis = () => { const t = v.currentTime; x.clearRect(0, 0, c.width, c.height); gambar(x, t, c.width, c.height, c.width / (c.clientWidth || c.width)); const [a, b] = tulis(t); papan[0].textContent = P.memuat ? 'memuat videonya' : a; papan[1].textContent = b; papan[1].hidden = !!P.memuat; ket.textContent = a; if (document.activeElement !== geser || !geser.matches(':active')) geser.value = t; };
    const jalan = () => { if (!P.hidup) return; if (v.currentTime !== terakhir || P.perlu) { terakhir = v.currentTime; P.perlu = false; P.lukis(); } requestAnimationFrame(jalan); };
    P.dekat = (u, w, kali = 2.3) => { bidik.style.transform = u == null ? '' : `scale(${kali}) translate(${jepit(50 - u * 100, -50 + 50 / kali, 50 - 50 / kali)}%,${jepit(50 - w * 100, -50 + 50 / kali, 50 - 50 / kali)}%)`; };
    const tunggu = n => new Promise(r => v.addEventListener(n, r, { once: true }));
    P.ke = async (t, diam = true) => {
      if (diam) v.pause(); const lambat = setTimeout(() => { P.memuat = P.perlu = true; }, 300);
      // yang sedang diunduh tidak dimulai dari awal lagi
      if (v.readyState < 1) { const ada = tunggu('loadedmetadata'); if (v.networkState !== 2) { v.preload = 'auto'; v.load(); } await ada; }
      const siap = tunggu('seeked'); v.currentTime = jepit(t, 0, lama - .02); await siap; clearTimeout(lambat); P.memuat = false; P.perlu = true;
    };
    P.main = () => { P.dekat(); if (v.currentTime > lama - .1) v.currentTime = 0; return v.play().catch(() => {}); };
    tombol.onclick = () => { P.otomatis = false; v.paused ? P.main() : v.pause(); };
    v.onplay = () => { tombol.textContent = 'Jeda'; P.dekat(); }; v.onpause = () => { tombol.textContent = v.currentTime > lama - .1 ? 'Putar lagi' : 'Putar'; };
    geser.oninput = () => { P.otomatis = false; P.dekat(); P.ke(+geser.value); };
    // jalan sendiri begitu terlihat, berhenti kalau sudah lewat
    P.mata = new IntersectionObserver(([e]) => { if (!P.hidup || P.sibuk) return; if (e.isIntersecting && P.otomatis && v.paused && v.currentTime < lama - .1) P.main(); else if (!e.isIntersecting && !v.paused) v.pause(); }, { threshold: .55 }); P.mata.observe(el.querySelector('.panggung'));
    P.tutup = () => { P.hidup = false; P.mata.disconnect(); v.pause(); v.removeAttribute('src'); v.load(); };
    requestAnimationFrame(jalan); P.perlu = true; return P;
  }

  /* ---------- modelnya, dijalankan di browser ---------- */
  let ort = null; const sesi = {};
  async function siapkan(nama, kabar) {
    if (!ort) { kabar('Mengunduh ONNX Runtime'); ort = await import(ORT + 'ort.wasm.min.mjs'); ort.env.wasm.wasmPaths = ORT; ort.env.wasm.numThreads = self.crossOriginIsolated ? Math.min(4, navigator.hardwareConcurrency || 1) : 1; }
    if (!sesi[nama]) { kabar('Mengunduh modelnya'); sesi[nama] = await ort.InferenceSession.create(`kamera/${nama}.onnx`, { executionProviders: ['wasm'] }); }
    return sesi[nama];
  }
  // satu gambar dari video jadi daftar benda: letak, besar, dan seberapa yakin
  const lembar = document.createElement('canvas'), kuas = lembar.getContext('2d', { willReadFrequently: true });
  async function cari(s, v, L, T, batas) {
    if (lembar.width !== L || lembar.height !== T) { lembar.width = L; lembar.height = T; } kuas.drawImage(v, 0, 0, L, T); const d = kuas.getImageData(0, 0, L, T).data, n = L * T, a = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { a[i] = d[i * 4] / 255; a[n + i] = d[i * 4 + 1] / 255; a[2 * n + i] = d[i * 4 + 2] / 255; }
    const o = (await s.run({ gambar: new ort.Tensor('float32', a, [1, 3, T, L]) }))[s.outputNames[0]].data, hasil = []; for (let i = 0; i < o.length; i += 4) if (o[i + 3] >= batas) hasil.push([o[i] / L, o[i + 1] / T, o[i + 2] / L, o[i + 3]]); return hasil;
  }
  // memproses videonya dari awal sampai akhir, sambil ditampilkan
  async function jalankan(P, D, detik, tiap, kabar) {
    P.sibuk = true; P.otomatis = false; P.v.pause(); P.dekat(); const s = await siapkan(D.model, kabar), hasil = []; let hitung = 0;
    for (let i = 0; i < detik.length; i++) { await P.ke(detik[i]); const t0 = performance.now(); hasil.push(await cari(s, P.v, D.ukuran[0], D.ukuran[1], D.batas)); hitung += performance.now() - t0; tiap(i, hasil); P.perlu = true; kabar(`Membaca gambar ke-${i + 1} dari ${detik.length}`, (i + 1) / detik.length); await new Promise(r => setTimeout(r)); }
    P.sibuk = false; return { hasil, ms: hitung };
  }
  const tombolModel = `<div class="jalankan"><button type="button" class="kedua" id="ai-jalan">Jalankan AI-nya di browser ini</button><p id="ai-kabar" aria-live="polite"></p><i id="ai-maju" hidden><u></u></i></div>`;
  const kabari = (t, maju) => { $('#ai-kabar').textContent = t; $('#ai-maju').hidden = maju == null; if (maju != null) $('#ai-maju u').style.width = maju * 100 + '%'; };
  const galat = e => { console.error(e); kabari('Modelnya belum bisa dijalankan di browser ini. Hasil yang tampil dihitung lebih dulu dengan model yang sama.'); };
  const sql = t => `<pre class="tanya-sql">${t.replace(/\b(SELECT|FROM|LEFT JOIN|USING|WHERE|IS NULL|GROUP BY|ORDER BY|AS|ON|AND)\b/g, '<u>$1</u>')}</pre>`;

  /* ---------- kebun sawit ---------- */
  async function kebun(el) {
    const D = await muat('kebun'), N = D.tanam.length, langkah = D.tiap, jarak = 3.3; let titik, versi = 0, tabel, jawab = {}, P;
    const di = t => { const a = jepit(t / langkah, 0, D.terbang.length - 1), i = Math.min(Math.floor(a), D.terbang.length - 2), f = a - i, p = D.terbang[i], q = D.terbang[i + 1]; return { x: p.x + (q.x - p.x) * f, y: p.y + (q.y - p.y) * f, h: p.tinggi + (q.tinggi - p.tinggi) * f, r: p.putaran + (q.putaran - p.putaran) * f }; };
    const keLayar = (p, x, y) => { const W = (p.h - D.tajuk) / D.lensa, c = Math.cos(p.r), s = Math.sin(p.r), a = x - p.x, b = y - p.y; return [.5 + (a * c + b * s) / W, .5 - (b * c - a * s) / W * 16 / 9, W]; };
    const keTanah = (p, u, v) => { const W = (p.h - D.tajuk) / D.lensa, c = Math.cos(p.r), s = Math.sin(p.r), a = (u - .5) * W, b = (.5 - v) * W * 9 / 16; return [p.x + a * c - b * s, p.y + a * s + b * c]; };
    // tiap titik tanam: kapan dia lewat di depan kamera, dan berapa kali modelnya melihat pohon di situ
    function cocokkan(hasil) {
      const T = D.tanam.map(t => ({ ...t, lihat: 0, lewat: 0, sejak: null, habis: 0, detik: 0, tengah: 9 }));
      hasil.forEach((h, i) => {
        const t = i * langkah, p = di(t), ketemu = new Set();
        for (const [u, v] of h) { const [x, y] = keTanah(p, u, v); let k = -1, d = jarak; T.forEach((o, j) => { const e = Math.hypot(o.x - x, o.y - y); if (e < d) { d = e; k = j; } }); if (k >= 0) ketemu.add(k); }
        T.forEach((o, j) => { const [u, v] = keLayar(p, o.x, o.y); if (u < .05 || u > .95 || v < .03 || v > .97) return; o.lewat++; o.habis = t; if (Math.abs(u - .5) < o.tengah) { o.tengah = Math.abs(u - .5); o.detik = t; } if (ketemu.has(j)) { o.lihat++; if (o.lihat < 3) o.sejak = t; } });
      });
      T.forEach(o => { o.ada = o.lihat >= Math.max(1, o.lewat * .35); }); return T;
    }
    const nomor = o => `Baris ${o.baris}, pohon ke-${o.nomor}`, hilang = () => titik.filter(o => !o.ada).sort((a, b) => a.detik - b.detik);
    el.innerHTML = `<div class="tonton"><div class="judulnya"><h3>Satu hektare ini seharusnya berisi ${N} pohon.</h3><p class="antar">Drone lewat di atasnya selama ${D.detik} detik. AI mencari tajuk pohon di tiap gambar, lalu mencocokkannya dengan catatan tanam.</p></div>
      <div class="tontonan"><div id="layar-kebun"></div><div class="petak-tanam" id="petak" role="img" aria-label="Peta ${N} titik tanam"></div><p class="petunjuk"><span><i class="ada"></i>pohonnya terlihat</span><span><i class="hilang"></i>tidak ada pohonnya</span></p></div>
      <div class="caranya"><h4>Begini cara menemukannya</h4><p class="antar">Hasil dari video dan catatan tanam ada di tabel Iceberg, jadi cukup digabung dengan satu SQL.</p>${sql('SELECT t.baris, t.nomor\nFROM kebun.tanam t LEFT JOIN kamera.pohon p USING (baris, nomor)\nWHERE p.detik IS NULL')}<p class="ket-sql" id="ket-sql"></p></div>
      <div class="isinya"><p class="putusan" id="temuan" aria-live="polite"></p><div class="lima"><h4>Yang perlu diperiksa</h4><ol id="hilang"></ol></div>${tombolModel}<div id="rapor-kebun"></div></div></div>`;
    const petak = $('#petak'); petak.innerHTML = [1, 2, 3, 4].map(b => `<div>${D.tanam.filter(t => t.baris === b).sort((a, c) => a.nomor - c.nomor).map(t => `<i data-k="${t.baris}-${t.nomor}"></i>`).join('')}</div>`).join('');
    const bulatan = Object.fromEntries([...petak.querySelectorAll('i')].map(i => [i.dataset.k, i])), kunci = o => `${o.baris}-${o.nomor}`; let sorot = null, batasBaca = Infinity;
    const sudah = (o, t) => o.ada && o.sejak != null && o.sejak <= t, lewat = (o, t) => !o.ada && o.detik + 1 <= t;
    P = panggung($('#layar-kebun'), { video: D.video, sampul: D.sampul, lama: D.detik, tulis: t => [`detik ${satu.format(t)}`, `${titik.filter(o => sudah(o, t)).length} pohon`],
      gambar(x, t, W, H, k) {
        const p = di(t), tebal = 1.6 * k; x.lineWidth = tebal; x.font = `600 ${Math.min(34, 14 * k)}px Mona, sans-serif`; x.textAlign = 'center';
        for (const o of titik) {
          const [u, v, lebar] = keLayar(p, o.x, o.y); if (u < -.06 || u > 1.06) continue; const a = u * W, b = v * H, r = 3.75 / lebar * W;
          if (sudah(o, t)) { x.strokeStyle = 'rgba(255,182,92,.95)'; x.beginPath(); x.arc(a, b, r, 0, 7); x.stroke(); x.fillStyle = '#ffb65c'; x.beginPath(); x.arc(a, b, 2.4 * k, 0, 7); x.fill(); }
          else if ((lewat(o, t) || o === sorot) && t <= batasBaca) { x.strokeStyle = '#ff6a55'; x.lineWidth = tebal * 1.6; x.setLineDash([7 * k, 5 * k]); x.beginPath(); x.arc(a, b, r, 0, 7); x.stroke(); x.setLineDash([]); x.lineWidth = tebal; if (o !== sorot) { x.fillStyle = '#fff'; x.fillText('tidak ada', a, b + 4 * k); } }
        }
        for (const o of titik) { const k = bulatan[kunci(o)], c = sudah(o, t) ? 'ada' : lewat(o, t) ? 'hilang' : ''; if (k.className !== c) k.className = c; }
      } });
    function daftar() {
      const h = hilang(), sisa = h.filter(o => !jawab[kunci(o)]).length, mati = h.filter(o => jawab[kunci(o)] === 'pohon mati').length;
      $('#temuan').innerHTML = `<b>AI melihat ${titik.length - h.length} pohon, jadi ada ${h.length} yang hilang.</b> ${sisa ? 'Klik salah satunya untuk membuka videonya.' : `${h.length} bibit dibutuhkan${mati ? `, dan ${mati} pohon mati harus ditebang dulu` : ''}. Jawaban Anda tersimpan sebagai versi ke-${versi} tabelnya.`}`;
      $('#hilang').innerHTML = h.map(o => `<li class="${o === sorot ? 'terbuka' : ''}"><button type="button" data-k="${kunci(o)}" aria-pressed="${o === sorot}"><span>detik ${satu.format(o.detik)}</span><em>${nomor(o)}</em><b>${jawab[kunci(o)] || ''}</b></button></li>`).join('');
      const q = $('#layar-kebun .periksa'); q.hidden = !sorot; if (sorot) q.innerHTML = `<p><b>${nomor(sorot)}.</b> Apa yang Anda lihat di lingkaran merah?</p><div><button type="button" class="kedua" data-j="tanah kosong">Tanah kosong</button><button type="button" class="kedua" data-j="pohon mati">Pohon mati</button></div><small>${h.length - sisa} dari ${h.length} sudah diperiksa</small>`;
    }
    async function periksa(o) { P.otomatis = false; sorot = o; daftar(); await P.ke(o.detik); if (sorot !== o) return; const [u, v] = keLayar(di(P.v.currentTime), o.x, o.y); P.dekat(u, v); }
    $('#hilang').onclick = e => { const b = e.target.closest('button'); if (!b || P.sibuk) return; nada('detik'); if (innerWidth < 900) $('#layar-kebun').scrollIntoView({ block: 'start', behavior: hemat ? 'auto' : 'smooth' }); periksa(titik.find(o => kunci(o) === b.dataset.k)); };
    // sesudah dijawab, langsung lompat ke titik berikutnya yang belum diperiksa
    $('#layar-kebun .periksa').onclick = async e => {
      const b = e.target.closest('button'); if (!b) return; const o = sorot, h = hilang(), i = h.indexOf(o); jawab[kunci(o)] = b.dataset.j; nada('saklar'); await catatJawaban(o, b.dataset.j);
      const n = [...h.slice(i + 1), ...h.slice(0, i)].find(x => !jawab[kunci(x)]); if (n) return periksa(n); sorot = null; P.dekat(); P.perlu = true; daftar(); nada('nyala');
    };
    // dua tabel Iceberg di memori: catatan tanam, dan yang dilihat AI
    async function simpanHasil() {
      const { Tabel, tanyaBersama } = Gudang, tanam = await Tabel.buat('mem://kebun/tanam', [['baris', 'int'], ['nomor', 'int'], ['x', 'double'], ['y', 'double']]), pohon = await Tabel.buat('mem://kamera/pohon', [['baris', 'int'], ['nomor', 'int'], ['detik', 'double'], ['video', 'string']]);
      await tanam.catat({ tambah: [await tanam.tulis(D.tanam.map(({ baris, nomor, x, y }) => ({ baris, nomor, x, y })))] }); await pohon.catat({ tambah: [await pohon.tulis(titik.filter(o => o.ada).map(o => ({ baris: o.baris, nomor: o.nomor, detik: o.detik, video: D.video })))] });
      const t0 = performance.now(), h = await tanyaBersama('SELECT t.baris, t.nomor FROM kebun.tanam t LEFT JOIN kamera.pohon p USING (baris, nomor) WHERE p.detik IS NULL', { 'kebun.tanam': tanam, 'kamera.pohon': pohon });
      $('#ket-sql').textContent = `${h.length} baris, dijawab dalam ${Math.max(1, Math.round(performance.now() - t0))} ms. Yang disimpan nomor pohon, detik, dan nama videonya. Videonya sendiri tetap di tempatnya.`;
      tabel = await Tabel.buat('mem://kebun/periksa', [['baris', 'int'], ['nomor', 'int'], ['keadaan', 'string']]); versi = 0;
    }
    async function catatJawaban(o, keadaan) { const r = { baris: o.baris, nomor: o.nomor, keadaan }; if (versi) await tabel.betulkan([r], ['baris', 'nomor']); else await tabel.catat({ tambah: [await tabel.tulis([r])] }); versi = tabel.versi.length; }
    const R = D.nilai; $('#rapor-kebun').innerHTML = `<div class="rapor"><h4>Seteliti apa modelnya?</h4><div class="kita"><span>Pohon yang ketemu</span><i style="width:${R.dapat * 100}%"></i><b>${persen(R.dapat)}</b></div><div class="kita"><span>Yang ditunjuk memang pohon</span><i style="width:${R.tepat * 100}%"></i><b>${persen(R.tepat)}</b></div><p>Diuji di ${bulat.format(R.benar + R.luput)} pohon dari ${R.kumpulan_ujian} kebun yang belum pernah dilihatnya. Modelnya dilatih dengan ${bulat.format(R.gambar_latihan)} gambar, dan ukurannya cuma ${satu.format(R.byte / 1e6)} MB. Semua gambarnya dibuat dengan Blender, jadi lebih mudah dikenali daripada foto asli. Untuk kebun sungguhan, modelnya harus dilatih lagi dan angkanya pasti lebih rendah.</p></div>`;
    titik = cocokkan(D.hasil.map(h => { const a = []; for (let i = 0; i < h.length; i += 2) a.push([h[i] / 1e4, h[i + 1] / 1e4]); return a; })); daftar(); P.perlu = true; simpanHasil().catch(e => console.error(e));
    $('#ai-jalan').onclick = async () => {
      const b = $('#ai-jalan'); b.disabled = true; sorot = null; jawab = {}; const lama = titik;
      try { const { hasil, ms } = await jalankan(P, D, Array.from({ length: D.hasil.length }, (_, i) => Math.min(i * langkah, D.detik - .03)), (i, h) => { batasBaca = i * langkah; titik = cocokkan(h); titik.forEach((o, j) => { o.detik = lama[j].detik; }); daftarSementara(); }, kabari); batasBaca = Infinity; titik = cocokkan(hasil); await simpanHasil(); daftar(); P.perlu = true; kabari(`Selesai. Browser Anda membaca ${hasil.length} gambar dalam ${satu.format(ms / 1000)} detik dan menemukan ${titik.filter(o => o.ada).length} pohon.`); nada('nyala'); } catch (e) { batasBaca = Infinity; P.sibuk = false; titik = lama; daftar(); galat(e); }
      b.disabled = false; b.textContent = 'Jalankan sekali lagi';
    };
    const daftarSementara = () => { $('#temuan').innerHTML = `<b>Sejauh ini ${titik.filter(o => o.sejak != null).length} pohon.</b>`; $('#hilang').innerHTML = ''; };
    return P;
  }

  /* ---------- antrean bank ---------- */
  const jamDari = m => `${String(Math.floor(m / 60)).padStart(2, '0')}.${String(Math.floor(m) % 60).padStart(2, '0')}`;
  async function antrean(el) {
    const D = await muat('antrean'), M = D.orang.length, B = D.buka, FPS = D.fps, LAYAN = D.layanan, W = 900, H = 250, kiri = 34, dasar = H - 30; let orang, P, tabel, teller = [10, 12], dua = new Set();
    const isi = D.hasil.map(h => { const a = []; for (let i = 0; i < h.length; i += 3) a.push([h[i] / 1e4, h[i + 1] / 1e4, h[i + 2]]); return a; }); let kepala = isi; orang = D.orang.slice();
    // letak kepala di gambar jadi letak berdiri di lantai, supaya bisa diketahui ada di jalur antrean atau tidak
    const K = D.kamera.matriks, f = D.kamera.lensa / 36, diJalur = (u, v) => { const a = (u - .5) / f, b = (.5 - v) * 9 / 16 / f, dx = K[0] * a + K[1] * b - K[2], dy = K[4] * a + K[5] * b - K[6], dz = K[8] * a + K[9] * b - K[10], s = (1.63 - K[11]) / dz, x = K[3] + dx * s, y = K[7] + dy * s; return x > D.daerah[0][0] && x < D.daerah[1][0] && y > D.daerah[0][1] && y < D.daerah[2][1]; };
    const skala = Math.max(...D.orang) + 2, X = m => kiri + m / M * (W - kiri), Y = n => dasar - n / skala * (dasar - 12);
    // hitungan tiap menit dihaluskan dulu, lalu naik turunnya dipakai apa adanya. Selama teller 3 buka, antreannya berkurang lebih cepat
    const halus = q => q.map((_, m) => { const d = q.slice(Math.max(0, m - 3), m + 4); return d.reduce((a, b) => a + b, 0) / d.length; });
    function andai(a, b) { const s = halus(orang), q = [s[0]]; for (let m = 1; m < M; m++) { const jam = (B + m) / 60; q.push(jepit(q[m - 1] + s[m] - s[m - 1] - (jam >= a && jam < b ? 1 / LAYAN : 0), 0, s[m])); } return q.map((x, m) => jepit(x + orang[m] - s[m], 0, orang[m])); }
    const tunggu = (q, a = 0, b = 0) => { let s = 0, n = 0; q.forEach((x, m) => { const jam = (B + m) / 60, t = jam >= a && jam < b ? 3 : 2; s += x * LAYAN / t; n++; }); return s / n; };
    const garis = (q, tutup) => `M${q.map((n, m) => `${X(m).toFixed(1)} ${Y(n).toFixed(1)}`).join('L')}${tutup ? `L${X(M - 1)} ${dasar}L${X(0)} ${dasar}Z` : ''}`;
    el.innerHTML = `<div class="tonton"><div class="judulnya"><h3>Jam berapa teller perlu ditambah?</h3><p class="antar">Satu hari di kantor cabang dipadatkan jadi ${Math.round(M / FPS)} detik. AI menghitung kepala di jalur antrean. Yang duduk, yang sedang dilayani, dan petugasnya tidak ikut dihitung.</p></div>
      <div class="tontonan"><div id="layar-antrean"></div>
        <svg class="grafik antri" id="grafik-antrean" viewBox="0 0 ${W} ${H}" role="img" aria-label="Jumlah orang yang antre dari jam 08.00 sampai 15.00">${[0, 5, 10, 15].filter(n => n < skala).map(n => `<line x1="${kiri}" x2="${W}" y1="${Y(n)}" y2="${Y(n)}"/><text x="${kiri - 8}" y="${Y(n) + 5}" text-anchor="end">${n}</text>`).join('')}${[8, 9, 10, 11, 12, 13, 14].map(j => `<text x="${X(j * 60 - B) + 2}" y="${H - 8}">${jamDari(j * 60)}</text>`).join('')}<rect class="tambahan" id="jam-tambahan" y="12" height="${dasar - 12}"/><path class="luas" id="g-asli"/><path class="andai" id="g-andai"/><line class="penunjuk" id="g-kini" y1="6" y2="${dasar}"/></svg>
        <p class="petunjuk"><span><i class="asli"></i>orang yang antre, dihitung AI</span><span><i class="garis"></i>kalau teller 3 ikut dibuka</span></p></div>
      <div class="caranya"><h4>Ringkasan tiap jam</h4><p class="antar">Klik jamnya untuk melihat videonya waktu antreannya paling panjang.</p>${sql('SELECT jam, avg(orang) AS rata, max(orang) AS paling_panjang\nFROM kamera.antrean\nGROUP BY jam ORDER BY jam')}<div class="tabel jam-jaman"><table><thead><tr><th>Jam</th><th class="kanan">Rata-rata</th><th class="kanan">Paling panjang</th><th class="kanan">Perkiraan menunggu</th></tr></thead><tbody id="tiap-jam"></tbody></table></div></div>
      <div class="isinya"><p class="putusan" id="puncak"></p>
        <div class="teller"><h4>Coba buka teller 3</h4><div><label for="t-dari">Dari jam</label><output id="o-dari"></output><input id="t-dari" type="range" min="8" max="14.5" step="0.5" value="10"></div><div><label for="t-sampai">Sampai jam</label><output id="o-sampai"></output><input id="t-sampai" type="range" min="8.5" max="15" step="0.5" value="12"></div><dl id="akibat" aria-live="polite"></dl></div>${tombolModel}<div id="rapor-antrean"></div></div></div>`;
    const menit = t => jepit(Math.floor(t * FPS + .001), 0, M - 1);
    P = panggung($('#layar-antrean'), { video: D.video, sampul: D.sampul, lama: M / FPS, tulis: t => [`jam ${jamDari(B + menit(t))}`, `${orang[menit(t)] ?? 0} orang antre`],
      gambar(x, t, w, h, k) {
        const m = menit(t), s = D.daerah_gambar; x.fillStyle = 'rgba(255,182,92,.10)'; x.strokeStyle = 'rgba(255,182,92,.75)'; x.lineWidth = 1.6 * k; x.beginPath(); s.forEach(([a, b], i) => { x[i ? 'lineTo' : 'moveTo'](a / 1280 * w, b / 720 * h); }); x.closePath(); x.fill(); x.stroke();
        for (const [u, v, antri] of kepala[m] || []) { x.beginPath(); x.arc(u * w, v * h, antri ? 7 * k : 2.6 * k, 0, 7); if (antri) { x.strokeStyle = '#ffb65c'; x.lineWidth = 2.2 * k; x.stroke(); } else { x.fillStyle = 'rgba(255,255,255,.75)'; x.fill(); } }
        $('#g-kini').setAttribute('x1', X(m)); $('#g-kini').setAttribute('x2', X(m));
      } });
    function tampil() {
      const q = andai(teller[0], teller[1]), puncak = orang.indexOf(Math.max(...orang)), a = Math.max(...orang), b = Math.round(Math.max(...q)), ta = tunggu(orang), tb = tunggu(q, teller[0], teller[1]);
      $('#g-asli').setAttribute('d', garis(orang, true)); $('#g-andai').setAttribute('d', garis(q)); const r = $('#jam-tambahan'); r.setAttribute('x', X(teller[0] * 60 - B)); r.setAttribute('width', Math.max(0, X(teller[1] * 60 - B) - X(teller[0] * 60 - B)));
      $('#puncak').innerHTML = `<b>Paling panjang jam ${jamDari(B + puncak)}, ${a} orang antre.</b> Waktu itu cuma dua dari tiga teller yang buka.`;
      $('#o-dari').textContent = jamDari(teller[0] * 60); $('#o-sampai').textContent = jamDari(teller[1] * 60);
      $('#akibat').innerHTML = `<div><dt>Antrean terpanjang</dt><dd>${a} jadi <b>${b} orang</b></dd></div><div><dt>Rata-rata menunggu</dt><dd>${bulat.format(ta)} jadi <b>${bulat.format(tb)} menit</b></dd></div>`;
    }
    const [dari, sampai] = [$('#t-dari'), $('#t-sampai')]; dari.oninput = () => { teller[0] = +dari.value; if (teller[1] <= teller[0]) { teller[1] = teller[0] + .5; sampai.value = teller[1]; } tampil(); }; sampai.oninput = () => { teller[1] = +sampai.value; if (teller[0] >= teller[1]) { teller[0] = teller[1] - .5; dari.value = teller[0]; } tampil(); };
    async function simpanHasil(semua) {
      const { Tabel, tanyaBersama } = Gudang; tabel = await Tabel.buat('mem://kamera/antrean', [['jam', 'int'], ['menit', 'int'], ['orang', 'int'], ['detik', 'double'], ['video', 'string']]);
      await tabel.catat({ tambah: [await tabel.tulis(semua.map(([m, n]) => ({ jam: Math.floor((B + m) / 60), menit: (B + m) % 60, orang: n, detik: Math.round(m / FPS * 100) / 100, video: D.video })))] });
      const r = await tanyaBersama('SELECT jam, avg(orang) AS rata, max(orang) AS paling_panjang FROM kamera.antrean GROUP BY jam ORDER BY jam', { 'kamera.antrean': tabel });
      $('#tiap-jam').innerHTML = r.map(x => { const j = Number(x.jam), m = semua.filter(([m]) => Math.floor((B + m) / 60) === j).reduce((a, b) => b[1] > a[1] ? b : a); return `<tr><th scope="row"><button type="button" class="tautkan" data-m="${m[0]}">${jamDari(j * 60)}</button></th><td class="kanan">${satu.format(Number(x.rata))} orang</td><td class="kanan">${Number(x.paling_panjang)} orang, jam ${jamDari(B + m[0])}</td><td class="kanan">${bulat.format(Number(x.rata) * LAYAN / 2)} menit</td></tr>`; }).join('');
    }
    const buka = m => { P.otomatis = false; P.dekat(); P.ke((m + .5) / FPS); };
    $('#tiap-jam').onclick = e => { const b = e.target.closest('button'); if (b && !P.sibuk) { buka(+b.dataset.m); nada('detik'); $('#layar-antrean').scrollIntoView({ block: 'center', behavior: hemat ? 'auto' : 'smooth' }); } };
    const g = $('#grafik-antrean'); let tekan = false; const tunjuk = e => { const r = g.getBoundingClientRect(); buka(jepit(Math.round(((e.clientX - r.left) / r.width * W - kiri) / (W - kiri) * M), 0, M - 1)); }; g.onpointerdown = e => { if (P.sibuk) return; tekan = true; g.setPointerCapture(e.pointerId); tunjuk(e); }; g.onpointermove = e => { if (tekan) tunjuk(e); }; g.onpointerup = g.onpointercancel = () => { tekan = false; };
    const R = D.nilai; $('#rapor-antrean').innerHTML = `<div class="rapor"><h4>Seteliti apa hitungannya?</h4><div class="kita"><span>Persis sama</span><i style="width:${R.persis * 100}%"></i><b>${persen(R.persis)}</b></div><div class="kita"><span>Meleset paling banyak satu orang</span><i style="width:${R.satu * 100}%"></i><b>${persen(R.satu)}</b></div><p>Dicocokkan dengan jumlah sebenarnya di ${bulat.format(M)} menit itu. Modelnya dilatih dengan ${bulat.format(R.gambar_latihan)} gambar dari hari lain. Yang disimpan cuma jumlah orang dan detiknya, bukan wajahnya. Kantor dan orang-orangnya dibuat dengan Blender, jadi tidak ada rekaman orang sungguhan di sini.</p></div>`;
    tampil(); P.perlu = true; simpanHasil(orang.map((n, m) => [m, n])).catch(e => console.error(e));
    $('#ai-jalan').onclick = async () => {
      const b = $('#ai-jalan'), LOMPAT = 5; b.disabled = true; const asli = [orang, kepala], baca = Array.from({ length: Math.ceil(M / LOMPAT) }, (_, i) => i * LOMPAT), baru = Array(M).fill(null);
      try {
        const { hasil, ms } = await jalankan(P, D, baca.map(m => (m + .5) / FPS), (i, h) => { const k = h[i].map(([u, v]) => [u, v, diJalur(u, v) ? 1 : 0]), n = k.filter(x => x[2]).length; kepala = kepala.slice(); for (let j = 0; j < LOMPAT; j++) { kepala[baca[i] + j] = k; baru[baca[i] + j] = n; } orang = asli[0].map((x, m) => baru[m] ?? x); }, kabari);
        orang = baru.slice(0, M).map(x => x ?? 0); tampil(); await simpanHasil(baca.map(m => [m, orang[m]])); const beda = baca.filter(m => Math.abs(orang[m] - asli[0][m]) > 0).length; kabari(`Selesai. Browser Anda membaca ${hasil.length} gambar, satu untuk tiap lima menit, dalam ${satu.format(ms / 1000)} detik. ${beda ? `${hasil.length - beda} di antaranya` : 'Semuanya'} sama dengan hitungan di server.`); nada('nyala'); P.perlu = true;
      } catch (e) { [orang, kepala] = asli; P.sibuk = false; tampil(); galat(e); }
      b.disabled = false; b.textContent = 'Jalankan sekali lagi';
    };
    return P;
  }

  /* ---------- pilihan videonya ---------- */
  const ISI = { kebun, antrean }, tempat = $('#rekaman'); if (!tempat) return; let giliran = 0;
  async function buka(k) { const ke = ++giliran; document.querySelectorAll('#pilih-kamera button').forEach(b => b.setAttribute('aria-selected', b.dataset.k === k)); if (sekarang) { sekarang.tutup(); sekarang = null; } tempat.innerHTML = ''; try { const P = await ISI[k](tempat); if (ke !== giliran) P.tutup(); else sekarang = P; } catch (e) { console.error(e); tempat.innerHTML = '<p class="antar">Videonya belum bisa dimuat. Coba muat ulang halamannya.</p>'; } }
  document.querySelectorAll('#pilih-kamera button').forEach(b => { b.onclick = () => buka(b.dataset.k); });
  new IntersectionObserver((e, o) => { if (e[0].isIntersecting) { o.disconnect(); buka('kebun'); } }, { rootMargin: '500px' }).observe($('#kamera'));
  window.Kamera = { buka, get P() { return sekarang; } };
})();
