/*
 * suara.js - suara danau, musik, dan bunyi pendek. Baru dimuat setelah pengunjung menekan saklar,
 * karena browser memang tidak mengizinkan halaman berbunyi sendiri.
 *
 * author: Rizky Alfaridzy
 */
const Suara = (() => {
  let ctx, utama, saring, simpan = {}, alamat = 'suara/', alamIni = null, musik = null, nyala = false; const jalur = {};
  const ambil = n => simpan[n] ||= fetch(alamat + n + '.mp3').then(r => r.arrayBuffer()).then(b => ctx.decodeAudioData(b)).catch(() => null);
  // mengulang tanpa terdengar sambungannya: dua putaran ditumpuk sebentar di ujungnya
  async function ulang(n, keras, silang = 2.5) {
    const b = await ambil(n); if (!b) return null; const g = ctx.createGain(); g.gain.value = 0; g.connect(saring); let hidup = true, t = ctx.currentTime + .05;
    const main = () => { if (!hidup) return; const s = ctx.createBufferSource(), k = ctx.createGain(), d = b.duration - .1; s.buffer = b; s.connect(k); k.connect(g); k.gain.setValueAtTime(0, t); k.gain.linearRampToValueAtTime(1, t + silang); k.gain.setValueAtTime(1, t + d - silang); k.gain.linearRampToValueAtTime(0, t + d); s.start(t, .05, d); t += d - silang; setTimeout(main, Math.max(200, (t - ctx.currentTime - 4) * 1000)); }; main();
    return { ke: (v, l = 2) => { g.gain.cancelScheduledValues(ctx.currentTime); g.gain.setTargetAtTime(v * keras, ctx.currentTime, l / 3); }, henti: () => { g.gain.setTargetAtTime(0, ctx.currentTime, .8); setTimeout(() => { hidup = false; g.disconnect(); }, 4000); } };
  }
  async function alam(n) { if (!ctx || alamIni === n) { alamIni = n; return; } alamIni = n; for (const k in jalur) if (k !== n && jalur[k]) jalur[k].ke(0, 3); if (!jalur[n]) jalur[n] = await ulang(n, n === 'malam' ? .55 : .5); if (jalur[n] && alamIni === n) jalur[n].ke(1, 3); }
  return {
    get nyala() { return nyala; },
    async nyalakan(n = 'malam') {
      if (!ctx) { ctx = new (window.AudioContext || window.webkitAudioContext)(); saring = ctx.createBiquadFilter(); saring.type = 'lowpass'; saring.frequency.value = 19000; utama = ctx.createGain(); utama.gain.value = 0; saring.connect(utama); utama.connect(ctx.destination); ['saklar', 'padam', 'nyala', 'titip', 'detik'].forEach(ambil); }
      await ctx.resume(); nyala = true; utama.gain.setTargetAtTime(.9, ctx.currentTime, .4); const dulu = alamIni || n; alamIni = null; alam(dulu); if (!musik) musik = await ulang('nada', .34, 4); musik?.ke(1, 5);
    },
    matikan() { nyala = false; if (ctx) { utama.gain.setTargetAtTime(0, ctx.currentTime, .25); setTimeout(() => { if (!nyala) ctx.suspend(); }, 1500); } },
    alam, async bunyi(n, keras = 1, cepat = 1) { if (!nyala) return; const b = await ambil(n); if (!b) return; const s = ctx.createBufferSource(), g = ctx.createGain(); s.buffer = b; s.playbackRate.value = cepat; g.gain.value = keras; s.connect(g); g.connect(utama); s.start(); },
    redam(ya) { if (ctx) saring.frequency.setTargetAtTime(ya ? 260 : 19000, ctx.currentTime, ya ? .12 : .9); },
    siapkan: n => { if (ctx) n.forEach(ambil); }
  };
})();
