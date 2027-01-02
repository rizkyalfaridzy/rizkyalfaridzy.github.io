/*
 * film.js - foto yang hidup. Satu tempat dirender dalam beberapa lapis cahaya (senja, malam, siang, lampu tiap ruangan),
 * lalu dicampur di kartu grafis. Karena cahayanya terpisah, jamnya bisa diputar dan lampunya bisa dimatikan kapan saja.
 *
 * author: Rizky Alfaridzy
 */
(function () {
  const VS = `attribute vec2 p; varying vec2 u; void main(){ u = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }`;
  const FS = `precision highp float; varying vec2 u;
  uniform sampler2D tSenja, tKosong, tMalam, tSiang, tBawah, tAtas, tDermaga, tPijar, tPeta, tPetaKosong, tBobot;
  uniform vec3 sLangit, sLampu, sPijar, lampu, warnaKabut, pandang; uniform vec4 w;
  uniform float tujuh[7], waktu, dekat, kabut, belah, terang, redup, bintang, ufuk, alfa, pudar; uniform vec2 ukuran, gambar, geser, pusat;
  vec3 buka(vec3 c){ return pow(c, vec3(2.4)); }
  float acak(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float halus(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(acak(i), acak(i + vec2(1, 0)), f.x), mix(acak(i + vec2(0, 1)), acak(i + vec2(1, 1)), f.x), f.y); }
  float awan(vec2 p){ float a = 0., k = .5; for (int i = 0; i < 4; i++){ a += k * halus(p); p = p * 2.03 + 7.1; k *= .5; } return a; }
  vec3 film(vec3 x){ return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
  // bagian tiap lampu dermaga di titik ini, tersimpan di tiga ubin gambar kecil
  float bagian(vec2 v){ vec3 a = texture2D(tBobot, vec2(v.x, v.y / 3.)).rgb, b = texture2D(tBobot, vec2(v.x, (v.y + 1.) / 3.)).rgb; float c = texture2D(tBobot, vec2(v.x, (v.y + 2.) / 3.)).r;
    float n = a.r + a.g + a.b + b.r + b.g + b.b + c; return (a.r * tujuh[0] + a.g * tujuh[1] + a.b * tujuh[2] + b.r * tujuh[3] + b.g * tujuh[4] + b.b * tujuh[5] + c * tujuh[6]) / max(n, .004); }
  void main(){
    float rl = ukuran.x / ukuran.y, rg = gambar.x / gambar.y; vec2 k = rl > rg ? vec2(1., rg / rl) : vec2(rl / rg, 1.);
    vec2 v = (vec2(u.x, 1. - u.y) - .5) * k + .5 + (pusat - .5) * (1. - k); v = pusat + (v - pusat) / dekat;
    bool kiri = v.x < belah || w.w > .5;
    vec3 peta = kiri ? texture2D(tPetaKosong, v).rgb : texture2D(tPeta, v).rgb; float jauh = 4. * pow(500., peta.b);
    v = clamp(v + geser * (9. / (jauh + 7.)), .002, .998); peta = kiri ? texture2D(tPetaKosong, v).rgb : texture2D(tPeta, v).rgb; float vx = v.x; vec2 asal = v;
    jauh = 4. * pow(500., peta.b); float langit = peta.g;
    if (peta.r > .5){  // riak air: makin dekat kamera makin besar
      float d = clamp((v.y - ufuk) / (1. - ufuk), 0., 1.), pers = 1. / (d + .045); vec2 q = vec2((v.x - .5) * pers * 5.5, pers * 3.2);
      float a = halus(q * vec2(.9, 2.6) + vec2(waktu * .22, -waktu * .55)) + .55 * halus(q * vec2(2.3, 6.1) + vec2(-waktu * .33, -waktu * .8)) + .3 * halus(q * vec2(5.1, 13.) + vec2(waktu * .5, waktu * 1.1));
      vec2 b = v + vec2((a - .92) * .0035, (a - .92) * .019) * (.20 + d * 1.1); if ((kiri ? texture2D(tPetaKosong, b).r : texture2D(tPeta, b).r) > .5) v = b;
    }
    vec3 c = vec3(0.);
    if (w.x > .002) c += buka(kiri ? texture2D(tKosong, v).rgb : texture2D(tSenja, v).rgb) * sLangit.x * w.x;
    if (w.y > .002) c += buka(texture2D(tMalam, v).rgb) * sLangit.y * w.y;
    if (w.z > .002) c += buka(texture2D(tSiang, v).rgb) * sLangit.z * w.z;
    float ada = kiri ? 0. : redup, dm = bagian(asal) * lampu.z;
    vec3 L = buka(texture2D(tBawah, v).rgb) * sLampu.x * lampu.x + buka(texture2D(tAtas, v).rgb) * sLampu.y * lampu.y + buka(texture2D(tDermaga, v).rgb) * sLampu.z * dm;
    vec3 P = texture2D(tPijar, v).rgb; P = P * P * sPijar * vec3(lampu.x, lampu.y, dm); c += (L * 3.1 + (P.r + P.g + P.b) * vec3(1., .58, .26) * .34) * ada;
    if (bintang > .01 && langit > .5){ vec2 g = v * vec2(190., 107.), id = floor(g); float r = acak(id); if (r > .952){ vec2 t = fract(g) - .5 - (vec2(acak(id + 3.1), acak(id + 8.7)) - .5) * .7; c += vec3(.75, .84, 1.) * exp(-dot(t, t) * 90.) * (r - .952) * 17. * bintang * (.72 + .28 * sin(waktu * 2. + r * 900.)) * smoothstep(.34, .05, v.y); } }
    // kabut: tipis di atas air, ditambah udara yang memutihkan kejauhan
    float tinggi = pandang.x + jauh * ((.5 - v.y) * pandang.z + pandang.y), pekat = exp(-max(tinggi, 0.) / 2.3) * (1. - exp(-jauh * .016)) * smoothstep(13., 33., jauh);
    float gerak = awan(vec2(v.x * 5.2 + waktu * .018, v.y * 21. - waktu * .006)) * .75 + awan(vec2(v.x * 11. - waktu * .03, v.y * 34. + 3.)) * .35;
    float f = clamp(pekat * smoothstep(.22, .86, gerak) * kabut * (1. - langit), 0., .86), samar = (1. - exp(-max(jauh - 45., 0.) * .0016)) * (1. - langit) * .62 * min(1., kabut + .35);
    c = mix(c, warnaKabut, samar); c = mix(c, warnaKabut * 1.15 + (P.r + P.g) * vec3(1., .6, .3) * .10 * ada, f);
    c = film(c * terang); vec2 t = u - .5; c *= 1. - dot(t, t) * .55; c = pow(c, vec3(1. / 2.2));
    if (belah > .001 && belah < .999) c = mix(c, vec3(1.), smoothstep(1.6, .6, abs(vx - belah) * ukuran.x * dekat / k.x) * .92);
    c += (acak(u * ukuran + fract(waktu) * 61.) - .5) * .022; gl_FragColor = vec4(c * pudar, alfa);
  }`;
  // langit: bobot senja, malam, siang; lalu warna dan tebal kabut
  const SUASANA = {
    senja: { w: [1.72, 0, 0], kabut: [.245, .225, .36], tebal: .9, terang: 1, bintang: .12 },
    malam: { w: [.13, 1.5, 0], kabut: [.018, .023, .042], tebal: .7, terang: 1.05, bintang: 1 },
    fajar: { w: [.95, 0, .022], kabut: [.46, .40, .44], tebal: 1.25, terang: 1, bintang: 0 },
    siang: { w: [0, 0, .125], kabut: [.60, .74, .90], tebal: .26, terang: 1.02, bintang: 0 }
  };
  const JAM = [[5, 'malam'], [5.8, 'fajar'], [7, 'siang'], [16.2, 'siang'], [17.7, 'senja'], [18.4, 'senja'], [19.6, 'malam'], [24, 'malam']];
  const ISI = [['tSenja', 'senja'], ['tPeta', 'peta'], ['tBawah', 'bawah'], ['tAtas', 'atas'], ['tDermaga', 'dermaga'], ['tPijar', 'pijar'], ['tBobot', 'bobot'], ['tMalam', 'malam'], ['tSiang', 'siang'], ['tKosong', 'senja-kosong'], ['tPetaKosong', 'peta-kosong']];
  const PANDANG = { lebar: [[1.75, .0896, .7232], .655], dermaga: [[2.62, .0047, .81], .5] };   // tinggi kamera, arah tunduk, bukaan lensa; lalu garis air
  const salin = o => JSON.parse(JSON.stringify(o));

  class Film {
    constructor(kanvas, alamat) {
      this.k = kanvas; this.alamat = alamat; this.t0 = performance.now(); this.hidup = false; this.adegan = {}; this.kini = null; this.lalu = null; this.silang = 1; this.pudar = 0; this.pudarTuju = 1;
      this.s = { w: [0, 0, 0], kabut: [0, 0, 0], tebal: 0, terang: 1, bintang: 0, lampu: [0, 0, 0], tujuh: [0, 0, 0, 0, 0, 0, 0], dekat: 1, geser: [0, 0], belah: 0, redup: 1, pusat: [.66, .55] };
      this.tuju = salin(this.s); this.laju = { w: 1.3, kabut: 1.3, tebal: 1, terang: 2, bintang: .9, lampu: 5, tujuh: 5, dekat: .5, geser: 2.4, belah: 9, redup: 26, pusat: 1.2 };
      const gl = this.gl = kanvas.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'high-performance' }); if (!gl) throw new Error('tanpa webgl');
      const buat = (t, k) => { const o = gl.createShader(t); gl.shaderSource(o, k); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
      const p = gl.createProgram(); gl.attachShader(p, buat(gl.VERTEX_SHADER, VS)); gl.attachShader(p, buat(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); gl.useProgram(p);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); const a = gl.getAttribLocation(p, 'p'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
      const simpan = {}; this.l = n => simpan[n] || (simpan[n] = gl.getUniformLocation(p, n)); ISI.forEach(([u], i) => gl.uniform1i(this.l(u), i)); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      kanvas.addEventListener('webglcontextlost', e => { e.preventDefault(); this.hidup = false; kanvas.dispatchEvent(new Event('mati')); });
      addEventListener('resize', () => this.ukur()); this.ukur();
    }
    // memuat satu sudut kamera. Gambar yang tidak ada diganti hitam, jadi adegan tetap jalan
    async muat(nama, kabar) {
      const gl = this.gl, rumah = this.alamat + nama + '/', skala = await fetch(rumah + 'skala.json').then(r => r.json()), A = { tek: [], skala, besar: [1920, 1080], pandang: PANDANG[nama][0], ufuk: PANDANG[nama][1] }; let n = 0;
      await Promise.all(ISI.map(([, f], i) => new Promise(ok => {
        const g = new Image(); g.decoding = 'async'; const beres = ada => {
          const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
          if (ada) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, g); if (f === 'senja') A.besar = [g.naturalWidth, g.naturalHeight]; } else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, 1, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array(f === 'bobot' ? [255, 255, 255] : 3));
          for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, a, b);
          A.tek[i] = t; if (kabar) kabar(++n / ISI.length); ok(); };
        g.onload = () => beres(true); g.onerror = () => beres(false); if (skala.ada && !skala.ada.includes(f)) beres(false); else g.src = rumah + f + '.webp';
      }))); this.adegan[nama] = A; return A;
    }
    ke(nama) { if (this.kini === nama || !this.adegan[nama]) return; this.lalu = this.kini; this.kini = nama; this.silang = this.lalu ? 0 : 1; }
    ukur() { const d = Math.min(devicePixelRatio || 1, this.batas || 1.5), w = Math.round(this.k.clientWidth * d), h = Math.round(this.k.clientHeight * d); if (w && h && (this.k.width !== w || this.k.height !== h)) { this.k.width = w; this.k.height = h; this.gl.viewport(0, 0, w, h); } }
    terap(s) { Object.assign(this.tuju, { w: s.w.slice(), kabut: s.kabut.slice(), tebal: s.tebal, terang: s.terang, bintang: s.bintang }); }
    suasana(n, cepat) { this.terap(SUASANA[n]); if (cepat) this.lompat('w', 'kabut', 'tebal', 'terang', 'bintang'); }
    jam(j, cepat) { let i = 0; while (i < JAM.length - 2 && JAM[i + 1][0] <= j) i++; const [a, A] = JAM[i], [b, B] = JAM[i + 1], t = Math.max(0, Math.min(1, (j - a) / (b - a))), P = SUASANA[A], Q = SUASANA[B], m = (x, y) => x + (y - x) * t; this.terap({ w: P.w.map((x, i) => m(x, Q.w[i])), kabut: P.kabut.map((x, i) => m(x, Q.kabut[i])), tebal: m(P.tebal, Q.tebal), terang: m(P.terang, Q.terang), bintang: m(P.bintang, Q.bintang) }); if (cepat) this.lompat('w', 'kabut', 'tebal', 'terang', 'bintang'); }
    lompat(...n) { for (const k of n) this.s[k] = Array.isArray(this.tuju[k]) ? this.tuju[k].slice() : this.tuju[k]; }
    langkah(dt) { for (const k in this.s) { const e = 1 - Math.exp(-dt * this.laju[k]), a = this.s[k], b = this.tuju[k]; if (Array.isArray(a)) for (let i = 0; i < a.length; i++) a[i] += (b[i] - a[i]) * e; else this.s[k] += (b - a) * e; } this.silang = Math.min(1, this.silang + dt / 1.4); this.pudar += (this.pudarTuju - this.pudar) * (1 - Math.exp(-dt * 1.6)); }
    lukis(nama, alfa, t) {
      const A = this.adegan[nama]; if (!A) return; const gl = this.gl, l = this.l, s = this.s, k = A.skala; A.tek.forEach((x, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, x); });
      gl.uniform2f(l('ukuran'), this.k.width, this.k.height); gl.uniform2fv(l('gambar'), A.besar); gl.uniform1f(l('waktu'), t); gl.uniform4f(l('w'), s.w[0], s.w[1], s.w[2], 0); gl.uniform3fv(l('lampu'), s.lampu); gl.uniform1fv(l('tujuh[0]'), s.tujuh);
      gl.uniform3f(l('sLangit'), k.senja || 0, k.malam || 0, k.siang || 0); gl.uniform3f(l('sLampu'), k.bawah || 0, k.atas || 0, k.dermaga || 0); gl.uniform3fv(l('sPijar'), k.pijar || [0, 0, 0]); gl.uniform3fv(l('pandang'), A.pandang); gl.uniform1f(l('ufuk'), A.ufuk);
      gl.uniform2fv(l('pusat'), s.pusat); gl.uniform2fv(l('geser'), s.geser); gl.uniform1f(l('dekat'), s.dekat); gl.uniform1f(l('kabut'), s.tebal); gl.uniform3fv(l('warnaKabut'), s.kabut); gl.uniform1f(l('belah'), nama === 'lebar' ? s.belah : 0); gl.uniform1f(l('terang'), s.terang); gl.uniform1f(l('redup'), s.redup); gl.uniform1f(l('bintang'), s.bintang); gl.uniform1f(l('pudar'), this.pudar); gl.uniform1f(l('alfa'), alfa); gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    gambarSatu(t) { const gl = this.gl; gl.disable(gl.BLEND); if (this.silang < 1 && this.lalu) { this.lukis(this.lalu, 1, t); gl.enable(gl.BLEND); const e = this.silang; this.lukis(this.kini, e * e * (3 - 2 * e), t); } else this.lukis(this.kini, 1, t); }
    mulai() { if (this.hidup) return; this.hidup = true; let lalu = performance.now(), lambat = 0; const putar = k => { if (!this.hidup) return; requestAnimationFrame(putar); if (document.hidden || this.diam) { lalu = k; return; } const dt = Math.min(.1, (k - lalu) / 1000); lalu = k; if (dt > .034) { if (++lambat > 50 && (this.batas || 1.5) > .6) { this.batas = Math.max(.6, (this.batas || 1.5) * .75); this.ukur(); lambat = 0; } } else if (lambat > 0) lambat--; this.langkah(dt); if (this.tiap) this.tiap(dt, k); this.gambarSatu((k - this.t0) / 1000); }; requestAnimationFrame(putar); }
  }
  window.Film = Film;
})();
