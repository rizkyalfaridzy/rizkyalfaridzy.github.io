# Video yang dibaca AI

Dua video di [situsnya](https://rizkyalfaridzy.github.io/#kamera): drone di atas kebun sawit, dan kamera antrean di kantor cabang bank. Kebun, kantor, dan orang-orangnya dibuat dengan Blender, jadi tidak ada rekaman orang sungguhan.

Karena dibuat sendiri, jumlah pohon dan jumlah orang yang sebenarnya diketahui pasti. Hasil modelnya jadi bisa diperiksa sampai satu pohon dan satu orang.

## Urutannya

1. `kebun.py` dan `antrean.py` membuat videonya. Dengan perintah `latih`, keduanya juga membuat ratusan gambar dari kebun lain dan hari lain, lengkap dengan letak bendanya.
2. `latih.py` melatih satu rancangan model dua kali: untuk pohon, lalu untuk kepala orang. Sebagian gambar disisihkan untuk ujian dan tidak pernah dilihat modelnya waktu belajar.
3. `hasil.py` menjalankan modelnya ke video, lalu mencocokkannya dengan catatan tanam atau dengan jalur antrean.

Hasilnya dipakai di dua tempat. Di situs, modelnya bisa dijalankan langsung di browser. Di [sistem lengkapnya](../lakehouse/README.md), ketik `./jalan.sh video`. Airflow membaca videonya dari NAS dan menulis hasilnya ke Iceberg.

## Isi folder

| Berkas | Isinya |
|---|---|
| `sawit.onnx`, `kepala.onnx` | Dua model yang sudah jadi |
| `model.json` | Hasil ujiannya, dan seberapa yakin modelnya harus sebelum dihitung |
| `video/` | Videonya, beserta catatan terbang drone dan letak kamera |
| `kebun.json`, `antrean.json` | Yang dilihat modelnya, dipakai halaman web |

## Membuat ulang

```bash
pip install bpy==5.3.1 numpy
python kebun.py film --dari 0 --sampai 576 --ke bingkai
python kebun.py latih --benih 1 --banyak 40 --ke gambar
pip install torch pillow onnx onnxscript onnxruntime
python latih.py --gambar gambar --ke . --nama sawit --ukuran 512 288
```

Satu gambar butuh sekitar setengah menit di komputer 4 inti, jadi sebaiknya dibagi ke beberapa komputer.

Untuk video antrean, orang-orangnya dari [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox), dengan lisensi MIT. `orang.py` membekukan tiap orang dalam beberapa sikap.

## Seteliti apa

| Video | Hasilnya |
|---|---|
| Kebun sawit | 128 pohon yang ada terlihat semua, dan 8 titik yang kosong atau pohonnya mati ketahuan semua |
| Antrean bank | Di 81% menit jumlahnya sama persis dengan yang sebenarnya, dan di 96% menit melesetnya paling banyak satu orang |

Yang luput di antrean biasanya orang yang kepalanya tertutup orang di depannya.

## Batasnya

Modelnya belajar dari gambar buatan komputer. Untuk kebun atau kantor sungguhan, modelnya harus dilatih lagi dengan foto dari tempat itu.
