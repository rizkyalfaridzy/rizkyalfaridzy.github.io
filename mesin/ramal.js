/*
 * ramal.js - tiga model yang bisa dicoba: uang tunai, transaksi janggal, dan panen sawit.
 * Modelnya dilatih LightGBM di Python. Yang sawit dihitung ulang di browser ini, pohon demi pohon.
 *
 * author: Rizky Alfaridzy
 */
(() => {
  'use strict';
  const $ = s => document.querySelector(s), esc = t => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;'), hemat = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const satu = new Intl.NumberFormat('id-ID', { minimumFractionDigits: 1, maximumFractionDigits: 1 }), bulat = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 0 }), persen = x => bulat.format(x * 100) + '%', persen1 = x => satu.format(x * 100) + '%';
  const HARI = ['Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu'], BULAN = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'];
  const tgl = (s, n = 0) => { const d = new Date(s + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d; }, panjang = d => `${HARI[d.getUTCDay()]}, ${d.getUTCDate()} ${BULAN[d.getUTCMonth()]}`;
  const simpan = {}, muat = async k => simpan[k] ??= await (await fetch(`ramal/${k}.json`)).json();
  const nada = n => typeof Suara !== 'undefined' && Suara.bunyi(n);

  // nilai sebuah model: telusuri tiap pohon sampai ke daunnya, lalu jumlahkan
  function hitung(pohon, x) { let n = 0; for (const [f, b, ki, ka, daun] of pohon) { let i = f.length ? 0 : -1; while (i >= 0) i = x[f[i]] <= b[i] ? ki[i] : ka[i]; n += daun[-i - 1]; } return n; }
  const rapor = (judul, baris, catatan) => { const maks = Math.max(...baris.map(b => b[1])); return `<div class="rapor"><h4>${judul}</h4>${baris.map(([nama, n, tulis], i) => `<div class="${i ? '' : 'kita'}"><span>${nama}</span><i style="width:${n / maks * 100}%"></i><b>${tulis}</b></div>`).join('')}<p>${catatan}</p></div>`; };
  const KARANGAN = 'Datanya karangan, jadi angka ini cuma menunjukkan cara mengujinya. Di data sungguhan hasilnya pasti berbeda.';

  /* ---------- uang tunai ---------- */
  let ronde = 0, skor = [];
  async function tunai(el) {
    const D = await muat('tunai'), R = D.ronde, r = R[ronde % R.length], T = tgl(r.tanggal), semua = [...r.lalu, r.nyata, r.model], puncak = Math.max(...semua, r.minggu_lalu) * 1.22;
    const W = 900, H = 300, kiri = 40, dasar = H - 34, n = r.lalu.length + 7, w = (W - kiri) / n, y = v => dasar - v / puncak * (dasar - 16), rata = r.lalu.reduce((a, b) => a + b, 0) / r.lalu.length, dekat = T.getUTCDate() >= 25 || T.getUTCDate() <= 3;
    const suasana = T.getUTCDay() === 0 ? 'Hari Minggu, kantor tutup.' : dekat && T.getUTCDate() >= 25 ? 'Baru saja gajian.' : T.getUTCDate() <= 5 ? 'Uang gajian masih ada.' : 'Hari biasa.';
    el.innerHTML = `<div class="duaan"><div>
      <h3>Bayangkan Anda mengurus uang tunai di ${r.kota}.</h3><p class="antar">Besok ${panjang(T)}. ${suasana} Kira-kira berapa uang tunai yang akan ditarik orang? Anda cuma bisa melihat data sampai enam hari sebelumnya, sama seperti modelnya.</p>
      <svg class="grafik" viewBox="0 0 ${W} ${H}" role="img" aria-label="Penarikan tunai ${r.lalu.length} hari di ${r.kota}, dalam miliar rupiah">
        ${[0, .25, .5, .75].map(a => a * puncak).map(v => `<line x1="${kiri}" x2="${W}" y1="${y(v)}" y2="${y(v)}"/><text x="${kiri - 8}" y="${y(v) + 5}" text-anchor="end">${satu.format(v)}</text>`).join('')}
        ${r.lalu.map((v, i) => { const d = tgl(r.mulai, i); return `<g><rect class="${d.getUTCDay() === 0 ? 'minggu' : 'lalu'}" x="${kiri + i * w + w * .14}" width="${w * .72}" y="${y(v)}" height="${dasar - y(v)}" rx="2"><title>${panjang(d)}: Rp${satu.format(v)} miliar</title></rect>${d.getUTCDate() === 1 || d.getUTCDate() === 25 ? `<text x="${kiri + i * w + w / 2}" y="${H - 10}" text-anchor="middle">${d.getUTCDate()} ${BULAN[d.getUTCMonth()].slice(0, 3)}</text>` : ''}</g>`; }).join('')}
        <rect class="gelap" x="${kiri + r.lalu.length * w}" width="${w * 6}" y="16" height="${dasar - 16}"/><text x="${kiri + (r.lalu.length + 3) * w}" y="${dasar / 2}" text-anchor="middle">belum</text><text x="${kiri + (r.lalu.length + 3) * w}" y="${dasar / 2 + 18}" text-anchor="middle">diketahui</text>
        <g id="batangku"><rect class="tebak" x="${kiri + (n - 1) * w + w * .04}" width="${w * .92}" rx="2"/></g><g id="kenyataan"></g><text x="${Math.min(W - 20, kiri + (n - .5) * w)}" y="${H - 10}" text-anchor="middle">${T.getUTCDate()} ${BULAN[T.getUTCMonth()].slice(0, 3)}</text>
      </svg>
      <div class="tebakan"><label for="kira">Tebakan Anda</label><output id="kira-angka"></output><input id="kira" type="range" min="0" max="${puncak / 1.05}" step="0.1" value="${rata.toFixed(1)}"><button class="gelapkan" id="kunci">Kunci tebakan</button></div>
      <div id="putusan" aria-live="polite"></div></div>
      <div>${rapor('Meleset rata-rata, diuji setengah tahun', [['Model', D.rapor.meleset_model, persen1(D.rapor.meleset_model)], ['Sama dengan minggu lalu', D.rapor.meleset_minggu_lalu, persen1(D.rapor.meleset_minggu_lalu)]], `Di sepuluh kota, uang tunai yang menganggur turun dari Rp${satu.format(D.rapor.menganggur_biasa)} miliar jadi Rp${satu.format(D.rapor.menganggur_model)} miliar sehari, dan hari yang kekurangan uang turun dari ${persen(D.rapor.kurang_biasa)} jadi ${persen(D.rapor.kurang_model)}. ${KARANGAN}`)}</div></div>`;
    const geser = $('#kira'), tampil = () => { const v = +geser.value, b = $('#batangku rect'); b.setAttribute('y', y(v)); b.setAttribute('height', Math.max(0, dasar - y(v))); $('#kira-angka').textContent = `Rp${satu.format(v)} miliar`; }; geser.oninput = tampil; tampil();
    $('#kunci').onclick = () => {
      const v = +geser.value, beda = Math.abs(v - r.nyata) / r.nyata, bm = Math.abs(r.model - r.nyata) / r.nyata; geser.disabled = true; $('#kunci').remove(); skor.push([beda, bm]); nada(beda <= bm ? 'nyala' : 'tolak');
      const x = kiri + (n - 1) * w; $('#kenyataan').innerHTML = `<rect class="nyata" x="${x + w * .2}" width="${w * .6}" y="${y(r.nyata)}" height="${dasar - y(r.nyata)}" rx="2"/><path class="model" d="M${x - w * .5} ${y(r.model)}H${x + w}"/><text x="${x - w * .7}" y="${y(r.model) + 5}" text-anchor="end">model</text>`;
      const arah = v < r.nyata ? 'kurang' : 'kelebihan', A = skor.reduce((a, b) => a + b[0], 0) / skor.length, B = skor.reduce((a, b) => a + b[1], 0) / skor.length;
      $('#putusan').innerHTML = `<p class="putusan"><b>Yang ditarik Rp${satu.format(r.nyata)} miliar.</b> Anda ${beda < .005 ? 'tepat' : `${arah} Rp${satu.format(Math.abs(v - r.nyata))} miliar`}, model ${Math.abs(r.model - r.nyata) < .05 ? 'nyaris tepat' : `meleset Rp${satu.format(Math.abs(r.model - r.nyata))} miliar`}. ${beda <= bm ? 'Ronde ini Anda yang menang.' : 'Ronde ini model yang menang.'}</p>${skor.length > 1 ? `<p>Setelah ${skor.length} ronde, Anda meleset rata-rata ${persen(A)}, model ${persen(B)}.</p>` : ''}<button class="gelapkan" id="lagi">${ronde + 1 < R.length ? 'Hari dan kota lain' : 'Ulangi dari awal'}</button>`;
      $('#lagi').onclick = () => { ronde++; if (ronde >= R.length) { ronde = 0; skor = []; } tunai(el); };
    };
  }

  /* ---------- transaksi janggal ---------- */
  let kartu = 0, benar = 0, main = 0;
  async function janggal(el) {
    const D = await muat('janggal'), R = D.ronde, r = R[kartu % R.length], K = { qris: 'QRIS', mobile: 'HP', atm: 'ATM', transfer: 'Transfer' }, pertama = r.baris.findIndex(b => b.janggal), P = D.rapor;
    const jam = b => { const d = new Date(b.waktu.replace(' ', 'T') + ':00Z'); return [`${HARI[d.getUTCDay()].slice(0, 3)} ${d.getUTCDate()} ${BULAN[d.getUTCMonth()].slice(0, 3)}`, b.waktu.slice(11).replace(':', '.')]; };
    el.innerHTML = `<div class="duaan"><div><h3>Kartu orang ini dicuri.</h3><p class="antar">Ini delapan transaksi terakhirnya. Menurut Anda, mulai dari baris mana kartunya dipakai orang lain?</p>
      <ol class="kejadian" id="kejadian">${r.baris.map((b, i) => `<li><button type="button" data-i="${i}"><span>${jam(b)[0]}</span><time>${jam(b)[1]}</time><span>${b.kota}</span><span>${K[b.kanal]}</span><b>Rp${bulat.format(b.nominal)}</b></button></li>`).join('')}</ol><div id="putusan" aria-live="polite"></div></div>
      <div>${rapor(`Dari ${P.kasus} pencurian, yang ketahuan`, [['Model', P.ketemu_model, persen(P.ketemu_model)], ['Curigai semua di atas Rp10 juta', P.ketemu_aturan, persen(P.ketemu_aturan)]], `Diuji di ${bulat.format(P.transaksi_diuji)} transaksi yang belum pernah dilihat model. Petugas cuma perlu memeriksa 10 transaksi sehari, dan ${persen(P.benar_model)} di antaranya memang pencurian. ${KARANGAN}`)}</div></div>`;
    $('#kejadian').onclick = e => {
      const t = e.target.closest('button'); if (!t || el.querySelector('.terbuka')) return; const i = +t.dataset.i, kena = i === pertama; main++; benar += kena; nada(kena ? 'nyala' : 'tolak'); $('#kejadian').classList.add('terbuka');
      el.querySelectorAll('#kejadian button').forEach((b, j) => { const x = r.baris[j]; b.disabled = true; if (j === i) b.classList.add('dipilih'); if (x.janggal) b.classList.add('dicuri'); b.insertAdjacentHTML('afterend', `<div class="curiga"><i><u style="width:${x.nilai * 100}%"></u></i><span>${x.nilai >= .5 ? `${Math.min(99, Math.round(x.nilai * 100))}% dicurigai: ${esc(x.alasan.join(', '))}` : x.janggal ? 'terlewat, modelnya belum curiga' : 'wajar'}</span></div>`); });
      const lolos = r.baris.filter(x => x.janggal && x.nilai < .5).length;
      $('#putusan').innerHTML = `<p class="putusan"><b>${kena ? 'Betul.' : i > pertama ? 'Terlambat.' : 'Bukan yang itu.'}</b> ${kena ? 'Pencuriannya memang mulai dari situ.' : `Mulainya dari baris ke-${pertama + 1}.`} ${lolos ? 'Modelnya juga melewatkan transaksi yang pertama, dan baru curiga di transaksi berikutnya.' : 'Modelnya membandingkan dengan kebiasaan orang ini sendiri, bukan dengan orang lain.'}</p><p>Sejauh ini ${benar} dari ${main} tebakan Anda tepat.</p><button class="gelapkan" id="lagi">${kartu + 1 < R.length ? 'Kartu berikutnya' : 'Ulangi dari awal'}</button>`;
      $('#lagi').onclick = () => { kartu++; if (kartu >= R.length) { kartu = 0; benar = 0; main = 0; } janggal(el); };
    };
  }

  /* ---------- panen sawit ---------- */
  const TANGGA = ['#fdf0dc', '#fbdcb0', '#f6c07c', '#eba04c', '#d27f27', '#a95f14', '#7a420c'], warna = (v, a, b) => TANGGA[Math.max(0, Math.min(TANGGA.length - 1, Math.floor((v - a) / (b - a) * TANGGA.length)))];
  async function sawit(el) {
    const D = await muat('sawit'), B = D.blok, [th, bl] = D.bulan.split('-').map(Number), sudut = 2 * Math.PI * (bl - 1) / 12, P = D.rapor;
    const rata = k => B.reduce((a, b) => a + b[k], 0) / B.length, awal = { kering: Math.round(rata('kering')), pupuk: Math.round(rata('pupuk') * 10) / 10, hujan: Math.round(rata('hujan') / 10) * 10 };
    // penggeser mengubah semua blok bersama-sama, selisih antarbloknya dipertahankan
    const panen = (b, s) => Math.max(0, hitung(D.pohon, [b.umur, b.gambut, Math.max(0, b.pupuk + s.pupuk - awal.pupuk), Math.max(0, b.kering + s.kering - awal.kering), Math.max(0, b.hujan + s.hujan - awal.hujan), Math.sin(sudut), Math.cos(sudut)]));
    const biasa = B.map(b => panen(b, awal)), TOTAL = biasa.reduce((a, v, i) => a + v * B[i].luas, 0), s = { ...awal }; let pilih = null, kini = biasa, urut = false;
    const GESER = [['kering', 'Kemarau 6 sampai 10 bulan lalu', 0, 110, 1, v => v < 8 ? 'hampir tidak ada' : v < 35 ? 'ringan' : v < 70 ? 'panjang' : 'sangat parah'], ['pupuk', 'Pupuk setahun terakhir', 2, 9, .1, v => `${satu.format(v)} kg tiap pohon`], ['hujan', 'Hujan bulan ini', 40, 560, 10, v => `${bulat.format(v)} mm`]];
    el.innerHTML = `<div class="duaan"><div><h3>Kebun 96 blok, panen ${BULAN[bl - 1]} ${th}.</h3><p class="antar">Satu kotak mewakili satu blok kebun. Makin tua warnanya, makin banyak panennya. Coba geser lamanya kemarau, lalu lihat blok mana yang panennya paling turun.</p>
      <div class="geser-sawit">${GESER.map(([k, nama, a, b, t]) => `<div><label for="g-${k}">${nama}</label><output id="o-${k}"></output><input id="g-${k}" type="range" min="${a}" max="${b}" step="${t}" value="${s[k]}"></div>`).join('')}</div>
      <p class="putusan" id="panen" aria-live="polite"></p>
      <div class="kebun" id="kebun">${['A', 'B', 'C', 'D'].map(a => `<div><span>Afdeling ${a}</span><div>${B.map((b, i) => b.afdeling === a ? `<button type="button" data-i="${i}" aria-label="Blok ${b.blok}"></button>` : '').join('')}</div></div>`).join('')}</div>
      <p class="skala"><span>sedikit</span>${TANGGA.map(c => `<i style="background:${c}"></i>`).join('')}<span>banyak</span><button type="button" class="tautkan" id="balik">Kembalikan seperti semula</button></p><div id="rinci-blok" aria-live="polite"></div></div>
      <div><div class="lima"><h4 id="judul-lima"></h4><ol id="lima"></ol><button type="button" class="tautkan" id="semua-blok" aria-expanded="false">Lihat semua 96 blok</button></div>
      ${rapor(`Meleset per blok, diuji ${P.bulan_diuji} bulan`, [['Model', P.meleset_model, persen1(P.meleset_model)], ['Sama dengan bulan lalu', P.meleset_bulan_lalu, persen1(P.meleset_bulan_lalu)], ['Sama dengan tahun lalu', P.meleset_tahun_lalu, persen1(P.meleset_tahun_lalu)]], `Untuk panen sekebun, model meleset ${persen1(P.kebun_model)}, tebakan bulan lalu ${persen1(P.kebun_bulan_lalu)}. ${KARANGAN}`)}</div></div><div id="tabel-blok"></div>`;
    const kotak = [...el.querySelectorAll('.kebun button')].sort((a, b) => a.dataset.i - b.dataset.i), lo = .9, hi = 2.4;
    function gambar() {
      kini = B.map(b => panen(b, s)); const total = kini.reduce((a, v, i) => a + v * B[i].luas, 0), beda = total - TOTAL, sama = Math.abs(beda) < .5;
      kotak.forEach((k, i) => { k.style.background = warna(kini[i], lo, hi); k.setAttribute('aria-pressed', i === pilih); k.title = `${B[i].blok}: ${satu.format(kini[i])} ton per hektare`; });
      GESER.forEach(([k, , , , , tulis]) => { $('#o-' + k).textContent = tulis(s[k]); });
      $('#panen').innerHTML = `<b>${bulat.format(total)} ton.</b> ${sama ? 'Ini perkiraan dengan keadaan sekarang.' : `${beda < 0 ? 'Turun' : 'Naik'} ${bulat.format(Math.abs(beda))} ton, atau ${persen1(Math.abs(beda) / TOTAL)}, dari perkiraan sekarang.`}`;
      const daftar = B.map((b, i) => ({ b, i, v: kini[i], d: (kini[i] - biasa[i]) * b.luas })), lima = [...daftar].sort((a, b) => sama ? a.v - b.v : beda < 0 ? a.d - b.d : b.d - a.d).slice(0, 5);
      $('#judul-lima').textContent = sama ? 'Lima blok dengan panen terendah' : beda < 0 ? 'Lima blok yang panennya paling turun' : 'Lima blok yang panennya paling naik';
      $('#lima').innerHTML = lima.map(({ b, i, v, d }) => `<li><button type="button" data-i="${i}"><b>${b.blok}</b><span>tanam ${b.tanam}${b.gambut ? ', gambut' : ''}</span><em>${sama ? `${satu.format(v)} ton/ha` : `${d < 0 ? '-' : '+'}${satu.format(Math.abs(d))} ton`}</em></button></li>`).join('');
      if (pilih !== null) { const b = B[pilih]; $('#rinci-blok').innerHTML = `<p>Blok <b>${b.blok}</b>, ${satu.format(b.luas)} hektare, umur pohon ${Math.floor(b.umur)} tahun, tanah ${b.gambut ? 'gambut' : 'mineral'}, pupuk ${satu.format(b.pupuk)} kg tiap pohon setahun. Perkiraannya ${satu.format(kini[pilih])} ton per hektare, ${bulat.format(kini[pilih] * b.luas)} ton seluruhnya.</p>`; }
      if (urut) $('#tabel-blok').innerHTML = `<div class="tabel"><table><thead><tr><th>Blok</th><th>Tanam</th><th>Tanah</th><th class="kanan">Luas, ha</th><th class="kanan">Pupuk, kg</th><th class="kanan">Ton per ha</th><th class="kanan">Panen, ton</th><th class="kanan">Selisih, ton</th></tr></thead><tbody>${daftar.sort((a, b) => a.d - b.d || a.v - b.v).map(({ b, v, d }) => `<tr><th scope="row">${b.blok}</th><td>${b.tanam}</td><td>${b.gambut ? 'gambut' : 'mineral'}</td><td class="kanan">${satu.format(b.luas)}</td><td class="kanan">${satu.format(b.pupuk)}</td><td class="kanan">${satu.format(v)}</td><td class="kanan">${satu.format(v * b.luas)}</td><td class="kanan">${satu.format(d)}</td></tr>`).join('')}</tbody></table></div>`;
    }
    GESER.forEach(([k]) => { $('#g-' + k).oninput = e => { s[k] = +e.target.value; gambar(); }; });
    const ambil = e => { const t = e.target.closest('[data-i]'); if (t) { pilih = +t.dataset.i; gambar(); } }; $('#kebun').onclick = ambil; $('#lima').onclick = ambil;
    $('#balik').onclick = () => { Object.assign(s, awal); GESER.forEach(([k]) => { $('#g-' + k).value = s[k]; }); pilih = null; $('#rinci-blok').innerHTML = ''; gambar(); };
    $('#semua-blok').onclick = e => { urut = !urut; e.target.setAttribute('aria-expanded', urut); e.target.textContent = urut ? 'Tutup daftarnya' : 'Lihat semua 96 blok'; if (!urut) $('#tabel-blok').innerHTML = ''; gambar(); };
    gambar();
  }

  const PILIHAN = { tunai, janggal, sawit };
  async function buka(k) { document.querySelectorAll('#pilih-ramal button').forEach(b => b.setAttribute('aria-selected', b.dataset.k === k)); const el = $('#ramalan'); try { await PILIHAN[k](el); } catch (e) { el.innerHTML = '<p class="antar">Modelnya belum bisa dimuat. Coba muat ulang halaman ini.</p>'; console.error(e); } }
  document.querySelectorAll('#pilih-ramal button').forEach(b => { b.onclick = () => buka(b.dataset.k); });
  new IntersectionObserver((e, o) => { if (e[0].isIntersecting) { o.disconnect(); buka('tunai'); } }, { rootMargin: '400px' }).observe($('#ramal'));
  window.Ramal = { buka, hitung, muat };
})();
