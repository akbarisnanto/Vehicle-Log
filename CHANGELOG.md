# Changelog

Semua perubahan penting Vehicle Log dicatat di file ini.
Format mengikuti [Keep a Changelog](https://keepachangelog.com/id/1.1.0/),
dan penomoran versi mengikuti [Semantic Versioning](https://semver.org/lang/id/).

## [1.0.0] - 2026-12-30

Rilis publik pertama.

### Ditambahkan

- Banyak akun dan banyak kendaraan per akun (motor dan mobil), data antar
  pengguna terisolasi.
- Setup awal terpandu dengan pengingat bawaan yang menyesuaikan jenis
  kendaraan.
- Pencatatan isi bensin, servis, ganti oli, pajak STNK, kilometer harian,
  dan biaya lain dari satu tombol +, satu form relevan per layar.
- Odometer bertambah otomatis tiap ganti hari berdasarkan estimasi
  pemakaian harian, tercatat di Riwayat Odometer, dan tetap bisa diupdate
  manual tanpa dobel dengan entri kilometer harian.
- Pengingat berdasarkan kilometer, hari, minggu, atau bulan dengan
  progress bar dan status Aman/Segera/Terlambat; bisa ditandai sudah
  dilakukan, diedit, dan ditunda.
- Statistik dan laporan: pengeluaran, jarak, biaya per km, konsumsi
  bensin, grafik 6 bulan, per kategori, dengan filter kendaraan, periode,
  dan kategori.
- Ekspor dan impor Excel (.xlsx) dengan template, serta laporan PDF.
- Antarmuka Bahasa Indonesia dan Inggris, tampilan glassmorphism ringan.
- Docker Compose dan Dockerfile (font Montserrat opsional), database
  SQLite satu file, tanpa dependensi di luar standard library Python.
