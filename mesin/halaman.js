/*
 * halaman.js - jalannya cerita: saklar, belahan danau, titipan, tujuh percobaan, lalu pagi.
 *
 * author: Rizky Alfaridzy
 */
(() => {
  'use strict';
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)], akar = document.documentElement, badan = document.body;
  const jepit = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), halus = x => { x = jepit(x); return x * x * (3 - 2 * x); }, hemat = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const sempit = () => innerWidth / innerHeight < 1, aman = t => String(t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  const { rp, ribu, kb, pukul, tunggu } = Lab, miliar = n => 'Rp' + (n / 1e9).toLocaleString('id-ID', { maximumFractionDigits: 1, minimumFractionDigits: 1 }) + ' miliar';

  /* ---------- film ---------- */
  let film = null; const lampu = { rumah: false, atas: 1, padam: false, tujuh: [0, 0, 0, 0, 0, 0, 0] };
  try { film = new Film($('#layar'), 'gambar/'); window.film = film; } catch (e) { console.info('Gambar bergerak dimatikan:', e.message); }
  if (film) {
    film.batas = Math.min(devicePixelRatio || 1, sempit() ? 1.4 : 1.5); film.diam = hemat && false;
    film.muat('lebar').then(() => { film.ke('lebar'); film.suasana('senja', true); atur(); film.lompat('pusat', 'dekat'); film.mulai(); akar.classList.add('hidup'); return film.muat('dermaga'); }).then(() => atur()).catch(e => console.info(e.message));
    $('#layar').addEventListener('mati', () => akar.classList.remove('hidup'));
    if (matchMedia('(hover:hover)').matches && !hemat) addEventListener('pointermove', e => { film.tuju.geser = [(e.clientX / innerWidth - .5) * -.012, (e.clientY / innerHeight - .5) * -.008]; }, { passive: true });
  }
  const T = film ? film.tuju : { lampu: [], tujuh: [] };
  function terapLampu() { if (!film) return; const a = lampu.padam ? 0 : 1, r = lampu.rumah ? a : 0; T.lampu = [r, lampu.atas * r, r]; T.tujuh = lampu.tujuh.slice(); }

  /* ---------- saklar dan suara ---------- */
  const tblSuara = $('#suara'), tblSaklar = $('#saklar');
  function suara(ya) { tblSuara.setAttribute('aria-pressed', ya); ya ? Suara.nyalakan(siangkah() ? 'pagi' : 'malam') : Suara.matikan(); }
  tblSuara.onclick = () => suara(!Suara.nyala);
  async function nyalakan(bunyi) {
    if (lampu.rumah) return; lampu.rumah = true; tblSaklar.setAttribute('aria-pressed', 'true'); tblSaklar.querySelector('b').textContent = 'Lampunya menyala'; tblSaklar.querySelector('small').textContent = 'Gulir ke bawah untuk mulai';
    if (!film) return; const k = T; k.lampu = [0, 1, 0]; if (bunyi) Suara.bunyi('saklar'); await tunggu(520); k.lampu = [1, 1, 0]; if (bunyi) Suara.bunyi('saklar', .7, .9); await tunggu(620); k.lampu = [1, 1, 1];
    for (let i = 0; i < 7; i++) { if (aktif !== 'pembuka') break; lampu.tujuh[i] = 1; k.tujuh = lampu.tujuh.slice(); if (bunyi) Suara.bunyi('saklar', .28, 1.15 + i * .03); await tunggu(170); } atur();
  }
  tblSaklar.onclick = async () => { if (lampu.rumah) { lampu.rumah = false; lampu.tujuh.fill(0); tblSaklar.setAttribute('aria-pressed', 'false'); tblSaklar.querySelector('b').textContent = 'Nyalakan lampunya'; Suara.bunyi('saklar'); terapLampu(); return; } if (!Suara.nyala) { tblSuara.setAttribute('aria-pressed', 'true'); await Promise.race([Suara.nyalakan('malam'), tunggu(700)]); } nyalakan(true); };

  /* ---------- guliran ---------- */
  const bagian = $$('main > section'), jamIsi = bagian.filter(b => b.dataset.jam); let aktif = 'pembuka', sudahTitip = false, tarikSendiri = null, selesai = new Set(), sibuk = false, labKe = -1;
  $('#jam').innerHTML = jamIsi.map(b => `<li><a href="#${b.id}">${b.dataset.jam}</a></li>`).join('');
  const siangkah = () => ['fajar', 'banding', 'denah', 'karya', 'kontak'].includes(aktif);
  function atur() {
    const y = scrollY + innerHeight * .5; let kini = bagian[0]; for (const b of bagian) if (b.offsetTop <= y) kini = b; const ganti = kini.id !== aktif; aktif = kini.id;
    akar.classList.toggle('diDermaga', aktif === 'dermaga'); akar.classList.toggle('pagi', siangkah()); const atas = scrollY + 40; akar.classList.toggle('diKertas', bagian.some(b => b.classList.contains('kertasnya') && b.offsetTop <= atas && b.offsetTop + b.offsetHeight > atas));
    $$('#jam a').forEach(a => a.getAttribute('href') === '#' + aktif ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
    if (aktif === 'dermaga' && labKe < 0) { labKe = [0, 1, 2, 3, 4, 5, 6].find(k => !selesai.has(k)) ?? 0; buka(labKe); }
    if (ganti) { Suara.alam(siangkah() ? 'pagi' : 'malam'); if (aktif !== 'pembuka' && !lampu.rumah) nyalakan(false); }
    const d = $('#danau'), p = jepit((scrollY - d.offsetTop) / (d.offsetHeight - innerHeight)), sebelum = scrollY < d.offsetTop - innerHeight * .1;
    let belah = 0; if (aktif === 'danau' || (scrollY > d.offsetTop - innerHeight && scrollY < d.offsetTop + d.offsetHeight)) { const masuk = halus((scrollY - d.offsetTop + innerHeight * .5) / (innerHeight * .75)), balik = halus((p - .52) / .26), tengah = jepit(kebalikan(.5), .1, .9); belah = masuk * (1 - balik * (1 - tengah)); if (tarikSendiri != null && p > .7) belah = tarikSendiri; if (p >= .995 && scrollY > d.offsetTop + d.offsetHeight - innerHeight) belah *= 1 - halus((scrollY - (d.offsetTop + d.offsetHeight - innerHeight)) / (innerHeight * .6)); }
    if (p < .5) tarikSendiri = null;
    $('#tanpa').style.opacity = sempit() ? halus((p - .02) / .1) * (1 - halus((p - .5) / .1)) : halus((p - .02) / .12); $('#dengan').style.opacity = halus((p - .68) / .12); const tr = $('#tarik'); tr.style.opacity = halus((p - .55) / .1); tr.style.pointerEvents = p > .62 ? 'auto' : 'none'; tr.style.left = posisiGaris(belah) * 100 + '%'; tr.setAttribute('aria-valuenow', Math.round(belah * 100));
    // di belahan dan sesudahnya, kamar atas dan lampu dermaga menunggu pengunjung
    const cerita = aktif !== 'pembuka' && !(aktif === 'danau' && belah < .97 && p < .3); if (lampu.rumah && !sibuk) { lampu.atas = cerita ? (sudahTitip ? 1 : 0) : 1; lampu.tujuh = Array.from({ length: 7 }, (_, i) => cerita ? (selesai.has(i) ? 1 : 0) : 1); if (siangkah()) { lampu.atas = 1; lampu.tujuh.fill(1); } terapLampu(); }
    if (!film) return; const s = film.tuju; s.belah = belah;
    const kertas = bagian.some(b => b.classList.contains('kertasnya') && b.offsetTop <= scrollY && b.offsetTop + b.offsetHeight >= scrollY + innerHeight); film.diam = kertas;
    if (aktif === 'dermaga') { film.ke('dermaga'); s.pusat = sempit() ? [.72, .5] : [.7, .55]; s.dekat = 1; if (!sibuk) film.suasana('malam'); }
    else { film.ke('lebar'); s.pusat = sempit() ? [.655, .5] : [.66, .56]; s.dekat = aktif === 'pembuka' ? 1 + jepit(scrollY / innerHeight) * .05 : aktif === 'titip' ? (sempit() ? 1 : 1.16) : 1; if (aktif === 'titip') { s.pusat = sempit() ? [.69, .5] : [.8, .46]; film.jam(18.9); } else if (aktif === 'fajar') film.suasana('fajar'); else if (siangkah()) film.suasana('siang'); else film.suasana('senja'); }
  }
  // letak garis belahan di layar, mengikuti potongan gambar yang memenuhi layar
  function posisiGaris(b) { const rl = innerWidth / innerHeight, rg = 16 / 9, k = rl > rg ? 1 : rl / rg, px = film ? film.s.pusat[0] : .66, z = film ? film.s.dekat : 1; const v = px + (b - px) * z; return (v - .5 - (px - .5) * (1 - k)) / k + .5; }
  function kebalikan(x) { const rl = innerWidth / innerHeight, rg = 16 / 9, k = rl > rg ? 1 : rl / rg, px = film ? film.s.pusat[0] : .66, z = film ? film.s.dekat : 1; const v = (x - .5) * k + .5 + (px - .5) * (1 - k); return px + (v - px) / z; }
  addEventListener('scroll', atur, { passive: true }); addEventListener('resize', atur);
  const tr = $('#tarik'); let pegang = false; tr.addEventListener('pointerdown', e => { pegang = true; tr.setPointerCapture(e.pointerId); }); tr.addEventListener('pointermove', e => { if (pegang) { tarikSendiri = jepit(kebalikan(e.clientX / innerWidth), .02, .98); atur(); if (film) film.lompat('belah'); } }); ['pointerup', 'pointercancel'].forEach(n => tr.addEventListener(n, () => { pegang = false; }));
  tr.addEventListener('keydown', e => { const g = { ArrowLeft: -.04, ArrowRight: .04 }[e.key]; if (g) { e.preventDefault(); tarikSendiri = jepit((tarikSendiri ?? .5) + g, .02, .98); atur(); } });

  /* ---------- titipan ---------- */
  const siap = Lab.siapkan().catch(e => { console.error(e); return null; });
  async function simpanTitipan(nama, uang) { await siap; const h = await Lab.titip(nama, uang); sudahTitip = true; return h; }
  $('#form-titip').addEventListener('submit', async e => {
    e.preventDefault(); const f = new FormData(e.target), nama = (f.get('nama') || '').trim().slice(0, 18) || 'Anda', uang = +f.get('uang'), b = e.target.querySelector('button'); b.disabled = true; const h = await simpanTitipan(nama, uang); b.disabled = false;
    Suara.bunyi('titip'); lampu.atas = 1; terapLampu(); selesai.clear(); gambarLampu(); $('#titip-nama').textContent = nama; $('#titip-bukti').textContent = `Baris ke-${ribu(h.baris)} di tabel bank.tabungan, versi ${h.versi}, ${kb(h.ukuran)}, ditulis dalam ${h.ms.toLocaleString('id-ID', { maximumFractionDigits: 0 })} ms.`; $('#titip-isi').hidden = true; $('#titip-jadi').hidden = false; labKe = -1;
  });

  /* ---------- tujuh percobaan ---------- */
  const isi = $('#lab-isi');
  const kepala = (h, t) => `<h2>${h}</h2><p class="tanya">${t}</p>`, kartu = (id, judul, k = {}) => `<div class="kertas" id="${id}"><h3>${judul}</h3><p class="saldo${k.buruk ? ' buruk' : ''}">${k.saldo ?? ''}</p><div class="ket">${k.ket ?? ''}</div><div class="rinci"${k.rinci ? '' : ' hidden'}>${k.rinci ?? ''}</div></div>`;
  // kartu kiri bisa diganti: folder biasa, atau database lain yang hasilnya ada di banding.js
  let lawan = 'folder', folder = {}, awalnya = {}, tahap = 'awal', judulFolder = '';
  const LAWAN = Object.keys(Banding.tempat).filter(k => k !== 'lakehouse');
  const dua = (a, b, ja = 'Di folder biasa', jb = 'Di lakehouse') => { folder = { ket: '', rinci: '', buruk: false, ...a }; awalnya = folder; tahap = 'awal'; judulFolder = ja;
    return `<div class="lawan" role="radiogroup" aria-label="Lakehouse dibandingkan dengan">${LAWAN.map(k => `<button type="button" role="radio" data-k="${k}" aria-checked="${k === lawan}">${Banding.tempat[k].nama}</button>`).join('')}</div><div class="lembar${lawan === 'folder' ? '' : ' penuh'}" aria-live="polite">${kartu('kiri', ja, a)}${kartu('kanan', jb, b)}</div>`; };
  const kiri = (k, t) => { folder = { ...folder, buruk: false, ...k }; if (t) tahap = t; gambarKiri(); };
  function gambarKiri() {
    const e = $('#kiri'); if (!e) return; const d = Banding.isi[lawan][labKe], db = lawan !== 'folder'; e.parentNode.classList.toggle('penuh', db); e.classList.toggle('db', db && ['akhir', 'padam', 'hapus'].includes(tahap)); e.querySelector('h3').textContent = db ? `Di ${Banding.tempat[lawan].nama}` : judulFolder;
    isiKartu('kiri', !db ? folder : tahap === 'akhir' && d.ulang ? { saldo: '13 dari 13', ket: d.ulang, rinci: '' } : tahap === 'akhir' ? { saldo: aman(d.judul), buruk: !d.nilai, syarat: d.nilai === 1, ket: aman(d.isi), rinci: /rror/.test(d.jawab) ? `<code>${aman(d.jawab)}</code>` : d.dok ? `<a href="${d.dok}">Dokumentasi IBM</a>` : '' }
      : tahap === 'tulis' ? { saldo: '0 dari 13', ket: 'Sedang ditulis, dan belum terlihat siapa pun.', rinci: '' } : tahap === 'padam' ? { saldo: `${d.padam} dari 13`, syarat: d.padam > 0, ket: d.padam ? 'Sebagian sudah dapat, sebagian belum.' : 'Tidak ada yang berubah.', rinci: '' }
      : tahap === 'hapus' ? (d.hapus ? { saldo: d.hapus, ket: 'Perintahnya tidak diterima, karena tidak pakai WHERE.', rinci: '' } : { saldo: 'Rp0', buruk: true, ket: 'Terhapus juga.', rinci: '' }) : awalnya);
  }
  isi.addEventListener('click', e => { const b = e.target.closest('.lawan button'); if (!b) return; lawan = b.dataset.k; isi.querySelectorAll('.lawan button').forEach(x => x.setAttribute('aria-checked', x === b)); gambarKiri(); });
  const isiKartu = (id, k) => { const e = document.getElementById(id); if (!e) return; if (k.saldo != null) { const s = e.querySelector('.saldo'); s.innerHTML = k.saldo; s.classList.toggle('buruk', !!k.buruk); s.classList.toggle('syarat', !!k.syarat); } if (k.ket != null) e.querySelector('.ket').innerHTML = k.ket; if (k.rinci != null) { const r = e.querySelector('.rinci'); r.innerHTML = k.rinci; r.hidden = !k.rinci; } };
  const perintah = t => `<div class="perintah" id="perintah">${t}</div>`, tombol = (id, t, k = 'utama') => `<button type="button" class="${k}" id="${id}">${t}</button>`, baris = (a, b, k = '') => `<div class="${k}"><span>${a}</span><span>${b}</span></div>`;
  const ganti = t => { const p = $('#perintah'); if (p) p.innerHTML = t; };
  function beres(i, teks) {
    const baru = !selesai.has(i); selesai.add(i); lampu.tujuh[i] = 1; terapLampu(); gambarLampu(); if (baru) Suara.bunyi('saklar', .8);
    const sisa = [0, 1, 2, 3, 4, 5, 6].find(k => !selesai.has(k)), lanjut = sisa == null ? `<a class="utama" href="#fajar">Semuanya sudah dicoba. Lanjut</a>` : tombol('lanjut', 'Coba yang berikutnya'); $('#akhir').innerHTML = `<p class="simpulan">${teks}</p><div class="aksi">${lanjut}</div>`; if (sisa != null) $('#lanjut').onclick = () => buka(sisa);
    if (!sempit()) return; $('#akhir').scrollIntoView({ block: 'nearest', behavior: hemat ? 'auto' : 'smooth' });
  }
  const akhir = '<div id="akhir" aria-live="polite"></div>';

  const DAFTAR = [
    { nama: 'Gagal di tengah jalan', async mulai() {
      const L = Lab.bonus(), kota = await L.daftarKota(), N = kota.length; let jalan = false, putus = false, dapat = Array(N).fill(0);
      const petak = (a, tunggu) => `<div class="kotak" role="img" aria-label="${N} kelompok nasabah">${a.map((x, i) => `<i class="${x > 1 ? 'ganda' : x ? (tunggu ? 'tunggu' : 'isi') : ''}" title="${aman(kota[i])}"></i>`).join('')}</div>`, kosong = Array(N).fill(0);
      isi.innerHTML = kepala('Pekerjaannya berhenti di tengah jalan.', `Bank membagikan bonus ${rp(50000)} ke ${ribu(120001)} nasabah, satu kelompok demi satu kelompok. Matikan listriknya sebelum semua kebagian, lalu ulangi dari awal. Lihat siapa yang dapat dua kali.`) + `<div class="aksi" id="aksi">${tombol('mulai', 'Bagikan bonusnya')}</div>` + akhir + dua({ saldo: `0 dari ${N}`, ket: 'Kelompok yang sudah dapat bonus.' + petak(kosong) }, { saldo: `0 dari ${N}`, ket: 'Kelompok yang sudah dapat bonus.' + petak(kosong) }) + perintah('<u>UPDATE</u> bank.tabungan <u>SET</u> saldo = saldo + 50000');
      async function jalankan(jeda) { jalan = true; putus = false; const tulis = Array(N).fill(0); for (let i = 0; i < N; i++) { if (putus) break; await L.satu(i); dapat[i]++; tulis[i] = 1; kiri({ saldo: `${dapat.filter(x => x).length} dari ${N}`, ket: `Sedang menulis ${aman(kota[i])}.` + petak(dapat) }, 'tulis'); isiKartu('kanan', { saldo: `0 dari ${N}`, ket: 'Ditulis ke tempat sementara dulu.' + petak(tulis, true) }); await tunggu(jeda); } jalan = false; return tulis; }
      $('#mulai').onclick = async () => {
        $('#aksi').innerHTML = tombol('cabut', 'Cabut listriknya', 'utama bahaya'); $('#cabut').onclick = () => { putus = true; $('#cabut').disabled = true; };
        await jalankan(620); if (!putus) { kiri({}, 'awal'); $('#aksi').innerHTML = '<p class="tanya" style="margin:0">Terlambat, pembagiannya sudah selesai.</p>' + tombol('lagi', 'Coba lagi, lebih cepat'); await L.catat(); $('#lagi').onclick = () => buka(0); return; }
        sibuk = true; lampu.padam = true; terapLampu(); Suara.bunyi('padam'); Suara.redam(true); const n = dapat.filter(x => x).length;
        kiri({ saldo: `${n} dari ${N}`, buruk: true, ket: `Komputernya mati. ${n} kelompok sudah dapat, ${N - n} belum.` + petak(dapat) }, 'padam'); isiKartu('kanan', { saldo: `0 dari ${N}`, ket: `Dianggap belum terjadi, karena belum selesai. ${n} berkas yang telanjur ditulis tidak dipakai.` + petak(kosong) });
        $('#aksi').innerHTML = ''; await tunggu(1700); $('#aksi').innerHTML = tombol('hidup', 'Nyalakan lagi, ulangi dari awal');
        $('#hidup').onclick = async () => { $('#hidup').disabled = true; Suara.bunyi('nyala'); Suara.redam(false); await tunggu(500); lampu.padam = false; terapLampu(); await tunggu(500); L.ulang(); await jalankan(110); await L.catat(); sibuk = false; const t = await L.total(), g = dapat.filter(x => x > 1).length;
          kiri({ saldo: `${g} dobel`, buruk: true, ket: `${g} kelompok dapat dua kali. Bank kelebihan bayar ${rp(t.folder.total - t.lake.total)}.` + petak(dapat) }, 'akhir'); isiKartu('kanan', { saldo: `${N} dari ${N}`, ket: 'Semua dapat, masing-masing sekali.' + petak(Array(N).fill(1)) }); $('#aksi').innerHTML = '';
          beres(0, 'Perubahannya masuk semua, atau tidak sama sekali. Jadi pekerjaan yang gagal aman dijalankan ulang, datanya tidak jadi dobel. Istilahnya <b>transaksi ACID</b>.'); };
      };
    } },
    { nama: 'Data kemarin', async mulai() {
      const L = Lab.masaLalu(), f = await L.folder(), V = L.versi, akhirMenit = 19 * 60; let lalu = -1;
      isi.innerHTML = kepala('Berapa saldo yang tercatat jam 10 tadi?', 'Pertanyaan seperti ini sering datang dari auditor. Geser jamnya.') + `<div class="geserjam"><output id="pukul">19.00</output><input type="range" id="putar" min="480" max="${akhirMenit}" step="5" value="${akhirMenit}" aria-label="Jam"><div><span>08.00</span><span>19.00</span></div></div>` + akhir + dua({ saldo: miliar(f.total), ket: 'Total sekarang. Folder biasa cuma menyimpan yang terakhir.' }, { saldo: miliar(f.total), ket: 'Total sekarang.', rinci: '-' }) + perintah('');
      const lihat = async m => { const ms = L.jam(Math.floor(m / 60), m % 60), h = await L.pada(ms), sekarang = m >= akhirMenit, j = pukul(ms); $('#pukul').textContent = j; $('#putar').setAttribute('aria-valuetext', j); if (film) film.jam(m / 60); kiri(sekarang ? { saldo: miliar(f.total), ket: 'Total sekarang. Folder biasa cuma menyimpan yang terakhir.' } : { saldo: 'Tidak tahu', buruk: true, ket: `Berkasnya sudah tertimpa, jadi isi jam ${j} tidak tersimpan di mana pun.` }, sekarang ? 'awal' : 'akhir');
        isiKartu('kanan', { saldo: miliar(h.total), ket: `${ribu(h.baris)} nasabah, dibaca dari versi ${h.ke} dalam ${Math.max(1, Math.round(h.ms))} ms.`, rinci: `<div class="versi">${V.map((v, i) => `<span class="${i + 1 === h.ke ? 'penting' : ''}">${i + 1} <i>${pukul(v.jam)}</i></span>`).join('')}</div>` }); ganti(`<u>SELECT</u> sum(saldo) <u>FROM</u> bank.tabungan\n<u>TIMESTAMP AS OF</u> '${j.replace('.', ':')}'`); if (h.ke !== lalu && lalu > 0) Suara.bunyi('detik', .7); lalu = h.ke; if (m <= 620 && !selesai.has(1)) beres(1, 'Setiap perubahan disimpan sebagai versi baru, dan versi lamanya tetap ada. Istilahnya <b>time travel</b>. Laporan kemarin bisa dibuat ulang dengan angka yang sama persis.'); };
      $('#putar').oninput = e => { sibuk = true; lihat(+e.target.value); }; $('#putar').onchange = () => { setTimeout(() => { sibuk = false; }, 50); }; lihat(akhirMenit);
    } },
    { nama: 'Salah hapus', async mulai() {
      const L = Lab.terhapus(), s = await L.saldo(), n = aman(Lab.orang.nama);
      isi.innerHTML = kepala('Ada yang salah hapus.', `Perintah hapusnya lupa diberi syarat, jadi ${ribu(120001)} nasabah ikut terhapus, termasuk ${n}.`) + `<div class="aksi" id="aksi">${tombol('hapus', 'Hapus semuanya', 'utama bahaya')}</div>` + akhir + dua({ saldo: rp(s.folder), ket: `Saldo ${n}.` }, { saldo: rp(s.lake), ket: `Saldo ${n}.` }) + perintah('<u>DELETE FROM</u> bank.tabungan');
      $('#hapus').onclick = async () => { $('#hapus').disabled = true; sibuk = true; Suara.bunyi('hapus'); await L.hapus(); lampu.atas = 0; lampu.rumah = true; T.lampu = [.12, 0, 1]; kiri({ saldo: 'Rp0', buruk: true, ket: 'Tiga belas berkasnya sudah tidak ada.' }, 'hapus'); isiKartu('kanan', { saldo: 'Rp0', buruk: true, ket: 'Kosong juga, tapi versi sebelumnya masih tersimpan.' }); await tunggu(1300); $('#aksi').innerHTML = tombol('kembali', 'Kembalikan');
        $('#kembali').onclick = async () => { $('#kembali').disabled = true; Suara.bunyi('mundur', .7, 1.35); if (film) { film.laju.w = 3; film.suasana('senja'); } await tunggu(900); const ms = await L.kembali(); await L.pulihkan(); const h = await L.saldo(); sibuk = false; lampu.atas = 1; terapLampu(); setTimeout(() => { if (film) { film.laju.w = 1.3; if (aktif === 'dermaga') film.suasana('malam'); } }, 2600); $('#aksi').innerHTML = ''; ganti(`<u>CALL</u> system.rollback_to_snapshot('bank.tabungan', ${L.sebelum})`);
          isiKartu('kanan', { saldo: rp(h.lake), ket: `Kembali utuh dalam ${Math.max(1, Math.round(ms))} ms. Tidak ada berkas yang disalin.` }); kiri({ saldo: rp(h.folder), buruk: !h.folder, ket: 'Dipulihkan dari backup jam 08.00. Uang ini baru masuk jam 18.31, jadi tidak ikut kembali.' }, 'akhir'); beres(2, `Uang ${n} kembali, karena tabelnya tinggal diarahkan ke versi sebelum kejadian. Istilahnya <b>rollback</b>.`); }; };
    } },
    { nama: 'Uji coba', async mulai() {
      const L = Lab.cabang(), LAMA = 10000, BARU = 15000, n = aman(Lab.orang.nama), saya = (await L.saldo()).lake;
      isi.innerHTML = kepala('Mencoba perubahan tanpa mengganggu data asli.', `Biaya admin mau dinaikkan dari ${rp(LAMA)} jadi ${rp(BARU)}. Hitung dulu tambahan pemasukannya, dan berapa orang yang saldonya jadi terlalu sedikit, tanpa memotong saldo siapa pun.`) + `<div class="aksi" id="aksi">${tombol('coba', 'Coba biaya yang baru')}</div>` + akhir + dua({ saldo: rp(saya), ket: `Saldo ${n}. Belum ada yang dipotong.` }, { saldo: rp(saya), ket: `Saldo ${n}. Belum ada yang dipotong.` }) + perintah(`<u>ALTER TABLE</u> bank.tabungan <u>CREATE BRANCH</u> uji;\n<u>UPDATE</u> bank.tabungan.branch_uji <u>SET</u> saldo = saldo - ${BARU}`);
      $('#coba').onclick = async () => { $('#coba').disabled = true; const b = await L.salinFolder(), h = await L.coba(BARU), dua2 = (a, c) => baris('saldo asli', a, 'penting') + baris('di percobaan', c); Suara.bunyi('detik'); kiri({ saldo: kb(b), syarat: true, ket: 'Harus disalin dulu semuanya. Di bank sungguhan ukurannya terabyte, dan salinannya gampang tertukar.' }, 'akhir'); isiKartu('kanan', { saldo: `+Rp${ribu(h.orang * (BARU - LAMA) / 1e6)} juta`, ket: `Tambahan pemasukan tiap bulan. ${ribu(h.kurang)} orang saldonya jadi di bawah ${rp(L.MINIMUM)}. Saldo aslinya belum dipotong.`, rinci: dua2(rp(saya), rp(saya - BARU)) }); $('#aksi').innerHTML = tombol('gabung', 'Setuju, berlakukan') + tombol('buang', 'Batal, buang', 'kedua');
        const tutup = (k, teks) => { $('#aksi').innerHTML = ''; isiKartu('kanan', k); beres(3, teks); }; $('#gabung').onclick = async () => { await L.gabung(); ganti("<u>CALL</u> system.fast_forward('bank.tabungan', 'main', 'uji')"); tutup({ saldo: rp((await L.saldo()).lake), ket: `Biaya yang baru sekarang berlaku, jadi saldo ${n} ikut terpotong.`, rinci: '' }, 'Hasil percobaannya jadi data utama dalam satu langkah. Istilahnya <b>branch</b>, sama seperti cara programmer mencoba kode.'); }; $('#buang').onclick = async () => { ganti('<u>ALTER TABLE</u> bank.tabungan <u>DROP BRANCH</u> uji'); tutup({ saldo: rp((await L.saldo()).lake), ket: `Percobaannya dibuang. Saldo ${n} memang tidak pernah terpotong.`, rinci: '' }, 'Kalau batal, tidak ada yang perlu dibereskan. Istilahnya <b>branch</b>, sama seperti cara programmer mencoba kode.'); }; };
    } },
    { nama: 'Salah ketik', async mulai() {
      const L = Lab.satuBaris(), r = await L.lama();
      isi.innerHTML = kepala('Membetulkan satu data yang salah.', `Saldo ${aman(r.nama)} di ${aman(r.kota)} tercatat ${rp(Number(r.saldo))}, padahal seharusnya bukan segitu. Isi angka yang benar.`) + `<form class="aksi" id="aksi" style="margin-top:18px"><input class="isian" id="benar" inputmode="numeric" value="7.777.000" aria-label="Saldo yang benar" maxlength="13"><button class="utama">Betulkan</button></form>` + akhir + dua({ saldo: '&nbsp;', ket: 'Berapa banyak yang harus ditulis ulang?' }, { saldo: '&nbsp;', ket: 'Berapa banyak yang harus ditulis ulang?' }) + perintah(`<u>UPDATE</u> bank.tabungan <u>SET</u> saldo = <span id="nilai">7777000</span>\n<u>WHERE</u> nomor = ${L.NO}`);
      const masuk = $('#benar'), angka = () => Math.min(9999999999, parseInt(masuk.value.replace(/\D/g, ''), 10) || 0); masuk.oninput = () => { const n = angka(); masuk.value = n ? ribu(n) : ''; $('#nilai').textContent = n; };
      $('#aksi').onsubmit = async e => { e.preventDefault(); const n = angka(); if (!n) { masuk.focus(); return; } const h = await L.betulkan(n); Suara.bunyi('detik'); kiri({ saldo: kb(h.folder.byte), buruk: true, ket: `Satu berkas ${aman(r.kota)} berisi ${ribu(h.folder.baris)} orang harus ditulis ulang, cuma demi satu baris.` }, 'akhir'); isiKartu('kanan', { saldo: kb(h.lake.byte), ket: `Cuma catatan kecil: baris lama dicoret, baris baru ${rp(Number(h.hasil.saldo))} ditambahkan.` }); beres(4, `Yang ditulis ${Math.round(h.folder.byte / h.lake.byte)} kali lebih sedikit. Datanya tetap berupa berkas, tapi bisa <b>diubah dan dihapus per baris</b> seperti di database.`); };
    } },
    { nama: 'Kolom baru', async mulai() {
      const L = Lab.kolomBaru(), n = aman(Lab.orang.nama);
      isi.innerHTML = kepala('Menambah kolom baru.', `Mulai hari ini, setiap setoran perlu dicatat dari perangkat apa. Masalahnya, ${ribu(120001)} data lama tidak punya kolom itu.`) + `<div class="aksi" id="aksi">${tombol('tambah', 'Tambah kolom, lalu setor lewat HP')}</div>` + akhir + dua({ saldo: '13 berkas', ket: 'Isinya nomor, nama, kota, saldo.' }, { saldo: '13 berkas', ket: 'Isinya nomor, nama, kota, saldo.' }) + perintah('<u>ALTER TABLE</u> bank.tabungan <u>ADD COLUMN</u> perangkat <u>STRING</u>');
      $('#tambah').onclick = async () => { $('#tambah').disabled = true; const k = await L.tambah(), h = await L.setor(50000, 'HP'); Suara.bunyi('detik'); kiri({ saldo: 'Tidak cocok', buruk: true, ket: `${h.beda[0]} berkas punya 4 kolom, 1 berkas punya 5. Semuanya harus ditulis ulang, ${kb(h.byte)}.` }, 'akhir'); isiKartu('kanan', { saldo: `${k.ditulisUlang} ditulis ulang`, ket: 'Cukup menambah satu catatan. Data lama terbaca "belum tercatat".', rinci: baris(`${n}, ${rp(Number(h.lama.saldo))}`, h.lama.perangkat || 'belum tercatat') + baris(`${n}, ${rp(Number(h.baru.saldo))}`, aman(h.baru.perangkat), 'penting') }); $('#aksi').innerHTML = ''; beres(5, 'Kolomnya boleh ditambah kapan saja tanpa menulis ulang data lama. Istilahnya <b>schema evolution</b>.'); };
    } },
    { nama: 'Banyak alat', async mulai() {
      const L = Lab.banyakAlat(), nama = ['Tim laporan', 'Tim analis', 'Direksi'];
      isi.innerHTML = kepala('Satu data, dipakai banyak alat.', 'Tim laporan memakai SQL, analis memakai Python, dan direksi melihat dashboard. Coba tanyakan hal yang sama ke semuanya: berapa total saldo?') + `<div class="aksi" id="aksi">${tombol('tanya', 'Tanyakan ke semuanya')}</div>` + akhir + dua({ saldo: '3 salinan', ket: 'Tiap tim menyimpan salinannya sendiri, diambil di jam yang berbeda.' }, { saldo: '1 tabel', ket: 'Semua alat membaca tabel yang sama.' }, 'Masing-masing punya salinan', 'Di lakehouse') + perintah('<u>SELECT</u> sum(saldo) <u>FROM</u> bank.tabungan');
      $('#tanya').onclick = async () => { $('#tanya').disabled = true; const s = await L.salinan(), beda = new Set(s.map(x => x[1])).size; kiri({ saldo: `${beda} jawaban`, buruk: true, ket: 'Rapatnya habis untuk mencari angka siapa yang benar.', rinci: s.map(([j, t], i) => baris(nama[i] + (j === 'sekarang' ? '' : `, ${j}`), miliar(t))).join('') }, 'akhir'); isiKartu('kanan', { saldo: 'menghitung', ket: 'Tiga mesin berbeda sedang membaca tabel yang sama.', rinci: '' }); const h = await Mesin.totalSaldo(L.a.t, (n, t, ms) => { const r = $('#kanan .rinci'); r.hidden = false; r.insertAdjacentHTML('beforeend', baris(n, `${miliar(t)}, ${ms} ms`, 'penting')); Suara.bunyi('detik', .6); }); const sama = new Set(h.map(x => Math.round(x))).size === 1; isiKartu('kanan', { saldo: sama ? '1 jawaban' : 'periksa lagi', buruk: !sama, ket: 'Sama persis sampai ke rupiahnya, tanpa menyalin apa pun.' }); $('#aksi').innerHTML = ''; beres(6, 'Formatnya terbuka, jadi tidak tergantung pada satu alat. Spark, Flink, Trino, dbt, dan Superset bisa membaca <b>tabel yang sama</b>.'); };
    } }
  ];
  function gambarLampu() { const o = $('#lampu7'); if (!o.children.length) { o.innerHTML = DAFTAR.map((d, i) => `<li><button type="button" title="${d.nama}" aria-label="Lampu ${i + 1}, ${d.nama}"></button></li>`).join(''); [...o.querySelectorAll('button')].forEach((b, i) => { b.onclick = () => buka(i); }); } [...o.querySelectorAll('button')].forEach((b, i) => { b.classList.toggle('nyala', selesai.has(i)); i === labKe ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current'); }); }
  async function buka(i) { if (!sudahTitip) await simpanTitipan('Anda', 1000000); sibuk = false; lampu.padam = false; Suara.redam(false); labKe = i; gambarLampu(); await DAFTAR[i].mulai(); gambarKiri(); atur(); }
  gambarLampu(); atur(); window.Cerita = { buka, atur, selesai };
})();
