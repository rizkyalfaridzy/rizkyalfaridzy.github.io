/*
 * jalur.js - bagian terang: susunan sistem, cara kerja tiap alat, dan simulasi pemeriksaan di Jenkins.
 *
 * author: Rizky Alfaridzy
 */
(() => {
  'use strict';
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)], esc = t => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;'), hemat = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const A = Denah.ALAT, URUT = ['kafka', 'flink', 'iceberg', 'spark', 'dbt', 'airflow', 'trino', 'clickhouse', 'superset', 'loket', 'ml', 'video', 'asisten', 'postgres', 'nginx', 'keycloak', 'rbac', 'jaringan', 'cadangan', 'docker', 'kubernetes', 'jenkins', 'trivy', 'zap'];

  /* ---------- denah ---------- */
  $('#rumahnya').innerHTML = Denah.rumah(); $('#pilihan').innerHTML = URUT.map(k => `<button type="button" role="tab" data-alat="${k}" aria-selected="false">${A[k].nama}</button>`).join('');
  let pilih = null, langkah = -1, jalan = 0, tampil = 'kerja';
  const pegang = (el, k) => { el.addEventListener('click', () => buka(k, true)); el.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); buka(k, true); } }); };
  $$('#rumahnya .ruang, #pilihan button').forEach(el => pegang(el, el.dataset.alat));
  function sorot(daftar, mati) {
    const s = $('#gambar'); if (!s) return; const ada = new Set(daftar || []); s.classList.toggle('pilihan-aktif', ada.size > 0); s.classList.toggle('sedang-mati', !!mati); s.querySelectorAll('.n').forEach(n => n.classList.toggle('sorot', ada.has(n.dataset.n))); s.querySelectorAll('.e').forEach(e => e.classList.toggle('sorot', ada.has(e.dataset.a) && ada.has(e.dataset.b)));
  }
  function ke(i) { const a = A[pilih]; langkah = i; $$('#langkah button').forEach((b, j) => j === i ? b.setAttribute('aria-current', 'step') : b.removeAttribute('aria-current')); i < 0 ? sorot(null) : i < a.langkah.length ? sorot(a.langkah[i][1]) : sorot(a.mati[2], true); }
  function buka(k, gulir) {
    clearInterval(jalan); pilih = k; const a = A[k]; $$('#rumahnya .ruang').forEach(r => r.classList.toggle('dipilih', r.dataset.alat === k)); $$('#pilihan button').forEach(b => b.setAttribute('aria-selected', b.dataset.alat === k));
    const tab = $(`#pilihan [data-alat="${k}"]`), p = $('#pilihan'); p.scrollTo({ left: tab.offsetLeft - p.clientWidth / 2 + tab.clientWidth / 2, behavior: hemat ? 'auto' : 'smooth' });
    $('#isi-alat').innerHTML = `<div class="kepala"><div><h3>${a.nama}${window.VersiAlat && VersiAlat[k] ? `<small>${k === 'ml' ? 'MLflow' : 'versi'} ${VersiAlat[k]}</small>` : ''}</h3><p>${a.satu}</p></div><div class="tampilan" role="tablist" aria-label="Tampilan ${a.nama}"><button type="button" role="tab" data-t="kerja">Cara kerjanya</button>${window.Layar && Layar.ada(k) ? '<button type="button" role="tab" data-t="layar">Tampilan aslinya</button>' : ''}${window.Berkas && Berkas[k] ? '<button type="button" role="tab" data-t="berkas">Kodenya</button>' : ''}</div></div><div id="tampilan"></div>`;
    $$('.tampilan button').forEach(b => { b.onclick = () => lihat(b.dataset.t); }); lihat($(`.tampilan [data-t="${tampil}"]`) ? tampil : 'kerja');
    if (gulir) { const y = $('#pilihan').getBoundingClientRect().top + scrollY - 92; if (Math.abs(y - scrollY) > 60) scrollTo({ top: y, behavior: hemat ? 'auto' : 'smooth' }); }
  }
  function lihat(t) {
    clearInterval(jalan); tampil = t; const a = A[pilih], el = $('#tampilan'), k = pilih; $$('.tampilan button').forEach(b => b.setAttribute('aria-selected', b.dataset.t === t));
    if (t === 'kerja') {
      el.innerHTML = `<div class="kerja"><div class="gambar" id="gambar">${Denah.gambar(k)}</div><ol class="langkah" id="langkah">${a.langkah.map(([x], i) => `<li><button type="button"><b>${i + 1}</b><span>${x}</span></button></li>`).join('')}<li class="mati"><button type="button"><b aria-hidden="true">!</b><span><strong>${a.mati[0]}.</strong> ${a.mati[1]}</span></button></li></ol></div>`;
      $$('#langkah button').forEach((b, i) => { b.onclick = () => { clearInterval(jalan); ke(langkah === i ? -1 : i); }; }); langkah = -1;
      if (!hemat && !a.tabel) { let i = 0; ke(0); jalan = setInterval(() => { i = (i + 1) % a.langkah.length; ke(i); }, 4200); } else ke(0);
    } else if (t === 'berkas') {
      el.innerHTML = Berkas[k].map(x => `<figure class="berkas"><figcaption><a href="https://github.com/rizkyalfaridzy/rizkyalfaridzy.github.io/blob/main/${x.alamat}">${esc(x.nama)}</a><small>${esc(x.untuk)}</small></figcaption><pre tabindex="0"><code>${esc(x.isi)}</code></pre></figure>`).join('');
    } else { el.innerHTML = ''; Layar.pasang(k, el); }
  }
  new IntersectionObserver((e, o) => { if (e[0].isIntersecting) { o.disconnect(); buka('kafka'); } }, { rootMargin: '300px' }).observe($('#denah'));

  /* ---------- jalur Jenkins ---------- */
  const TAHAP = [['Cek kode', 'ruff, yamllint, hadolint', 900], ['Uji data', 'dbt build dengan data contoh', 1300], ['pip-audit', 'celah di paket Python', 700], ['Bangun image', 'sekali, dipakai sampai akhir', 1400], ['Trivy', 'kunci, setelan, isi image', 1300], ['Tempat uji', 'dipasang di Kubernetes', 1200], ['OWASP ZAP', 'dicoba diserang', 1500], ['Rilis', 'diganti satu per satu', 1200], ['Cek akhir', 'dibuka dari luar', 1000]];
  // catatannya dipotong dari jalannya yang asli di Jenkins
  const RUSAK = [
    { nama: 'Kodenya benar', gagal: -1, akhir: 'Lolos semua pemeriksaan, lalu dipasang bergantian. Orang yang sedang memakai aplikasinya tidak merasakan apa-apa.' },
    { nama: 'Rumus saldonya salah', gagal: 1, log: '[ERROR]: in test saldo_sama_dengan_sumber\n  Got 1 result, configured to fail if != 0\nDone. PASS=13 WARN=0 ERROR=1 SKIP=9 TOTAL=23', akhir: 'Ketahuan di uji data. Jumlah saldonya tidak cocok dengan data aslinya, jadi angka yang salah tidak sempat masuk ke dashboard.' },
    { nama: 'Paket Python-nya punya celah', gagal: 2, log: 'Found 10 known vulnerabilities in 1 package\n  Name    Version  ID               Fix Versions\n  jinja2  3.1.2    PYSEC-2026-1471  3.1.6', akhir: 'Ketahuan di pip-audit. Versi yang sudah diperbaiki tersedia, jadi tinggal diperbarui.' },
    { nama: 'Ada kunci rahasia di dalam kode', gagal: 4, log: 'loket/server/app/setelan_lama.py (secrets)\nTotal: 1 (HIGH: 0, CRITICAL: 1)\nCRITICAL: GitHub Personal Access Token\n  3 [ KUNCI = "****************************************"', akhir: 'Ketahuan di Trivy, sebelum dipasang. Kuncinya tetap harus diganti, karena sudah telanjur tersimpan di Git.' },
    { nama: 'Pengaman halamannya dicopot', gagal: 6, log: 'FAIL-NEW: Missing Anti-clickjacking Header [10020] x 3\nFAIL-NEW: Strict-Transport-Security Header Not Set [10035] x 5\nFAIL-NEW: Content Security Policy (CSP) Header Not Set [10038] x 3\nFAIL-NEW: 4   WARN-NEW: 5   PASS: 59', akhir: 'Ketahuan di OWASP ZAP, waktu masih di tempat uji. Yang dipakai orang masih versi lama, jadi tidak terpengaruh.' },
    { nama: 'Aplikasinya tidak mau menyala', gagal: 5, log: 'loket-77684c595c-kzjng   0/1   CrashLoopBackOff   4 (77s ago)\nRuntimeError: setelan baru belum diisi\ndeployment.apps/loket rolled back', akhir: 'Ketahuan waktu dipasang di tempat uji, lalu otomatis dikembalikan ke versi sebelumnya. Orang yang memakai aplikasinya tidak terganggu.' }
  ];
  $('#rusak').innerHTML = RUSAK.map((r, i) => `<button type="button" role="radio" aria-checked="false" data-i="${i}">${r.nama}</button>`).join(''); $('#tahap').innerHTML = TAHAP.map(([a, b]) => `<li><i aria-hidden="true"></i><b>${a}</b><span>${b}</span></li>`).join('');
  const tanda = { '': '', jalan: '', lulus: '<svg viewBox="0 0 16 16"><path d="M3 8.5l3.2 3.2L13 4.8"/></svg>', gagal: '<svg viewBox="0 0 16 16"><path d="M4 4l8 8M12 4l-8 8"/></svg>' }; let sesi = 0;
  async function naikkan(i) {
    const ini = ++sesi, r = RUSAK[i], li = $$('#tahap li'), log = $('#catatan'), tulis = t => { log.insertAdjacentHTML('beforeend', `<div>${t}</div>`); log.scrollTop = log.scrollHeight; }; $$('#rusak button').forEach((b, j) => b.setAttribute('aria-checked', j === i)); li.forEach(x => { x.className = ''; x.querySelector('i').innerHTML = ''; }); log.innerHTML = '';
    for (let t = 0; t < TAHAP.length; t++) {
      li[t].className = 'jalan'; tulis(`<span class="redup">[${t + 1}/${TAHAP.length}]</span> ${TAHAP[t][0]}`); if (innerWidth < 900) li[t].scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' }); await new Promise(x => setTimeout(x, hemat ? 60 : TAHAP[t][2] * .55)); if (ini !== sesi) return; const g = r.gagal === t; li[t].className = g ? 'gagal' : 'lulus'; li[t].querySelector('i').innerHTML = tanda[g ? 'gagal' : 'lulus'];
      if (g) { tulis(`<span class="galat">${esc(r.log)}</span>`); tulis(`<strong>${r.akhir}</strong>`); return; }
    } tulis(`<strong>${r.akhir}</strong>`);
  }
  $$('#rusak button').forEach(b => { b.onclick = () => naikkan(+b.dataset.i); });
  new IntersectionObserver((e, o) => { if (e[0].isIntersecting) { o.disconnect(); naikkan(4); } }, { threshold: .45 }).observe($('#jalur'));
  window.Jalur = { buka, lihat, naikkan, ke };
})();
