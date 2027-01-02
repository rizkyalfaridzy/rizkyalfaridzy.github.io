"""
Dashboard dari video. Dipasang kalau tabelnya sudah ada, yaitu setelah ./jalan.sh video.

author: Rizky Alfaridzy
"""

from papan import RAK, daftar

TABEL = {
    "antrean": (RAK, "kamera", None, {
        "rata_orang": ("avg(CAST(orang AS double))", "Rata-rata"),
        "paling_panjang": ("max(orang)", "Paling panjang"),
    }),
    "pohon_hilang": (RAK, "kamera", None, {
        "detik_video": ("max(detik)", "Detik di video"),
        "jumlah_titik": ("count(*)", "Titik tanpa pohon"),
    }),
}


def tegak(kelompok: str, ukuran: list[str]) -> dict:
    return {
        "viz_type": "echarts_timeseries_bar", "orientation": "vertical", "x_axis": kelompok, "metrics": ukuran, "groupby": [],
        "row_limit": 24, "x_axis_sort": kelompok, "x_axis_sort_asc": True, "show_legend": True, "legendOrientation": "top",
        "show_value": False, "y_axis_format": ",.1~f", "color_scheme": "rumah", "adhoc_filters": [], "time_range": "No filter",
        "rich_tooltip": True, "truncate_metric": True, "xAxisForceCategorical": True, "order_desc": False,
    }


GRAFIK = {
    "antrean_jam": ("Orang yang antre di teller tiap jam", "antrean", tegak("pukul", ["rata_orang", "paling_panjang"])),
    "pohon_hilang": ("Titik tanam yang tidak ada pohonnya", "pohon_hilang",
                     {**daftar(["letak"], ["detik_video"]), "order_desc": False, "timeseries_limit_metric": "detik_video",
                      "column_config": {"detik_video": {"d3NumberFormat": ",.1f", "horizontalAlign": "right"}}}),
}

ARTI = {
    "antrean_jam": "Banyaknya orang yang antre di teller bank tiap jam, dihitung dari kamera: rata-rata dan paling panjang",
    "pohon_hilang": "Titik di kebun sawit yang menurut catatan ada pohonnya, tapi tidak terlihat di video drone",
}

CARA = """### Dari mana angkanya

**Antrean.** Model menghitung kepala orang di tiap gambar, lalu cuma yang berdiri di jalur antrean yang dihitung.
Yang duduk, yang sedang dilayani, dan petugasnya tidak ikut. Satu gambar mewakili satu menit.

**Pohon.** Tajuk yang terlihat dari drone dicocokkan dengan catatan tanam, memakai letak drone waktu merekam.
Titik yang tidak ada pohonnya muncul di tabel, beserta detiknya di video.

Videonya bisa dibuka di halaman Video. Kebun, kantor, dan orang-orangnya dibuat komputer."""

PAPAN = {
    "Video": ("video", {
        "Antrean bank": [(70, [("antrean_jam", 12)])],
        "Kebun sawit": [(56, [("pohon_hilang", 7)])],
        "Dari mana angkanya": [(44, [(CARA, 8)])],
    }, 0),
}
