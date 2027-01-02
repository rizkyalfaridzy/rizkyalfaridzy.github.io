"""
Membuat satu hari di kantor cabang bank, dari jam 08.00 sampai 15.00, dilihat dari kamera di sudut atas.
Satu gambar untuk tiap menit. Antreannya dihitung dulu: kapan orang datang, dan berapa lama dilayani.

    python antrean.py film --orang orang.blend --dari 0 --sampai 30
    python antrean.py data                        jumlah orang yang sebenarnya, untuk menguji modelnya

author: Rizky Alfaridzy
"""

import argparse
import json
import math
import zlib
from itertools import pairwise
from pathlib import Path

import bpy
import numpy as np

BUKA, TUTUP = 8 * 60, 15 * 60
BENIH_HARI = 23
# rata-rata orang yang datang tiap menit, menurut jamnya
RAMAI = [(480, 0.34), (540, 0.50), (590, 0.60), (610, 0.80), (680, 0.78), (715, 0.52), (760, 0.38), (800, 0.60), (835, 0.66), (865, 0.44), (889, 0.34), (890, 0.0)]
LAYANAN, TELLER = 3.25, 2
LOKET = [-2.5, 0.0, 2.5]
LORONG, RENTANG, JARAK_ORANG, TIAP_LORONG = 1.45, 1.05, 0.80, 8
STAF = ["Business_Female_01", "Business_Male_05"]
SATPAM = "Security_Male_01"
KAMERA = {"letak": (-5.75, -4.35, 3.95), "lihat": (0.95, 1.05, 0.28), "lensa": 22.5}


def hari():
    """Siapa datang jam berapa, mulai dilayani jam berapa, di loket mana, dan selesai jam berapa."""
    rng = np.random.default_rng(BENIH_HARI)
    jam, laju = zip(*RAMAI, strict=True)
    datang, t = [], BUKA + 0.4
    while t < TUTUP:
        t += rng.exponential(1 / 0.9)
        if rng.random() < np.interp(t, jam, laju) / 0.9:
            datang.append(t)
    kosong, orang = [BUKA + 0.5] * TELLER, []
    for i, t in enumerate(datang):
        k = int(np.argmin(kosong))
        mulai = max(t + 0.35, kosong[k] + 0.25)
        lama = float(np.clip(rng.lognormal(math.log(LAYANAN) - 0.10, 0.45), 1.2, 9))
        kosong[k] = mulai + lama
        orang.append({"ke": i, "datang": t, "mulai": mulai, "selesai": mulai + lama, "loket": k})
    # yang duduk menunggu layanan lain, tidak ikut antre di teller
    duduk, t = [], BUKA + 4
    while t < TUTUP - 15:
        duduk.append({"datang": t, "selesai": t + rng.uniform(14, 42), "kursi": None})
        t += rng.exponential(9.5)
    for i, d in enumerate(duduk):
        terpakai = {x["kursi"] for x in duduk[:i] if x["selesai"] + 1 > d["datang"]}
        bebas = [k for k in range(6) if k not in terpakai]
        d["kursi"] = int(rng.choice(bebas)) if bebas else None
    return orang, [d for d in duduk if d["kursi"] is not None]


def tempat(i):
    """Letak orang ke-i dari depan antrean, dan ke mana dia menghadap."""
    lorong, n = divmod(i, TIAP_LORONG)
    x = -2.85 + n * JARAK_ORANG
    return (x if lorong % 2 == 0 else -x, LORONG - lorong * RENTANG, -90 if lorong % 2 == 0 else 90)


PINTU = (5.6, -2.9)


def menit_ke(i, pelanggan):
    """Semua orang yang terlihat pada satu menit. Yang antre ditandai, supaya bisa dihitung."""
    t, (orang, duduk) = BUKA + i, hari()
    ada, dipakai = [], {}
    rng = np.random.default_rng(500 + i)

    def siapa(kunci):
        """Orang yang sama memakai tubuh yang sama selama dia ada di dalam."""
        r = np.random.default_rng(zlib.crc32(repr(kunci).encode()))
        for k in r.permutation(len(pelanggan)):
            if k not in dipakai.values():
                dipakai[kunci] = int(k)
                return pelanggan[int(k)]
        return pelanggan[int(r.integers(len(pelanggan)))]

    hadir = sorted([("a", o["ke"], o) for o in orang if o["datang"] <= t < o["selesai"] + 0.5] + [("d", d["kursi"] * 1000 + int(d["datang"]), d) for d in duduk if d["datang"] <= t < d["selesai"]],
                   key=lambda x: x[2]["datang"])
    antre = [o for o in orang if o["datang"] <= t < o["mulai"]]
    urutan = {o["ke"]: k for k, o in enumerate(sorted(antre, key=lambda o: o["datang"]))}
    for jenis, nomor, o in hadir:
        badan = siapa((jenis, nomor))
        # sikapnya bertahan dua sampai empat menit, tidak berganti tiap gambar
        s = np.random.default_rng((nomor * 7919 + int((t + nomor % 3) // 3)) % 2**32)
        sikap = str(s.choice(["berdiri0", "berdiri1", "berdiri2", "berdiri3", "telepon0", "bicara0"], p=[0.2, 0.18, 0.16, 0.16, 0.24, 0.06]))
        geser = s.normal(0, 0.05, 2) + rng.normal(0, 0.012, 2)
        if jenis == "d":
            ada.append({"badan": badan, "sikap": f"duduk{nomor % 2}", "x": 4.72, "y": -0.35 + o["kursi"] * 0.62, "arah": -90 + s.normal(0, 7), "apa": "duduk"})
        elif nomor in urutan:
            x, y, arah = tempat(urutan[nomor])
            baru = t - o["datang"] < 0.55
            if baru:
                u = rng.uniform(0.25, 0.85)
                x, y = PINTU[0] + (x - PINTU[0]) * u, PINTU[1] + (y - PINTU[1]) * u
                arah, sikap = math.degrees(math.atan2(tempat(urutan[nomor])[1] - PINTU[1], tempat(urutan[nomor])[0] - PINTU[0])) + 90, f"jalan{nomor % 2}"
            ada.append({"badan": badan, "sikap": sikap, "x": x + geser[0], "y": y + geser[1], "arah": arah + s.normal(0, 16), "apa": "datang" if baru else "antre"})
        elif t < o["selesai"]:
            ada.append({"badan": badan, "sikap": str(s.choice(["berdiri0", "berdiri1", "bicara0", "bicara1"])), "x": LOKET[o["loket"]] + geser[0], "y": 2.42 + geser[1] * 0.5, "arah": 180 + s.normal(0, 9), "apa": "dilayani"})
        else:
            u = rng.uniform(0.3, 0.9)
            x0, y0 = 3.95, 2.0
            ada.append({"badan": badan, "sikap": f"jalan{nomor % 2}", "x": x0 + (PINTU[0] - x0) * u, "y": y0 + (PINTU[1] - y0) * u, "arah": 15, "apa": "pulang"})
    for k, nama in enumerate(STAF):
        s = np.random.default_rng(900 + k * 50 + i // 4)
        ada.append({"badan": nama, "sikap": str(s.choice(["berdiri0", "berdiri2", "bicara0", "bicara1"])), "x": LOKET[k] + s.normal(0, 0.08), "y": 4.05, "arah": s.normal(0, 14), "apa": "petugas"})
    s = np.random.default_rng(1200 + i // 7)
    ada.append({"badan": SATPAM, "sikap": str(s.choice(["berdiri0", "berdiri1", "berdiri3"])), "x": 5.35 + s.normal(0, 0.12), "y": -1.35 + s.normal(0, 0.2), "arah": -60 + s.normal(0, 30), "apa": "petugas"})
    return ada


def bahan(nama, warna, kasar=0.5, logam=0.0, terang=0.0, **lain):
    b = bpy.data.materials.new(nama)
    b.use_nodes = True
    u = b.node_tree.nodes["Principled BSDF"]
    u.inputs["Base Color"].default_value, u.inputs["Roughness"].default_value, u.inputs["Metallic"].default_value = (*warna, 1), kasar, logam
    if terang:
        u.inputs["Emission Color"].default_value, u.inputs["Emission Strength"].default_value = (*warna, 1), terang
    for k, v in lain.items():
        u.inputs[k.replace("_", " ")].default_value = v
    return b


class Cabang:
    def __init__(self, orang):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if orang:
            with bpy.data.libraries.load(str(orang)) as (ada, ambil):
                ambil.meshes = ada.meshes
        self.pelanggan = sorted({m.name.split("|")[0] for m in bpy.data.meshes} - {SATPAM, "Business_Female_04", *STAF})
        self.isi = bpy.context.scene.collection.objects
        self.orang, self.ubun = [], {}
        self.bahan()
        self.ruang()
        self.loket()
        self.antrean()
        self.kursi()
        self.hiasan()
        self.atur()

    def kotak(self, letak, ukuran, bahan, tumpul=0.008, putar=0.0):
        bpy.ops.mesh.primitive_cube_add(size=1, location=letak, rotation=(0, 0, putar))
        o = bpy.context.object
        o.scale = ukuran
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        if tumpul:
            m = o.modifiers.new("tumpul", "BEVEL")
            m.width, m.segments, m.limit_method = tumpul, 2, "ANGLE"
        o.data.materials.append(bahan)
        return o

    def tabung(self, letak, jari, tinggi, bahan, sisi=28):
        bpy.ops.mesh.primitive_cylinder_add(vertices=sisi, radius=jari, depth=tinggi, location=letak)
        o = bpy.context.object
        bpy.ops.object.shade_auto_smooth()
        o.data.materials.append(bahan)
        return o

    def tulisan(self, isi, letak, besar, bahan, putar=(math.pi / 2, 0, 0)):
        c = bpy.data.curves.new(isi, "FONT")
        c.body, c.size, c.align_x, c.align_y, c.extrude = isi, besar, "CENTER", "CENTER", 0.006
        o = bpy.data.objects.new(isi, c)
        o.location, o.rotation_euler = letak, putar
        c.materials.append(bahan)
        self.isi.link(o)
        return o

    def bahan(self):
        self.b = {
            "dinding": bahan("dinding", (0.74, 0.72, 0.69), 0.85), "putih": bahan("putih", (0.80, 0.79, 0.77), 0.28), "biru": bahan("biru", (0.018, 0.038, 0.095), 0.32),
            "kayu": bahan("kayu", (0.300, 0.168, 0.085), 0.48), "kayugelap": bahan("kayugelap", (0.155, 0.082, 0.042), 0.5), "baja": bahan("baja", (0.62, 0.62, 0.63), 0.28, 1.0),
            "hitam": bahan("hitam", (0.014, 0.014, 0.016), 0.35), "layar": bahan("layar", (0.10, 0.20, 0.36), 0.3, terang=0.9), "nyala": bahan("nyala", (1.0, 0.86, 0.62), 0.5, terang=7.0),
            "mati": bahan("mati", (0.10, 0.11, 0.13), 0.5), "kain": bahan("kain", (0.040, 0.066, 0.130), 0.9), "jingga": bahan("jingga", (0.72, 0.30, 0.055), 0.6),
            "tali": bahan("tali", (0.030, 0.050, 0.125), 0.7), "pot": bahan("pot", (0.50, 0.49, 0.47), 0.6), "luar": bahan("luar", (0.44, 0.43, 0.41), 0.95), "pagar": bahan("pagar", (0.050, 0.105, 0.028), 0.9),
            "kaca": bahan("kaca", (0.93, 0.97, 0.98), 0.02, Transmission_Weight=1.0, IOR=1.06), "merah": bahan("merah", (0.55, 0.045, 0.030), 0.5),
        }
        # lantai keramik besar, agak mengilap
        b = self.b["lantai"] = bahan("lantai", (0.6, 0.6, 0.6), 0.17)
        n, s, u = b.node_tree.nodes, b.node_tree.links, b.node_tree.nodes["Principled BSDF"]
        k, t, c = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexBrick"), n.new("ShaderNodeTexNoise")
        t.offset, t.squash = 0.0, 1.0
        t.inputs["Color1"].default_value, t.inputs["Color2"].default_value, t.inputs["Mortar"].default_value = (0.560, 0.535, 0.500, 1), (0.505, 0.482, 0.450, 1), (0.250, 0.235, 0.215, 1)
        t.inputs["Scale"].default_value, t.inputs["Mortar Size"].default_value, t.inputs["Brick Width"].default_value, t.inputs["Row Height"].default_value = 1.0, 0.0035, 0.8, 0.8
        c.inputs["Scale"].default_value, c.inputs["Detail"].default_value = 2.2, 8
        m = n.new("ShaderNodeMapRange")
        m.inputs["To Min"].default_value, m.inputs["To Max"].default_value = 0.11, 0.30
        s.new(k.outputs["Object"], t.inputs["Vector"])
        s.new(k.outputs["Object"], c.inputs["Vector"])
        s.new(c.outputs["Fac"], m.inputs["Value"])
        s.new(m.outputs["Result"], u.inputs["Roughness"])
        s.new(t.outputs["Color"], u.inputs["Base Color"])

    def ruang(self):
        b = self.b
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.4, 0))
        o = bpy.context.object
        o.scale = (12.6, 11.2, 1)
        bpy.ops.object.transform_apply(scale=True)
        o.data.materials.append(b["lantai"])
        self.kotak((0, 5.75, 2.05), (12.6, 0.1, 4.1), b["dinding"], 0)
        self.kotak((-6.35, 0.4, 2.05), (0.1, 11.2, 4.1), b["dinding"], 0)
        self.kotak((0, -5.25, 2.05), (12.6, 0.1, 4.1), b["dinding"], 0)
        self.kotak((0, 0.4, 4.15), (12.6, 11.2, 0.1), b["putih"], 0)
        # dinding kaca di sisi kanan, arah datangnya matahari pagi
        self.kotak((6.3, 0.4, 3.45), (0.16, 11.2, 1.35), b["dinding"], 0)
        self.kotak((6.3, 0.4, 0.06), (0.16, 11.2, 0.12), b["hitam"], 0)
        for y in np.arange(-5.1, 5.9, 1.55):
            self.kotak((6.3, y, 1.45), (0.10, 0.06, 2.7), b["hitam"], 0.004)
        k = self.kotak((6.3, 0.4, 1.45), (0.012, 11.0, 2.7), b["kaca"], 0)
        k.visible_shadow = False
        self.kotak((11, 0.4, -0.16), (9, 30, 0.1), b["luar"], 0)
        self.kotak((9.6, 0.4, 0.45), (0.7, 30, 1.1), b["pagar"], 0.05)
        # gagang pintu dan karpetnya
        self.kotak((6.18, -2.85, 1.05), (0.05, 0.04, 0.9), b["baja"])
        self.kotak((6.18, -2.62, 1.05), (0.05, 0.04, 0.9), b["baja"])
        self.kotak((5.3, -2.75, 0.008), (1.3, 1.9, 0.016), b["kain"], 0.004)

    def loket(self):
        b = self.b
        for x in np.arange(-5.9, 5.95, 0.115):
            self.kotak((x, 5.66, 2.05), (0.062, 0.06, 4.1), b["kayu"], 0.004)
        self.kotak((0, 3.28, 0.52), (8.1, 0.62, 1.04), b["biru"], 0.012)
        self.kotak((0, 2.955, 0.10), (8.1, 0.03, 0.20), b["hitam"], 0)
        self.kotak((0, 3.20, 1.075), (8.3, 0.92, 0.055), b["putih"], 0.012)
        self.kotak((0, 2.962, 0.94), (8.1, 0.022, 0.035), b["nyala"], 0)
        for x in (-4.05, -1.25, 1.25, 4.05):
            self.kotak((x, 3.28, 1.36), (0.05, 0.74, 0.54), b["kayu"], 0.006)
        for k, x in enumerate(LOKET):
            buka = k < TELLER
            self.kotak((x + 0.78, 3.38, 1.30), (0.44, 0.03, 0.28), b["hitam"], 0.01, 0.35)
            self.kotak((x + 0.775, 3.397, 1.30), (0.41, 0.012, 0.25), b["layar" if buka else "hitam"], 0, 0.35)
            self.kotak((x + 0.78, 3.40, 1.13), (0.05, 0.05, 0.10), b["hitam"])
            self.kotak((x - 0.62, 3.22, 1.125), (0.24, 0.32, 0.05), b["putih"], 0.01)
            # papan nomor loket di atasnya
            self.kotak((x, 3.05, 2.72), (1.05, 0.08, 0.46), b["biru"], 0.02)
            self.tulisan(str(k + 1), (x - 0.30, 3.0, 2.715), 0.36, b["nyala" if buka else "mati"])
            self.tulisan("Teller", (x + 0.14, 3.0, 2.72), 0.17, b["nyala" if buka else "mati"])
            for s in (-0.4, 0.4):
                self.kotak((x + s, 3.05, 3.52), (0.018, 0.018, 1.16), b["baja"], 0)
        # loket tiga tidak dibuka
        self.kotak((LOKET[2], 3.02, 1.24), (0.46, 0.02, 0.27), b["jingga"], 0.008)
        self.tulisan("TUTUP", (LOKET[2], 3.005, 1.24), 0.125, b["putih"])
        self.kotak((0, 5.05, 0.55), (7.6, 0.45, 1.1), b["kayugelap"], 0.01)
        for x in (-3.0, -0.9, 1.6):
            self.kotak((x, 5.0, 1.24), (0.55, 0.32, 0.28), b["putih"], 0.015)

    def antrean(self):
        b = self.b
        batas = [LORONG + RENTANG / 2 - k * RENTANG for k in range(4)]
        for k, y in enumerate(batas):
            dari, ke = -3.35, 3.35
            if 0 < k < 3:
                dari, ke = (dari, ke - 1.0) if k % 2 == 1 else (dari + 1.0, ke)
            tiang = np.linspace(dari, ke, 5)
            for x in tiang:
                self.tabung((x, y, 0.49), 0.026, 0.98, b["baja"])
                self.tabung((x, y, 0.012), 0.155, 0.024, b["baja"])
                self.tabung((x, y, 0.985), 0.036, 0.05, b["hitam"])
            for p, q in pairwise(tiang):
                self.kotak(((p + q) / 2, y, 0.90), (q - p - 0.05, 0.006, 0.055), b["tali"], 0)

    def kursi(self):
        b = self.b
        self.kotak((4.83, 1.2, 0.36), (0.07, 3.9, 0.06), b["baja"])
        for y in (-0.5, 1.2, 2.9):
            self.kotak((4.83, y, 0.17), (0.5, 0.05, 0.34), b["baja"])
        for k in range(6):
            y = -0.35 + k * 0.62
            self.kotak((4.80, y, 0.43), (0.47, 0.54, 0.055), b["biru"], 0.02)
            s = self.kotak((5.08, y, 0.72), (0.05, 0.54, 0.50), b["biru"], 0.02)
            s.rotation_euler = (0, math.radians(12), 0)

    def hiasan(self):
        b = self.b
        from kebun import bahan_daun, jaring, kumpul, pelepah, putar
        daun, rng = bahan_daun("daunhias", 0.15, 0.4), np.random.default_rng(3)
        bagian = []
        for i in range(17):
            t, m, w = pelepah(rng, rng.uniform(0.95, 1.5), math.radians(rng.uniform(58, 84)), math.radians(rng.uniform(45, 85)), 20, 0.05, np.array([0.045, 0.120, 0.028]) * rng.uniform(0.7, 1.4), buka=0.42)
            bagian.append((putar(t, i * 2.4), m, w))
        m = jaring("palemhias", *kumpul(bagian), daun)
        for x, y in ((-5.55, 2.55), (5.55, 4.75), (5.75, -4.3)):
            o = bpy.data.objects.new("palemhias", m)
            o.location, o.rotation_euler, o.scale = (x, y, 0.50), (0, 0, x + y), (1.15,) * 3
            self.isi.link(o)
            self.tabung((x, y, 0.26), 0.25, 0.52, b["pot"])
        self.kotak((-6.27, -1.1, 1.85), (0.03, 2.6, 1.4), b["biru"], 0.01)
        self.kotak((3.95, -1.95, 0.60), (0.42, 0.42, 1.2), b["putih"], 0.02)
        self.kotak((3.95, -2.05, 1.30), (0.36, 0.06, 0.26), b["layar"], 0.01)

    def atur(self):
        s = bpy.context.scene
        s.render.engine, s.cycles.device = "CYCLES", "CPU"
        s.cycles.use_denoising, s.cycles.denoiser = True, "OPENIMAGEDENOISE"
        s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces, s.cycles.transparent_max_bounces = 7, 4, 3, 12
        s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
        s.cycles.sample_clamp_indirect = 3.0
        s.cycles.use_adaptive_sampling, s.cycles.adaptive_threshold = True, 0.02
        s.render.use_persistent_data = True
        s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = "AgX", "AgX - Medium High Contrast", 0.22
        d = bpy.data.worlds.new("langit")
        s.world = d
        d.use_nodes = True
        self.langit = d.node_tree.nodes["Background"]
        for x in (-4.4, -1.5, 1.5, 4.4):
            for y in (-3.4, -0.6, 2.2, 4.4):
                l = bpy.data.lights.new("lampu", "AREA")
                l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", 1.2, 0.3, 34, (1.0, 0.950, 0.880)
                o = bpy.data.objects.new("lampu", l)
                o.location = (x, y, 4.08)
                self.isi.link(o)
        m = bpy.data.lights.new("matahari", "SUN")
        m.angle = math.radians(0.8)
        self.matahari = bpy.data.objects.new("matahari", m)
        self.isi.link(self.matahari)
        k = bpy.data.cameras.new("kamera")
        k.lens, k.sensor_width, k.clip_end = KAMERA["lensa"], 36, 200
        o = bpy.data.objects.new("kamera", k)
        self.isi.link(o)
        s.camera = self.kamera = o
        self.arahkan()

    def taruh(self, ada):
        for o in self.orang:
            bpy.data.objects.remove(o)
        self.orang = []
        for a in ada:
            m = bpy.data.meshes.get(f"{a['badan']}|{a['sikap']}") or bpy.data.meshes[f"{a['badan']}|berdiri0"]
            o = bpy.data.objects.new("orang", m)
            o.location = (a["x"], a["y"], 0.08 if a["apa"] == "duduk" else 0.0)
            o.rotation_euler = (0, 0, math.radians(a["arah"]))
            self.isi.link(o)
            self.orang.append(o)

    def waktu(self, i, terang=1.0):
        """Letak matahari dan cahaya dari luar pada satu menit."""
        jam = (BUKA + i) / 60
        naik, pagi = 90 - abs(jam - 11.85) * 15.2, jam < 11.85
        self.matahari.rotation_euler = (0, math.radians((90 - naik) * (1 if pagi else -1)), math.radians(18))
        self.matahari.data.energy, self.matahari.data.color = 5.2 * terang * min(1, max(0, naik / 35)), (1.0, 0.90 + 0.06 * min(1, naik / 70), 0.76 + 0.16 * min(1, naik / 70))
        self.langit.inputs["Color"].default_value, self.langit.inputs["Strength"].default_value = (0.62, 0.78, 1.0, 1), 1.5 * terang

    def menit(self, i):
        ada = menit_ke(i, self.pelanggan)
        self.taruh(ada)
        self.waktu(i)
        return ada

    def arahkan(self, geser=(0, 0, 0), lirik=(0, 0, 0), lensa=1.0):
        from mathutils import Vector
        letak = Vector(KAMERA["letak"]) + Vector(geser)
        self.kamera.location = letak
        self.kamera.rotation_euler = (Vector(KAMERA["lihat"]) + Vector(lirik) - letak).to_track_quat("-Z", "Y").to_euler()
        self.kamera.data.lens = KAMERA["lensa"] * lensa

    def kepala(self, lebar, tinggi):
        """Kepala yang terlihat dari kamera: letaknya di gambar, besarnya, dan berapa bagian yang tidak tertutup."""
        from mathutils import Vector
        bpy.context.view_layer.update()
        graf, mata, hasil = bpy.context.evaluated_depsgraph_get(), self.kamera.matrix_world.translation.copy(), []
        sumbu = self.kamera.matrix_world.to_3x3()
        for o in self.orang:
            if o.data.name not in self.ubun:
                t = np.empty(len(o.data.vertices) * 3, np.float32)
                o.data.vertices.foreach_get("co", t)
                t = t.reshape(-1, 3)
                self.ubun[o.data.name] = Vector(t[t[:, 2] > t[:, 2].max() - 0.05].mean(0)) - Vector((0, 0, 0.09))
            pusat = o.matrix_world @ self.ubun[o.data.name]
            tampak = 0
            for dx, dy in ((0, 0), (-0.07, 0), (0.07, 0), (0, 0.08), (0, -0.07), (0.05, 0.06), (-0.05, 0.06)):
                arah = pusat + sumbu @ Vector((dx, dy, 0)) - mata
                kena, _, _, _, benda, _ = bpy.context.scene.ray_cast(graf, mata, arah.normalized(), distance=arah.length - 0.02)
                tampak += (not kena) or benda.original == o
            x, y, jauh = self.titik(*pusat, lebar, tinggi)
            r = 0.145 * self.kamera.data.lens / 36 * lebar / jauh
            if 0 < x < lebar and 0 < y < tinggi:
                hasil.append([x, y, round(r, 2), round(tampak / 7, 2)])
        return hasil

    def titik(self, x, y, z, lebar, tinggi):
        from bpy_extras.object_utils import world_to_camera_view as proyeksi
        from mathutils import Vector
        u, v, jauh = proyeksi(bpy.context.scene, self.kamera, Vector((x, y, z)))
        return round(u * lebar, 1), round((1 - v) * tinggi, 1), round(jauh, 2)


def film(pilihan):
    c = Cabang(pilihan.orang)
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y, s.cycles.samples = pilihan.lebar, pilihan.lebar * 9 // 16, pilihan.contoh
    s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 93
    for i in range(pilihan.dari, min(pilihan.sampai, TUTUP - BUKA), pilihan.langkah):
        c.menit(i)
        s.render.filepath = str(pilihan.ke / f"{i:04d}.jpg")
        bpy.ops.render.render(write_still=True)


def latih(pilihan):
    """Hari lain yang dibuat acak, dengan kamera yang letaknya sedikit bergeser."""
    c, rng, daftar = Cabang(pilihan.orang), np.random.default_rng(4000 + pilihan.benih), {}
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y, s.cycles.samples = pilihan.lebar, pilihan.lebar * 9 // 16, pilihan.contoh
    s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 92
    lampu = {o: o.data.energy for o in s.collection.objects if o.type == "LIGHT" and o.data.type == "AREA"}
    sikap = ["berdiri0", "berdiri1", "berdiri2", "berdiri3", "telepon0", "bicara0", "bicara1", "jalan0", "jalan1"]
    for i in range(pilihan.banyak):
        badan = [str(b) for b in rng.permutation(c.pelanggan)]
        ada = []
        for k in range(int(rng.integers(0, 22))):
            x, y, arah = tempat(k)
            ada.append({"badan": badan.pop(), "sikap": str(rng.choice(sikap)), "x": x + rng.normal(0, 0.14), "y": y + rng.normal(0, 0.12), "arah": arah + rng.normal(0, 35), "apa": "antre"})
        for k in range(int(rng.integers(0, 4))):
            ada.append({"badan": badan.pop(), "sikap": str(rng.choice(sikap)), "x": LOKET[k % 3] + rng.normal(0, 0.15), "y": 2.42, "arah": 180 + rng.normal(0, 25), "apa": "dilayani"})
        for _ in range(int(rng.integers(0, 6))):
            if badan:
                ada.append({"badan": badan.pop(), "sikap": str(rng.choice(sikap)), "x": rng.uniform(-4.6, 5.5), "y": rng.uniform(-3.4, 2.0), "arah": rng.uniform(0, 360), "apa": "lewat"})
        for k in range(6):
            if badan and rng.random() < 0.4:
                ada.append({"badan": badan.pop(), "sikap": f"duduk{rng.integers(2)}", "x": 4.72, "y": -0.35 + k * 0.62, "arah": -90 + rng.normal(0, 10), "apa": "duduk"})
        for k in range(3):
            if rng.random() < 0.75:
                ada.append({"badan": ["Business_Female_01", "Business_Male_05", "Business_Female_04"][k], "sikap": str(rng.choice(sikap[:7])), "x": LOKET[k] + rng.normal(0, 0.25), "y": 4.05, "arah": rng.normal(0, 30), "apa": "petugas"})
        ada.append({"badan": SATPAM, "sikap": str(rng.choice(sikap)), "x": 5.35 + rng.normal(0, 0.2), "y": rng.uniform(-3.5, -0.8), "arah": rng.uniform(0, 360), "apa": "petugas"})
        c.taruh(ada)
        c.waktu(int(rng.integers(0, 420)), rng.uniform(0.6, 1.3))
        kuat = rng.uniform(0.7, 1.3)
        for o, e in lampu.items():
            o.data.energy = e * kuat
        c.arahkan(rng.normal(0, 0.16, 3), rng.normal(0, 0.16, 3), rng.uniform(0.94, 1.08))
        nama = f"{pilihan.benih:02d}_{i:03d}.jpg"
        s.render.filepath = str(pilihan.ke / nama)
        bpy.ops.render.render(write_still=True)
        k = c.kepala(pilihan.lebar, pilihan.lebar * 9 // 16)
        daftar[nama] = {"ada": [x[:3] for x in k if x[3] >= 0.4], "samar": [x[:3] for x in k if 0 < x[3] < 0.4]}
    (pilihan.ke / f"letak_{pilihan.benih:02d}.json").write_text(json.dumps(daftar))


def data(pilihan):
    """Jumlah yang sebenarnya tiap menit, dan letak kameranya supaya titik di gambar bisa dijadikan letak di lantai."""
    c = Cabang(None)
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = 1280, 720
    bpy.context.view_layer.update()
    kiri, kanan, bawah, atas = -3.45, 3.45, LORONG - 2.5 * RENTANG, LORONG + RENTANG / 2
    daerah = [(kiri, bawah), (kanan, bawah), (kanan, atas), (kiri, atas)]
    menit = []
    for i in range(TUTUP - BUKA):
        ada = menit_ke(i, [f"x{k}" for k in range(40)])
        # yang baru datang dan sudah masuk jalurnya ikut dihitung
        menit.append({"di_jalur": int(sum(kiri < a["x"] < kanan and bawah < a["y"] < atas for a in ada))} | {k: sum(a["apa"] == k for a in ada) for k in ("antre", "dilayani", "datang", "pulang", "duduk")})
    isi = {"buka": BUKA, "menit": menit, "kamera": {**KAMERA, "matriks": [round(x, 6) for r in c.kamera.matrix_world for x in r]}, "daerah": daerah,
           "daerah_gambar": [c.titik(x, y, 0, 1280, 720)[:2] for x, y in daerah]}
    (pilihan.ke / "antrean.json").write_text(json.dumps(isi))
    q = [m["di_jalur"] for m in menit]
    print("paling panjang", max(q), "jam", (BUKA + int(np.argmax(q))) / 60, "| tiap setengah jam", [max(q[k : k + 30]) for k in range(0, 420, 30)], "| akhir", q[-5:])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("kerja", choices=["film", "latih", "data"])
    p.add_argument("--orang", type=Path, default=Path("orang.blend"))
    p.add_argument("--dari", type=int, default=0)
    p.add_argument("--sampai", type=int, default=1)
    p.add_argument("--langkah", type=int, default=1)
    p.add_argument("--benih", type=int, default=0)
    p.add_argument("--banyak", type=int, default=40)
    p.add_argument("--lebar", type=int, default=1280)
    p.add_argument("--contoh", type=int, default=64)
    p.add_argument("--ke", type=Path, default=Path("hasil"))
    pilihan = p.parse_args()
    pilihan.ke.mkdir(parents=True, exist_ok=True)
    {"film": film, "latih": latih, "data": data}[pilihan.kerja](pilihan)
