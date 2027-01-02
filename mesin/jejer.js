/*
 * jejer.js - tujuh kejadian yang sama di enam tempat, lalu soal cepat dan hemat. Datanya dari banding.js.
 *
 * author: Rizky Alfaridzy
 */
(() => {
  'use strict';
  const $ = s => document.querySelector(s), B = Banding, KEJADIAN = ['Gagal di tengah jalan', 'Data kemarin', 'Salah hapus', 'Uji coba', 'Salah ketik', 'Kolom baru', 'Banyak alat'], ARTI = ['Tidak bisa', 'Bisa, ada syaratnya', 'Aman'];
  const aman = t => String(t).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c]), kunci = Object.keys(B.tempat);
  const tanda = n => `<svg class="tanda t${n}" viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="8"/>${n === 1 ? '<path d="M10 2a8 8 0 0 0 0 16z"/>' : ''}</svg>`;
  const nama = k => B.tempat[k].nama + (k === 'folder' || k === 'lakehouse' || k === 'netezza' ? '' : ' ' + B.tempat[k].versi);

  const tabel = $('#jejer');
  tabel.innerHTML = `<thead><tr><td></td>${kunci.map(k => `<th scope="col" class="${k}"><span>${B.tempat[k].nama}</span><small>${B.tempat[k].versi}</small></th>`).join('')}</tr></thead><tbody>${KEJADIAN.map((j, i) => `<tr><th scope="row">${j}</th>${kunci.map(k => { const d = B.isi[k][i]; return `<td class="${k}"><button type="button" data-k="${k}" data-i="${i}" aria-pressed="false" aria-label="${B.tempat[k].nama}, ${j}: ${ARTI[d.nilai]}. ${aman(d.judul)}">${tanda(d.nilai)}<span>${aman(d.judul)}</span></button></td>`; }).join('')}</tr>`).join('')}</tbody>`;
  $('#jejer-arti').innerHTML = [2, 1, 0].map(n => `<span>${tanda(n)}${ARTI[n]}</span>`).join('');

  function lihat(k, i, geser) {
    const d = B.isi[k][i]; tabel.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === k && +b.dataset.i === i));
    $('#jejer-isi').innerHTML = `<div><h3>${nama(k)}, ${KEJADIAN[i].toLowerCase()}</h3><p class="arti">${tanda(d.nilai)}${ARTI[d.nilai]}</p><p>${aman(d.isi)}</p>${d.dok ? `<p class="sumber"><a href="${d.dok}">Dokumentasi IBM</a></p>` : ''}</div>${d.sql || d.jawab ? `<pre>${d.sql ? aman(d.sql) : ''}${d.jawab ? `${d.sql ? '\n\n' : ''}<u>${aman(d.jawab)}</u>` : ''}</pre>` : ''}`;
    if (geser && innerWidth < 900) $('#jejer-isi').scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  }
  tabel.addEventListener('click', e => { const b = e.target.closest('button'); if (b) lihat(b.dataset.k, +b.dataset.i, true); });
  lihat('clickhouse', 2);

  $('#jejer-ukur').innerHTML = B.ukur.map(u => { const besar = Math.max(...u.isi.map(x => x[1])); return `<div><h4>${u.judul}</h4><dl>${u.isi.map(([n, x, kita]) => `<div class="${kita ? 'kita' : ''}"><dt>${n}</dt><dd>${x.toLocaleString('id-ID', { maximumFractionDigits: x < 10 ? 1 : 0 })} ${u.satuan}</dd><i style="width:${Math.max(.4, x / besar * 100)}%"></i></div>`).join('')}</dl></div>`; }).join('');
  $('#jejer-kapan').textContent = `Diuji ${B.kapan} di komputer dengan ${B.mesin}, semuanya memakai pengaturan bawaan.`;
})();
