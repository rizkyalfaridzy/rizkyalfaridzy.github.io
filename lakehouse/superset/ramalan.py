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
    "tunai_rapor": ("Perkiraan uang tunai meleset berapa persen", "rapor_tunai", banding()),
    "kartu_telepon": ("Transaksi yang perlu diperiksa petugas", "kartu_dicuri",
                      {**daftar(["waktu", "nasabah", "kota", "lewat", "alasan"], ["rupiah", "yakin", "benar_dicuri"]),
                       "table_timestamp_format": "%d-%m-%Y %H:%M",
                       "column_config": {"rupiah": {"d3NumberFormat": ",.0f"}, "yakin": {"d3NumberFormat": ".0%"}}}),
    "kartu_rapor": ("Pencurian kartu yang ketahuan, persen", "rapor_janggal", banding()),
    "sawit_bulan": ("Panen sebulan dan perkiraannya, ton", "panen_sawit",
                    garis("bulan", "P1M", ["nyata_ton", "ramalan_ton"], dari_nol=False, rumus=",.0f")),
    "sawit_blok": ("Semua blok bulan ini, dari yang panennya paling jauh di bawah perkiraan", "panen_sawit",
                   {**daftar(["blok", "afdeling", "tahun_tanam"], ["selisih_persen", "nyata_ton", "ramalan_ton"], benar("terakhir")),
                    "order_desc": False, "timeseries_limit_metric": "selisih_persen",
                    "column_config": {"selisih_persen": {"d3NumberFormat": "+,.1f"}, "nyata_ton": {"d3NumberFormat": ",.0f"},
                                      "ramalan_ton": {"d3NumberFormat": ",.0f"}}}),
    "sawit_rapor": ("Perkiraan panen meleset berapa persen", "rapor_sawit", banding()),
}

ARTI = {
    "tunai_hari": "Penarikan tunai bank tiap hari: yang terjadi, perkiraan modelnya, dan yang sebaiknya disiapkan",
    "tunai_depan": "Uang tunai yang perlu disiapkan bank tujuh hari ke depan, tiap kota",
    "tunai_rapor": "Seberapa jauh perkiraan uang tunai meleset, dibanding cara biasa",
    "kartu_telepon": "Transaksi yang dicurigai memakai kartu curian, lengkap dengan alasannya",
    "kartu_rapor": "Berapa persen kartu curian yang ketahuan, dibanding aturan biasa",
    "sawit_bulan": "Panen sawit semua kebun tiap bulan dan perkiraannya",
    "sawit_blok": "Panen sawit tiap blok bulan ini dibanding perkiraannya",
    "sawit_rapor": "Seberapa jauh perkiraan panen sawit meleset, dibanding cara biasa",
}

CARA = """### Cara mengujinya

**Diuji dengan data lama.** Modelnya cuma boleh belajar dari data sampai tanggal tertentu, lalu disuruh menebak sesudahnya.
Tebakannya dibandingkan dengan yang benar-benar terjadi.

**Dibandingkan dengan cara biasa.** Untuk uang tunai, cara biasanya "sama dengan minggu lalu". Untuk sawit, "sama dengan
bulan lalu". Untuk kartu curian, "curigai semua transaksi di atas sepuluh juta". Kalau modelnya tidak lebih baik, modelnya tidak dipakai.

**Yang perlu disiapkan** adalah jumlah yang cukup untuk sembilan dari sepuluh hari. Sengaja dibuat di atas perkiraan,
karena ATM yang kosong lebih merugikan daripada uang yang menganggur.

**Yang diperiksa petugas** paling banyak sepuluh transaksi sehari, lengkap dengan alasannya.

Semua datanya karangan. Angkanya menunjukkan cara kerjanya, bukan hasil bank atau kebun tertentu."""

PAPAN = {
    "Perkiraan": ("ramalan", {
        "Uang tunai bank": [(60, [("tunai_hari", 8), ("tunai_rapor", 4)]), (70, [("tunai_depan", 12)])],
        "Kartu yang dicuri": [(80, [("kartu_telepon", 8), ("kartu_rapor", 4)])],
        "Panen sawit": [(60, [("sawit_bulan", 8), ("sawit_rapor", 4)]), (76, [("sawit_blok", 12)])],
        "Cara mengujinya": [(70, [(CARA, 8)])],
    }, 0),
}
