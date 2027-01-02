import json, urllib.request, time
A='http://127.0.0.1:18080'
def post(j,d):
    t=time.time(); r=urllib.request.Request(A+j,json.dumps(d).encode(),{'Content-Type':'application/json'})
    try: o=json.loads(urllib.request.urlopen(r,timeout=300).read())
    except urllib.error.HTTPError as e: return {'galat':e.read().decode()[:600]}, 0
    return o, time.time()-t
MENU="""Grafik yang tersedia:
1. Total simpanan, miliar rupiah
2. Uang masuk kemarin, juta rupiah
3. Uang keluar kemarin, juta rupiah
4. Simpanan tiap hari, miliar rupiah
5. Uang masuk dan keluar tiap hari, juta rupiah
6. Lima kota terbesar, miliar rupiah
7. Lewat mana uangnya bergerak, juta rupiah
8. Semua kota, hari terakhir
9. Semua hari
10. Uang masuk dan keluar tiap menit, juta rupiah
11. Transaksi tiap menit"""
TANYA=["Kota mana yang simpanannya paling besar?","Bagaimana uang masuk dan keluar kemarin?","Simpanan kita naik atau turun sebulan ini?","Orang lebih banyak menarik uang lewat apa?"]
P="Anda memilih grafik yang bisa menjawab pertanyaan. Pilih satu sampai tiga nomor, yang paling tepat di depan."
S={"type":"object","required":["nomor"],"additionalProperties":False,"properties":{"nomor":{"type":"array","minItems":1,"maxItems":3,"items":{"enum":list(range(1,12))}}}}
G='root ::= nomor (", " nomor)? (", " nomor)?\nnomor ::= '+' | '.join(f'"{i}"' for i in range(1,12))
def pesan(t): return [{"role":"system","content":P},{"role":"user","content":f"{MENU}\n\nPertanyaan: {t}"}]
dasar={"temperature":0.2,"top_p":0.9,"seed":7,"cache_prompt":True}
K={
 'skema':lambda t:{**dasar,"messages":pesan(t),"max_tokens":60,"chat_template_kwargs":{"enable_thinking":False},"response_format":{"type":"json_schema","json_schema":{"name":"jawaban","strict":True,"schema":S}}},
 'skema tanpa kwargs':lambda t:{**dasar,"messages":pesan(t),"max_tokens":200,"response_format":{"type":"json_schema","json_schema":{"name":"jawaban","strict":True,"schema":S}}},
 'grammar':lambda t:{**dasar,"messages":pesan(t),"max_tokens":20,"chat_template_kwargs":{"enable_thinking":False},"grammar":G},
 'bebas':lambda t:{**dasar,"messages":pesan(t),"max_tokens":60,"chat_template_kwargs":{"enable_thinking":False}},
}
for n,f in K.items():
    for t in TANYA[:2] if n!='grammar' else TANYA:
        o,d=post('/v1/chat/completions',f(t)); c=o.get('choices',[{}])[0]; print('##',n,'|',t,'|',round(d,1),'dtk |',json.dumps(c,ensure_ascii=False)[:500] if c else o, '|', {k:round(v,1) for k,v in o.get('timings',{}).items() if k in('prompt_n','prompt_per_second','predicted_n','predicted_per_second')},flush=True)
TULIS=open('tulis.txt').read()
FAKTA=json.load(open('fakta.json'))
for t,f in FAKTA:
    o,d=post('/v1/chat/completions',{**dasar,"messages":[{"role":"system","content":TULIS},{"role":"user","content":"FAKTA:\n"+"\n".join(f"- {x}" for x in f)+f"\n\nPERTANYAAN: {t}"}],"max_tokens":260,"chat_template_kwargs":{"enable_thinking":False}})
    c=o.get('choices',[{}])[0]; print('>>',t,'|',round(d,1),'dtk |',c.get('message'),'|',c.get('finish_reason'),{k:round(v,1) for k,v in o.get('timings',{}).items() if k in('prompt_n','prompt_per_second','predicted_n','predicted_per_second')},flush=True)
