# Vehicle Log

**Logbook kendaraan pribadi yang ringan dan rapi, untuk motor dan mobil.**

Vehicle Log adalah aplikasi web self-hosted untuk mencatat perawatan dan
pengeluaran kendaraan: isi bensin, servis, ganti oli, pajak STNK, kilometer
harian, dan biaya lain. Satu aplikasi bisa dipakai banyak akun, dan tiap akun
bisa punya banyak kendaraan. Seluruh aplikasi adalah satu file Python
(standard library saja) dengan database SQLite, berjalan nyaman di perangkat
kecil seperti STB Armbian dengan RAM sekitar 20 MB.

<p>
  <img src="screenshots/dashboard.svg" alt="Dasbor Vehicle Log" width="240">
  <img src="screenshots/pengingat.svg" alt="Pengingat dengan progress bar" width="240">
  <img src="screenshots/laporan.svg" alt="Laporan dan statistik" width="240">
</p>
<p>
  <img src="screenshots/tambah-aktivitas.svg" alt="Tambah aktivitas" width="240">
  <img src="screenshots/form-bensin.svg" alt="Form isi bensin" width="240">
</p>

## Fitur

- **Banyak akun, banyak kendaraan** — tiap pengguna login dengan akunnya
  sendiri dan mengelola kendaraan pribadinya (motor dan mobil).
- **Setup awal terpandu** — pengguna baru mengisi nama, jenis, tahun, plat,
  odometer, estimasi pemakaian harian, dan pengingat awal sekali saja.
  Nilai bawaan pengingat menyesuaikan jenis kendaraan (motor: oli mesin
  2.000 km, oli gardan 10.000 km; mobil: oli mesin 5.000 km, oli
  transmisi/gardan 40.000 km; pajak STNK 12 bulan).
- **Catat aktivitas dari satu tombol +** — isi bensin (jenis BBM, isi penuh,
  liter, km terbaru), servis, ganti oli, pajak STNK, kilometer harian, dan
  biaya lain (tol, parkir, cuci, asuransi, ban, aki, dan sebagainya).
  Satu layar hanya menampilkan form yang relevan dengan aktivitas itu.
- **Odometer bertambah otomatis** — berdasarkan estimasi pemakaian harian
  (km/hari), odometer tersimpan benar-benar naik tiap ganti hari dan
  tercatat di Riwayat Odometer. Pengguna tetap bisa mengupdate odometer
  manual kapan saja, dan entri kilometer harian manual tidak dobel dengan
  estimasi otomatis.
- **Pengingat servis dan jatuh tempo** — berdasarkan kilometer, hari,
  minggu, atau bulan, semuanya dengan progress bar dan status
  Aman/Segera/Terlambat. Setiap servis, ganti oli, atau pajak menanyakan km
  terbaru dan interval berikutnya (km dan/atau bulan sekaligus), sehingga
  pengingat langsung terbarui dan tidak menumpuk duplikat. Pengingat bisa
  ditandai sudah dilakukan, diedit, atau ditunda.
- **Statistik dan laporan** — pengeluaran bulan ini dan total, jarak,
  biaya per km, konsumsi bensin, grafik pengeluaran 6 bulan, dan
  pengeluaran per kategori, dengan filter kendaraan, periode, dan kategori.
  Angka estimasi dan aktual dilabeli dengan jelas.
- **Ekspor, impor, dan PDF** — ekspor Excel (.xlsx) untuk backup, impor
  kembali dari file yang sama (dengan template), dan laporan PDF.
- **Bahasa Indonesia dan Inggris**, tampilan glassmorphism modern yang
  ringan dan smooth di ponsel.
- **Aman untuk dipakai bersama** — kata sandi ter-hash, data antar pengguna
  terisolasi, ganti kata sandi dan hapus akun dari Pengaturan.

## Menjalankan

Dengan Docker Compose:

```bash
docker compose up -d --build
```

Lalu buka `http://localhost:8090`, daftar akun, dan ikuti setup awal.
Data tersimpan di folder `./data` (SQLite).

Tanpa Docker, cukup Python 3.10+:

```bash
DB_PATH=./vehiclelog.db PORT=8090 python3 app.py
```

Variabel lingkungan:

| Variabel  | Bawaan              | Keterangan              |
|-----------|---------------------|-------------------------|
| `PORT`    | `8090`              | Port HTTP               |
| `DB_PATH` | `/data/vehiclelog.db` | Lokasi file SQLite    |

## Keamanan

Vehicle Log dirancang untuk jaringan rumah. Bila dibuka ke internet,
letakkan di belakang HTTPS (misalnya reverse proxy atau tunnel) dan
pertimbangkan lapisan akses tambahan. Pendaftaran akun terbuka untuk siapa
pun yang bisa menjangkau aplikasinya.

## Lisensi

MIT — lihat [LICENSE](LICENSE).
