import os, sys, time, traceback
from playwright.sync_api import sync_playwright
A, S = os.environ['ALAMAT'], os.environ['SANDI_DEMO']
def masuk(b, akun, w=1440, h=900):
    k = b.new_context(ignore_https_errors=True, viewport={'width': w, 'height': h}, device_scale_factor=1.5, locale='id-ID', timezone_id='Asia/Jakarta'); p = k.new_page()
    p.goto(A + '/oauth2/start?rd=/', wait_until='domcontentloaded'); p.wait_for_selector('#username'); p.fill('#username', akun); p.fill('#password', S); p.click('#kc-login'); p.wait_for_timeout(2500); return p
def jepret(p, nama, **k):
    p.mouse.move(2, 2); p.wait_for_timeout(250)
    if k.get('full_page'): p.evaluate('window.scrollTo(0,0)'); p.wait_for_timeout(300)
    p.screenshot(path=f'hasil/{nama}.jpg', type='jpeg', quality=88, **k); print('ok', nama, p.url, flush=True)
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
    def trino():
        dewi.goto(A + '/ui/'); dewi.wait_for_timeout(5000)
        kotak = dewi.locator('[role=combobox]').filter(has_text='RUNNING').first; kotak.click(); dewi.wait_for_timeout(800)
        print('pilihan', dewi.locator('[role=option]').all_inner_texts())
        dewi.locator('[role=option]').filter(has_text='FINISHED').first.click(); dewi.wait_for_timeout(600); dewi.keyboard.press('Escape'); dewi.wait_for_timeout(6000)
        dewi.evaluate("window.scrollTo(0, 99999)"); jepret(dewi, 'trino')
        u = dewi.locator('a[href*="/queries/"], a[href*="query"]').all(); print('tautan', [x.get_attribute('href') for x in u[:5]])
        if u: u[0].click(); dewi.wait_for_timeout(6000); jepret(dewi, 'trino_rinci')
    def superset():
        sari.goto(A + '/dasbor/login/'); sari.wait_for_timeout(6000)
        for n in ('ringkasan', 'langsung', 'ramalan', 'video'): sari.goto(A + f'/dasbor/superset/dashboard/{n}/'); sari.wait_for_timeout(13000); jepret(sari, 'superset_' + n)
    def loket():
        budi.goto(A + '/#loket'); budi.wait_for_timeout(3000); budi.click('text=Ambil contoh nomor'); budi.wait_for_timeout(2500); budi.click('button:has-text("Setor Rp")'); budi.wait_for_timeout(16000); jepret(budi, 'loket', full_page=True)
    def coba_():
        dewi.goto(A + '/#coba'); dewi.wait_for_timeout(4000); jepret(dewi, 'coba_awal', full_page=True)
        t = dewi.locator('main button.utama'); print('langkah', t.count())
        for i in range(t.count()):
            t.nth(i).click(); dewi.wait_for_timeout(700)
            dewi.wait_for_function("!document.querySelector('main').innerText.includes('Sedang dikerjakan')", timeout=60000); dewi.wait_for_timeout(300)
        jepret(dewi, 'coba', full_page=True); print(dewi.inner_text('main')[:600])
    def catatan(): dewi.goto(A + '/#catatan'); dewi.wait_for_timeout(4000); jepret(dewi, 'catatan')
    def tanya():
        sari.goto(A + '/#tanya'); sari.reload(); sari.wait_for_selector('#t:not([disabled])', timeout=90000)
        def tanyakan(x, ke):
            sari.fill('#t', x); sari.keyboard.press('Enter'); t0 = time.time()
            sari.locator('.jawaban').nth(ke).wait_for(timeout=200000); sari.wait_for_selector('#t:not([disabled])', timeout=200000); print('dijawab', round(time.time() - t0, 1), 'detik', flush=True); sari.wait_for_timeout(1200)
        for ke, x in enumerate(['Simpanan kita naik atau turun sebulan ini?', 'Orang lebih banyak menarik uang lewat apa?', 'Kota mana yang simpanannya paling besar?', 'Jam berapa antrean teller paling panjang?', 'Pohon sawit mana yang hilang?']): tanyakan(x, ke)
        print(sari.inner_text('main')[:3000]); jepret(sari, 'tanya_semua', full_page=True)
        for nama, x in (('tanya', 'Kota mana yang simpanannya paling besar?'), ('tanya_antrean', 'Jam berapa antrean teller paling panjang?')):
            sari.reload(); sari.wait_for_selector('#t:not([disabled])', timeout=60000); tanyakan(x, 0)
            r = sari.query_selector('.tautkan'); r and r.click(); sari.wait_for_timeout(800); jepret(sari, nama, full_page=True)
    def video():
        sari.goto(A + '/#video'); sari.wait_for_selector('main tbody tr', timeout=60000); sari.wait_for_timeout(2500)
        sari.click('main tbody tr:nth-child(3) button'); sari.wait_for_timeout(3000); jepret(sari, 'video_kebun', full_page=True); print(sari.inner_text('main')[:400])
        sari.click('main [role=tab]:nth-child(2)'); sari.wait_for_selector('main tbody tr', timeout=60000); sari.wait_for_timeout(2500)
        sari.click('main tbody tr:nth-child(4) button'); sari.wait_for_timeout(3000); jepret(sari, 'video_antrean', full_page=True); print(sari.inner_text('main')[:500])
        dewi.goto(A + '/airflow/dags/lihat_video'); dewi.wait_for_timeout(8000); jepret(dewi, 'airflow_video')
    def mlflow():
        dewi.goto(A + '/mlflow/#/models'); dewi.wait_for_timeout(6000); dewi.keyboard.press('Escape'); dewi.wait_for_timeout(700)
        for x in dewi.locator('button[aria-label*="lose" i]').all():
            try: x.click(timeout=1500)
            except Exception as e: print('tutup', str(e)[:80])
        dewi.wait_for_timeout(800); jepret(dewi, 'mlflow_daftar'); print('model', dewi.locator('a[href*="models/"]').all_inner_texts()[:8])
        dewi.goto(A + '/mlflow/#/models/uang_tunai_aman'); dewi.wait_for_timeout(6000); dewi.keyboard.press('Escape'); dewi.wait_for_timeout(700); jepret(dewi, 'mlflow_model')
        dewi.goto(A + '/mlflow/#/experiments'); dewi.wait_for_timeout(6000); print('percobaan', dewi.locator('a[href*="experiments/"]').all_inner_texts()[:8]); jepret(dewi, 'mlflow_percobaan')
    def jenkins():
        dewi.goto(A + '/jenkins/job/rilis/'); dewi.wait_for_timeout(6000); jepret(dewi, 'jenkins_naik'); print(dewi.title(), dewi.url)
        for n in (1, 2): dewi.goto(A + f'/jenkins/job/rilis/{n}/'); dewi.wait_for_timeout(6000); jepret(dewi, f'jenkins_{n}'); dewi.goto(A + f'/jenkins/job/rilis/{n}/stages/'); dewi.wait_for_timeout(7000); jepret(dewi, f'jenkins_{n}_tahap')
    def login():
        k = b.new_context(ignore_https_errors=True, viewport={'width': 1440, 'height': 900}, device_scale_factor=1.5); p = k.new_page(); p.goto(A + '/oauth2/start?rd=/'); p.wait_for_timeout(3000); jepret(p, 'keycloak')
    for f in ([tanya, superset] if sys.argv[1] == 'utama' else [jenkins]): coba(f)
    b.close()
