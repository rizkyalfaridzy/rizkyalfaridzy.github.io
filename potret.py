import os, sys, time, traceback
from playwright.sync_api import sync_playwright
A, S = os.environ['ALAMAT'], os.environ['SANDI_DEMO']
def masuk(b, akun, w=1440, h=900):
    k = b.new_context(ignore_https_errors=True, viewport={'width': w, 'height': h}, device_scale_factor=1.5, locale='id-ID', timezone_id='Asia/Jakarta'); p = k.new_page()
    p.goto(A + '/oauth2/start?rd=/', wait_until='domcontentloaded'); p.wait_for_selector('#username'); p.fill('#username', akun); p.fill('#password', S); p.click('#kc-login'); p.wait_for_timeout(2500); return p
def jepret(p, nama, **k): p.screenshot(path=f'hasil/{nama}.jpg', type='jpeg', quality=88, **k); print('ok', nama, p.url, flush=True)
def coba(f):
    try: f()
    except Exception: print('gagal', f.__name__, traceback.format_exc()[-700:], flush=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(channel='chrome', args=['--no-sandbox'])
    dewi, sari, budi = masuk(b, 'dewi'), masuk(b, 'sari'), masuk(b, 'budi')
    def airflow():
        dewi.goto(A + '/airflow/auth/login/'); dewi.wait_for_timeout(5000); dewi.goto(A + '/airflow/dags/tutup_buku'); dewi.wait_for_timeout(9000); jepret(dewi, 'airflow_tutup_buku')
        dewi.goto(A + '/airflow/dags'); dewi.wait_for_timeout(7000); jepret(dewi, 'airflow_daftar')
    def flink():
        dewi.goto(A + '/flink/#/job/running'); dewi.wait_for_timeout(5000); dewi.click('text=pembayaran'); dewi.wait_for_timeout(6000); jepret(dewi, 'flink_pekerjaan'); u = dewi.url.rsplit('/', 1)[0]
        dewi.goto(u + '/checkpoints'); dewi.wait_for_timeout(5000); jepret(dewi, 'flink_checkpoint')
    def spark(): dewi.goto(A + '/spark/jobs/'); dewi.wait_for_timeout(3000); jepret(dewi, 'spark'); dewi.goto(A + '/spark/connect/'); dewi.wait_for_timeout(3000); jepret(dewi, 'spark_connect')
    def trino(): dewi.goto(A + '/ui/'); dewi.wait_for_timeout(5000); jepret(dewi, 'trino'); print(dewi.title())
    def superset():
        sari.goto(A + '/dasbor/login/'); sari.wait_for_timeout(6000)
        for n in ('ringkasan', 'langsung', 'ramalan'): sari.goto(A + f'/dasbor/superset/dashboard/{n}/'); sari.wait_for_timeout(13000); jepret(sari, 'superset_' + n)
    def loket():
        budi.goto(A + '/#loket'); budi.wait_for_timeout(3000); budi.click('text=Ambil contoh nomor'); budi.wait_for_timeout(2500); budi.click('button:has-text("Setor Rp")'); budi.wait_for_timeout(16000); jepret(budi, 'loket', full_page=True)
    def coba_(): dewi.goto(A + '/#coba'); dewi.wait_for_timeout(4000); jepret(dewi, 'coba', full_page=True)
    def catatan(): dewi.goto(A + '/#catatan'); dewi.wait_for_timeout(4000); jepret(dewi, 'catatan')
    def tanya():
        sari.goto(A + '/#tanya'); sari.wait_for_timeout(3000); t = sari.query_selector('textarea, input[type=text]'); t.fill('Kota mana yang simpanannya paling besar?'); sari.keyboard.press('Enter'); sari.wait_for_timeout(1500); x = sari.query_selector('button:has-text("Tanya")'); x and x.is_enabled() and x.click(); sari.wait_for_timeout(45000); jepret(sari, 'tanya', full_page=True); print(sari.inner_text('main')[:900])
    def mlflow(): dewi.goto(A + '/mlflow/#/models'); dewi.wait_for_timeout(6000); jepret(dewi, 'mlflow_model'); dewi.goto(A + '/mlflow/'); dewi.wait_for_timeout(6000); jepret(dewi, 'mlflow')
    def jenkins():
        dewi.goto(A + '/jenkins/job/naik/'); dewi.wait_for_timeout(6000); jepret(dewi, 'jenkins_naik'); print(dewi.title(), dewi.url)
        for n in (1, 2): dewi.goto(A + f'/jenkins/job/naik/{n}/'); dewi.wait_for_timeout(6000); jepret(dewi, f'jenkins_{n}'); dewi.goto(A + f'/jenkins/job/naik/{n}/stages/'); dewi.wait_for_timeout(7000); jepret(dewi, f'jenkins_{n}_tahap')
    def login():
        k = b.new_context(ignore_https_errors=True, viewport={'width': 1440, 'height': 900}, device_scale_factor=1.5); p = k.new_page(); p.goto(A + '/oauth2/start?rd=/'); p.wait_for_timeout(3000); jepret(p, 'keycloak')
    for f in ([airflow, flink, trino, superset, loket, coba_, catatan, spark, login, mlflow, tanya] if sys.argv[1] == 'utama' else [jenkins]): coba(f)
    b.close()
