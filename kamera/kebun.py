"""
Membuat kebun sawit tiga dimensi di Blender, lalu merekamnya dari atas seperti drone.

Semua pohonnya dibuat komputer, jadi letak aslinya diketahui pasti. Letak itulah yang dipakai
untuk melatih dan menguji modelnya.

    python kebun.py film  --dari 0 --sampai 24        potongan video dronenya
    python kebun.py latih --benih 3 --banyak 40       gambar latihan beserta letak pohonnya
    python kebun.py data                              catatan tanam dan catatan terbangnya

author: Rizky Alfaridzy
"""

import argparse
import json
import math
from pathlib import Path

import bpy
import numpy as np

# satu hektare dengan jarak tanam segitiga 9,2 meter: 136 pohon
JARAK = 9.2
ANTAR = JARAK * math.sqrt(3) / 2
BARIS, NOMOR = 4, 34
FPS, DETIK = 24, 24
TINGGI, LEBAR_PANDANG = 47.0, 71.0
BENIH_KEBUN = 1912
# tinggi tajuk dari tanah, dipakai untuk menghitung letak pohon dari gambarnya
TAJUK = 7.4
# yang tidak akan terlihat dari atas: lima titik kosong dan tiga pohon yang sudah kering
KOSONG = [(1, 9), (2, 20), (2, 21), (3, 30), (4, 5)]
KERING = [(1, 26), (3, 13), (4, 17)]


def jaring(nama, titik, muka, warna, bahan, halus=False):
    """Mesh dari numpy. Muka yang segitiga ditulis dengan -1 di ujungnya."""
    titik, muka = np.asarray(titik, np.float32), np.asarray(muka, np.int32)
    banyak = np.where(muka[:, 3] < 0, 3, 4)
    sudut = muka.ravel()[(np.arange(4)[None, :] < banyak[:, None]).ravel()]
    m = bpy.data.meshes.new(nama)
    m.vertices.add(len(titik))
    m.vertices.foreach_set("co", titik.ravel())
    m.loops.add(len(sudut))
    m.loops.foreach_set("vertex_index", sudut)
    m.polygons.add(len(muka))
    m.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(banyak)[:-1]]).astype(np.int32))
    m.polygons.foreach_set("use_smooth", np.full(len(muka), halus))
    w = m.color_attributes.new("warna", "FLOAT_COLOR", "POINT")
    w.data.foreach_set("color", np.column_stack([warna, np.ones(len(titik))]).astype(np.float32).ravel())
    m.update(calc_edges=True)
    m.materials.append(bahan)
    return m


def satu(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def pelepah(rng, panjang, naik, lengkung, pasang, lebar, warna, *, lipat=1.0, buka=1.0, layu=0.0):
    """Satu pelepah: tulang yang melengkung, dengan anak daun di kiri dan kanannya."""
    n = 26
    t = np.linspace(0, 1, n)
    arah = naik - lengkung * t ** 1.25
    belok = rng.normal(0, 0.10) * t ** 2
    langkah = panjang / (n - 1)
    T = np.column_stack([np.cos(arah) * np.cos(belok), np.cos(arah) * np.sin(belok), np.sin(arah)])
    P = np.vstack([[0, 0, 0], np.cumsum(T[:-1] * langkah, axis=0)])
    S = satu(np.cross(T, np.tile([0, 0, 1.0], (n, 1)) + 1e-6))
    N = np.cross(S, T)
    titik, muka, cat = [], [], []
    # tulangnya
    tebal = np.interp(t, [0, 0.2, 1], [0.11, 0.05, 0.012])[:, None]
    tulang = np.stack([P - S * tebal, P + N * tebal, P + S * tebal], 1).reshape(-1, 3)
    titik.append(tulang)
    k = np.arange(n - 1)[:, None] * 3
    muka.append(np.concatenate([k + [0, 1, 4, 3], k + [1, 2, 5, 4]]))
    cat.append(np.tile(np.array(warna) * [2.0, 1.7, 1.9], (len(tulang), 1)))
    # anak daunnya
    awal = len(tulang)
    u = np.repeat(np.linspace(0, 1, pasang), 2) + rng.normal(0, 0.004, pasang * 2)
    sisi = np.tile([-1.0, 1.0], pasang)
    tt = np.clip(0.17 + 0.83 * u, 0, 1)
    def di(A):
        return np.column_stack([np.interp(tt, t, A[:, i]) for i in range(3)])
    p, tx, sx, nx = di(P), satu(di(T)), satu(di(S)), satu(di(N))
    pjg = 0.98 * np.sin(np.pi * np.clip(0.13 + 0.80 * u, 0, 1)) ** 0.62 * buka * (panjang / 5.2) ** 0.5
    pjg = pjg * rng.normal(1, 0.07, len(u))
    bu = np.radians(np.interp(u, [0, 0.5, 1], [72, 58, 22])) * lipat + rng.normal(0, 0.07, len(u))
    # anak daun sawit tidak sebidang: selang-seling agak ke atas dan agak ke bawah
    bidang = np.radians(np.tile([24, 24, -14, -14], pasang // 2 + 1)[: len(u)]) + rng.normal(0, 0.16, len(u))
    keluar = sx * (sisi * np.cos(bidang))[:, None] + nx * np.sin(bidang)[:, None]
    d1 = satu(tx * np.cos(bu)[:, None] + keluar * np.sin(bu)[:, None])
    turun = np.array([0, 0, -1.0]) * (rng.uniform(0.25, 0.75, len(u)) + layu)[:, None]
    d2 = satu(d1 + turun)
    pipih = satu(np.cross(d1, nx + rng.normal(0, 0.25, nx.shape)))
    l = lebar * rng.uniform(0.85, 1.15, len(u))[:, None]
    a, b = p + d1 * 0.02, p + d1 * (pjg * 0.5)[:, None]
    c = b + d2 * (pjg * 0.5)[:, None]
    daun = np.stack([a - pipih * l * 0.35, a + pipih * l * 0.35, b + pipih * l * 0.5, b - pipih * l * 0.5, c], 1)
    titik.append(daun.reshape(-1, 3))
    k = awal + np.arange(len(u))[:, None] * 5
    muka.append(np.concatenate([k + [0, 1, 2, 3], np.column_stack([k[:, 0] + 3, k[:, 0] + 2, k[:, 0] + 4, np.full(len(u), -1)])]))
    beda = rng.normal(1, 0.13, (len(u), 1, 1)) * np.array([1, 1, 1.06, 1.06, 1.28])[None, :, None]
    cat.append((np.array(warna)[None, None, :] * beda).repeat(1, 0).reshape(-1, 3))
    return np.vstack(titik), np.vstack(muka), np.vstack(cat)


def kumpul(bagian):
    titik, muka, warna, geser = [], [], [], 0
    for t, m, w in bagian:
        titik.append(t)
        muka.append(np.where(m < 0, -1, m + geser))
        warna.append(w)
        geser += len(t)
    return np.vstack(titik), np.vstack(muka), np.vstack(warna)


def putar(t, sudut):
    c, s = math.cos(sudut), math.sin(sudut)
    return t @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])


def pohon(rng, kering=False):
    """Satu pohon, titik nolnya di pangkal tajuk."""
    HIJAU, KUNING, COKELAT = np.array([0.066, 0.108, 0.022]), np.array([0.190, 0.190, 0.038]), np.array([0.150, 0.095, 0.050])
    bagian, banyak = [], int(rng.integers(15, 21) if kering else rng.integers(37, 44))
    for i in range(banyak):
        umur = i / (banyak - 1)
        if kering:
            naik, lengkung = math.radians(rng.uniform(-25, 15)), math.radians(rng.uniform(45, 85))
            w = COKELAT * rng.uniform(0.7, 1.5) * [1, 0.98, 0.95]
            bagian.append((i, pelepah(rng, rng.uniform(3.0, 4.6), naik, lengkung, 30, 0.05, w, buka=0.62, lipat=0.72, layu=0.9)))
            continue
        naik = math.radians(np.interp(umur, [0, 0.12, 0.45, 0.8, 1], [84, 72, 48, 18, -6]) + rng.normal(0, 3.5))
        lengkung = math.radians(np.interp(umur, [0, 0.3, 1], [18, 58, 66]) + rng.normal(0, 6))
        panjang = float(np.interp(umur, [0, 0.1, 0.35, 1], [2.3, 4.2, 5.7, 5.5]) * rng.normal(1, 0.035))
        w = HIJAU * np.interp(umur, [0, 0.25, 1], [1.5, 1.1, 0.88]) * rng.normal(1, 0.07)
        w = w + (KUNING - w) * np.interp(umur, [0, 0.06, 0.18, 0.86, 1], [0.55, 0.28, 0.0, 0.0, 0.30])
        if umur > 0.93 and rng.random() < 0.55:
            w = COKELAT * rng.uniform(0.9, 1.3)
        bagian.append((i, pelepah(rng, panjang, naik, lengkung, 62, 0.062, w, buka=np.interp(umur, [0, 0.1], [0.35, 1.0]), lipat=np.interp(umur, [0, 0.1], [0.3, 1.0]))))
    hasil = []
    for i, (t, m, w) in bagian:
        t = putar(t + [0.16, 0, 0], i * 2.39996 + rng.normal(0, 0.05))
        t[:, 2] += 0.55 * (1 - i / banyak)
        hasil.append((t, m, w))
    return kumpul(hasil)


def batang(rng, tinggi, mati=False):
    n, r = 14, 26
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    z = np.linspace(-tinggi, 0.25, r)
    jari = (0.30 + 0.05 * np.sin(z * 9.0))[:, None] + rng.normal(0, 0.025, (r, n))
    t = np.stack([jari * np.cos(a), jari * np.sin(a), np.repeat(z[:, None], n, 1)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(r - 1), np.arange(n), indexing="ij")
    i, j, k = i.ravel(), j.ravel(), (j.ravel() + 1) % n
    w = np.array([0.13, 0.115, 0.10] if mati else [0.085, 0.066, 0.045]) * rng.uniform(0.7, 1.35, (len(t), 1))
    sisi = np.column_stack([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j])
    a = np.arange(n)
    tutup = np.column_stack([(r - 1) * n + a, (r - 1) * n + (a + 1) % n, np.full(n, len(t)), np.full(n, -1)])
    return np.vstack([t, [[0, 0, 0.30]]]), np.vstack([sisi, tutup]), np.vstack([w, [[0.20, 0.15, 0.10]]])


def rumpun(rng, jenis):
    """Rumput dan pakis di antara barisan, supaya tanahnya tidak rata."""
    bagian = []
    for _ in range(18 if jenis else 26):
        p, a = rng.uniform(0.35, 0.75) if jenis else rng.uniform(0.25, 0.5), rng.uniform(0, 2 * np.pi)
        n, tegak = 4, math.radians(rng.uniform(35, 80))
        t = np.linspace(0, 1, n)
        r, z = p * np.cos(tegak) * t * (1 + 0.5 * t), p * np.sin(tegak) * (t - 0.55 * t ** 2.2)
        l = (0.055 if jenis else 0.016) * np.array([0.7, 1.0, 0.8, 0.05])
        T = np.stack([np.column_stack([r, -l, z]), np.column_stack([r, l, z])], 1).reshape(-1, 3)
        k = np.arange(n - 1)[:, None] * 2
        w = (np.array([0.052, 0.105, 0.020]) if jenis else np.array([0.105, 0.135, 0.036])) * rng.uniform(0.6, 1.5)
        bagian.append((putar(T, a) + [*rng.normal(0, 0.10, 2), 0], k + [0, 1, 3, 2], np.tile(w, (len(T), 1))))
    return kumpul(bagian)


def bahan_daun(nama, tembus=0.28, kasar=0.42):
    b = bpy.data.materials.new(nama)
    b.use_nodes = True
    n, s = b.node_tree.nodes, b.node_tree.links
    n.clear()
    warna = n.new("ShaderNodeVertexColor")
    warna.layer_name = "warna"
    acak = n.new("ShaderNodeObjectInfo")
    hsv = n.new("ShaderNodeHueSaturation")
    geser = n.new("ShaderNodeMapRange")
    geser.inputs["To Min"].default_value, geser.inputs["To Max"].default_value = 0.72, 1.30
    warnai = n.new("ShaderNodeMapRange")
    warnai.inputs["To Min"].default_value, warnai.inputs["To Max"].default_value = 0.480, 0.506
    utama, lewat, campur, keluar = n.new("ShaderNodeBsdfPrincipled"), n.new("ShaderNodeBsdfTranslucent"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeOutputMaterial")
    utama.inputs["Roughness"].default_value, utama.inputs["Specular IOR Level"].default_value = kasar, 0.42
    campur.inputs[0].default_value = tembus
    s.new(acak.outputs["Random"], geser.inputs["Value"])
    s.new(acak.outputs["Random"], warnai.inputs["Value"])
    s.new(geser.outputs["Result"], hsv.inputs["Value"])
    s.new(warnai.outputs["Result"], hsv.inputs["Hue"])
    s.new(warna.outputs["Color"], hsv.inputs["Color"])
    s.new(hsv.outputs["Color"], utama.inputs["Base Color"])
    s.new(hsv.outputs["Color"], lewat.inputs["Color"])
    s.new(utama.outputs[0], campur.inputs[1])
    s.new(lewat.outputs[0], campur.inputs[2])
    s.new(campur.outputs[0], keluar.inputs["Surface"])
    return b


def bahan_tanah(topeng, ukuran):
    """Warna tanahnya diatur gambar: merah untuk tanah terbuka, hijau untuk jalan, biru untuk bekas roda."""
    b = bpy.data.materials.new("tanah")
    b.use_nodes = True
    n, s = b.node_tree.nodes, b.node_tree.links
    n.clear()
    letak = n.new("ShaderNodeTexCoord")
    peta = n.new("ShaderNodeMapping")
    peta.inputs["Scale"].default_value = (1 / ukuran[0], 1 / ukuran[1], 1)
    peta.inputs["Location"].default_value = (0.5, 0.5, 0)
    gambar = n.new("ShaderNodeTexImage")
    gambar.image = topeng
    gambar.extension = "EXTEND"
    pisah = n.new("ShaderNodeSeparateColor")
    s.new(letak.outputs["Object"], peta.inputs["Vector"])
    s.new(peta.outputs["Vector"], gambar.inputs["Vector"])
    s.new(gambar.outputs["Color"], pisah.inputs["Color"])

    def bintik(skala, rinci, kasar=0.6):
        x = n.new("ShaderNodeTexNoise")
        x.inputs["Scale"].default_value, x.inputs["Detail"].default_value, x.inputs["Roughness"].default_value = skala, rinci, kasar
        s.new(letak.outputs["Object"], x.inputs["Vector"])
        return x

    def lereng(dari, *warna):
        r = n.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = warna[0][0], (*warna[0][1], 1)
        r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = warna[-1][0], (*warna[-1][1], 1)
        for p, c in warna[1:-1]:
            r.color_ramp.elements.new(p).color = (*c, 1)
        s.new(dari, r.inputs["Fac"])
        return r.outputs["Color"]

    def campur(faktor, a, c):
        m = n.new("ShaderNodeMix")
        m.data_type = "RGBA"
        s.new(faktor, m.inputs["Factor"])
        s.new(a, m.inputs["A"] if False else m.inputs[6])
        s.new(c, m.inputs[7])
        return m.outputs[2]

    besar, sedang, kecil = bintik(0.11, 4), bintik(1.3, 6, 0.68), bintik(9.0, 5, 0.7)
    rumput = lereng(sedang.outputs["Fac"], (0.30, (0.028, 0.050, 0.012)), (0.52, (0.066, 0.094, 0.024)), (0.74, (0.135, 0.140, 0.048)))
    kering = lereng(kecil.outputs["Fac"], (0.34, (0.090, 0.085, 0.035)), (0.70, (0.215, 0.185, 0.085)))
    jarang = lereng(besar.outputs["Fac"], (0.50, (0, 0, 0)), (0.72, (0.6, 0.6, 0.6)))
    dasar = campur(jarang, rumput, kering)
    tanah = lereng(kecil.outputs["Fac"], (0.28, (0.085, 0.048, 0.027)), (0.55, (0.170, 0.098, 0.055)), (0.78, (0.270, 0.165, 0.098)))
    jalan = lereng(kecil.outputs["Fac"], (0.25, (0.150, 0.066, 0.030)), (0.55, (0.255, 0.122, 0.056)), (0.80, (0.370, 0.195, 0.100)))
    roda = lereng(kecil.outputs["Fac"], (0.25, (0.215, 0.108, 0.054)), (0.80, (0.385, 0.222, 0.122)))
    dasar = campur(pisah.outputs["Red"], dasar, tanah)
    dasar = campur(pisah.outputs["Green"], dasar, jalan)
    dasar = campur(pisah.outputs["Blue"], dasar, roda)
    utama, keluar, timbul = n.new("ShaderNodeBsdfPrincipled"), n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeBump")
    utama.inputs["Roughness"].default_value, utama.inputs["Specular IOR Level"].default_value = 0.95, 0.15
    timbul.inputs["Strength"].default_value, timbul.inputs["Distance"].default_value = 0.55, 0.16
    s.new(sedang.outputs["Fac"], timbul.inputs["Height"])
    s.new(timbul.outputs["Normal"], utama.inputs["Normal"])
    s.new(dasar, utama.inputs["Base Color"])
    s.new(utama.outputs[0], keluar.inputs["Surface"])
    return b


def awan(rng, bentuk, sel):
    """Bercak acak yang halus, untuk membuat tepinya tidak lurus."""
    k = rng.random((bentuk[0] // sel + 3, bentuk[1] // sel + 3))
    y, x = np.arange(bentuk[0]) / sel, np.arange(bentuk[1]) / sel
    i, j = y.astype(int), x.astype(int)
    fy, fx = (y - i)[:, None], (x - j)[None, :]
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a, b, c, d = (k[np.ix_(i + p, j + q)] for p, q in ((0, 0), (0, 1), (1, 0), (1, 1)))
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


class Kebun:
    """Satu hamparan: pohon, tanah, rumput, dan cahayanya."""

    def __init__(self, benih, titik, jalan, pasar, tumpukan, ukuran, rapat=1.0, lintang=()):
        """titik: daftar (x, y, keadaan, baris, nomor). Keadaannya hidup, kering, atau kosong."""
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.rng = np.random.default_rng(benih)
        self.ukuran, self.titik, self.pohonnya = ukuran, titik, []
        self.daun, self.kayu = bahan_daun("daun"), bahan_daun("kayu", 0.0, 0.9)
        self.semak = bahan_daun("semak", 0.3, 0.6)
        self.tanam()
        self.hampar(jalan, pasar, lintang)
        self.tumpuk(tumpukan, lintang)
        self.rumput(jalan, pasar, rapat)
        self.atur()

    def taruh(self, mesh, letak, putaran=(0, 0, 0), skala=1.0, induk=None):
        o = bpy.data.objects.new(mesh.name, mesh)
        o.location, o.rotation_euler, o.scale = letak, putaran, (skala,) * 3
        o.parent = induk
        bpy.context.scene.collection.objects.link(o)
        return o

    def tanam(self):
        rng = self.rng
        hidup = [jaring(f"tajuk{i}", *pohon(rng), self.daun) for i in range(8)]
        kering = [jaring(f"kering{i}", *pohon(rng, True), self.daun) for i in range(2)]
        kayu = jaring("batang", *batang(rng, 9.0), self.kayu, True)
        mati = jaring("batangmati", *batang(rng, 9.0, True), self.kayu, True)
        for x, y, keadaan, baris, nomor in self.titik:
            if keadaan == "kosong":
                if rng.random() < 0.6:
                    self.taruh(mati, (x, y, rng.uniform(0.15, 0.5)), (0, 0, rng.uniform(0, 6.3)), 1.15)
                continue
            z = rng.normal(6.4, 0.45)
            miring = (rng.normal(0, 0.03), rng.normal(0, 0.03), rng.uniform(0, 2 * np.pi))
            skala = rng.normal(0.86, 0.045) if keadaan == "hidup" else rng.uniform(0.85, 1.0)
            pilih = hidup[int(rng.integers(len(hidup)))] if keadaan == "hidup" else kering[int(rng.integers(len(kering)))]
            o = self.taruh(pilih, (x, y, z), miring, skala)
            self.taruh(kayu if keadaan == "hidup" else mati, (x, y, z), miring, 1.0)
            self.pohonnya.append({"o": o, "x": x, "y": y, "z": z, "jari": 4.75 * skala, "hidup": keadaan == "hidup",
                                  "baris": baris, "nomor": nomor, "miring": miring, "goyang": rng.uniform(0, 6.3)})

    def hampar(self, jalan, pasar, lintang):
        rng, (L, W) = self.rng, self.ukuran
        cm = 8
        bentuk = (int(W * 100 / cm), int(L * 100 / cm))
        y, x = (np.arange(bentuk[0]) * cm / 100 - W / 2)[:, None], (np.arange(bentuk[1]) * cm / 100 - L / 2)[None, :]
        tepi = awan(rng, bentuk, 14) * 0.7 + awan(rng, bentuk, 5) * 0.3 - 0.5
        merah, hijau, biru = (np.zeros(bentuk) for _ in range(3))

        def lembut(jauh, batas, kabur):
            return np.clip((batas - jauh) / kabur + 0.5, 0, 1)

        for py in pasar:
            merah = np.maximum(merah, lembut(np.abs(y - py - 0.35 * np.sin(x / 7.0 + py)) + tepi * 1.1, 0.62, 0.35) * 0.85)
        for px, py, keadaan, *_ in self.titik:
            i, j = int((py + W / 2) * 100 / cm), int((px + L / 2) * 100 / cm)
            r = int(300 / cm)
            a, b, c, d = max(i - r, 0), min(i + r, bentuk[0]), max(j - r, 0), min(j + r, bentuk[1])
            if a >= b or c >= d:
                continue
            jauh = np.hypot(y[a:b] - py, x[:, c:d] - px) + tepi[a:b, c:d] * 1.3
            merah[a:b, c:d] = np.maximum(merah[a:b, c:d], lembut(jauh, 1.25 if keadaan == "kosong" else 1.75, 0.5) * (0.55 if keadaan == "kosong" else 0.9))
        for dari, lebar in [(np.abs(y - jy + 0.25 * np.sin(x / 19.0)), l) for jy, l in jalan] + [(np.abs(x - jx + 0.25 * np.sin(y / 17.0)), l) for jx, l in lintang]:
            dari = dari + tepi * 0.9
            hijau = np.maximum(hijau, lembut(dari, lebar / 2, 0.45))
            biru = np.maximum(biru, lembut(np.abs(dari - 0.95), 0.33, 0.35) * 0.85)
        # bercak rumput yang botak
        merah = np.maximum(merah, np.clip((awan(rng, bentuk, 60) + tepi * 0.45 - 0.80) * 5, 0, 0.6))
        piksel = np.ones((*bentuk, 4), np.float32)
        piksel[..., 0], piksel[..., 1], piksel[..., 2] = merah, hijau, biru
        g = bpy.data.images.new("topeng", bentuk[1], bentuk[0], float_buffer=False)
        g.colorspace_settings.name = "Non-Color"
        g.pixels.foreach_set(piksel.ravel())
        self.gersang = np.maximum(merah, hijau)
        t = np.array([[-L / 2, -W / 2, 0], [L / 2, -W / 2, 0], [L / 2, W / 2, 0], [-L / 2, W / 2, 0]])
        self.taruh(jaring("tanah", t, [[0, 1, 2, 3]], np.ones((4, 3)), bahan_tanah(g, self.ukuran)), (0, 0, 0))

    def tumpuk(self, tumpukan, lintang):
        """Pelepah kering yang disusun di antara barisan."""
        rng, L = self.rng, min([self.ukuran[0]] + [2 * abs(x) - 2 * l for x, l in lintang])
        bentuk = [jaring(f"rebah{i}", *pelepah(rng, rng.uniform(4.2, 5.2), 0.05, 0.10, 34, 0.05, np.array([0.170, 0.112, 0.062]) * rng.uniform(0.7, 1.25), buka=0.7, lipat=0.6), self.semak) for i in range(5)]
        for y in tumpukan:
            for x in np.arange(-L / 2, L / 2, 1.5):
                if rng.random() < 0.8:
                    self.taruh(bentuk[int(rng.integers(5))], (x + rng.normal(0, 0.5), y + rng.normal(0, 0.45), rng.uniform(0.08, 0.38)),
                               (rng.normal(0, 0.2), 0, rng.normal(0, 0.35) + (np.pi if rng.random() < 0.5 else 0)), rng.uniform(0.7, 1.0))

    def rumput(self, jalan, pasar, rapat):
        rng, (L, W) = self.rng, self.ukuran
        for jenis in (0, 1):
            anak = self.taruh(jaring(f"rumpun{jenis}", *rumpun(rng, jenis), self.semak), (0, 0, 0))
            n = int(L * W * (1.5 if jenis else 2.4) * rapat)
            x, y = rng.uniform(-L / 2, L / 2, n), rng.uniform(-W / 2, W / 2, n)
            g = self.gersang[np.clip((y + W / 2) * 12.5, 0, self.gersang.shape[0] - 1).astype(int), np.clip((x + L / 2) * 12.5, 0, self.gersang.shape[1] - 1).astype(int)]
            pilih = g + rng.random(n) * 0.35 < 0.42
            x, y, n = x[pilih], y[pilih], int(pilih.sum())
            # tiap segitiga kecil jadi satu rumpun: letak, arah, dan besarnya ikut segitiganya
            a, r = rng.uniform(0, 2 * np.pi, n), rng.uniform(0.55, 1.45, n)
            sudut = a[:, None] + np.array([0, 2 * np.pi / 3, 4 * np.pi / 3])
            t = np.stack([x[:, None] + r[:, None] * np.cos(sudut) * 0.1, y[:, None] + r[:, None] * np.sin(sudut) * 0.1, np.full((n, 3), 0.01)], -1).reshape(-1, 3)
            k = np.arange(n)[:, None] * 3
            induk = self.taruh(jaring(f"tebar{jenis}", t, np.column_stack([k + [0, 1, 2], np.full(n, -1)]), np.ones((len(t), 3)), self.semak), (0, 0, 0))
            induk.instance_type, induk.use_instance_faces_scale, induk.instance_faces_scale = "FACES", True, 7.6
            induk.show_instancer_for_render = False
            anak.parent = induk

    def atur(self):
        s = bpy.context.scene
        s.render.engine, s.cycles.device = "CYCLES", "CPU"
        s.cycles.use_denoising, s.cycles.denoiser = True, "OPENIMAGEDENOISE"
        s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces, s.cycles.transmission_bounces = 4, 3, 1, 3
        s.cycles.use_adaptive_sampling, s.cycles.adaptive_threshold = True, 0.03
        s.render.use_persistent_data = True
        s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
        dunia = bpy.data.worlds.new("langit")
        s.world = dunia
        dunia.use_nodes = True
        self.langit = dunia.node_tree.nodes["Background"]
        lampu = bpy.data.lights.new("matahari", "SUN")
        lampu.angle = math.radians(0.6)
        self.matahari = bpy.data.objects.new("matahari", lampu)
        s.collection.objects.link(self.matahari)
        k = bpy.data.cameras.new("drone")
        k.sensor_width, k.clip_end = 36, 500
        self.kamera = bpy.data.objects.new("drone", k)
        s.collection.objects.link(self.kamera)
        s.camera = self.kamera

    def cahaya(self, tinggi=56, arah=215, terang=5.6, biru=0.95, gelap=0.28):
        self.matahari.rotation_euler = (math.radians(90 - tinggi), 0, math.radians(arah))
        self.matahari.data.energy, self.matahari.data.color = terang, (1.0, 0.93, 0.82)
        self.langit.inputs["Color"].default_value, self.langit.inputs["Strength"].default_value = (0.50, 0.68, 1.0, 1), biru
        bpy.context.scene.view_settings.exposure = gelap

    def pandang(self, x, y, tinggi, putaran=0.0, miring=(0.0, 0.0), lebar=LEBAR_PANDANG, acuan=TINGGI):
        self.kamera.location = (x, y, tinggi)
        self.kamera.rotation_euler = (miring[1], miring[0], putaran)
        self.kamera.data.lens = 36 * acuan / lebar

    def angin(self, detik):
        """Tajuknya bergoyang sedikit, berurutan seperti ada angin yang lewat."""
        for p in self.pohonnya:
            g = 0.011 * math.sin(detik * 1.7 - p["x"] * 0.10 + p["goyang"] * 0.35) + 0.005 * math.sin(detik * 3.9 + p["goyang"])
            p["o"].rotation_euler = (p["miring"][0] + g * 0.6, p["miring"][1] + g, p["miring"][2] + g * 0.5)

    def gambar(self, alamat, lebar, tinggi, contoh, mutu=93):
        s = bpy.context.scene
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage, s.cycles.samples = lebar, tinggi, 100, contoh
        s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", mutu
        s.render.filepath = str(alamat)
        bpy.ops.render.render(write_still=True)

    def tampak(self, lebar, tinggi):
        """Letak tiap tajuk di gambar, dalam piksel."""
        from bpy_extras.object_utils import world_to_camera_view as proyeksi
        from mathutils import Vector
        bpy.context.view_layer.update()
        hasil = []
        for p in self.pohonnya:
            if not p["hidup"]:
                continue
            u, v, jauh = proyeksi(bpy.context.scene, self.kamera, Vector((p["x"], p["y"], p["z"] + 1.0)))
            jari = p["jari"] * self.kamera.data.lens / 36 * lebar / jauh
            if -0.1 < u < 1.1 and -0.15 < v < 1.15:
                hasil.append([round(u * lebar, 1), round((1 - v) * tinggi, 1), round(jari, 1)])
        return hasil


def blok():
    """Blok yang direkam dronenya: empat baris, masing-masing 34 titik tanam."""
    rng, titik = np.random.default_rng(BENIH_KEBUN), []
    for b in range(1, BARIS + 1):
        for n in range(1, NOMOR + 1):
            keadaan = "kosong" if (b, n) in KOSONG else "kering" if (b, n) in KERING else "hidup"
            titik.append((((n - 0.5) + (0.5 if b % 2 == 0 else 0)) * JARAK - (NOMOR + 0.5) * JARAK / 2 + rng.normal(0, 0.16),
                          (b - (BARIS + 1) / 2) * ANTAR + rng.normal(0, 0.16), keadaan, b, n))
    # blok tetangga di seberang jalan, cuma untuk bayangannya
    for sisi in (-1, 1):
        for n in range(-2, NOMOR + 5):
            titik.append((n * JARAK - (NOMOR + 0.5) * JARAK / 2 + 3, sisi * (1.5 * ANTAR + 15.2), "hidup", 0, 0))
    return titik


def terbang(detik):
    """Letak drone pada detik tertentu, seperti catatan GPS-nya."""
    panjang = (NOMOR - 0.5) * JARAK / 2 - LEBAR_PANDANG / 2 * (1 - TAJUK / TINGGI) + 7
    return {"x": -panjang + 2 * panjang * detik / DETIK,
            "y": 0.35 * math.sin(detik * 0.55) + 0.12 * math.sin(detik * 1.7),
            "tinggi": TINGGI + 0.25 * math.sin(detik * 0.8 + 1),
            "putaran": 0.010 * math.sin(detik * 0.45 + 0.6)}


def kebun_film():
    tengah = 1.5 * ANTAR + 7.1
    return Kebun(BENIH_KEBUN, blok(), jalan=[(-tengah, 5.0), (tengah, 5.0)], pasar=[-ANTAR, ANTAR], tumpukan=[0.0], ukuran=(430, 96),
                 lintang=[(-NOMOR * JARAK / 2 - 7.5, 5.5), (NOMOR * JARAK / 2 + 7.5, 5.5)])


def film(pilihan):
    k = kebun_film()
    k.cahaya()
    for i in range(pilihan.dari, pilihan.sampai, pilihan.langkah):
        t = terbang(i / FPS)
        k.pandang(t["x"], t["y"], t["tinggi"], t["putaran"])
        k.angin(i / FPS)
        k.gambar(pilihan.ke / f"{i:04d}.jpg", pilihan.lebar, pilihan.lebar * 9 // 16, pilihan.contoh)


def latih(pilihan):
    """Kebun lain yang dibuat acak: jarak, tinggi terbang, arah matahari, dan pohon yang hilang."""
    rng, daftar = np.random.default_rng(7000 + pilihan.benih), {}
    jarak, sisi = rng.uniform(8.2, 9.8), 190
    antar, titik = jarak * math.sqrt(3) / 2, []
    hilang, kering = rng.uniform(0.03, 0.28), rng.uniform(0.02, 0.12)
    jalan_ke = [int(x) for x in rng.choice(np.arange(-9, 10), 3, replace=False)]
    baris = np.arange(-int(sisi / 2 / antar), int(sisi / 2 / antar) + 1)
    for b in baris:
        if b in jalan_ke:
            continue
        for n in range(-int(sisi / 2 / jarak), int(sisi / 2 / jarak) + 1):
            u = rng.random()
            titik.append(((n + (b % 2) * 0.5) * jarak + rng.normal(0, 0.35), b * antar + rng.normal(0, 0.35),
                          "kosong" if u < hilang else "kering" if u < hilang + kering else "hidup", 0, 0))
    k = Kebun(8000 + pilihan.benih, titik, jalan=[(b * antar, rng.uniform(3, 6)) for b in jalan_ke],
              pasar=[(b + 0.5) * antar for b in baris[::2]], tumpukan=[(b + 0.5) * antar for b in baris[1::2]], ukuran=(sisi + 30, sisi + 30), rapat=rng.uniform(0.4, 1.0))
    for i in range(pilihan.banyak):
        k.cahaya(rng.uniform(24, 78), rng.uniform(0, 360), rng.uniform(2.8, 6.4), rng.uniform(0.45, 1.3), rng.uniform(-0.6, 0.7))
        k.pandang(rng.uniform(-50, 50), rng.uniform(-60, 60), rng.uniform(38, 62), rng.uniform(0, 2 * np.pi) if rng.random() < 0.5 else rng.normal(0, 0.1), (rng.normal(0, 0.03), rng.normal(0, 0.03)))
        nama = f"{pilihan.benih:02d}_{i:03d}.jpg"
        k.gambar(pilihan.ke / nama, pilihan.lebar, pilihan.lebar * 9 // 16, pilihan.contoh)
        daftar[nama] = k.tampak(pilihan.lebar, pilihan.lebar * 9 // 16)
    (pilihan.ke / f"letak_{pilihan.benih:02d}.json").write_text(json.dumps(daftar))


def data(pilihan):
    """Catatan tanam dan catatan terbang, yang dipakai halaman untuk mencocokkan hasil modelnya."""
    # baris satu yang paling atas di gambar
    tanam = [{"baris": BARIS + 1 - b, "nomor": n, "x": round(x, 2), "y": round(y, 2), "keadaan": k} for x, y, k, b, n in blok() if b]
    jalur = [{kunci: round(nilai, 4) for kunci, nilai in terbang(i / 4).items()} for i in range(DETIK * 4 + 1)]
    (pilihan.ke / "kebun.json").write_text(json.dumps({"tanam": tanam, "terbang": jalur, "tiap": 0.25, "lensa": TINGGI / LEBAR_PANDANG, "tajuk": TAJUK, "detik": DETIK}))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("kerja", choices=["film", "latih", "data"])
    p.add_argument("--dari", type=int, default=0)
    p.add_argument("--sampai", type=int, default=1)
    p.add_argument("--langkah", type=int, default=1)
    p.add_argument("--benih", type=int, default=0)
    p.add_argument("--banyak", type=int, default=40)
    p.add_argument("--lebar", type=int, default=1280)
    p.add_argument("--contoh", type=int, default=48)
    p.add_argument("--ke", type=Path, default=Path("hasil"))
    pilihan = p.parse_args()
    pilihan.ke.mkdir(parents=True, exist_ok=True)
    {"film": film, "latih": latih, "data": data}[pilihan.kerja](pilihan)
