"""
Pengganti Gemini waktu menguji, supaya ujinya tidak butuh kunci sungguhan.
Bentuk tanya jawabnya sama: kuncinya diperiksa, nama modelnya diperiksa, lalu dijawab.

author: Rizky Alfaridzy
"""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Model(BaseHTTPRequestHandler):
    def do_POST(self):
        isi = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
        if self.headers.get("Authorization") != f"Bearer {os.environ['KUNCI']}":
            self.jawab(401, {"error": "kuncinya salah"})
        elif self.path != "/v1beta/openai/chat/completions" or isi.get("model") != os.environ["NAMA"]:
            self.jawab(404, {"error": "alamat atau modelnya tidak dikenal"})
        else:
            perintah, tanya = (p["content"] for p in isi["messages"])
            fakta = [b[2:] for b in tanya.splitlines() if b.startswith("- ")]
            self.jawab(200, {"choices": [{"message": {"content": fakta[0] if fakta else "1"}}]})

    def jawab(self, kode: int, isi: dict):
        badan = json.dumps(isi).encode()
        self.send_response(kode)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(badan)))
        self.end_headers()
        self.wfile.write(badan)


ThreadingHTTPServer(("0.0.0.0", 9000), Model).serve_forever()
