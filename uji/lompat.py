import os, sys, time
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.webkit.launch()
    for hp in (0, 1):
        h = b.new_page(**(p.devices["iPhone 15"] if hp else {"viewport": {"width": 1440, "height": 900}}))
        h.on("console", lambda m: print("   konsol", m.text[:200])); h.on("pageerror", lambda e: print("   galat", str(e)[:200]))
        h.add_init_script("""document.addEventListener('DOMContentLoaded',()=>{for(const n of ['loadstart','loadedmetadata','loadeddata','canplay','play','playing','pause','seeking','seeked','stalled','suspend','waiting','error','abort','emptied'])document.addEventListener(n,e=>{if(e.target.tagName==='VIDEO')console.log(Math.round(performance.now()),n,e.target.readyState,e.target.currentTime.toFixed(2))},true)})""")
        h.goto("https://rizkyalfaridzy.github.io/", wait_until="load"); print("hp" if hp else "laptop")
        h.evaluate("document.querySelector('#kamera').scrollIntoView()"); h.wait_for_selector("#hilang li", timeout=30000)
        if len(sys.argv) > 1: h.wait_for_timeout(int(sys.argv[1]))
        h.click("#hilang li:nth-child(3) button"); print("  diklik", h.evaluate("Math.round(performance.now())"))
        for i in range(12):
            h.wait_for_timeout(500); print("  ", h.evaluate("(()=>{const v=document.querySelector('#layar-kebun video');return [Math.round(performance.now()),v.readyState,v.networkState,v.currentTime,v.seeking,v.paused,v.src.slice(-20)]})()"))
        h.screenshot(path=f"potret/lompat_{hp}.png"); h.close()
    b.close()
