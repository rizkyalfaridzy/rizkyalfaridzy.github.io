"""Memotret tiap bagian situs di Safari, ukuran laptop dan iPhone."""
import sys
from playwright.sync_api import sync_playwright
A = sys.argv[1]
with sync_playwright() as p:
    b = p.webkit.launch()
    for n, k in (("l", {"viewport": {"width": 1440, "height": 900}}), ("h", p.devices["iPhone 15"])):
        h = b.new_page(**k); h.on("pageerror", lambda e: print("GALAT", n, str(e)[:200]))
        h.set_default_timeout(120000); h.goto(A, wait_until="domcontentloaded", timeout=120000); h.wait_for_timeout(9000); h.screenshot(path=f"potret/{n}_0depan.png")
        h.evaluate("document.querySelector('#titip').scrollIntoView()"); h.wait_for_timeout(1200); h.fill("#nama", "Budi"); h.click("#form-titip button"); h.wait_for_timeout(1500); h.screenshot(path=f"potret/{n}_1titip.png")
        h.evaluate("document.querySelector('#dermaga').scrollIntoView()"); h.wait_for_selector(".lawan"); h.wait_for_timeout(1500); h.screenshot(path=f"potret/{n}_2dermaga.png")
        for i in (2, 5):
            h.evaluate(f"Cerita.buka({i})"); h.wait_for_timeout(1500)
            t = h.query_selector("#aksi button"); t and t.click(); h.wait_for_timeout(2500); h.evaluate("document.querySelector('#dermaga').scrollIntoView()"); h.wait_for_timeout(900); h.screenshot(path=f"potret/{n}_3cerita{i}.png")
        for i, s in enumerate(("#fajar", "#banding", "#denah", "#jalur", "#meja", "#lengkap", "#ramal", "#kamera", "#karya", "#kontak")):
            h.evaluate(f"document.querySelector('{s}').scrollIntoView()"); h.wait_for_timeout(3500); h.screenshot(path=f"potret/{n}_{i + 4:02d}{s[1:]}.png")
        print(n, "lebar lebih", h.evaluate("document.documentElement.scrollWidth-innerWidth")); h.close()
    b.close()
