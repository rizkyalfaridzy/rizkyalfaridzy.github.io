"""
Memasang sambungan, tabel, grafik, dashboard, dan hak aksesnya.
Aman dijalankan berulang: yang sudah ada diperbarui, bukan digandakan.

author: Rizky Alfaridzy
"""

import json
import logging
import os
import time
import uuid

from superset.app import create_app

log = logging.getLogger("siapkan")
RUMAH = uuid.UUID("7d3f2a52-6d1b-4b55-9a35-2f4d0b1c8e10")


def kode_tetap(*nama: str) -> uuid.UUID:
    return uuid.uuid5(RUMAH, "/".join(nama))


def pembuat():
    """Semua yang dipasang di sini tercatat atas nama admin datanya, bukan tanpa nama."""
    from superset import security_manager as akun

    return akun.find_user("dewi") or akun.add_user("dewi", "Dewi", "Lestari", "dewi@rumah.test", akun.find_role("Admin"))


def tunggu_laporan(alamat: str, menit: int = 15) -> None:
    """Grafiknya dipasang di atas tabel dbt, jadi ditunggu sampai tutup buku pertama selesai."""
    from sqlalchemy import create_engine, text

    mesin = create_engine(alamat)
    for _ in range(menit * 12):
        try:
            with mesin.connect() as s:
                if s.execute(text("SELECT count(*) FROM emas.arus_kanal")).scalar() and \
                        s.execute(text("SELECT count(*) FROM emas.saldo_nasabah")).scalar():
                    return
        except Exception as galat:
            log.info("menunggu laporan pertama: %s", str(galat).split("\n")[0][:120])
        time.sleep(5)
    raise TimeoutError("laporan pertama belum jadi")


def main() -> None:
    import papan
    import ramalan
    import video
    from papan import ETALASE, RAK, WARNA
    from sqlalchemy import text
    from superset import db, security_manager
    from superset.connectors.sqla.models import RowLevelSecurityFilter, SqlaTable, SqlMetric
    from superset.models.core import Database
    from superset.models.dashboard import Dashboard
    from superset.models.slice import Slice
    from superset.utils.core import RowLevelSecurityFilterType

    s = db.session
    alamat = {
        RAK: os.environ.get("TRINO_SUPERSET", "trino://superset@trino:8080/rumah"),
        ETALASE: os.environ.get("CLICKHOUSE_SUPERSET", "")
        or f"clickhousedb://superset:{os.environ['SANDI_CH_SUPERSET']}@clickhouse:8123/etalase",
    }

    tunggu_laporan(alamat[RAK])
    semua_tabel, semua_grafik, semua_papan, arti, pusat = {**papan.TABEL}, {**papan.GRAFIK}, {**papan.PAPAN}, {**papan.ARTI}, set()
    # dashboard tambahan baru dipasang kalau tabelnya sudah ada isinya
    for lain, skema in ((ramalan, "ramalan"), (video, "kamera")):
        if lain.TABEL.keys() <= tabel_di(alamat[RAK], skema):
            semua_tabel |= lain.TABEL
            semua_grafik |= lain.GRAFIK
            semua_papan |= lain.PAPAN
            arti |= lain.ARTI
            pusat |= lain.TABEL.keys()
    sambungan = {}
    for nama, uri in alamat.items():
        d = s.query(Database).filter_by(database_name=nama).one_or_none() or Database(database_name=nama)
        d.uuid = kode_tetap("database", nama)
        d.set_sqlalchemy_uri(uri)
        d.expose_in_sqllab = True
        d.allow_run_async = False
        d.extra = json.dumps({"engine_params": {"connect_args": {"timezone": "Asia/Jakarta"}} if nama == RAK else {},
                              "metadata_params": {}})
        s.add(d)
        sambungan[nama] = d
    s.commit()

    tabel = {}
    for nama, (pemilik, skema, waktu, ukuran) in semua_tabel.items():
        t = s.query(SqlaTable).filter_by(table_name=nama, schema=skema).one_or_none() or SqlaTable(table_name=nama, schema=skema)
        t.uuid = kode_tetap("tabel", nama)
        t.database = sambungan[pemilik]
        t.catalog = "rumah" if pemilik == RAK else None
        t.main_dttm_col = waktu
        s.add(t)
        s.flush()
        t.fetch_metadata()
        # nama kolom yang ditampilkan, kecuali kalau namanya sudah dipakai salah satu ukuran
        terpakai = {tampil for _, tampil in ukuran.values()}
        for k in t.columns:
            tampil = k.column_name.replace("_", " ").capitalize()
            k.verbose_name = None if tampil in terpakai else tampil
        lama = {m.metric_name: m for m in t.metrics}
        for kode, (rumus, tampil) in ukuran.items():
            m = lama.get(kode) or SqlMetric(metric_name=kode, table=t)
            m.expression, m.verbose_name = rumus, tampil
            s.add(m)
        tabel[nama] = t
    s.commit()

    grafik = {}
    for kode, (judul, nama, susunan) in semua_grafik.items():
        g = s.query(Slice).filter_by(uuid=kode_tetap("grafik", kode)).one_or_none() or Slice(uuid=kode_tetap("grafik", kode))
        g.slice_name, g.datasource_type, g.datasource_id, g.viz_type = judul, "table", tabel[nama].id, susunan["viz_type"]
        g.description = arti[kode]
        g.params = json.dumps({**susunan, "datasource": f"{tabel[nama].id}__table"})
        g.query_context = json.dumps(pertanyaan(tabel[nama].id, susunan))
        s.add(g)
        grafik[kode] = g
    s.commit()

    for judul, (slug, tab, segar) in semua_papan.items():
        p = s.query(Dashboard).filter_by(slug=slug).one_or_none() or Dashboard(slug=slug)
        p.uuid, p.dashboard_title, p.published = kode_tetap("papan", slug), judul, True
        letak, dipakai = susun(judul, tab, grafik)
        p.position_json = json.dumps(letak)
        p.json_metadata = json.dumps({
            "refresh_frequency": segar, "cross_filters_enabled": True, "color_scheme": "rumah", "label_colors": WARNA,
            "native_filter_configuration": [], "chart_configuration": {}, "timed_refresh_immune_slices": [],
        })
        p.slices = dipakai
        s.add(p)
    s.commit()

    # ------------------------------------------------ peran
    for nama in ("Analis", "Cabang Bandung"):
        peran = security_manager.add_role(nama)
        for kode, t in tabel.items():
            # petugas cabang tidak perlu melihat urusan kantor pusat
            if nama == "Cabang Bandung" and kode in pusat:
                continue
            izin = security_manager.add_permission_view_menu("datasource_access", t.get_perm())
            if izin not in peran.permissions:
                security_manager.add_permission_role(peran, izin)
    for nama_db in sambungan.values():
        izin = security_manager.add_permission_view_menu("database_access", nama_db.get_perm())
        security_manager.add_permission_role(security_manager.find_role("Analis"), izin)

    # cabang cuma melihat barisnya sendiri
    aturan = s.query(RowLevelSecurityFilter).filter_by(name="Cabang Bandung").one_or_none() or RowLevelSecurityFilter(name="Cabang Bandung")
    aturan.filter_type = RowLevelSecurityFilterType.REGULAR
    aturan.clause = "kota = 'Bandung'"
    aturan.description = "Petugas cabang cuma melihat angka kotanya sendiri"
    aturan.roles = [security_manager.find_role("Cabang Bandung")]
    aturan.tables = [t for t in tabel.values() if "kota" in t.column_names]
    s.add(aturan)
    s.commit()
    s.execute(text("SELECT 1"))
    print(f"{len(tabel)} tabel, {len(grafik)} grafik, {len(semua_papan)} dashboard siap")


def tabel_di(uri: str, skema: str) -> set[str]:
    """Kosong kalau pekerjaan yang mengisinya belum pernah dijalankan."""
    from sqlalchemy import create_engine, text

    with create_engine(uri).connect() as db:
        return {b[0] for b in db.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema = :skema"), {"skema": skema})}


def pertanyaan(tabel: int, susunan: dict) -> dict:
    """Pertanyaan grafiknya dalam bentuk yang dipakai API dan MCP, supaya datanya bisa diambil tanpa browser."""
    ukuran = susunan.get("metrics") or [susunan["metric"]]
    sumbu = susunan.get("x_axis")
    if susunan.get("time_grain_sqla"):
        kolom = [{"timeGrain": susunan["time_grain_sqla"], "columnType": "BASE_AXIS", "sqlExpression": sumbu,
                  "label": sumbu, "expressionType": "SQL"}]
        urut = [[sumbu, True]]
    else:
        kolom = [sumbu] if sumbu else susunan["groupby"]
        urut = [[ukuran[0], not susunan.get("order_desc", True)]]
    saringan = [{"col": a["subject"], "op": a["operator"], **({"val": a["comparator"]} if a["comparator"] else {})}
                for a in susunan.get("adhoc_filters", [])]
    return {
        "datasource": {"id": tabel, "type": "table"},
        "force": False,
        "queries": [{
            "filters": saringan, "extras": {"having": "", "where": ""}, "applied_time_extras": {},
            "columns": kolom, "metrics": ukuran, "orderby": urut, "annotation_layers": [],
            "row_limit": susunan.get("row_limit", 5000), "series_columns": [], "series_limit": 0,
            "order_desc": True, "url_params": {}, "custom_params": {}, "custom_form_data": {},
        }],
        "form_data": {**susunan, "datasource": f"{tabel}__table"},
        "result_format": "json",
        "result_type": "full",
    }


def susun(judul: str, tab: dict, grafik: dict) -> tuple[dict, list]:
    """Susunan letak dashboard dalam bentuk yang dipahami Superset."""
    akar, induk = "ROOT_ID", "TABS-utama"
    letak = {
        "DASHBOARD_VERSION_KEY": "v2",
        akar: {"type": "ROOT", "id": akar, "children": [induk]},
        "HEADER_ID": {"type": "HEADER", "id": "HEADER_ID", "meta": {"text": judul}},
        induk: {"type": "TABS", "id": induk, "children": [], "parents": [akar], "meta": {}},
    }
    dipakai = []
    for i, (nama, baris) in enumerate(tab.items()):
        kode_tab = f"TAB-{i}"
        letak[induk]["children"].append(kode_tab)
        letak[kode_tab] = {"type": "TAB", "id": kode_tab, "children": [], "parents": [akar, induk], "meta": {"text": nama}}
        for j, (tinggi, isi) in enumerate(baris):
            kode_baris = f"ROW-{i}-{j}"
            letak[kode_tab]["children"].append(kode_baris)
            letak[kode_baris] = {"type": "ROW", "id": kode_baris, "children": [], "parents": [akar, induk, kode_tab],
                                 "meta": {"background": "BACKGROUND_TRANSPARENT"}}
            for k, (apa, lebar) in enumerate(isi):
                g = grafik.get(apa)
                jenis = "CHART" if g else "MARKDOWN"
                kode = f"{jenis}-{i}-{j}-{k}"
                letak[kode_baris]["children"].append(kode)
                letak[kode] = {
                    "type": jenis, "id": kode, "children": [], "parents": [akar, induk, kode_tab, kode_baris],
                    "meta": {"width": lebar, "height": tinggi,
                             **({"chartId": g.id, "uuid": str(g.uuid), "sliceName": g.slice_name} if g else {"code": apa})},
                }
                if g and g not in dipakai:
                    dipakai.append(g)
    return letak, dipakai


if __name__ == "__main__":
    aplikasi = create_app()
    with aplikasi.app_context():
        from superset.utils.core import override_user

        with override_user(pembuat()):
            main()
