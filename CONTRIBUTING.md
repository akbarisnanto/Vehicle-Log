# Berkontribusi

Terima kasih sudah tertarik mengembangkan Vehicle Log.

## Prinsip proyek

- **Satu file, tanpa dependensi.** Seluruh aplikasi ada di `app.py` dan
  hanya memakai standard library Python 3.10+. Usulan yang menambah
  dependensi eksternal kemungkinan besar ditolak.
- **Ringan.** Aplikasi harus tetap nyaman di perangkat kecil (STB Armbian,
  Raspberry Pi) dengan RAM sekitar 20 MB.
- **Satu layar, satu form.** Tampilan tidak menumpuk banyak form sekaligus;
  tiap aktivitas menampilkan form yang relevan saja.
- **Bahasa Indonesia dan Inggris.** Teks antarmuka baru harus ditambahkan
  ke kedua bahasa di kamus `T` dalam `app.py`.

## Menjalankan untuk pengembangan

```bash
DB_PATH=./vehiclelog.db PORT=8090 python3 app.py
```

Lalu buka `http://localhost:8090`, daftar akun uji, dan jalankan setup
awal. Untuk menguji perubahan, catat aktivitas motor dan mobil, periksa
pengingat kilometer dan waktu, ekspor lalu impor kembali file Excel-nya,
dan pastikan tidak ada error di konsol server.

## Mengirim perubahan

1. Fork repo ini dan buat branch dari `main`.
2. Buat perubahan sekecil dan sefokus mungkin, satu topik per pull request.
3. Jelaskan di pull request: masalahnya apa, perubahannya apa, dan cara
   mengujinya.
4. Jangan sertakan file database, backup, atau data pribadi apa pun.

## Melaporkan bug

Buka issue dengan langkah reproduksi yang jelas: halaman apa, diisi apa,
hasilnya apa, dan yang diharapkan apa. Sertakan versi dan cara menjalankan
(Docker Compose, Docker, atau Python langsung) bila relevan.
