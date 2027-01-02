"""
Menyiapkan orang-orang tiga dimensi untuk video antrean: tiap orang dibekukan dalam beberapa sikap,
lalu disimpan jadi satu berkas Blender.

Modelnya dari Microsoft Rocketbox (lisensi MIT), jadi tidak ada orang sungguhan di videonya.

    python orang.py --bahan orang/bahan --gerak orang/gerak --ke orang.blend

author: Rizky Alfaridzy
"""

import argparse
import re
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

BERDIRI = ["idle_neutral_01", "idle_neutral_02", "idle_neutral_03", "idle_neutral_04", "idle_neutral_05", "idle_waiting_01", "idle_look_around_01", "idle_look_around_02", "idle_shake_leg_01"]
TELEPON, JALAN = ["cell_phone_textmessage"], ["walk_neutral_01", "walk_neutral_02", "walk_slow_01", "walk_stroll_01"]
DUDUK, BICARA = ["sit_chair_idle_neutral_01", "sit_chair_idle_waiting_01", "sit_chair_idle_relaxed_01"], ["gestic_talk_neutral_01", "gestic_listen_neutral_01", "gestic_talk_relaxed_01"]
SIKAP = {"berdiri": (BERDIRI, 4), "telepon": (TELEPON, 1), "bicara": (BICARA, 2), "jalan": (JALAN, 2), "duduk": (DUDUK, 2)}


def bahan(nama, warna, bening):
    b = bpy.data.materials.new(nama)
    b.use_nodes = True
    n, s = b.node_tree.nodes, b.node_tree.links
    utama = n["Principled BSDF"]
    utama.inputs["Roughness"].default_value, utama.inputs["Specular IOR Level"].default_value = 0.62, 0.3
    g = n.new("ShaderNodeTexImage")
    g.image = bpy.data.images.load(str(warna))
    g.image.pack()
    s.new(g.outputs["Color"], utama.inputs["Base Color"])
    if bening:
        s.new(g.outputs["Alpha"], utama.inputs["Alpha"])
    return b


def gerakan(alamat):
    """Kerangka yang bergerak, beserta gerakannya."""
    lama, aksi = set(bpy.data.objects), set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=str(alamat))
    pilih = next(a for a in bpy.data.actions if a not in aksi and re.match(r"Bip01(\.\d+)?\|", a.name))
    rangka = next(o for o in bpy.data.objects if o not in lama and o.type == "ARMATURE")
    return rangka, pilih.frame_range


def tiru(badan, contoh):
    """Menyalin sikap satu kerangka ke kerangka lain yang sikap awalnya berbeda, tulang demi tulang dari pinggulnya."""
    ke_badan = badan.matrix_world.to_3x3().normalized().inverted() @ contoh.matrix_world.to_3x3().normalized()
    jadi = {}
    for b in badan.pose.bones:
        awal, induk = b.bone.matrix_local, b.parent
        dasar = jadi[induk.name] @ induk.bone.matrix_local.inverted() @ awal if induk else awal.copy()
        asal = contoh.pose.bones.get(b.name)
        if asal is None:
            putar = Matrix.Identity(4)
        else:
            putar = (dasar.to_3x3().normalized().inverted() @ ke_badan @ asal.matrix.to_3x3().normalized()).to_4x4()
        if induk is None and asal is not None:
            # pinggulnya ikut naik turun, supaya yang duduk memang duduk
            geser = dasar.inverted() @ Matrix.Translation(ke_badan @ asal.matrix.translation)
            putar = Matrix.Translation(geser.translation) @ putar
        b.matrix_basis = putar
        jadi[b.name] = dasar @ putar
    bpy.context.view_layer.update()


def polos(asal, titik, nama):
    """Mesh yang isinya cuma bentuk, letak gambar, dan bahannya. Bobot tulangnya tidak dipakai lagi."""
    sudut, muka = np.empty(len(asal.loops), np.int32), len(asal.polygons)
    asal.loops.foreach_get("vertex_index", sudut)
    mulai, bahan_ke = np.empty(muka, np.int32), np.empty(muka, np.int32)
    asal.polygons.foreach_get("loop_start", mulai)
    asal.polygons.foreach_get("material_index", bahan_ke)
    uv = np.empty(len(asal.loops) * 2, np.float32)
    asal.uv_layers[0].uv.foreach_get("vector", uv)
    m = bpy.data.meshes.new(nama)
    m.vertices.add(len(titik))
    m.vertices.foreach_set("co", titik.ravel())
    m.loops.add(len(sudut))
    m.loops.foreach_set("vertex_index", sudut)
    m.polygons.add(muka)
    m.polygons.foreach_set("loop_start", mulai)
    for b in asal.materials:
        m.materials.append(b)
    m.polygons.foreach_set("material_index", bahan_ke)
    m.polygons.foreach_set("use_smooth", np.ones(muka, bool))
    m.uv_layers.new(name="letak").uv.foreach_set("vector", uv)
    m.update(calc_edges=True)
    m.use_fake_user = True
    return m


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--bahan", type=Path, required=True)
    p.add_argument("--gerak", type=Path, required=True)
    p.add_argument("--ke", type=Path, required=True)
    p.add_argument("--banyak", type=int, default=99)
    pilihan = p.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rng = np.random.default_rng(31)
    semua = {}
    for f in sorted(pilihan.gerak.glob("*.fbx")):
        semua[f.name.split(".")[0]] = gerakan(f)
    jadi = []
    for f in sorted(pilihan.bahan.glob("*.fbx"))[: pilihan.banyak]:
        lama = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(f))
        baru = [o for o in bpy.data.objects if o not in lama]
        rangka = next(o for o in baru if o.type == "ARMATURE")
        badan = next(o for o in baru if o.type == "MESH")
        kode = re.match(r"([a-z]+\d+)_", badan.data.materials[0].name).group(1)
        for i, m in enumerate(list(badan.data.materials)):
            jenis = m.name.split("_")[1].split(".")[0]
            kena = jenis == "opacity"
            warna = pilihan.bahan / f"{kode}_{jenis}_color.{'png' if kena else 'jpg'}"
            badan.data.materials[i] = bahan(f"{f.stem}_{jenis}", warna if warna.exists() else pilihan.bahan / f"{kode}_head_color.jpg", kena)
        huruf = "f" if "Female" in f.stem else "m"
        rangka.animation_data_clear()
        for sikap, (daftar, banyak) in SIKAP.items():
            punya = [f"{huruf}_{x}" for x in daftar if f"{huruf}_{x}" in semua]
            for k, nama in enumerate(rng.choice(punya, min(banyak, len(punya)), replace=False)):
                contoh, (awal, akhir) = semua[nama]
                bpy.context.scene.frame_set(int(rng.uniform(awal + 2, akhir - 2)))
                tiru(rangka, contoh)
                siap = badan.evaluated_get(bpy.context.evaluated_depsgraph_get())
                beku = bpy.data.meshes.new_from_object(siap)
                beku.transform(badan.matrix_world)
                t = np.empty(len(beku.vertices) * 3, np.float32)
                beku.vertices.foreach_get("co", t)
                t = t.reshape(-1, 3)
                kaki = t[t[:, 2] < np.quantile(t[:, 2], 0.06)]
                pusat = kaki.mean(0) if sikap != "duduk" else t[t[:, 2] < np.quantile(t[:, 2], 0.5)].mean(0)
                t -= [pusat[0], pusat[1], t[:, 2].min()]
                bersih = polos(beku, t, f"{f.stem}|{sikap}{k}")
                bpy.data.meshes.remove(beku)
                jadi.append((bersih.name, round(float(t[:, 2].max()), 2)))
        for o in baru:
            bpy.data.objects.remove(o)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    for _ in range(3):
        bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(pilihan.ke.resolve()), compress=True)
    print(len(jadi), "sikap", jadi[:6], pilihan.ke.stat().st_size // 1024 // 1024, "MB")


if __name__ == "__main__":
    main()
