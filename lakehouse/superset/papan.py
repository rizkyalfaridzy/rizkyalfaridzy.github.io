"""
Isi dashboard ditulis sebagai kode, jadi perubahannya tercatat di Git dan bisa diperiksa orang lain.

author: Rizky Alfaridzy
"""

RAK, ETALASE = "Rak (Trino)", "Etalase (ClickHouse)"

# nama tabel: (database, skema, kolom waktu, ukuran yang dihitung)
TABEL = {
    "saldo_harian": (RAK, "emas", "tanggal", {
        "saldo_miliar": ("sum(saldo) / 1e9", "Simpanan (miliar rupiah)"),
        "masuk_juta": ("sum(masuk) / 1e6", "Uang masuk (juta rupiah)"),
        "keluar_juta": ("sum(keluar) / 1e6", "Uang keluar (juta rupiah)"),
        "saldo_rupiah": ("sum(saldo)", "Simpanan"),
        "masuk_rupiah": ("sum(masuk)", "Uang masuk"),
        "keluar_rupiah": ("sum(keluar)", "Uang keluar"),
        "jumlah_transaksi": ("sum(transaksi)", "Transaksi"),
        "jumlah_nasabah": ("sum(nasabah)", "Nasabah"),
    }),
    "arus_kanal": (RAK, "emas", "jam", {
        "masuk_juta": ("sum(masuk) / 1e6", "Uang masuk (juta rupiah)"),
        "keluar_juta": ("sum(keluar) / 1e6", "Uang keluar (juta rupiah)"),
        "jumlah_transaksi": ("sum(transaksi)", "Transaksi"),
    }),
    "saldo_nasabah": (RAK, "emas", "terakhir", {
        "saldo_rupiah": ("sum(saldo)", "Simpanan"),
        "jumlah_nasabah": ("count(*)", "Nasabah"),
    }),
    "langsung": (ETALASE, "etalase", "jam", {
        "masuk_juta": ("sumIf(nominal, arah = 'masuk') / 1e6", "Uang masuk (juta rupiah)"),
        "keluar_juta": ("sumIf(nominal, arah = 'keluar') / 1e6", "Uang keluar (juta rupiah)"),
        "jumlah_transaksi": ("sum(jumlah)", "Transaksi"),
    }),
}

SATU = ",.1f"
# menit yang sedang berjalan belum penuh, jadi belum digambar
SATU_JAM = "DATEADD(DATETIME('now'), -1, HOUR) : DATETRUNC(DATETIME('now'), MINUTE)"
# uang masuk selalu biru dan uang keluar selalu jingga, di grafik mana pun
WARNA = {"masuk_juta": "#2b62b0", "keluar_juta": "#d97a1f"}


def cuma(kolom: str) -> list[dict]:
    return [{"expressionType": "SIMPLE", "clause": "WHERE", "subject": kolom, "operator": "IS TRUE", "comparator": None}]


def selama(kolom: str, rentang: str) -> list[dict]:
    return [{"expressionType": "SIMPLE", "clause": "WHERE", "subject": kolom, "operator": "TEMPORAL_RANGE", "comparator": rentang}]


JAM = {"PT1M": "%H:%M", "P1D": "%-d %b", "P1M": "%b %Y"}


def angka(ukuran: str, dibanding: str, saringan: list | None = None) -> dict:
    return {
        "viz_type": "big_number", "x_axis": "tanggal", "time_grain_sqla": "P1D", "metric": ukuran,
        "compare_lag": 1, "compare_suffix": dibanding, "y_axis_format": SATU, "adhoc_filters": saringan or [],
        "show_trend_line": True, "start_y_axis_at_zero": False, "time_range": "No filter", "rolling_type": "None",
        "header_font_size": 0.4, "subheader_font_size": 0.15, "color_picker": {"r": 43, "g": 98, "b": 176, "a": 1},
    }


def garis(waktu: str, tiap: str, ukuran: list[str], *, dari_nol: bool, rumus: str = SATU, saringan: list | None = None) -> dict:
    return {
        "viz_type": "echarts_timeseries_line", "x_axis": waktu, "time_grain_sqla": tiap, "metrics": ukuran, "groupby": [],
        "row_limit": 5000, "truncate_metric": True, "show_legend": len(ukuran) > 1, "legendType": "plain",
        "legendOrientation": "top", "rich_tooltip": True, "tooltipTimeFormat": JAM[tiap], "y_axis_format": rumus,
        "truncateYAxis": not dari_nol, "y_axis_bounds": [0 if dari_nol else None, None], "seriesType": "line",
        "markerEnabled": False, "color_scheme": "rumah", "x_axis_time_format": JAM[tiap],
        "adhoc_filters": saringan or [], "minorTicks": False, "zoomable": False,
    }


def batang(kelompok: str, ukuran: list[str], *, batas: int, naik: bool = False, saringan: list | None = None) -> dict:
    return {
        "viz_type": "echarts_timeseries_bar", "orientation": "horizontal", "x_axis": kelompok, "metrics": ukuran, "groupby": [],
        "row_limit": batas, "x_axis_sort": ukuran[0], "x_axis_sort_asc": not naik, "show_legend": len(ukuran) > 1,
        "legendOrientation": "top", "show_value": len(ukuran) == 1, "y_axis_format": SATU, "color_scheme": "rumah",
        "adhoc_filters": saringan or [], "time_range": "No filter", "rich_tooltip": True, "truncate_metric": True,
        "xAxisForceCategorical": True, "sort_series_type": "sum", "order_desc": not naik,
    }


def daftar(kelompok: list[str], ukuran: list[str], saringan: list | None = None) -> dict:
    return {
        "viz_type": "table", "query_mode": "aggregate", "groupby": kelompok, "metrics": ukuran, "row_limit": 1000,
        "adhoc_filters": saringan or [], "time_range": "No filter", "order_desc": True, "table_timestamp_format": "%d-%m-%Y",
        "show_cell_bars": False, "server_page_length": 20, "page_length": 20, "include_search": True,
        "column_config": {u: {"d3NumberFormat": ",.0f", "horizontalAlign": "right"} for u in ukuran},
    }


# kode: (judul, tabel, susunan)
GRAFIK = {
    "saldo": ("Total simpanan, miliar rupiah", "saldo_harian", angka("saldo_miliar", "dari sehari sebelumnya")),
    "masuk": ("Uang masuk kemarin, juta rupiah", "saldo_harian", angka("masuk_juta", "dari sehari sebelumnya", cuma("lengkap"))),
    "keluar": ("Uang keluar kemarin, juta rupiah", "saldo_harian", angka("keluar_juta", "dari sehari sebelumnya", cuma("lengkap"))),
    "saldo_hari": ("Simpanan tiap hari, miliar rupiah", "saldo_harian", garis("tanggal", "P1D", ["saldo_miliar"], dari_nol=False)),
    "arus_hari": ("Uang masuk dan keluar tiap hari, juta rupiah", "saldo_harian",
                  garis("tanggal", "P1D", ["masuk_juta", "keluar_juta"], dari_nol=True, saringan=cuma("lengkap"))),
    "lima_kota": ("Lima kota terbesar, miliar rupiah", "saldo_harian",
                  batang("kota", ["saldo_miliar"], batas=5, saringan=cuma("terakhir"))),
    "kanal": ("Lewat mana uangnya masuk dan keluar, juta rupiah", "arus_kanal", batang("kanal", ["masuk_juta", "keluar_juta"], batas=10)),
    "semua_kota": ("Semua kota, hari terakhir", "saldo_harian",
                   daftar(["kota"], ["saldo_rupiah", "masuk_rupiah", "keluar_rupiah", "jumlah_transaksi", "jumlah_nasabah"], cuma("terakhir"))),
    "semua_hari": ("Semua hari", "saldo_harian",
                   daftar(["tanggal"], ["saldo_rupiah", "masuk_rupiah", "keluar_rupiah", "jumlah_transaksi"])),
    "langsung_arus": ("Uang masuk dan keluar tiap menit, juta rupiah", "langsung",
                      garis("jam", "PT1M", ["masuk_juta", "keluar_juta"], dari_nol=True, saringan=selama("jam", SATU_JAM))),
    "langsung_jumlah": ("Transaksi tiap menit", "langsung",
                        garis("jam", "PT1M", ["jumlah_transaksi"], dari_nol=True, rumus=",.0f", saringan=selama("jam", SATU_JAM))),
}

# Dibaca orang di daftar grafik, dan dibaca asisten AI waktu memilih grafik mana yang bisa menjawab.
ARTI = {
    "saldo": "Jumlah simpanan semua nasabah hari ini, dibanding kemarin",
    "masuk": "Jumlah uang yang disetor dan diterima nasabah kemarin, semua kota",
    "keluar": "Jumlah uang yang ditarik dan dibelanjakan nasabah kemarin, semua kota",
    "saldo_hari": "Naik turunnya simpanan dari hari ke hari, sekitar sebulan terakhir",
    "arus_hari": "Uang masuk dibanding uang keluar dari hari ke hari, sekitar sebulan terakhir",
    "lima_kota": "Lima kota dengan simpanan terbesar",
    "kanal": "Uang masuk dan uang keluar menurut caranya: mobile, transfer, teller, QRIS, ATM",
    "semua_kota": "Simpanan, uang masuk, uang keluar, transaksi, dan jumlah nasabah tiap kota",
    "semua_hari": "Simpanan, uang masuk, uang keluar, dan transaksi tiap tanggal",
    "langsung_arus": "Uang masuk dan keluar tiap menit, selama satu jam terakhir",
    "langsung_jumlah": "Banyaknya transaksi tiap menit, selama satu jam terakhir",
}

CARA_HITUNG = """### Cara menghitungnya

**Total simpanan** = saldo awal semua nasabah + semua uang masuk - semua uang keluar, sampai akhir hari itu.

**Uang masuk dan keluar** = jumlah nominal transaksi hari itu. Hari ini tidak ikut digambar karena masih berjalan.

Angkanya dihitung dbt tiap 15 menit. Sebelum tampil di sini, totalnya dicocokkan dulu dengan data mentah.
Kalau selisih satu rupiah saja, angka lama yang dipakai.

Semua datanya karangan."""

# judul: (alamat, susunan per tab, jeda segar dalam detik)   tiap baris: [(kode grafik atau teks, lebar dari 12)]
PAPAN = {
    "Ringkasan direksi": ("ringkasan", {
        "Ringkasan": [
            (38, [("saldo", 4), ("masuk", 4), ("keluar", 4)]),
            (56, [("saldo_hari", 8), ("lima_kota", 4)]),
            (52, [("arus_hari", 8), ("kanal", 4)]),
        ],
        "Rincian": [
            (70, [("semua_kota", 12)]),
            (84, [("semua_hari", 12)]),
        ],
        "Cara menghitung": [(60, [(CARA_HITUNG, 8)])],
    }, 0),
    "Langsung": ("langsung", {
        "Satu jam terakhir": [
            (62, [("langsung_arus", 12)]),
            (48, [("langsung_jumlah", 12)]),
        ],
    }, 10),
}
