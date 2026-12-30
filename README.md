# Vehicle Log

**Logbook kendaraan pribadi yang ringan dan rapi, untuk motor dan mobil.**

Vehicle Log adalah aplikasi web self-hosted untuk mencatat perawatan dan
pengeluaran kendaraan: isi bensin, servis, ganti oli, pajak STNK, kilometer
harian, dan biaya lain. Satu aplikasi bisa dipakai banyak akun, dan tiap akun
bisa punya banyak kendaraan. Seluruh aplikasi adalah satu file Python
(standard library saja, tanpa dependensi) dengan database SQLite, berjalan
nyaman di perangkat kecil seperti STB Armbian, Raspberry Pi, atau VPS kecil
dengan RAM sekitar 20 MB.

> *Vehicle Log is a lightweight, self-hosted vehicle logbook for motorcycles
> and cars. Multi-user, multi-vehicle, one Python file, SQLite storage,
> Indonesian/English UI, Excel export/import and PDF reports.*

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
  sendiri dan mengelola kendaraan pribadinya (motor dan mobil). Data antar
  pengguna terisolasi.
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
  kembali dari file yang sama (dengan template yang bisa diunduh), dan
  laporan PDF.
- **Bahasa Indonesia dan Inggris**, tampilan glassmorphism modern yang
  ringan dan smooth di ponsel.
- **Aman untuk dipakai bersama** — kata sandi ter-hash (PBKDF2), sesi
  dengan cookie `HttpOnly`/`SameSite`, ganti kata sandi dan hapus akun dari
  Pengaturan.

## Menjalankan

### Docker Compose (disarankan)

```bash
git clone https://github.com/akbarisnanto/Vehicle-Log.git
cd Vehicle-Log
docker compose up -d --build
```

Lalu buka `http://localhost:8090`, daftar akun, dan ikuti setup awal.
Data tersimpan di folder `./data` (file SQLite `vehiclelog.db`), jadi
aman saat container dibangun ulang.

Port di host bisa diganti lewat file `.env` (lihat `.env.example`):

```bash
cp .env.example .env   # lalu ubah VEHICLE_LOG_PORT bila perlu
docker compose up -d --build
```

Perintah berguna:

```bash
docker compose ps        # status dan healthcheck
docker compose logs -f   # log aplikasi
docker compose down      # berhenti (data di ./data tetap ada)
docker compose up -d --build   # update setelah git pull
```

### Docker tanpa Compose

```bash
docker build -t vehiclelog .
docker run -d --name vehiclelog --restart unless-stopped \
  -p 8090:8090 -v "$PWD/data:/data" vehiclelog
```

### Tanpa Docker

Cukup Python 3.10+ (tanpa paket tambahan):

```bash
DB_PATH=./vehiclelog.db PORT=8090 python3 app.py
```

Font Montserrat bersifat opsional: bila file `montserrat.woff2` ada di
sebelah `app.py`, font itu dipakai; bila tidak, aplikasi memakai font
sistem.

## Konfigurasi

Variabel lingkungan:

| Variabel  | Bawaan                | Keterangan                          |
|-----------|-----------------------|-------------------------------------|
| `PORT`    | `8090`                | Port HTTP di dalam container/proses |
| `DB_PATH` | `/data/vehiclelog.db` | Lokasi file database SQLite         |

Khusus Docker Compose, `VEHICLE_LOG_PORT` di `.env` mengatur port di host
(bawaan `8090`).

Zona waktu tanggal mengikuti Asia/Jakarta (WIB) untuk tanggal bawaan form
dan kenaikan odometer harian.

## Cara pakai

1. **Daftar akun** di halaman Daftar (kata sandi minimal 8 karakter).
2. **Setup awal**: isi kendaraan pertama (nama, jenis motor/mobil, tahun,
   plat), odometer sekarang, estimasi pemakaian harian (km/hari), dan
   pengingat awal. Nilai bawaan bisa diubah atau dimatikan.
3. **Catat aktivitas** lewat tombol **+**: isi bensin, servis, ganti oli,
   pajak STNK, kilometer harian, biaya lain, tambah kendaraan, atau tambah
   pengingat. Form servis/oli/pajak menanyakan km terbaru dan interval
   berikutnya agar pengingat langsung terbarui.
4. **Pantau dasbor**: pengeluaran, jarak, pengingat mendatang dengan
   progress bar, dan catatan terakhir.
5. **Laporan** untuk statistik per kendaraan/periode/kategori, ekspor
   Excel, dan PDF.

## Backup, ekspor, dan impor

- **Ekspor Excel**: menu Laporan → Ekspor Excel menghasilkan file `.xlsx`
  berisi kendaraan, catatan, dan pengingat akunmu. Simpan file ini sebagai
  backup.
- **Impor Excel**: menu Laporan → Impor Excel menerima file hasil ekspor
  (template bisa diunduh dari halaman yang sama). Impor bersifat menambah
  dan melewati data yang sudah ada, jadi mengimpor file yang sama dua kali
  tidak menduplikat catatan.
- **Backup database penuh**: salin file `data/vehiclelog.db` saat aplikasi
  berhenti, atau salin folder `./data` seluruhnya. Mengembalikan backup
  cukup dengan meletakkan file itu kembali lalu menyalakan aplikasi.

## Struktur proyek

```text
Vehicle-Log/
├── app.py              # seluruh aplikasi (server, UI, ekspor/impor, PDF)
├── Dockerfile          # image python:3.12-alpine, font opsional
├── docker-compose.yml  # cara jalan yang disarankan
├── .env.example        # contoh konfigurasi port untuk Compose
├── screenshots/        # tangkapan layar untuk README
├── CHANGELOG.md        # riwayat versi
├── CONTRIBUTING.md     # panduan kontribusi
└── LICENSE             # lisensi MIT
```

## Keamanan

Vehicle Log dirancang untuk jaringan rumah. Bila dibuka ke internet,
letakkan di belakang HTTPS (misalnya reverse proxy atau tunnel) dan
pertimbangkan lapisan akses tambahan. Pendaftaran akun terbuka untuk siapa
pun yang bisa menjangkau aplikasinya, dan tidak ada pemulihan kata sandi
lewat email — kata sandi yang lupa harus direset pemilik server langsung
di database.

## Lisensi

MIT — lihat [LICENSE](LICENSE).
