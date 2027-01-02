"""
Dashboard ramalan. Dipasang kalau tabelnya sudah ada, yaitu setelah ./jalan.sh belajar.

author: Rizky Alfaridzy
"""

from papan import RAK, batang, daftar, garis

TABEL = {
    "uang_tunai": (RAK, "ramalan", "tanggal", {
        "nyata_miliar": ("sum(nyata)", "Yang terjadi (miliar rupiah)"),
        "tebakan_miliar": ("sum(tebakan)", "Perkiraan (miliar rupiah)"),
        "disiapkan_miliar": ("sum(disiapkan)", "Disiapkan (miliar rupiah)"),
    }),
    "panen_sawit": (RAK, "ramalan", "bulan", {
        "nyata_ton": ("sum(nyata)", "Yang dipanen (ton)"),
        "ramalan_ton": ("sum(ramalan)", "Perkiraan (ton)"),
        "selisih_persen": ("100.0 * (sum(nyata) / sum(ramalan) - 1)", "Selisih (persen)"),
    }),
    "kartu_dicuri": (RAK, "ramalan", "waktu", {
        "jumlah": ("count(*)", "Transaksi"),
        "benar_dicuri": ("count_if(benar)", "Ternyata memang dicuri"),
        "rupiah": ("sum(nominal)", "Nominal"),
        "yakin": ("max(nilai)", "Keyakinan"),
    }),
    **{f"rapor_{apa}": (RAK, "ramalan", None, {
        "model_persen": ("100 * max(hasil_model)", "Model"),
        "biasa_persen": ("100 * max(hasil_biasa)", "Cara biasa"),
    }) for apa in ("tunai", "janggal", "sawit")},
}


def benar(kolom: str, ya: bool = True) -> list[dict]:
    return [{"expressionType": "SIMPLE", "clause": "WHERE", "subject": kolom, "operator": "IS TRUE" if ya else "IS FALSE", "comparator": None}]


def banding() -> dict:
    return {**batang("model", ["model_persen", "biasa_persen"], batas=1), "show_value": True, "y_axis_bounds": [0, None]}


GRAFIK = {
    "tunai_hari": ("Penarikan tunai semua kota dan perkiraannya, miliar rupiah", "uang_tunai",
                   garis("tanggal", "P1D", ["nyata_miliar", "tebakan_miliar", "disiapkan_miliar"], dari_nol=False)),
    "tunai_depan": ("Yang perlu disiapkan tujuh hari ke depan, miliar rupiah", "uang_tunai",
                    {**daftar(["tanggal", "kota"], ["disiapkan_miliar", "tebakan_miliar"], benar("depan")),
                     "column_config": {u: {"d3NumberFormat": ",.1f", "horizontalAlign": "right"} for u in ("disiapkan_miliar", "tebakan_miliar")}}),
    "tunai_rapor": ("Meleset berapa persen. Makin kecil makin baik", "rapor_tunai", banding()),
    "kartu_telepon": ("Yang perlu ditelepon petugas", "kartu_dicuri",
                      {**daftar(["waktu", "nasabah", "kota", "lewat", "alasan"], ["rupiah", "yakin", "benar_dicuri"]),
                       "table_timestamp_format": "%d-%m-%Y %H:%M",
                       "column_config": {"rupiah": {"d3NumberFormat": ",.0f"}, "yakin": {"d3NumberFormat": ".0%"}}}),
    "kartu_rapor": ("Pencurian yang ketahuan, persen. Makin besar makin baik", "rapor_janggal", banding()),
    "sawit_bulan": ("Panen sebulan dan perkiraannya, ton", "panen_sawit",
                    garis("bulan", "P1M", ["nyata_ton", "ramalan_ton"], dari_nol=False, rumus=",.0f")),
    "sawit_blok": ("Semua blok bulan ini. Yang minusnya besar perlu didatangi", "panen_sawit",
                   {**daftar(["blok", "afdeling", "tahun_tanam"], ["selisih_persen", "nyata_ton", "ramalan_ton"], benar("terakhir")),
                    "order_desc": False, "timeseries_limit_metric": "selisih_persen",
                    "column_config": {"selisih_persen": {"d3NumberFormat": "+,.1f"}, "nyata_ton": {"d3NumberFormat": ",.0f"},
                                      "ramalan_ton": {"d3NumberFormat": ",.0f"}}}),
    "sawit_rapor": ("Meleset berapa persen. Makin kecil makin baik", "rapor_sawit", banding()),
}

CARA = """### Cara membuktikannya

**Diuji di masa lalu.** Modelnya berpura-pura berada di masa lalu, cuma boleh belajar dari yang sudah terjadi,
lalu tebakannya dicocokkan dengan kenyataan.

**Selalu ada lawannya.** Uang tunai dilawan "sama dengan minggu lalu", sawit dilawan "sama dengan bulan atau tahun lalu",
kartu dicuri dilawan "curigai semua di atas sepuluh juta". Model yang kalah tidak dipasang.

**Disiapkan** itu jumlah yang cukup untuk sembilan dari sepuluh hari. Sengaja di atas perkiraan tengah,
karena ATM kosong lebih mahal daripada uang menganggur.

**Yang dikirim ke petugas** paling banyak sepuluh transaksi sehari, lengkap dengan alasannya.

Semua datanya karangan, jadi angkanya membuktikan caranya, bukan kebun atau bank tertentu."""

PAPAN = {
    "Ramalan": ("ramalan", {
        "Uang tunai bank": [(60, [("tunai_hari", 8), ("tunai_rapor", 4)]), (70, [("tunai_depan", 12)])],
        "Kartu yang dicuri": [(80, [("kartu_telepon", 8), ("kartu_rapor", 4)])],
        "Panen sawit": [(60, [("sawit_bulan", 8), ("sawit_rapor", 4)]), (76, [("sawit_blok", 12)])],
        "Cara membuktikannya": [(70, [(CARA, 8)])],
    }, 0),
}
