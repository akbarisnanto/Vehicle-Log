#!/usr/bin/env python3
"""Vehicle Log - lightweight multi-user vehicle logbook. Python stdlib + SQLite."""
import gzip, hashlib, hmac, html, io, os, re, secrets, sqlite3, zipfile
from datetime import date, timedelta, datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
import xml.etree.ElementTree as ET

DB = os.environ.get("DB_PATH", "/data/vehiclelog.db")
PORT = int(os.environ.get("PORT", "8090"))
def today_jkt():
    # Asia/Jakarta is UTC+7 year-round; avoid UTC date lagging one day in the morning.
    return (datetime.now(timezone.utc) + timedelta(hours=7)).date()

T = {
 "id": dict(title="Vehicle Log", login="Masuk", register="Daftar", logout="Keluar",
  username="Nama pengguna", password="Kata sandi", vehicles="Kendaraan", add_vehicle="Tambah Kendaraan",
  name="Nama", plate="Plat nomor", vtype="Jenis", odometer="Odometer (km)", save="Simpan",
  dashboard="Dasbor", reminders="Pengingat", add_reminder="Tambah Pengingat", entries="Catatan",
  add_entry="Tambah Catatan", category="Kategori", date="Tanggal", cost="Biaya (Rp)", liters="Liter",
  note="Catatan", daily_km="Jarak hari ini (km)", fuel="Isi Bensin", service="Servis", oil="Ganti Oli",
  tax="Pajak STNK", km_entry="Kilometer Harian", other="Biaya Lain", export="Ekspor Excel",
  import_="Impor Excel", due="Jatuh tempo", overdue="Terlambat", soon="Segera", ok="Aman",
  interval="Interval", unit="Satuan", km="Kilometer", days="Hari", months="Bulan",
  current_odo="Odometer saat ini", total_cost="Total biaya", no_vehicles="Belum ada kendaraan.",
  no_reminders="Belum ada pengingat.", no_entries="Belum ada catatan.", vehicle="Kendaraan",
  last_done="Terakhir dilakukan", delete="Hapus", wrong="Nama pengguna atau kata sandi salah.",
  exists="Nama pengguna sudah dipakai.", imported="Impor selesai.", daily_hint="Isi jarak tempuh hari ini, odometer bertambah otomatis.",
  remaining_km="sisa {n} km", remaining_days="sisa {n} hari", ago_km="lewat {n} km", ago_days="lewat {n} hari",
  tagline="Catatan kendaraan pribadi, rapi di satu tempat.", login_sub="Selamat datang kembali.",
  register_sub="Buat akun untuk mulai mencatat kendaraanmu.", no_account="Belum punya akun?",
  have_account="Sudah punya akun?", create_account="Buat akun", pw_hint="Minimal 8 karakter."),
 "en": dict(title="Vehicle Log", login="Log in", register="Register", logout="Log out",
  username="Username", password="Password", vehicles="Vehicles", add_vehicle="Add Vehicle",
  name="Name", plate="Plate number", vtype="Type", odometer="Odometer (km)", save="Save",
  dashboard="Dashboard", reminders="Reminders", add_reminder="Add Reminder", entries="Entries",
  add_entry="Add Entry", category="Category", date="Date", cost="Cost (Rp)", liters="Liters",
  note="Note", daily_km="Distance today (km)", fuel="Fuel", service="Service", oil="Oil Change",
  tax="Vehicle Tax", km_entry="Daily Kilometers", other="Other Cost", export="Export Excel",
  import_="Import Excel", due="Due", overdue="Overdue", soon="Due soon", ok="OK",
  interval="Interval", unit="Unit", km="Kilometers", days="Days", months="Months",
  current_odo="Current odometer", total_cost="Total cost", no_vehicles="No vehicles yet.",
  no_reminders="No reminders yet.", no_entries="No entries yet.", vehicle="Vehicle",
  last_done="Last done", delete="Delete", wrong="Wrong username or password.",
  exists="Username already taken.", imported="Import finished.", daily_hint="Enter today's distance, the odometer increases automatically.",
  remaining_km="{n} km left", remaining_days="{n} days left", ago_km="{n} km overdue", ago_days="{n} days overdue",
  tagline="Your personal vehicle logbook, tidy in one place.", login_sub="Welcome back.",
  register_sub="Create an account to start logging your vehicles.", no_account="No account yet?",
  have_account="Already have an account?", create_account="Create account", pw_hint="At least 8 characters."),
}
CATS = ["fuel", "service", "oil", "tax", "km_entry", "other"]

S = {
 "id": dict(stats="Statistik", this_month="Pengeluaran bulan ini", all_time="Total pengeluaran",
  month_distance="Jarak bulan ini", per_km="Biaya per km", fuel_econ="Konsumsi bensin",
  monthly="Pengeluaran 6 bulan terakhir", by_cat="Pengeluaran per kategori",
  nearest="Pengingat terdekat", total_vehicles="Kendaraan", active_rem="Pengingat aktif",
  no_data="Belum ada data.", add="Tambah", add_activity="Tambah Aktivitas", choose="Mau menambahkan apa?", back="Kembali", close="Tutup",
  multi_hint="Isi yang perlu saja, kosongkan yang tidak ada. Semua tersimpan sekali klik.", optional="opsional",
  summary="Ringkasan", upcoming="Pengingat Mendatang", last_service="Servis Terakhir", service_page="Servis",
  est_odo="Estimasi Jarak Tempuh", update="Perbarui", daily_usage="Estimasi Penggunaan Harian", per_day="km/hari",
  service_history="Riwayat Servis", fuel_log="Log Bahan Bakar", odo_history="Riwayat Odometer", timeline="Linimasa",
  report="Laporan", make_pdf="Buat PDF", backup="Cadangkan Data", settings="Pengaturan", menu="Menu",
  start_odo="Odometer awal", used_of="{a} km dari {b} km", no_service="Belum ada servis tercatat.",
  setup_title="Setup Awal", setup_sub="Isi sekali saja, data ini tidak perlu diisi berkali-kali.",
  setup_vehicle="Kendaraanmu", setup_odo="Odometer & pemakaian", setup_reminders="Pengingat awal",
  setup_done="Selesai, mulai catat", skip="Lewati dulu", year="Tahun", weeks="Minggu",
  engine_oil="Ganti Oli Mesin", gear_oil="Ganti Oli Gardan", every="setiap",
  latest_km="Km terbaru kendaraan", latest_km_hint="Wajib saat servis, agar km akurat dan pengingat langsung terbarui.",
  next_reminder="Pengingat berikutnya", next_hint="Interval servis berikutnya, dalam satuan yang relevan.", saved="Tersimpan.", other_hint="Contoh: tol, parkir, cuci, asuransi, ban, aki.", service_hint="Contoh: servis berkala, ganti ban, ganti aki, kampas rem.", fuel_odo_hint="Opsional, isi km saat isi bensin agar odometer dan konsumsi akurat.", trans_oil="Ganti Oli Transmisi/Gardan", est_note="estimasi dari km harian"),
 "en": dict(stats="Statistics", this_month="Spending this month", all_time="Total spending",
  month_distance="Distance this month", per_km="Cost per km", fuel_econ="Fuel economy",
  monthly="Spending, last 6 months", by_cat="Spending by category",
  nearest="Nearest reminder", total_vehicles="Vehicles", active_rem="Active reminders",
  no_data="No data yet.", add="Add", add_activity="Add Activity", choose="What do you want to add?", back="Back", close="Close",
  multi_hint="Fill in only what applies, leave the rest empty. Everything saves in one click.", optional="optional",
  summary="Summary", upcoming="Upcoming Reminders", last_service="Last Service", service_page="Service",
  est_odo="Estimated Distance", update="Update", daily_usage="Estimated daily usage", per_day="km/day",
  service_history="Service History", fuel_log="Fuel Log", odo_history="Odometer History", timeline="Timeline",
  report="Report", make_pdf="Create PDF", backup="Back Up Data", settings="Settings", menu="Menu",
  start_odo="Initial odometer", used_of="{a} km of {b} km", no_service="No service recorded yet.",
  setup_title="Initial Setup", setup_sub="Fill this in once, you will not need to enter it again.",
  setup_vehicle="Your vehicle", setup_odo="Odometer & usage", setup_reminders="Initial reminders",
  setup_done="Done, start logging", skip="Skip for now", year="Year", weeks="Weeks",
  engine_oil="Engine Oil Change", gear_oil="Gear Oil Change", every="every",
  latest_km="Latest vehicle km", latest_km_hint="Required at service, so the km is accurate and reminders update right away.",
  next_reminder="Next reminder", next_hint="Next service interval, in the relevant unit.", saved="Saved.", other_hint="Example: toll, parking, wash, insurance, tires, battery.", service_hint="Example: periodic service, tires, battery, brake pads.", fuel_odo_hint="Optional, enter km when refueling so odometer and economy are accurate.", trans_oil="Transmission/Gear Oil Change", est_note="estimated from daily km"),
}
for _l in T: T[_l].update(S[_l])
T["id"].update(dict(total_distance="Total jarak tercatat", estimate="estimasi", actual="aktual", need_more="butuh data minimal 7 hari / 100 km",
 update_odo="Update odometer", delete_vehicle="Hapus kendaraan", odo_manual="Update odometer manual",
 odo_auto="Update odometer otomatis (+{n} km)",
 odo_hint="Isi angka odometer sebenarnya. Update otomatis harian berjalan lagi dari angka ini, jadi tidak dobel dengan km harian yang sudah dicatat.",
 done="Sudah dilakukan", edit="Edit", snooze="Tunda", snoozed="Ditunda sampai", days_short="hari",
 make_reminder="Buat/perbarui pengingat dari servis ini", fuel_type="Jenis BBM", full_tank="Isi penuh",
 subcategory="Subkategori", due_date="Tanggal jatuh tempo", interval_km="Interval berikutnya (km)",
 interval_months="Interval berikutnya (bulan)", both_hint="Boleh isi salah satu atau keduanya; keduanya membuat pengingat km dan bulan.",
 language="Bahasa", account="Akun", all_vehicles="Semua kendaraan", filter_vehicle="Filter kendaraan",
 swipe_hint="Di HP tiap catatan tampil sebagai kartu.", odo_entry="Update Odometer", odo="Update Odometer", save_changes="Simpan perubahan",
 edit_entry="Edit Catatan", used_days="{a} dari {b} hari", settings_sub="Bahasa tampilan dan akunmu.", import_err="Impor gagal, file tidak valid.", short_pw="Kata sandi minimal 8 karakter.",
 see_all="Lihat semua pengingat", deleted="Catatan dihapus.", undo="Urungkan", confirm_delete="Hapus catatan ini?",
 confirm_logout="Keluar dari Vehicle Log?", confirm_done="Tandai pengingat ini sudah dilakukan?",
 done_cost="Biaya (opsional)", done_note="Catatan (opsional)", last_entry="Catatan Terakhir",
 change_pw="Ganti kata sandi", current_pw="Kata sandi saat ini", new_pw="Kata sandi baru",
 confirm_pw="Ulangi kata sandi", pw_mismatch="Kata sandi tidak sama.", pw_changed="Kata sandi diganti.",
 delete_account="Hapus akun", confirm_delete_account="Hapus akun beserta semua kendaraan, catatan, dan pengingat? Tidak bisa dibatalkan.",
 forgot="Lupa kata sandi?", forgot_note="Tidak ada pemulihan lewat email. Minta pemilik server mereset kata sandimu.",
 show_pw="Tampilkan kata sandi", template="Unduh template Excel",
 import_warn="Impor menambahkan data dari file; baris yang sama persis dilewati agar tidak dobel. Periksa dulu isinya sebelum impor.",
 period="Periode", all_periods="Semua periode", this_month_f="Bulan ini", last_3m="3 bulan terakhir", last_12m="12 bulan terakhir",
 all_categories="Semua kategori", filter_category="Filter kategori", initial_odo="Odometer awal kendaraan",
 need_progress="data {km}/100 km, {days}/7 hari", snoozed_badge="Ditunda", example="cth.",
 default_hint="Nilai bawaan, bisa diubah atau dimatikan centangnya.", wrong_current="Kata sandi saat ini salah.",
 fuel_note_ph="cth. SPBU dekat rumah", km_note_ph="cth. perjalanan ke kampus", tax_note_ph="cth. pajak tahunan + SWDKLLJ",
 other_note_ph="cth. tol dan parkir", done_saved="Pengingat ditandai selesai.", snooze_saved="Pengingat ditunda.",
 account_deleted="Akun dihapus.", invalid_entry="Catatan tidak tersimpan: kendaraan atau data tidak valid.", setup_odo_hint="Odometer sekarang dan perkiraan pemakaian per hari; odometer bertambah otomatis tiap ganti hari dan tetap bisa diupdate manual."))
T["en"].update(dict(total_distance="Total recorded distance", estimate="estimate", actual="actual", need_more="needs at least 7 days / 100 km of data",
 update_odo="Update odometer", delete_vehicle="Delete vehicle", odo_manual="Manual odometer update",
 odo_auto="Automatic odometer update (+{n} km)",
 odo_hint="Enter the actual odometer. The automatic daily update restarts from this number, so it never double-counts recorded daily km.",
 done="Mark done", edit="Edit", snooze="Snooze", snoozed="Snoozed until", days_short="days",
 make_reminder="Create/update a reminder from this service", fuel_type="Fuel type", full_tank="Full tank",
 subcategory="Subcategory", due_date="Due date", interval_km="Next interval (km)",
 interval_months="Next interval (months)", both_hint="Fill either or both; both creates km and month reminders.",
 language="Language", account="Account", all_vehicles="All vehicles", filter_vehicle="Filter vehicle",
 swipe_hint="On phones each entry shows as a card.", odo_entry="Odometer Update", odo="Odometer Update", save_changes="Save changes",
 edit_entry="Edit Entry", used_days="{a} of {b} days", settings_sub="Your display language and account.", import_err="Import failed, invalid file.", short_pw="Password must be at least 8 characters.",
 see_all="See all reminders", deleted="Entry deleted.", undo="Undo", confirm_delete="Delete this entry?",
 confirm_logout="Log out of Vehicle Log?", confirm_done="Mark this reminder as done?",
 done_cost="Cost (optional)", done_note="Note (optional)", last_entry="Latest Entry",
 change_pw="Change password", current_pw="Current password", new_pw="New password",
 confirm_pw="Repeat password", pw_mismatch="Passwords do not match.", pw_changed="Password changed.",
 delete_account="Delete account", confirm_delete_account="Delete your account with all vehicles, entries, and reminders? This cannot be undone.",
 forgot="Forgot your password?", forgot_note="There is no email recovery. Ask the server owner to reset your password.",
 show_pw="Show password", template="Download Excel template",
 import_warn="Import adds data from the file; exact duplicate rows are skipped. Check the contents before importing.",
 period="Period", all_periods="All periods", this_month_f="This month", last_3m="Last 3 months", last_12m="Last 12 months",
 all_categories="All categories", filter_category="Filter category", initial_odo="Initial vehicle odometer",
 need_progress="data {km}/100 km, {days}/7 days", snoozed_badge="Snoozed", example="e.g.",
 default_hint="Default values; change them or uncheck to skip.", wrong_current="Current password is wrong.",
 fuel_note_ph="e.g. gas station near home", km_note_ph="e.g. trip to campus", tax_note_ph="e.g. annual tax",
 other_note_ph="e.g. toll and parking", done_saved="Reminder marked done.", snooze_saved="Reminder snoozed.",
 account_deleted="Account deleted.", invalid_entry="Entry not saved: invalid vehicle or data.", setup_odo_hint="Current odometer and estimated daily usage; the odometer increases automatically each new day and can still be updated manually."))

ICONS = {
 "home": '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.8V21h14V9.8"/><path d="M9.5 21v-6h5v6"/>',
 "car": '<path d="M5 17h14M6.5 17l1.6-5.2A2 2 0 0 1 10 10.3h4a2 2 0 0 1 1.9 1.5L17.5 17"/><circle cx="7.5" cy="19" r="1.6"/><circle cx="16.5" cy="19" r="1.6"/>',
 "bell": '<path d="M6 9a6 6 0 0 1 12 0c0 5 2 6 2 6H4s2-1 2-6"/><path d="M10 20a2 2 0 0 0 4 0"/>',
 "list": '<path d="M8 6h13M8 12h13M8 18h13"/><path d="M3.5 6h.01M3.5 12h.01M3.5 18h.01"/>',
 "plus": '<circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/>',
 "chart": '<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>',
 "fuel": '<path d="M5 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16"/><path d="M3 21h14"/><path d="M15 9h2a2 2 0 0 1 2 2v5a2 2 0 0 0 4 0V9.8a2 2 0 0 0-.6-1.4L20 6"/><path d="M8 7h4v4H8z"/>',
 "wrench": '<path d="M14.7 6.3a4.5 4.5 0 0 0-6 6L3 18l3 3 5.7-5.7a4.5 4.5 0 0 0 6-6L14 13l-3-3 3.7-3.7z"/>',
 "oil": '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/>',
 "doc": '<path d="M6 2h9l5 5v15H6z"/><path d="M14 2v6h6M9 13h6M9 17h6"/>',
 "road": '<path d="M5 21 9 3M19 21 15 3M12 18v-3M12 11V8M12 5V3"/>',
 "wallet": '<path d="M3 7a2 2 0 0 1 2-2h14v3"/><path d="M3 7v10a2 2 0 0 0 2 2h16a1 1 0 0 0 1-1v-8a1 1 0 0 0-1-1H5a2 2 0 0 1-2-2z"/><circle cx="16.5" cy="14" r="1"/>',
}
def icon(name):
    return ('<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + ICONS[name] + '</svg>')


_DB_READY = False
def db():
    global _DB_READY
    os.makedirs(os.path.dirname(DB) or ".", exist_ok=True)
    c = sqlite3.connect(DB, timeout=15); c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout=15000")
    c.execute("PRAGMA journal_mode=WAL")
    if _DB_READY:
        return c
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, pw TEXT, lang TEXT DEFAULT 'id');
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER);
    CREATE TABLE IF NOT EXISTS vehicles(id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, plate TEXT, vtype TEXT, odometer REAL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS entries(id INTEGER PRIMARY KEY, user_id INTEGER, vehicle_id INTEGER, category TEXT, date TEXT, odometer REAL, daily_km REAL DEFAULT 0, cost REAL DEFAULT 0, liters REAL DEFAULT 0, note TEXT);
    CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY, user_id INTEGER, vehicle_id INTEGER, title TEXT, category TEXT, interval_value REAL, unit TEXT, start_date TEXT, start_km REAL);
    """)
    cols = [r[1] for r in c.execute("PRAGMA table_info(vehicles)")]
    if "daily_usage" not in cols: c.execute("ALTER TABLE vehicles ADD COLUMN daily_usage REAL DEFAULT 0")
    if "odo_date" not in cols: c.execute("ALTER TABLE vehicles ADD COLUMN odo_date TEXT")
    if "year" not in cols: c.execute("ALTER TABLE vehicles ADD COLUMN year TEXT DEFAULT ''")
    if "created_at" not in cols: c.execute("ALTER TABLE vehicles ADD COLUMN created_at TEXT")
    c.execute("CREATE TABLE IF NOT EXISTS undo(id INTEGER PRIMARY KEY, user_id INTEGER, payload TEXT)")
    ecols = [r[1] for r in c.execute("PRAGMA table_info(entries)")]
    for col, typ in (("fuel_type","TEXT DEFAULT ''"),("full_tank","INTEGER DEFAULT 0"),
                     ("subcategory","TEXT DEFAULT ''"),("due_date","TEXT DEFAULT ''")):
        if col not in ecols: c.execute(f"ALTER TABLE entries ADD COLUMN {col} {typ}")
    rcols = [r[1] for r in c.execute("PRAGMA table_info(reminders)")]
    if "snoozed_until" not in rcols: c.execute("ALTER TABLE reminders ADD COLUMN snoozed_until TEXT DEFAULT ''")
    ucols = [r[1] for r in c.execute("PRAGMA table_info(users)")]
    if "setup_done" not in ucols:
        c.execute("ALTER TABLE users ADD COLUMN setup_done INTEGER DEFAULT 0")
        # existing users who already have vehicles never see the setup wizard
        c.execute("UPDATE users SET setup_done=1 WHERE id IN (SELECT DISTINCT user_id FROM vehicles)")
    c.commit()
    _DB_READY = True
    return c

def est_odo(v):
    odo = v["odometer"] or 0
    try: usage = v["daily_usage"] or 0; since = v["odo_date"]
    except Exception: return odo
    if usage > 0 and since:
        try: days = max(0, (today_jkt() - date.fromisoformat(since)).days)
        except Exception: days = 0
        return odo + usage * days
    return odo

def materialize_odometers(c, user_id=None, today=None):
    """Persist the daily odometer increment when the Asia/Jakarta day rolls over.

    On the first access of a new day, each vehicle with a daily-usage estimate
    gets daily_usage x missed days added to its stored odometer and odo_date
    advances to today, with an automatic entry in the odometer history.
    The increment covers the completed days [odo_date, today): a date that
    already has a manually recorded daily-km entry is skipped, because that
    entry already added its distance when it was recorded, so nothing is
    counted twice. Idempotent: once odo_date is today, later accesses the
    same day change nothing. Returns the number of vehicles advanced.
    """
    today = today or today_jkt()
    today_s = today.isoformat()
    sql = ("SELECT v.*, u.lang AS user_lang FROM vehicles v JOIN users u ON u.id=v.user_id"
           " WHERE COALESCE(v.daily_usage,0) > 0 AND v.odo_date IS NOT NULL AND v.odo_date < ?")
    args = [today_s]
    if user_id is not None:
        sql += " AND v.user_id=?"
        args.append(user_id)
    # Serialize concurrent first accesses so two requests cannot both add.
    own_txn = not c.in_transaction
    if own_txn:
        c.execute("BEGIN IMMEDIATE")
    try:
        rows = c.execute(sql, args).fetchall()
        advanced = 0
        for v in rows:
            try:
                since = date.fromisoformat(v["odo_date"])
            except Exception:
                continue
            days = (today - since).days
            if days <= 0:
                continue
            manual_dates = {r[0] for r in c.execute(
                "SELECT DISTINCT date FROM entries WHERE vehicle_id=? AND daily_km > 0"
                " AND date >= ? AND date < ?",
                (v["id"], since.isoformat(), today_s))}
            auto_days = days - len(manual_dates)
            added = (v["daily_usage"] or 0) * auto_days if auto_days > 0 else 0
            new_odo = (v["odometer"] or 0) + added
            cur = c.execute(
                "UPDATE vehicles SET odometer=?, odo_date=? WHERE id=? AND odo_date=? AND odometer=?",
                (new_odo, today_s, v["id"], v["odo_date"], v["odometer"]))
            if cur.rowcount != 1:
                continue
            advanced += 1
            if added > 0:
                lang = v["user_lang"] if v["user_lang"] in T else "id"
                covered = f"auto:{since.isoformat()}:{(today - timedelta(days=1)).isoformat()}"
                c.execute(
                    "INSERT INTO entries(user_id,vehicle_id,category,date,odometer,daily_km,cost,liters,note,subcategory)"
                    " VALUES(?,?,?,?,?,0,0,0,?,?)",
                    (v["user_id"], v["id"], "odo", today_s, new_odo,
                     T[lang]["odo_auto"].format(n=fmt(added)), covered))
        if own_txn:
            c.commit()
        return advanced
    except Exception:
        if own_txn:
            c.rollback()
        raise

def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 120000).hex()
    return f"{salt}${h}"

def check_pw(pw, stored):
    try:
        salt, _ = stored.split("$"); return hmac.compare_digest(hash_pw(pw, salt), stored)
    except Exception: return False

def esc(x): return html.escape(str(x if x is not None else ""))
def num(x):
    try: return float(str(x).replace(",", "."))
    except Exception: return 0.0
def fmt(n):
    n = float(n or 0)
    if n == int(n): return f"{n:,.0f}".replace(",", ".")
    return f"{n:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")

MONTHS_ID = ["Jan","Feb","Mar","Apr","Mei","Jun","Jul","Agu","Sep","Okt","Nov","Des"]
MONTHS_EN = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
def fmt_date(iso, lang="id"):
    try:
        d = date.fromisoformat(str(iso)[:10])
    except Exception:
        return str(iso or "")
    names = MONTHS_ID if lang == "id" else MONTHS_EN
    return f"{d.day} {names[d.month-1]} {d.year}"

def add_months(d, m):
    y = d.year + (d.month - 1 + int(m)) // 12; mo = (d.month - 1 + int(m)) % 12 + 1
    day = min(d.day, [31,29 if y%4==0 and (y%100!=0 or y%400==0) else 28,31,30,31,30,31,31,30,31,30,31][mo-1])
    return date(y, mo, day)

def reminder_status(r, vehicle, lang):
    t = T[lang]; today = today_jkt()
    try: snoozed = r["snoozed_until"]
    except Exception: snoozed = ""
    if snoozed and snoozed >= today.isoformat():
        return ("snoozed", f"{t['snoozed']}: {fmt_date(snoozed, lang)}", t["remaining_days"].format(n=(date.fromisoformat(snoozed)-today).days))
    if r["unit"] == "km":
        due_km = (r["start_km"] or 0) + (r["interval_value"] or 0)
        left = due_km - est_odo(vehicle)
        label = f"{t['due']}: {fmt(due_km)} km"
        if left < 0: return ("overdue", label, t["ago_km"].format(n=fmt(-left)))
        if left <= max(100, (r["interval_value"] or 0) * 0.1): return ("soon", label, t["remaining_km"].format(n=fmt(left)))
        return ("ok", label, t["remaining_km"].format(n=fmt(left)))
    start = date.fromisoformat(r["start_date"]) if r["start_date"] else today
    if r["unit"] == "days": due = start + timedelta(days=int(r["interval_value"]))
    elif r["unit"] == "weeks": due = start + timedelta(weeks=int(r["interval_value"]))
    else: due = add_months(start, r["interval_value"])
    left = (due - today).days
    label = f"{t['due']}: {fmt_date(due.isoformat(), lang)}"
    if left < 0: return ("overdue", label, t["ago_days"].format(n=-left))
    total_days = max(1, (due - start).days)
    if left <= max(1, min(30, total_days // 4)): return ("soon", label, t["remaining_days"].format(n=left))
    return ("ok", label, t["remaining_days"].format(n=left))

def reminder_progress(r, vehicle, lang):
    """(pct, caption) for km and time reminders alike."""
    t=T[lang]
    if r["unit"]=="km":
        total=r["interval_value"] or 0; used=max(0, est_odo(vehicle)-(r["start_km"] or 0))
        pct=min(100, round(used/total*100)) if total>0 else 0
        return pct, t["used_of"].format(a=fmt(used), b=fmt(total))
    start=date.fromisoformat(r["start_date"]) if r["start_date"] else today_jkt()
    if r["unit"]=="days": due=start+timedelta(days=int(r["interval_value"] or 0))
    elif r["unit"]=="weeks": due=start+timedelta(weeks=int(r["interval_value"] or 0))
    else: due=add_months(start, r["interval_value"] or 0)
    total=max(1,(due-start).days); used=max(0,(today_jkt()-start).days)
    return min(100, round(used/total*100)), t["used_days"].format(a=used,b=total)

def reminder_due_date(r):
    if r["unit"] == "km":
        return None
    start = date.fromisoformat(r["start_date"]) if r["start_date"] else today_jkt()
    if r["unit"] == "days": return start + timedelta(days=int(r["interval_value"] or 0))
    if r["unit"] == "weeks": return start + timedelta(weeks=int(r["interval_value"] or 0))
    return add_months(start, r["interval_value"] or 0)

def refresh_reminders(c, user_id, vid, cat, day, odo, interval, unit, note, lang):
    """After a service/oil/tax entry, reset matching reminders from the answers given:
    latest km, service date, and next interval in its relevant unit (km/weeks/months/days).
    Creates the reminder if none matches and an interval was given."""
    rows = c.execute("SELECT * FROM reminders WHERE user_id=? AND vehicle_id=? AND category=?",
                     (user_id, vid, cat)).fetchall()
    if cat == "oil":
        gear = any(w in (note or "").lower() for w in ("gardan", "gear"))
        rows = [r for r in rows if any(w in (r["title"] or "").lower() for w in ("gardan", "gear")) == gear]
    if not rows and interval and interval > 0:
        title = {"oil": T[lang]["engine_oil"], "service": T[lang]["service"],
                 "tax": T[lang]["tax"]}.get(cat, cat)
        if cat == "oil" and any(w in (note or "").lower() for w in ("gardan", "gear")):
            title = T[lang]["gear_oil"]
        c.execute("INSERT INTO reminders(user_id,vehicle_id,title,category,interval_value,unit,start_date,start_km)"
                  " VALUES(?,?,?,?,?,?,?,?)", (user_id, vid, title, cat, interval, unit, day, odo))
        return
    # A new service replaces older reminders of the same kind for this vehicle:
    # keep only the newest one, delete stale duplicates so overdue ones never pile up.
    rows.sort(key=lambda r: (r["start_km"] or 0, r["start_date"] or "", r["id"]), reverse=True)
    keep, stale = rows[0], rows[1:]
    for r in stale:
        c.execute("DELETE FROM reminders WHERE id=?", (r["id"],))
    if interval and interval > 0:
        c.execute("UPDATE reminders SET interval_value=?, unit=?, start_date=?, start_km=? WHERE id=?",
                  (interval, unit, day, odo, keep["id"]))
    else:
        c.execute("UPDATE reminders SET start_date=?, start_km=? WHERE id=?", (day, odo, keep["id"]))

# ---------- XLSX (stdlib zip + xml) ----------
def col_letter(i):
    s = ""
    while i >= 0:
        s = chr(65 + i % 26) + s; i = i // 26 - 1
    return s

def xlsx_write(sheets):
    """sheets: list of (name, rows) rows = list of lists of str/float."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
          + "".join(f'<Override PartName="/xl/worksheets/sheet{i+1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(len(sheets)))
          + "</Types>")
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>'
          '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
          '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8"?>'
          '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
          + "".join(f'<sheet name="{esc(n)}" sheetId="{i+1}" r:id="rId{i+1}"/>' for i, (n, _) in enumerate(sheets))
          + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8"?>'
          '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
          + "".join(f'<Relationship Id="rId{i+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i+1}.xml"/>' for i in range(len(sheets)))
          + "</Relationships>")
        for i, (_, rows) in enumerate(sheets):
            parts = ['<?xml version="1.0" encoding="UTF-8"?>',
                     '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>']
            for r, row in enumerate(rows):
                parts.append(f'<row r="{r+1}">')
                for c, val in enumerate(row):
                    ref = f"{col_letter(c)}{r+1}"
                    if isinstance(val, (int, float)):
                        parts.append(f'<c r="{ref}"><v>{val}</v></c>')
                    else:
                        parts.append(f'<c r="{ref}" t="inlineStr"><is><t>{esc(val)}</t></is></c>')
                parts.append("</row>")
            parts.append("</sheetData></worksheet>")
            z.writestr(f"xl/worksheets/sheet{i+1}.xml", "".join(parts))
    return out.getvalue()

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
def xlsx_read(data):
    sheets = []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", NS):
                shared.append("".join(t.text or "" for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")))
        names = sorted([n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n)],
                       key=lambda n: int(re.search(r"(\d+)", n).group(1)))
        for n in names:
            root = ET.fromstring(z.read(n)); rows = []
            for row in root.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row"):
                vals = []
                for c in row.findall("m:c", NS):
                    ref = c.get("r", "A1"); col = 0
                    for ch in re.match(r"[A-Z]+", ref).group(0): col = col * 26 + ord(ch) - 64
                    while len(vals) < col - 1: vals.append("")
                    t = c.get("t")
                    if t == "inlineStr":
                        vals.append("".join(x.text or "" for x in c.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")))
                    else:
                        v = c.find("m:v", NS); txt = v.text if v is not None else ""
                        vals.append(shared[int(txt)] if t == "s" and txt != "" else txt)
                rows.append(vals)
            sheets.append(rows)
    return sheets

CSS = """
@font-face{font-family:Montserrat;src:url(/static/montserrat.woff2) format('woff2');font-weight:400 800;font-display:swap}
*{box-sizing:border-box}
body{margin:0;font-family:Montserrat,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#fff;min-height:100vh;overflow-x:clip;font-size:15px;line-height:1.45;
background:linear-gradient(160deg,#0f2a4a,#14532d 55%,#7c2d12);background-attachment:fixed;background-size:cover;background-position:center}
.ic{width:1.25em;height:1.25em;flex:0 0 auto;display:block}
.muted{opacity:.78;font-size:.9em}.spacer{flex:1;min-width:0}
.logo{font-size:2.1em;font-weight:800;letter-spacing:1px;line-height:1.1}
.logo span{color:#4ade80}.logo.small{font-size:1.18em;letter-spacing:1.5px;white-space:nowrap}
header{display:flex;align-items:center;gap:10px;height:56px;padding:0 16px;background:rgba(0,0,0,.25);backdrop-filter:blur(10px);position:sticky;top:0;z-index:20}
header>*{flex:0 0 auto}header .spacer{flex:1 1 auto}
#who{white-space:nowrap;max-width:200px;overflow:hidden;text-overflow:ellipsis;opacity:.92}
button,.btn{cursor:pointer;border-radius:10px;border:1px solid rgba(255,255,255,.3);background:rgba(255,255,255,.14);color:#fff;
padding:9px 14px;font-size:.95em;font-family:inherit;text-decoration:none;display:inline-flex;align-items:center;gap:7px;justify-content:center}
button:hover,.btn:hover{background:rgba(255,255,255,.25)}
button.primary,.btn.primary{background:#16a34a;border-color:#16a34a;font-weight:700}
button.primary:hover,.btn.primary:hover{background:#15803d}
button.ghost{background:transparent}
button.danger{background:transparent;color:#fca5a5;border-color:rgba(248,113,113,.5);padding:5px 11px;font-size:.82em}
button.danger:hover{background:rgba(185,28,28,.35)}
header button,header .btn{height:38px;padding:0 12px;white-space:nowrap}
input,select{width:100%;background:rgba(0,0,0,.35);border:1px solid rgba(255,255,255,.3);color:#fff;border-radius:10px;
padding:11px 12px;font-size:1em;font-family:inherit;margin:4px 0 12px}
input::placeholder{color:rgba(255,255,255,.6)}
input:focus,select:focus{outline:none;border-color:#4ade80;box-shadow:0 0 0 3px rgba(74,222,128,.35)}
select option{color:#111}
label{font-size:.92em;opacity:.9}
a{color:#4ade80}
.layout{display:flex;align-items:stretch;min-height:calc(100dvh - 56px);width:100%}
#sidebar{position:sticky;top:56px;align-self:flex-start;height:calc(100dvh - 56px);width:200px;flex:0 0 200px;display:flex;flex-direction:column;gap:4px;
padding:14px 12px;background:rgba(0,0,0,.35);backdrop-filter:blur(14px);border-right:1px solid rgba(255,255,255,.2);z-index:10;overflow-y:auto}
#sidebar a{display:flex;align-items:center;gap:12px;color:#fff;text-decoration:none;min-height:46px;padding:10px 14px;border-radius:12px;font-size:.95em;white-space:nowrap}
#sidebar a .ic{width:22px;height:22px}
#sidebar a:hover{background:rgba(255,255,255,.16)}
#sidebar a.active{background:rgba(255,255,255,.22);font-weight:700}
main{flex:1;min-width:0;padding:16px 20px 40px;max-width:1100px;margin:0 auto;width:100%}
h2{font-size:1.32em;font-weight:700;letter-spacing:.2px;margin:20px 0 10px}
h2:first-child{margin-top:4px}h3{font-weight:700}
.panel{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.2);border-radius:16px;padding:20px 22px;backdrop-filter:blur(10px);margin:0 0 16px}
.panel h3{display:flex;align-items:center;gap:10px;margin:0 0 14px;font-size:1.08em}
.panel h3 .ic{width:22px;height:22px;color:#4ade80}
.stat-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:0 0 16px}
.stat-card{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.2);border-radius:16px;padding:16px;backdrop-filter:blur(10px)}
.stat-card small{display:block;opacity:.7;font-size:.8em;letter-spacing:.4px;text-transform:uppercase;margin-bottom:6px}
.stat-card b{font-size:1.45em;font-weight:800;line-height:1.15;font-variant-numeric:tabular-nums}
.stat-card .sub{opacity:.8;font-size:.88em;margin-top:4px}
.stat-line{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:16px;padding-top:14px;border-top:1px solid rgba(255,255,255,.16);text-align:center}
.stat-item{display:flex;flex-direction:column;align-items:center;gap:2px;min-width:0}
.stat-item small{opacity:.65;font-size:.8em;letter-spacing:.4px}
.stat-item b{font-size:.98em;font-weight:700;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:28px}
.two-col>div{min-width:0}
.two-col>div+div{border-left:1px solid rgba(255,255,255,.14);padding-left:28px}
.subhead{margin:0 0 12px;font-size:.92em;letter-spacing:1.4px;text-transform:uppercase;opacity:.8;font-weight:700}
.bar-row{display:grid;grid-template-columns:110px 1fr auto;align-items:center;gap:10px;margin:9px 0;font-size:.92em}
.bar{height:8px;background:rgba(0,0,0,.4);border-radius:99px;overflow:hidden}
.bar>i{display:block;height:100%;border-radius:99px;background:#4ade80;transition:width .6s ease}
.bar>i.warn{background:#facc15}.bar>i.bad{background:#f87171}
.bar-row .val{font-variant-numeric:tabular-nums;white-space:nowrap}
.chart{display:flex;align-items:flex-end;gap:10px;height:140px;padding-top:8px}
.chart-col{flex:1;display:flex;flex-direction:column;align-items:center;gap:6px;height:100%;justify-content:flex-end;min-width:0}
.chart-bar{width:100%;max-width:44px;border-radius:8px 8px 3px 3px;background:linear-gradient(180deg,#4ade80,#16a34a);min-height:3px}
.chart-col small{opacity:.7;font-size:.74em;white-space:nowrap}
.chart-col .amt{font-size:.74em;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
.vehicle-head{display:flex;align-items:center;gap:10px;margin-bottom:6px;flex-wrap:wrap}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;background:#4ade80;flex:0 0 auto}
.vehicle-title{font-weight:700;font-size:1.15em}
.vehicle-title small{font-weight:400;opacity:.65;font-size:.78em;margin-left:8px}
.pill{margin-left:auto;font-size:.72em;font-weight:700;padding:2px 10px;border-radius:99px;background:#166534;white-space:nowrap}
.big-odo{font-size:2.5em;font-weight:800;line-height:1.1;font-variant-numeric:tabular-nums}
.big-odo small{font-size:.4em;font-weight:600;opacity:.8}
.odo-label{font-size:.82em;font-weight:700;letter-spacing:2px;opacity:.75;text-transform:uppercase}
.row-actions{display:flex;gap:8px;justify-content:flex-end;margin-top:12px}
.list{display:flex;flex-direction:column;gap:8px}
.list-item{background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.18);border-radius:12px;padding:12px 14px;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.list-item:hover{background:rgba(255,255,255,.16)}
.tile{flex:0 0 auto;width:46px;height:46px;border-radius:12px;display:flex;align-items:center;justify-content:center;background:rgba(255,255,255,.85);color:#14532d}
.tile .ic{width:24px;height:24px}
.list-main{flex:1;min-width:140px;display:flex;flex-direction:column;gap:2px}
.badge{display:inline-flex;align-items:center;gap:6px;font-size:.72em;font-weight:700;padding:2px 9px;border-radius:99px;white-space:nowrap}
.badge::before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor}
.badge.ok{background:#166534}.badge.soon{background:#a16207}.badge.overdue{background:#7f1d1d}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:16px}
.grid .panel{margin:0}
.form-btn{width:100%;padding:12px;margin-top:2px}
.hint{opacity:.7;font-size:.85em;margin:-6px 0 12px}
.table-wrap{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:.94em}
td,th{padding:9px 8px;border-bottom:1px solid rgba(255,255,255,.14);text-align:left;white-space:nowrap;font-variant-numeric:tabular-nums}
th{opacity:.7;font-size:.85em;letter-spacing:.4px;text-transform:uppercase}
tr:last-child td{border-bottom:none}
.auth{display:flex;align-items:center;justify-content:center;min-height:100vh;padding:16px}
.auth-card{background:rgba(255,255,255,.12);backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.25);border-radius:20px;
padding:34px 32px;width:min(380px,100%);display:flex;flex-direction:column;gap:6px;text-align:center}
.auth-card .tagline{opacity:.8;font-size:.92em;margin:6px 0 20px}
.auth-card h2{margin:0 0 2px;font-size:1.2em}
.auth-sub{opacity:.8;font-size:.92em;margin:0 0 18px}
.auth-card label{text-align:left}
.auth-card button[type=submit]{width:100%;padding:13px;font-size:1em;margin-top:6px}
.auth-alt{opacity:.85;font-size:.92em;margin:18px 0 0}
.auth-alt a{font-weight:700;text-decoration:none}
.err{background:rgba(185,28,28,.28);border:1px solid rgba(248,113,113,.6);color:#fecaca;border-radius:11px;padding:10px 13px;font-size:.92em;margin:0 0 14px}
:focus-visible{outline:3px solid #4ade80;outline-offset:2px}
@media(max-width:1024px){
#sidebar{width:62px;flex-basis:62px;padding:12px 8px}
#sidebar a{justify-content:center;gap:0;min-height:48px;padding:0}
#sidebar a span{display:none}#sidebar a .ic{width:23px;height:23px}
#who{display:none}}
@media(max-width:820px){.two-col{grid-template-columns:1fr;gap:20px}.two-col>div+div{border-left:none;padding-left:0;border-top:1px solid rgba(255,255,255,.14);padding-top:18px}}
@media(max-width:700px){
body{font-size:14.5px}main{padding:12px 12px 32px}header{padding:0 10px;gap:6px}
.logo.small{font-size:1.05em;letter-spacing:1px}
.panel{padding:16px 14px}.stat-grid{grid-template-columns:repeat(2,1fr);gap:10px}
.stat-card{padding:14px}.stat-card b{font-size:1.25em}
.stat-line{grid-template-columns:repeat(2,1fr);gap:12px 8px}
.big-odo{font-size:2em}.bar-row{grid-template-columns:92px 1fr auto}
.chart{gap:6px;height:120px}.chart-col .amt{font-size:.66em}}
@media(max-width:380px){
#sidebar{width:52px;flex-basis:52px;padding:8px 5px}
main{padding:10px 9px 28px}header{padding:0 8px;gap:5px}
.stat-grid{grid-template-columns:1fr 1fr}.tile{display:none}}

.fab{position:fixed;right:22px;bottom:24px;width:64px;height:64px;border-radius:50%;background:#16a34a;border:none;color:#fff;
font-size:2.1em;font-weight:400;line-height:1;box-shadow:0 10px 28px rgba(0,0,0,.45);z-index:60;display:flex;align-items:center;justify-content:center;padding:0}
.fab:hover{background:#15803d;transform:scale(1.05)}
.fab{transition:transform .15s ease,background .15s ease}
.sheet-back{position:fixed;inset:0;background:rgba(0,0,0,.55);backdrop-filter:blur(3px);z-index:70;display:none}
.sheet-back.open{display:block}
.sheet{position:fixed;left:50%;bottom:0;transform:translate(-50%,105%);width:min(560px,100%);max-height:88dvh;overflow-y:auto;z-index:80;
background:linear-gradient(165deg,#123524,#0f2a4a);border:1px solid rgba(255,255,255,.28);border-bottom:none;border-radius:22px 22px 0 0;
padding:14px 18px calc(20px + env(safe-area-inset-bottom));transition:transform .25s ease;box-shadow:0 -12px 40px rgba(0,0,0,.5)}
.sheet.open{transform:translate(-50%,0)}
.sheet .grab{width:44px;height:5px;border-radius:99px;background:rgba(255,255,255,.4);margin:0 auto 12px}
.sheet h3{margin:0 0 4px;font-size:1.15em;text-align:center}
.sheet .sub{text-align:center;opacity:.75;font-size:.9em;margin:0 0 16px}
.act-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.act-btn{display:flex;flex-direction:column;align-items:center;gap:8px;padding:16px 6px;border-radius:16px;background:rgba(255,255,255,.12);
border:1px solid rgba(255,255,255,.2);color:#fff;font-size:.85em;font-weight:600;text-align:center;line-height:1.25}
.act-btn:hover{background:rgba(74,222,128,.28);border-color:#4ade80}
.act-btn .tile{width:48px;height:48px}
.act-form{display:none}
.act-form.open{display:block}
.act-form h3{display:flex;align-items:center;gap:10px;text-align:left;margin-bottom:14px}
.act-form h3 .ic{width:24px;height:24px;color:#4ade80}
.sheet .back-btn{background:transparent;border:none;color:#4ade80;font-weight:700;padding:6px 0;margin-bottom:8px}
@media(max-width:700px){.fab{right:16px;bottom:18px;width:60px;height:60px}.act-grid{grid-template-columns:repeat(4,1fr);gap:8px}.act-btn{font-size:.78em;padding:13px 4px}}
@media(max-width:380px){.act-grid{grid-template-columns:repeat(3,1fr)}}
.sheet{width:min(560px,100%)}
.multi-top{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.multi-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px}
.multi-sec{background:rgba(255,255,255,.09);border:1px solid rgba(255,255,255,.18);border-radius:16px;padding:14px}
.multi-sec h4{display:flex;align-items:center;gap:8px;margin:0 0 10px;font-size:.98em}
.multi-sec h4 .ic{width:20px;height:20px;color:#4ade80}
.multi-sec h4 small{opacity:.6;font-weight:500;margin-left:auto}
.multi-sec label{margin-top:8px}
.multi-sec input{margin-bottom:2px}
.multi-save{position:sticky;bottom:0;padding:14px 0 2px;background:linear-gradient(transparent,#0f2a4a 35%)}
.multi-save button{width:100%;padding:15px;font-size:1.02em}
.sheet-alt{display:flex;gap:10px;margin-top:14px}
.sheet-alt button{flex:1}
@media(max-width:700px){.multi-grid{grid-template-columns:1fr}.multi-top{grid-template-columns:1fr 1fr;gap:10px}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}

/* ===== iOS glassmorphism theme ===== */
body{color:#1c1c1e;background:
 radial-gradient(600px 400px at 15% -5%,rgba(255,159,67,.55),transparent 60%),
 radial-gradient(700px 500px at 95% 10%,rgba(94,92,230,.45),transparent 60%),
 radial-gradient(600px 600px at 50% 110%,rgba(48,209,88,.40),transparent 60%),
 linear-gradient(165deg,#fdf3e7,#e8ecff 55%,#e6f7ee);background-attachment:fixed}
header{background:rgba(255,255,255,.55);backdrop-filter:blur(20px) saturate(1.6);border-bottom:1px solid rgba(255,255,255,.6)}
.logo span{color:#ff7a00}
button,.btn{background:rgba(255,255,255,.55);border:1px solid rgba(255,255,255,.7);color:#1c1c1e;border-radius:14px;backdrop-filter:blur(12px)}
button:hover,.btn:hover{background:rgba(255,255,255,.8)}
button.primary,.btn.primary{background:#ff7a00;border-color:#ff7a00;color:#fff;box-shadow:0 8px 20px rgba(255,122,0,.35)}
button.primary:hover,.btn.primary:hover{background:#f26d00}
button.danger{color:#d70015;border-color:rgba(215,0,21,.35);background:rgba(255,255,255,.5)}
input,select{background:rgba(255,255,255,.65);border:1px solid rgba(255,255,255,.8);color:#1c1c1e;border-radius:14px}
input::placeholder{color:rgba(60,60,67,.55)}
input:focus,select:focus{border-color:#ff7a00;box-shadow:0 0 0 3px rgba(255,122,0,.25)}
a{color:#e56a00}
#sidebar{display:none}
main{max-width:860px;padding:18px 16px 130px}
.panel,.stat-card,.auth-card,.list-item,.multi-sec{background:rgba(255,255,255,.48);border:1px solid rgba(255,255,255,.65);
border-radius:24px;backdrop-filter:blur(20px) saturate(1.6);box-shadow:0 12px 32px rgba(80,70,140,.14)}
.panel h3 .ic,.multi-sec h4 .ic,.act-form h3 .ic{color:#ff7a00}
.stat-card b{color:#1c1c1e}
.bar{background:rgba(60,60,67,.15)}
.bar>i{background:linear-gradient(90deg,#ff9f43,#ff7a00)}
.chart-bar{background:linear-gradient(180deg,#ffb35c,#ff7a00)}
.dot{background:#30d158}
.pill{background:rgba(255,122,0,.16);color:#c25700}
.tile{background:rgba(255,122,0,.14);color:#e56a00;border-radius:14px}
.badge.ok{background:rgba(48,209,88,.2);color:#187a35}
.badge.snoozed{background:rgba(94,92,230,.18);color:#4338ca}
.gauge.bad>i{background:linear-gradient(90deg,#ff6961,#ff3b30)}
.gauge.soon>i{background:linear-gradient(90deg,#ffcc00,#ff9500)}
.drawer-close{position:absolute;top:14px;right:14px;width:38px;height:38px;border-radius:50%;font-size:1.2em;padding:0}
.drawer{position:fixed}
.pw-wrap{position:relative}.pw-wrap button{position:absolute;right:6px;top:6px;padding:6px 10px;font-size:.8em}
.badge.soon{background:rgba(255,204,0,.3);color:#8a6d00}
.badge.overdue{background:rgba(255,59,48,.18);color:#c81e12}
td,th{border-bottom:1px solid rgba(60,60,67,.12)}
.err{background:rgba(255,59,48,.14);border-color:rgba(255,59,48,.4);color:#a4130a}
.fab{background:#ff7a00;bottom:96px;box-shadow:0 12px 28px rgba(255,122,0,.45)}
.fab:hover{background:#f26d00}
.sheet{background:rgba(252,250,248,.82);backdrop-filter:blur(26px) saturate(1.7);border:1px solid rgba(255,255,255,.8);color:#1c1c1e;border-radius:28px 28px 0 0}
.sheet .grab{background:rgba(60,60,67,.3)}
.multi-save{background:linear-gradient(transparent,rgba(252,250,248,.95) 35%)}
.sheet .back-btn{color:#e56a00}
.act-btn{background:rgba(255,255,255,.55);border:1px solid rgba(255,255,255,.75);color:#1c1c1e}
.view{display:none}.view.active{display:block;animation:fadein .25s ease}
@keyframes fadein{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
.bottom-nav{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(14px + env(safe-area-inset-bottom));z-index:65;
display:flex;gap:4px;padding:8px;border-radius:26px;background:rgba(255,255,255,.55);backdrop-filter:blur(22px) saturate(1.7);
border:1px solid rgba(255,255,255,.75);box-shadow:0 16px 40px rgba(80,70,140,.22)}
.bottom-nav button{border:none;background:transparent;flex-direction:column;gap:2px;padding:8px 20px;border-radius:19px;font-size:.78em;font-weight:600;color:rgba(60,60,67,.75)}
.bottom-nav button .ic{width:23px;height:23px}
.bottom-nav button.active{background:rgba(255,122,0,.16);color:#e56a00}
.drawer-back{position:fixed;inset:0;background:rgba(30,25,50,.35);backdrop-filter:blur(3px);z-index:75;display:none}
.drawer-back.open{display:block}
.drawer{position:fixed;top:0;left:0;bottom:0;width:min(300px,84vw);z-index:76;transform:translateX(-105%);transition:transform .28s ease;
background:rgba(252,250,248,.78);backdrop-filter:blur(26px) saturate(1.7);border-right:1px solid rgba(255,255,255,.8);
padding:22px 16px;overflow-y:auto;color:#1c1c1e}
.drawer.open{transform:none}
.drawer h3{margin:6px 6px 14px;font-size:1.35em;letter-spacing:.2px}
.drawer-group{background:rgba(255,255,255,.62);border:1px solid rgba(255,255,255,.75);border-radius:20px;
overflow:hidden;box-shadow:0 10px 28px rgba(80,70,140,.12)}
.drawer a,.drawer button{display:flex;align-items:center;justify-content:flex-start;gap:12px;width:100%;min-height:54px;
padding:10px 14px;border-radius:0;color:#1c1c1e;text-decoration:none;font-weight:600;font-size:.97em;
background:transparent;border:none;box-shadow:none;backdrop-filter:none;text-align:left;position:relative}
.drawer a+button,.drawer button+button,.drawer button+a,.drawer a+a{box-shadow:inset 0 1px 0 rgba(60,60,67,.12)}
.drawer a:hover,.drawer button:hover{background:rgba(255,122,0,.10)}
.drawer a:active,.drawer button:active{background:rgba(255,122,0,.16)}
.drawer .menu-ic{flex:0 0 auto;width:32px;height:32px;border-radius:9px;display:flex;align-items:center;justify-content:center;
background:rgba(255,122,0,.15);color:#e56a00}
.drawer .menu-ic .ic{width:19px;height:19px;color:#e56a00}
.drawer .menu-label{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.drawer .chev{flex:0 0 auto;color:rgba(60,60,67,.4);font-size:1.25em;font-weight:400;line-height:1}
.gauge{height:12px;border-radius:99px;background:rgba(60,60,67,.14);overflow:hidden;margin:10px 0 6px}
.gauge>i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,#30d158,#ffcc00 70%,#ff7a00)}
.svc-card{display:flex;gap:14px;align-items:flex-start}
.svc-card .cost{margin-left:auto;font-weight:800;white-space:nowrap}
.inline-form{display:flex;gap:10px;align-items:end;flex-wrap:wrap}
.inline-form>div{flex:1;min-width:140px}
@media(max-width:700px){main{padding:14px 12px 130px}.fab{bottom:92px;right:16px}.bottom-nav{max-width:calc(100vw - 20px)}
.svc-card{flex-wrap:wrap}.svc-card .cost{margin-left:0}.inline-form>div{min-width:min(140px,100%)}
.drawer{width:min(300px,86vw);padding:20px 14px}}
@media(max-width:430px){.multi-top{grid-template-columns:1fr}.bottom-nav button{padding:8px 11px}
header{gap:6px;padding:0 10px}.logo.small{font-size:1em}}
@media print{.bottom-nav,.fab,header,.drawer,.drawer-back{display:none!important}.view{display:block!important}}
.setup-wrap{max-width:560px;margin:8px auto}
.setup-step{display:flex;align-items:center;gap:10px;margin:0 0 12px;font-weight:800}
.setup-step i{flex:0 0 auto;width:28px;height:28px;border-radius:50%;background:#ff7a00;color:#fff;font-style:normal;
display:flex;align-items:center;justify-content:center;font-size:.9em}
.setup-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.check-row{display:flex;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid rgba(60,60,67,.1)}
.check-row:last-child{border-bottom:none}
.check-row input[type=checkbox]{width:22px;height:22px;flex:0 0 auto;accent-color:#ff7a00;margin:0}
.check-row .grow{flex:1;min-width:0;font-weight:600}
.check-row input[type=number]{width:96px;margin:0}
.check-row select{width:118px;margin:0}
.interval-row{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.skip-row{text-align:center;margin-top:14px}
.skip-row button{background:transparent;border:none;box-shadow:none;color:rgba(60,60,67,.75);font-weight:600}
.veh-chips{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 14px}
.veh-chips .chip{border-radius:99px;padding:9px 16px;font-weight:700}
.veh-chips .chip.active{background:#ff7a00;border-color:#ff7a00;color:#fff}
main{padding-bottom:150px}
.saved-banner{position:sticky;top:66px;z-index:30;display:flex;gap:10px;align-items:center;background:rgba(220,252,231,.92);color:#14532d;
border:1px solid rgba(22,163,74,.4);border-radius:16px;padding:11px 14px;font-weight:700;margin:0 0 14px;backdrop-filter:blur(14px)}
.saved-banner button{margin-left:auto;padding:3px 10px}
.add-row{display:flex;justify-content:flex-end;margin:0 0 12px}
.rem-actions{display:flex;gap:7px;flex-wrap:wrap;flex-basis:100%}
.rem-actions details{flex:1;min-width:150px}.rem-actions summary{cursor:pointer;font-weight:700;padding:8px 4px}
.entry-actions{display:flex;gap:7px}
@media(max-width:700px){
 #entries-table thead{display:none}
 #entries-table,#entries-table tbody,#entries-table tr,#entries-table td{display:block;width:100%}
 #entries-table tr{background:rgba(255,255,255,.5);border:1px solid rgba(255,255,255,.7);border-radius:18px;padding:12px 14px;margin:0 0 12px}
 #entries-table td{display:flex;justify-content:space-between;gap:16px;white-space:normal;border-bottom:1px solid rgba(60,60,67,.08);padding:7px 0}
 #entries-table td::before{content:attr(data-label);font-weight:700;opacity:.65}
 #entries-table td:last-child{border-bottom:none;justify-content:flex-end}
 #entries-table td:last-child::before{content:""}
 main{padding-bottom:150px}
}
@media(max-width:520px){.setup-grid{grid-template-columns:1fr}.check-row input[type=number]{width:78px}.check-row select{width:104px}}

/* ===== performance: lighter glass, smooth scroll/animation ===== */
*{-webkit-tap-highlight-color:transparent}
body{background-attachment:scroll}
button,a,input,select,summary,label{touch-action:manipulation}
button,.btn{backdrop-filter:none;-webkit-backdrop-filter:none;background:rgba(255,255,255,.72)}
button:hover,.btn:hover{background:rgba(255,255,255,.88)}
header{background:rgba(255,255,255,.68);backdrop-filter:blur(12px) saturate(1.4);-webkit-backdrop-filter:blur(12px) saturate(1.4)}
.panel,.stat-card,.auth-card,.list-item,.multi-sec{background:rgba(255,255,255,.62);
backdrop-filter:blur(8px) saturate(1.35);-webkit-backdrop-filter:blur(8px) saturate(1.35);
box-shadow:0 6px 18px rgba(80,70,140,.10)}
.bottom-nav{background:rgba(255,255,255,.68);backdrop-filter:blur(14px) saturate(1.4);
-webkit-backdrop-filter:blur(14px) saturate(1.4);box-shadow:0 8px 24px rgba(80,70,140,.16)}
.sheet{background:rgba(252,250,248,.92);backdrop-filter:blur(16px) saturate(1.4);
-webkit-backdrop-filter:blur(16px) saturate(1.4);will-change:transform;transition:transform .22s ease-out}
.drawer{background:rgba(252,250,248,.9);backdrop-filter:blur(16px) saturate(1.4);
-webkit-backdrop-filter:blur(16px) saturate(1.4);will-change:transform;transition:transform .24s ease-out}
.sheet-back,.drawer-back{backdrop-filter:none;-webkit-backdrop-filter:none}
.saved-banner{backdrop-filter:none;-webkit-backdrop-filter:none}
.bar>i{transition:none}
.fab{will-change:transform;box-shadow:0 8px 20px rgba(255,122,0,.38)}
.view.active{animation-duration:.18s}
.list-item,#entries-table tbody tr{content-visibility:auto;contain-intrinsic-size:auto 64px}
@media(max-width:700px){
.panel,.stat-card,.auth-card,.list-item,.multi-sec{backdrop-filter:blur(6px) saturate(1.3);
-webkit-backdrop-filter:blur(6px) saturate(1.3)}
header,.bottom-nav{backdrop-filter:blur(10px) saturate(1.3);-webkit-backdrop-filter:blur(10px) saturate(1.3)}
.sheet,.drawer{backdrop-filter:blur(12px) saturate(1.3);-webkit-backdrop-filter:blur(12px) saturate(1.3)}}
@media(prefers-reduced-transparency:reduce){
.panel,.stat-card,.auth-card,.list-item,.multi-sec,header,.bottom-nav,.sheet,.drawer{
backdrop-filter:none;-webkit-backdrop-filter:none;background:rgba(255,255,255,.94)}}
"""

def _minify_css(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    css = re.sub(r"\s*([{}:;,>])\s*", r"\1", css)
    css = css.replace(";}", "}")
    return css.strip()

CSS_BYTES = _minify_css(CSS).encode()
CSS_GZIP = gzip.compress(CSS_BYTES, 9)
CSS_VER = hashlib.sha256(CSS_BYTES).hexdigest()[:12]
HEAD_ASSETS = (f"<link rel='preload' href='/static/montserrat.woff2' as='font' type='font/woff2' crossorigin>"
               f"<link rel='stylesheet' href='/static/app.css?v={CSS_VER}'>")

def make_pdf(c, user):
    """Minimal real PDF (stdlib only): vehicles, reminders, entries."""
    lang = user["lang"]; t = T[lang]
    vehicles = c.execute("SELECT * FROM vehicles WHERE user_id=?", (user["id"],)).fetchall()
    vmap = {v["id"]: v for v in vehicles}
    lines = [f"Vehicle Log - {user['username']}", f"{fmt_date(today_jkt().isoformat(), lang)}", ""]
    lines.append(t["vehicles"])
    for v in vehicles:
        lines.append(f"- {v['name']} {v['plate'] or ''} {v['vtype'] or ''} {v['year'] or ''}: {fmt(est_odo(v))} km")
    lines += ["", t["reminders"]]
    for r in c.execute("SELECT * FROM reminders WHERE user_id=?", (user["id"],)):
        v = vmap.get(r["vehicle_id"])
        if not v: continue
        st, label, left = reminder_status(r, v, lang)
        lines.append(f"- {r['title']} ({v['name']}): {label}, {left}")
    lines += ["", t["timeline"]]
    for e in c.execute("SELECT * FROM entries WHERE user_id=? ORDER BY date DESC, id DESC", (user["id"],)):
        v = vmap.get(e["vehicle_id"])
        lines.append(f"{fmt_date(e['date'], lang)} | {v['name'] if v else ''} | {t.get(e['category'], e['category'])}"
                     f" | {fmt(e['odometer'])} km | Rp{fmt(e['cost'])} | {e['note'] or ''}")
    def esc_pdf(x):
        return x.encode("latin-1", "replace").decode("latin-1").replace("\\", "/").replace("(", "[").replace(")", "]")
    pages = [lines[i:i+45] for i in range(0, max(len(lines), 1), 45)]
    objs = []
    kids = " ".join(f"{3 + i*2} 0 R" for i in range(len(pages)))
    objs.append("<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>")
    for i, page_lines in enumerate(pages):
        content = ["BT /F1 11 Tf 50 800 Td 15 TL"]
        for ln in page_lines:
            content.append(f"({esc_pdf(ln[:110])}) Tj T*")
        content.append("ET")
        stream = "\n".join(content)
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                    f"/Contents {4 + i*2} 0 R /Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> >> >>")
        objs.append(f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream")
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{obj}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return bytes(out)

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def _gzip_ok(self):
        return "gzip" in self.headers.get("Accept-Encoding", "")
    def send_html(self, body, code=200, headers=None):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Vary", "Accept-Encoding")
        if self._gzip_ok() and len(data) > 512:
            data = gzip.compress(data, 6)
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(data)))
        for k, v in (headers or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(data)
    def send_static(self, data, ctype, gz=None):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "public, max-age=31536000, immutable")
        self.send_header("Vary", "Accept-Encoding")
        if gz is not None and self._gzip_ok():
            data = gz
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers(); self.wfile.write(data)
    def redirect(self, path, headers=None):
        self.send_response(302); self.send_header("Location", path)
        for k, v in (headers or {}).items(): self.send_header(k, v)
        self.send_header("Content-Length", "0")
        self.end_headers()
    def user(self, c):
        m = re.search(r"session=([a-f0-9]+)", self.headers.get("Cookie", ""))
        if not m: return None
        return c.execute("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?", (m.group(1),)).fetchone()
    def form(self):
        n = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(n)
        if "multipart/form-data" in self.headers.get("Content-Type", ""):
            return raw
        return {k: v[0] for k, v in parse_qs(raw.decode()).items()}
    def page(self, user, body, view='dashboard', hide_nav=False):
        lang = user["lang"] if user else "id"; t = T[lang]
        other = "en" if lang == "id" else "id"
        nav = ""
        if user and not hide_nav:
            drawer_items = [
                (f"showView('vehicles');closeDrawer()", "car", t["vehicles"]),
                (f"showView('fuel');closeDrawer()", "fuel", t["fuel_log"]),
                (f"showView('odo');closeDrawer()", "road", t["odo_history"]),
                (f"showView('entries');closeDrawer()", "list", t["timeline"]),
                (f"showView('report');closeDrawer()", "chart", t["report"]),
                (f"showView('settings');closeDrawer()", "list", t["settings"]),
            ]
            def drawer_row(tag, attrs, ic, label):
                return (f"<{tag} {attrs}><span class='menu-ic'>{icon(ic)}</span>"
                        f"<span class='menu-label'>{label}</span><span class='chev'>&rsaquo;</span></{tag}>")
            nav = "<div class='drawer-back' id='drawerBack' onclick='closeDrawer()'></div><aside class='drawer' id='drawer'>"
            nav += f"<button type='button' class='drawer-close' aria-label='{t['close']}' onclick='closeDrawer()'>&times;</button>"
            nav += f"<h3>{t['menu']}</h3><div class='drawer-group'>"
            for js, ic, label in drawer_items:
                nav += drawer_row("button", f"type='button' onclick=\"{js}\"", ic, label)
            nav += drawer_row("a", "href='/pdf'", "doc", t["make_pdf"])
            nav += drawer_row("a", "href='/export'", "wallet", t["backup"])

            nav += "</div></aside>"
            nav += "<nav class='bottom-nav'>"
            for vname, ic, label in [("dashboard","home",t["dashboard"]),("service","wrench",t["service_page"]),("reminders","bell",t["reminders"])]:
                nav += (f"<button type='button' id='nav-{vname}' class='{'active' if vname==view else ''}' "
                        f"onclick=\"showView('{vname}')\">{icon(ic)}{label}</button>")
            nav += "</nav>"
            titles = {"dashboard":t["dashboard"],"service":t["service_page"],"reminders":t["reminders"],
                      "vehicles":t["vehicles"],"fuel":t["fuel_log"],"odo":t["odo_history"],
                      "entries":t["timeline"],"report":t["report"],"settings":t["settings"]}
            import json as _json
            nav += "<script>var VIEW_TITLES=" + _json.dumps(titles) + ";"
            nav += """
            function showView(v){document.querySelectorAll('.view').forEach(function(x){x.classList.remove('active')});
              var el=document.getElementById('view-'+v);if(!el){v='dashboard';el=document.getElementById('view-dashboard')}
              if(el)el.classList.add('active');
              document.querySelectorAll('.bottom-nav button').forEach(function(b){b.classList.remove('active')});
              var nb=document.getElementById('nav-'+v);if(nb)nb.classList.add('active');
              if(VIEW_TITLES[v])document.title=VIEW_TITLES[v]+' · Vehicle Log';
              try{history.replaceState(null,'',location.pathname+'?view='+v)}catch(e){}
              window.scrollTo(0,0)}
            function openDrawer(){document.getElementById('drawer').classList.add('open');document.getElementById('drawerBack').classList.add('open')}
            function closeDrawer(){document.getElementById('drawer').classList.remove('open');document.getElementById('drawerBack').classList.remove('open')}
            (function(){var q=new URLSearchParams(location.search);
              if(q.get('view'))showView(q.get('view'));
              if(q.get('saved')||q.get('imported')||q.get('deleted')||q.get('msg')){setTimeout(function(){var b=document.getElementById('savedBanner');if(b)b.remove()},6000);
                history.replaceState(null,'',location.pathname+(q.get('view')?'?view='+q.get('view'):''))}})();
            function filterEntries(cat){showView('entries');closeDrawer();
              document.querySelectorAll('#entries-table tr[data-cat]').forEach(function(r){
                r.style.display=(!cat||r.getAttribute('data-cat')===cat)?'':'none'})}
            </script>"""
        head = "<header>"
        if user and not hide_nav: head += f"<button type='button' class='ghost' aria-label='{t['menu']}' onclick='openDrawer()'>{icon('list')}</button>"
        head += "<div class='logo small'>VEHICLE<span>LOG</span></div><div class='spacer'></div>"
        if user:
            head += f"<span id='who'>{esc(user['username'])}</span>"
            head += f"<a class='btn ghost' href='/lang/{other}'>{'EN' if other=='en' else 'ID'}</a>"
            head += f"<form method='post' action='/logout' style='display:inline' onsubmit=\"return confirm('{t['confirm_logout']}')\"><button class='ghost'>{t['logout']}</button></form>"
        head += "</header>"
        return (f"<!doctype html><html lang='{lang}'><head><meta charset='utf-8'>"
                f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
                f"<meta name='theme-color' content='#fdf3e7'><title>{esc({'dashboard':t['dashboard'],'service':t['service_page'],'reminders':t['reminders'],'vehicles':t['vehicles'],'fuel':t['fuel_log'],'odo':t['odo_history'],'entries':t['timeline'],'report':t['report'],'settings':t['settings']}.get(view, t['dashboard']))} · {t['title']}</title>"
                f"{HEAD_ASSETS}</head><body>{head}"
                f"<div class='layout'>{nav}<main>{body}</main></div></body></html>")
    def auth_page(self, mode, err=""):
        t = T["id"]; login = mode == "login"
        msg = f"<p class='err'>{err}</p>" if err else ""
        hint = "" if login else f"<div class='hint' style='text-align:left'>{t['pw_hint']}</div>"
        body = f"""<main class='auth'><div class='auth-card'>
        <div class='logo'>VEHICLE<span>LOG</span></div>
        <p class='tagline'>{t['tagline']}</p>
        <h2>{t['login'] if login else t['create_account']}</h2>
        <p class='auth-sub'>{t['login_sub'] if login else t['register_sub']}</p>{msg}
        <form method='post' action='{'/login' if login else '/register'}'>
        <label>{t['username']}</label><input name='username' autocomplete='username' placeholder='{t['username']}' required autofocus>
        <label>{t['password']}</label><div class='pw-wrap'><input name='password' id='pw' type='password' placeholder='{t['password']}' autocomplete='{'current-password' if login else 'new-password'}' required{'' if login else " minlength='8'"}><button type='button' onclick="var i=document.getElementById('pw');i.type=i.type==='password'?'text':'password'">{t['show_pw']}</button></div>{hint}
        {'' if login else f"<label>{t['confirm_pw']}</label><input name='password2' type='password' placeholder='{t['confirm_pw']}' autocomplete='new-password' required minlength='8'>"}
        <button type='submit' class='primary'>{t['login'] if login else t['register']}</button></form>
        {f"<p class='auth-alt'><a href='#' onclick=\"alert('{t['forgot_note']}');return false\">{t['forgot']}</a></p>" if login else ''}
        <p class='auth-alt'>{t['no_account'] if login else t['have_account']}
        <a href='{'/register' if login else '/login'}'>{t['register'] if login else t['login']}</a></p>
        </div></main>"""
        return (f"<!doctype html><html lang='id'><head><meta charset='utf-8'>"
                f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
                f"<meta name='theme-color' content='#14532d'>"
                f"<title>{t['login'] if login else t['register']} · {t['title']}</title>"
                f"{HEAD_ASSETS}</head><body>{body}</body></html>")
    def do_GET(self):
        c = db()
        try: self._get(c)
        finally: c.close()
    def _get(self, c):
        p = urlparse(self.path).path; user = self.user(c)
        if p == "/static/app.css":
            return self.send_static(CSS_BYTES, "text/css; charset=utf-8", CSS_GZIP)
        if p == "/static/montserrat.woff2":
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "montserrat.woff2")
            if os.path.exists(path):
                return self.send_static(open(path, "rb").read(), "font/woff2")
            self.send_response(404); self.send_header("Content-Length", "0"); self.end_headers(); return
        if p.startswith("/lang/") and user:
            c.execute("UPDATE users SET lang=? WHERE id=?", (p.split("/")[-1] if p.split("/")[-1] in T else "id", user["id"])); c.commit()
            return self.redirect("/")
        if p not in ("/", "/login", "/register", "/export", "/pdf", "/template"):
            return self.send_html("Not found", 404)
        if not user:
            t = T["id"]
            q = parse_qs(urlparse(self.path).query)
            err = ""
            if "err" in q: err = {'wrong': t['wrong'], 'exists': t['exists'], 'short': t.get('short_pw',''), 'mismatch': t.get('pw_mismatch','')}.get(q['err'][0], '')
            return self.send_html(self.auth_page("register" if p == "/register" else "login", err))
        materialize_odometers(c, user["id"])
        t = T[user["lang"]]
        if p == "/export":
            vehicles = c.execute("SELECT * FROM vehicles WHERE user_id=?", (user["id"],)).fetchall()
            vname = {v["id"]: v["name"] for v in vehicles}
            sheets = [
             ("Vehicles", [["name","plate","type","odometer","year","daily_usage"]] + [[v["name"], v["plate"], v["vtype"], v["odometer"], v["year"] or "", v["daily_usage"] or 0] for v in vehicles]),
             ("Entries", [["vehicle","category","date","odometer","daily_km","cost","liters","note","fuel_type","full_tank","subcategory","due_date"]] +
              [[vname.get(e["vehicle_id"],""), e["category"], e["date"], e["odometer"] or 0, e["daily_km"] or 0, e["cost"] or 0, e["liters"] or 0, e["note"] or "", e["fuel_type"] or "", e["full_tank"] or 0, e["subcategory"] or "", e["due_date"] or ""]
               for e in c.execute("SELECT * FROM entries WHERE user_id=? ORDER BY date", (user["id"],))]),
             ("Reminders", [["vehicle","title","category","interval_value","unit","start_date","start_km","snoozed_until"]] +
              [[vname.get(r["vehicle_id"],""), r["title"], r["category"], r["interval_value"], r["unit"], r["start_date"], r["start_km"] or 0, r["snoozed_until"] or ""]
               for r in c.execute("SELECT * FROM reminders WHERE user_id=?", (user["id"],))]),
            ]
            data = xlsx_write(sheets)
            self.send_response(200)
            self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            self.send_header("Content-Disposition", "attachment; filename=vehicle-log.xlsx")
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data); return
        if p == "/template":
            sheets = [
             ("Vehicles", [["name","plate","type","odometer","year","daily_usage"],["Yamaha Mio J","B 1234 ABC","Motor",48629,2014,13]]),
             ("Entries", [["vehicle","category","date","odometer","daily_km","cost","liters","note","fuel_type","full_tank","subcategory","due_date"],
                          ["Yamaha Mio J","fuel","2026-12-30",48640,0,20000,2,"","Pertalite",1,"",""]]),
             ("Reminders", [["vehicle","title","category","interval_value","unit","start_date","start_km","snoozed_until"],
                            ["Yamaha Mio J","Ganti Oli Mesin","oil",2000,"km","2026-12-29",48616,""]]),
            ]
            data = xlsx_write(sheets)
            self.send_response(200)
            self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            self.send_header("Content-Disposition", "attachment; filename=vehicle-log-template.xlsx")
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data); return
        if p == "/pdf":
            data = make_pdf(c, user)
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Disposition", "attachment; filename=vehicle-log.pdf")
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data); return
        vehicles = c.execute("SELECT * FROM vehicles WHERE user_id=?", (user["id"],)).fetchall()
        if not vehicles and not user["setup_done"]:
            body = f"""<div class='setup-wrap'><h2>{t['setup_title']}</h2><p class='subhead'>{t['setup_sub']}</p>
            <form method='post' action='/setup'>
            <div class='panel'><div class='setup-step'><i>1</i>{t['setup_vehicle']}</div>
            <label>{t['name']}</label><input name='name' required autofocus placeholder='{t['example']} Yamaha Mio J'>
            <div class='setup-grid'><div><label>{t['vtype']}</label>
            <select name='vtype' onchange="setupType(this.value)"><option>Motor</option><option>Mobil</option></select></div>
            <div><label>{t['year']}</label><input name='year' type='number' min='1950' max='2100' placeholder='{t['example']} 2014'></div></div>
            <label>{t['plate']}</label><input name='plate' placeholder='{t['example']} B 1234 ABC'></div>
            <div class='panel'><div class='setup-step'><i>2</i>{t['setup_odo']}</div>
            <div class='setup-grid'><div><label>{t['odometer']}</label>
            <input name='odometer' type='number' step='any' min='0' value='0'></div>
            <div><label>{t['daily_usage']} ({t['per_day']})</label>
            <input name='daily_usage' type='number' step='any' min='0' placeholder='{t['example']} 13'></div></div>
            <div class='hint'>{t['setup_odo_hint']}</div></div>
            <div class='panel'><div class='setup-step'><i>3</i>{t['setup_reminders']}</div>
            <div class='hint'>{t['default_hint']}</div>
            <div class='check-row'><input type='checkbox' name='rem_oil' checked>
            <span class='grow'>{t['engine_oil']}<br><small class='muted'>{t['every']}</small></span>
            <input name='rem_oil_value' type='number' step='any' min='0' value='2000'>
            <select name='rem_oil_unit'><option value='km'>{t['km']}</option><option value='weeks'>{t['weeks']}</option>
            <option value='months'>{t['months']}</option><option value='days'>{t['days']}</option></select></div>
            <div class='check-row'><input type='checkbox' name='rem_gear' checked>
            <span class='grow'><span id='gearLabel'>{t['gear_oil']}</span><br><small class='muted'>{t['every']}</small></span>
            <input name='rem_gear_value' type='number' step='any' min='0' value='10000'>
            <select name='rem_gear_unit'><option value='km'>{t['km']}</option><option value='weeks'>{t['weeks']}</option>
            <option value='months'>{t['months']}</option><option value='days'>{t['days']}</option></select></div>
            <div class='check-row'><input type='checkbox' name='rem_tax' checked>
            <span class='grow'>{t['tax']}<br><small class='muted'>{t['every']}</small></span>
            <input name='rem_tax_value' type='number' step='any' min='0' value='12'>
            <select name='rem_tax_unit'><option value='months'>{t['months']}</option><option value='weeks'>{t['weeks']}</option>
            <option value='days'>{t['days']}</option><option value='km'>{t['km']}</option></select></div></div>
            <button class='primary form-btn'>{t['setup_done']}</button></form>
            <script>function setupType(v){{var car=v==='Mobil';
            document.querySelector('[name=rem_oil_value]').value=car?5000:2000;
            document.querySelector('[name=rem_gear_value]').value=car?40000:10000;
            document.getElementById('gearLabel').textContent=car?'{t['trans_oil']}':'{t['gear_oil']}';}}</script>
            <form method='post' action='/setup/skip' class='skip-row'><button>{t['skip']}</button></form></div>"""
            return self.send_html(self.page(user, body, hide_nav=True))
        vmap = {v["id"]: v for v in vehicles}
        _q = parse_qs(urlparse(self.path).query)
        cur_view = _q.get("view", ["dashboard"])[0]
        if cur_view not in ("dashboard","service","reminders","vehicles","fuel","odo","entries","report","settings"):
            cur_view = "dashboard"
        def act(name): return " active" if cur_view == name else ""
        all_entries = c.execute("SELECT * FROM entries WHERE user_id=? ORDER BY date DESC, id DESC", (user["id"],)).fetchall()
        rems = c.execute("SELECT * FROM reminders WHERE user_id=?", (user["id"],)).fetchall()
        today_d = today_jkt(); ym = today_d.strftime("%Y-%m")
        month_cost = sum(e["cost"] or 0 for e in all_entries if (e["date"] or "").startswith(ym))
        total_cost_all = sum(e["cost"] or 0 for e in all_entries)
        month_km_actual = sum(e["daily_km"] or 0 for e in all_entries if (e["date"] or "").startswith(ym))
        def est_days(v):
            try: created = date.fromisoformat(v["created_at"]) if v["created_at"] else None
            except Exception: created = None
            if not created: return today_d.day
            start = max(date(today_d.year, today_d.month, 1), created)
            return max(0, (today_d - start).days)
        month_km_est = sum((v["daily_usage"] or 0) * est_days(v) for v in vehicles)
        month_km = month_km_actual or month_km_est
        month_km_label = t["actual"] if month_km_actual else t["estimate"]
        total_km = sum(e["daily_km"] or 0 for e in all_entries)
        total_liters = sum(e["liters"] or 0 for e in all_entries)
        entry_days = len({e["date"] for e in all_entries if e["daily_km"]})
        enough = total_km >= 100 and entry_days >= 7
        per_km = (total_cost_all / total_km) if enough else None
        fuel_econ = (total_km / total_liters) if enough and total_liters > 0 else None
        by_cat = {}
        for e in all_entries:
            if e["cost"]: by_cat[e["category"]] = by_cat.get(e["category"], 0) + e["cost"]
        by_cat = sorted(by_cat.items(), key=lambda kv: -kv[1])
        months = []
        for i in range(5, -1, -1):
            d = add_months(date(today_d.year, today_d.month, 1), -i)
            key = d.strftime("%Y-%m")
            months.append((key, sum(e["cost"] or 0 for e in all_entries if (e["date"] or "").startswith(key))))
        max_month = max([v for _, v in months] + [1])
        max_cat = max([v for _, v in by_cat] + [1])
        rem_rows = []
        for r in rems:
            v = vmap.get(r["vehicle_id"])
            if not v: continue
            st, label, left = reminder_status(r, v, user["lang"])
            if r["unit"] == "km":
                left_val = (r["start_km"] or 0) + (r["interval_value"] or 0) - (v["odometer"] or 0)
            else:
                start_d = date.fromisoformat(r["start_date"]) if r["start_date"] else today_d
                if r["unit"] == "days": due_d = start_d + timedelta(days=int(r["interval_value"]))
                elif r["unit"] == "weeks": due_d = start_d + timedelta(weeks=int(r["interval_value"]))
                else: due_d = add_months(start_d, r["interval_value"])
                left_val = (due_d - today_d).days
            rem_rows.append(({"overdue": 0, "soon": 1, "snoozed": 2, "ok": 3}[st], left_val, r, v, st, label, left))
        rem_rows.sort(key=lambda x: (x[0], x[1]))
        nearest = rem_rows[0] if rem_rows else None

        svc_entries = [e for e in all_entries if e["category"] in ("service", "oil")]
        body = f"<section class='view{act('dashboard')}' id='view-dashboard'><h2 id='dashboard'>{t['dashboard']}</h2>"
        body += f"<div class='panel'><h3>{icon('bell')}{t['upcoming']}</h3>"
        if not rem_rows: body += f"<p class='muted'>{t['no_reminders']}</p>"
        dup_titles = {(x[2]["vehicle_id"], x[2]["title"]) for x in rem_rows
                      if sum(1 for y in rem_rows if y[2]["vehicle_id"]==x[2]["vehicle_id"] and y[2]["title"]==x[2]["title"]) > 1}
        def rem_title(r):
            suffix = f" ({t[r['unit']]})" if (r["vehicle_id"], r["title"]) in dup_titles else ""
            return esc(r["title"]) + suffix
        for _, _, r, v, st, label, left in rem_rows[:3]:
            body += (f"<div class='list-main'><b>{rem_title(r)}</b>"
                     f"<span class='muted'>{esc(v['name'])} · {label} · {left}</span></div>"
                     f"<span class='badge {st}'>{t.get(st, st) if st != 'snoozed' else t['snoozed_badge']}</span>")
            pct, cap = reminder_progress(r, v, user["lang"])
            gcls = " bad" if st == "overdue" else (" soon" if st == "soon" else "")
            body += f"<div class='gauge{gcls}'><i style='width:{pct}%'></i></div><span class='muted'>{cap}</span>"
        if len(rem_rows) > 3:
            body += f"<div class='add-row'><button type='button' onclick=\"showView('reminders')\">{t['see_all']} ({len(rem_rows)})</button></div>"
        body += "</div>"
        body += f"<div class='panel'><h3>{icon('list')}{t['last_entry']}</h3>"
        last_entries = [e for e in all_entries if e["category"] not in ("odo", "km_entry")]
        if last_entries:
            e = last_entries[0]; v = vmap.get(e["vehicle_id"])
            body += (f"<div class='svc-card'><div class='tile'>{icon('wrench')}</div><div class='list-main'>"
                     f"<b>{t.get(e['category'], e['category'])} · {esc(v['name'] if v else '')}</b>"
                     f"<span class='muted'>{fmt_date(e['date'], user['lang'])} · {fmt(e['odometer'])} km</span>"
                     f"<span class='muted'>{esc(e['note'])}</span></div>"
                     f"<span class='cost'>Rp{fmt(e['cost'])}</span></div>")
        else: body += f"<p class='muted'>{t['no_entries']}</p>"
        body += "</div>"
        body += "<div class='stat-grid'>"
        body += f"<div class='stat-card'><small>{t['this_month']}</small><b>Rp{fmt(month_cost)}</b><div class='sub'>{ym}</div></div>"
        body += f"<div class='stat-card'><small>{t['all_time']}</small><b>Rp{fmt(total_cost_all)}</b><div class='sub'>{sum(1 for e in all_entries if e['category'] not in ('odo','km_entry'))} {t['entries'].lower()}</div></div>"
        body += f"<div class='stat-card'><small>{t['month_distance']} ({month_km_label})</small><b>{fmt(month_km)} km</b><div class='sub'>{t['total_distance']}: {fmt(total_km)} km</div></div>"
        body += (f"<div class='stat-card'><small>{t['per_km']}</small><b>{'Rp' + fmt(per_km) if per_km is not None else '-'}</b>"
                 f"<div class='sub'>{t['fuel_econ']}: {fmt(fuel_econ) + ' km/L' if fuel_econ is not None else t['need_more'] + ' (' + t['need_progress'].format(km=fmt(min(total_km,100)), days=min(entry_days,7)) + ')'}</div></div>")
        body += "</div>"

        body += f"</section><section class='view{act('vehicles')}' id='view-vehicles'>"
        body += f"<h2 id='vehicles'>{t['vehicles']}</h2>"
        body += f"<div class='add-row'><button type='button' class='primary' onclick=\"openSheet('vehicle')\">+ {t['add_vehicle']}</button></div>"
        if not vehicles: body += f"<div class='panel'><p class='muted'>{t['no_vehicles']}</p></div>"
        for v in vehicles:
            vent = [e for e in all_entries if e["vehicle_id"] == v["id"]]
            vtotal = sum(e["cost"] or 0 for e in vent)
            vmonth = sum(e["cost"] or 0 for e in vent if (e["date"] or "").startswith(ym))
            vkm = sum(e["daily_km"] or 0 for e in vent)
            vrem = sum(1 for x in rem_rows if x[3]["id"] == v["id"])
            body += (f"<div class='panel'><div class='vehicle-head'><span class='dot'></span>"
                     f"<span class='vehicle-title'>{esc(v['name'])}<small>{esc(v['plate'])}</small></span>"
                     f"<span class='pill'>{esc(v['vtype']) or t['vehicle']}{' · ' + esc(v['year']) if v['year'] else ''}</span></div>"
                     f"<div class='odo-label'>{t['est_odo']}</div>"
                     f"<div class='big-odo'>{fmt(est_odo(v))} <small>km</small></div>"
                     f"<div class='stat-line' style='grid-template-columns:1fr 1fr'>"
                     f"<div class='stat-item'><small>{t['this_month']}</small><b>Rp{fmt(vmonth)}</b></div>"
                     f"<div class='stat-item'><small>{t['total_cost']}</small><b>Rp{fmt(vtotal)}</b></div>"
                     f"</div><div class='row-actions'><button type='button' onclick=\"openOdo({v['id']},{round(est_odo(v))})\">{t['update_odo']}</button></div></div>")

        body += f"</section><section class='view{act('service')}' id='view-service'>"
        body += f"<h2>{t['service_page']}</h2>"
        body += f"<div class='add-row'><button type='button' class='primary' onclick=\"openSheet('service')\">+ {t['service']}</button></div>"
        if not vehicles: body += f"<div class='panel'><p class='muted'>{t['no_vehicles']}</p></div>"
        if len(vehicles) > 1:
            body += "<div class='veh-chips'>"
            for i, v in enumerate(vehicles):
                body += (f"<button type='button' class='chip{' active' if i == 0 else ''}' "
                         f"onclick=\"pickVehicle({v['id']},this)\">{esc(v['name'])}</button>")
            body += "</div>"
        for i, v in enumerate(vehicles):
            body += (f"<div class='panel veh-panel' id='veh-{v['id']}'"
                     f"{'' if i == 0 else chr(32) + chr(115) + 'tyle=' + chr(34) + 'display:none' + chr(34)}>"
                     f"<div class='vehicle-head'><span class='dot'></span>"
                     f"<span class='vehicle-title'>{esc(v['name'])}<small>{esc(v['plate'])}</small></span>"
                     f"<span class='pill'>{esc(v['vtype']) or t['vehicle']}{' \u00b7 ' + esc(v['year']) if v['year'] else ''}</span></div>"
                     f"<div class='odo-label'>{t['est_odo']}</div>"
                     f"<div class='big-odo'>{fmt(est_odo(v))} <small>km</small></div>"
                     f"<form method='post' action='/vehicle/update'>"
                     f"<input type='hidden' name='id' value='{v['id']}'>"
                     f"<label>{t['odometer']}</label>"
                     f"<input name='odometer' type='number' step='any' value='{round(est_odo(v),1)}'>"
                     f"<label>{t['daily_usage']} ({t['per_day']})</label>"
                     f"<input name='daily_usage' type='number' step='any' min='0' value='{v['daily_usage'] or 0}'>"
                     f"<button class='primary form-btn'>{t['update']}</button>"
                     f"<div class='row-actions'><button class='danger' formaction='/vehicle/delete' "
                     f"onclick=\"return confirm('{t['delete_vehicle']}: {esc(v['name'])}?')\">{t['delete_vehicle']}</button></div></form></div>")
        body += """<script>
        function pickVehicle(id,btn){document.querySelectorAll('.veh-panel').forEach(function(x){x.style.display='none'});
          document.getElementById('veh-'+id).style.display='block';
          document.querySelectorAll('.veh-chips .chip').forEach(function(b){b.classList.remove('active')});
          btn.classList.add('active')}
        </script>"""
        body += f"<h2>{t['service_history']}</h2>"
        if not svc_entries: body += f"<div class='panel'><p class='muted'>{t['no_service']}</p></div>"
        for e in svc_entries:
            v = vmap.get(e["vehicle_id"])
            body += (f"<div class='panel svc-card'><div class='tile'>{icon('wrench' if e['category']=='service' else 'oil')}</div>"
                     f"<div class='list-main'><b>{t.get(e['category'], e['category'])} · {esc(v['name'] if v else '')}</b>"
                     f"<span class='muted'>{fmt_date(e['date'], user['lang'])} · {fmt(e['odometer'])} km</span>"
                     f"<span class='muted'>{esc(e['note'])}</span></div>"
                     f"<span class='cost'>Rp{fmt(e['cost'])}</span></div>")
        body += f"</section><section class='view{act('reminders')}' id='view-reminders'>"
        body += f"<h2 id='reminders'>{t['reminders']}</h2>"
        body += f"<div class='add-row'><button type='button' class='primary' onclick=\"openSheet('reminder')\">+ {t['add_reminder']}</button></div>"
        body += "<div class='panel'>"
        if not rem_rows: body += f"<p class='muted'>{t['no_reminders']}</p>"
        else:
            body += "<div class='list'>"
            for _, _, r, v, st, label, left in rem_rows:
                body += (f"<div class='list-item'><div class='tile'>{icon('bell')}</div>"
                         f"<div class='list-main'><b>{rem_title(r)}</b>"
                         f"<span class='muted'>{esc(v['name'])} · {label} · {left}</span></div>"
                         f"<span class='badge {st}'>{t['snoozed_badge'] if st=='snoozed' else t[st]}</span>"
                         + f"<div style='flex-basis:100%'><div class='gauge{' bad' if st=='overdue' else (' soon' if st=='soon' else '')}'><i style='width:{reminder_progress(r, v, user['lang'])[0]}%'></i></div>"
                         + f"<span class='muted'>{reminder_progress(r, v, user['lang'])[1]}</span></div>"
                         + f"<div class='rem-actions'><details><summary>{t['done']}</summary>"
                         + f"<form method='post' action='/reminder/done' onsubmit=\"return confirm('{t['confirm_done']}')\"><input type='hidden' name='id' value='{r['id']}'>"
                         + f"<label>{t['date']}</label><input name='date' type='date' value='{today_d.isoformat()}'>"
                         + f"<label>{t['latest_km']} ({t['optional']})</label><input name='odometer' type='number' step='any' min='0'>"
                         + f"<label>{t['done_cost']}</label><input name='cost' type='number' step='any' min='0'>"
                         + f"<label>{t['done_note']}</label><input name='note'>"
                         + f"<button class='primary form-btn'>{t['done']}</button></form></details>"
                         + f"<details><summary>{t['edit']}</summary><form method='post' action='/reminder/edit'><input type='hidden' name='id' value='{r['id']}'>"
                         + f"<label>{t['name']}</label><input name='title' value='{esc(r['title'])}' required>"
                         + f"<label>{t['interval']}</label><div class='interval-row'><input name='interval_value' type='number' step='any' value='{r['interval_value']}'>"
                         + f"<select name='unit'>" + "".join(f"<option value='{u}'{' selected' if r['unit']==u else ''}>{t[u]}</option>" for u in ('km','weeks','months','days')) + "</select></div>"
                         + f"<button class='primary form-btn'>{t['save_changes']}</button></form></details>"
                         + f"<details><summary>{t['snooze']}</summary><form method='post' action='/reminder/snooze'><input type='hidden' name='id' value='{r['id']}'>"
                         + f"<label>{t['snooze']} ({t['days_short']})</label><select name='days'><option>1</option><option>7</option><option>30</option></select>"
                         + f"<button class='primary form-btn'>{t['snooze']}</button></form></details>"
                         + f"<form method='post' action='/reminder/delete' onsubmit=\"return confirm('{t['confirm_delete']}')\"><input type='hidden' name='id' value='{r['id']}'>"
                         + f"<button class='danger'>{t['delete']}</button></form></div></div>")
            body += "</div>"
        body += "</div>"

        vopts = "".join(f"<option value='{v['id']}'>{esc(v['name'])}</option>" for v in vehicles)
        copts = "".join(f"<option value='{cat}'>{t[cat]}</option>" for cat in ("service","oil","tax","other"))
        today = today_d.isoformat()
        body += "</section>"
        q0 = parse_qs(urlparse(self.path).query)
        rep_vid = q0.get("report_vehicle", [""])[0]
        rep_period = q0.get("report_period", [""])[0]
        rep_cat = q0.get("report_category", [""])[0]
        def period_ok(e):
            if not rep_period: return True
            try: d = date.fromisoformat(e["date"])
            except Exception: return False
            if rep_period == "month": return (e["date"] or "").startswith(ym)
            months_back = {"3m": 3, "12m": 12}.get(rep_period, 0)
            return d >= add_months(today_d, -months_back) if months_back else True
        rep_entries = [e for e in all_entries
                       if (not rep_vid or str(e["vehicle_id"]) == rep_vid)
                       and (not rep_cat or e["category"] == rep_cat) and period_ok(e)]
        rep_months = []
        for i in range(5, -1, -1):
            d = add_months(date(today_d.year, today_d.month, 1), -i); key = d.strftime("%Y-%m")
            rep_months.append((key, sum(e["cost"] or 0 for e in rep_entries if (e["date"] or "").startswith(key))))
        rep_by_cat = {}
        for e in rep_entries:
            if e["cost"]: rep_by_cat[e["category"]] = rep_by_cat.get(e["category"], 0) + e["cost"]
        rep_by_cat = sorted(rep_by_cat.items(), key=lambda kv: -kv[1])
        report = f"<section class='view{act('report')}' id='view-report'><h2>{t['report']}</h2>"
        report += f"<form method='get' action='/'><input type='hidden' name='view' value='report'><label>{t['filter_vehicle']}</label>"
        report += f"<select name='report_vehicle' onchange='this.form.submit()'><option value=''>{t['all_vehicles']}</option>"
        for v in vehicles:
            report += f"<option value='{v['id']}'{' selected' if str(v['id'])==rep_vid else ''}>{esc(v['name'])}</option>"
        report += "</select>"
        report += f"<label>{t['period']}</label><select name='report_period' onchange='this.form.submit()'>"
        for val, lab in (("", t["all_periods"]), ("month", t["this_month_f"]), ("3m", t["last_3m"]), ("12m", t["last_12m"])):
            report += f"<option value='{val}'{' selected' if rep_period==val else ''}>{lab}</option>"
        report += "</select>"
        report += f"<label>{t['filter_category']}</label><select name='report_category' onchange='this.form.submit()'>"
        report += f"<option value=''>{t['all_categories']}</option>"
        for cat in CATS:
            report += f"<option value='{cat}'{' selected' if rep_cat==cat else ''}>{t[cat]}</option>"
        report += "</select></form>"
        report += f"<div class='panel'><h3>{icon('chart')}{t['stats']}</h3><div class='two-col'><div>"
        report += f"<p class='subhead'>{t['monthly']}</p><div class='chart'>"
        for key, val in rep_months:
            h = max(3, round(val / max([x for _,x in rep_months]+[1]) * 100))
            report += (f"<div class='chart-col'><span class='amt'>{fmt(val)}</span>"
                     f"<div class='chart-bar' style='height:{h}%'></div><small>{key[5:]}/{key[2:4]}</small></div>")
        report += "</div></div><div>"
        report += f"<p class='subhead'>{t['by_cat']}</p>"
        if not rep_by_cat: report += f"<p class='muted'>{t['no_data']}</p>"
        for cat, val in rep_by_cat:
            report += (f"<div class='bar-row'><span>{t.get(cat, cat)}</span>"
                     f"<div class='bar'><i style='width:{max(2, round(val / max([x for _,x in rep_by_cat]+[1]) * 100))}%'></i></div>"
                     f"<span class='val'>Rp{fmt(val)}</span></div>")
        report += "</div></div></div>"

        report += f"""<div class='panel'><h3>{icon('wallet')}{t['backup']}</h3>
        <p><a class='btn primary' href='/export'>{t['export']}</a>
        <a class='btn' href='/template'>{t['template']}</a></p>
        <p class='muted'>{t['import_warn']}</p>
        <form method='post' action='/import' enctype='multipart/form-data'>
        <label>{t['import_']}</label><input type='file' name='file' accept='.xlsx' required>
        <button class='form-btn'>{t['import_']}</button></form></div></section>"""
        body += report
        cat_icons = {"fuel":"fuel","service":"wrench","oil":"oil","tax":"doc","km_entry":"road","other":"wallet","odo":"road"}
        def entry_cards(rows, empty):
            out = ""
            if not rows: return f"<div class='panel'><p class='muted'>{empty}</p></div>"
            for e in rows:
                v = vmap.get(e["vehicle_id"])
                extra = " · ".join(x for x in [e["fuel_type"] if "fuel_type" in e.keys() else "", e["subcategory"] if "subcategory" in e.keys() else "", e["note"]] if x)
                cost_html = f"<span class='cost'>Rp{fmt(e['cost'])}</span>" if e["cost"] else ""
                out += (f"<div class='panel svc-card'><div class='tile'>{icon(cat_icons.get(e['category'],'list'))}</div>"
                        f"<div class='list-main'><b>{t.get(e['category'], e['category'])} · {esc(v['name'] if v else '')}</b>"
                        f"<span class='muted'>{fmt_date(e['date'], user['lang'])} · {fmt(e['odometer'])} km</span>"
                        f"<span class='muted'>{esc(extra)}</span></div>"
                        f"{cost_html}</div>")
            return out
        body += f"<section class='view{act('fuel')}' id='view-fuel'><h2>{t['fuel_log']}</h2>"
        body += f"<div class='add-row'><button type='button' class='primary' onclick=\"openSheet('fuel')\">+ {t['fuel']}</button></div>"
        body += entry_cards([e for e in all_entries if e["category"]=="fuel"][:50], t["no_entries"]) + "</section>"
        body += f"<section class='view{act('odo')}' id='view-odo'><h2>{t['odo_history']}</h2>"
        body += entry_cards([e for e in all_entries if e["category"] in ("km_entry","odo") or e["odometer"]][:100], t["no_entries"]) + "</section>"
        body += f"<section class='view{act('settings')}' id='view-settings'><h2>{t['settings']}</h2><div class='panel'>"
        body += f"<p class='muted'>{t['settings_sub']}</p><label>{t['language']}</label>"
        body += f"<div class='veh-chips'><a class='btn{' primary' if user['lang']=='id' else ''}' href='/lang/id'>Bahasa Indonesia</a>"
        body += f"<a class='btn{' primary' if user['lang']=='en' else ''}' href='/lang/en'>English</a></div>"
        body += f"<label>{t['account']}</label><p><b>{esc(user['username'])}</b></p></div>"
        body += f"<div class='panel'><h3>{icon('doc')}{t['change_pw']}</h3>"
        body += f"<form method='post' action='/account/password'>"
        body += f"<label>{t['current_pw']}</label><input name='current' type='password' autocomplete='current-password' required>"
        body += f"<label>{t['new_pw']}</label><input name='new' type='password' autocomplete='new-password' required minlength='8'>"
        body += f"<div class='hint'>{t['pw_hint']}</div>"
        body += f"<label>{t['confirm_pw']}</label><input name='new2' type='password' autocomplete='new-password' required minlength='8'>"
        body += f"<button class='primary form-btn'>{t['change_pw']}</button></form></div>"
        body += f"<div class='panel'><h3>{icon('wallet')}{t['delete_account']}</h3>"
        body += f"<form method='post' action='/account/delete' onsubmit=\"return confirm('{t['confirm_delete_account']}')\">"
        body += f"<label>{t['password']}</label><input name='password' type='password' autocomplete='current-password' required>"
        body += f"<button class='danger form-btn'>{t['delete_account']}</button></form></div></section>"
        body += f"<section class='view{act('entries')}' id='view-entries'>"

        # FAB sheet: pick one activity first, then only that activity's form shows.
        # One screen = one relevant form (no stacked multi-category form).
        def unit_opts(default):
            return "".join(f"<option value='{u}'{' selected' if u == default else ''}>{t[u]}</option>"
                           for u in ("km", "weeks", "months", "days"))
        sheet = "<div class='sheet-back' id='sheetBack' onclick='closeSheet()'></div>"
        sheet += f"<div class='sheet' id='sheet' role='dialog' aria-label=\"{t['add_activity']}\"><div class='grab'></div>"
        sheet += f"<div id='actMenu'><h3>{t['add_activity']}</h3><p class='sub'>{t['choose']}</p>"
        sheet += "<div class='act-grid'>"
        for cat in CATS:
            sheet += (f"<button type='button' class='act-btn' onclick=\"showForm('{cat}')\">"
                      f"<span class='tile'>{icon(cat_icons[cat])}</span>{t[cat]}</button>")
        sheet += (f"<button type='button' class='act-btn' onclick=\"showForm('vehicle')\">"
                  f"<span class='tile'>{icon('car')}</span>{t['add_vehicle']}</button>")
        sheet += (f"<button type='button' class='act-btn' onclick=\"showForm('reminder')\">"
                  f"<span class='tile'>{icon('bell')}</span>{t['add_reminder']}</button>")
        sheet += "</div></div>"
        # one form per entry category, only fields relevant to that activity
        for cat in CATS:
            sheet += (f"<div class='act-form' id='form-{cat}'>"
                      f"<button type='button' class='back-btn' onclick='showMenu()'>&larr; {t['back']}</button>"
                      f"<h3>{icon(cat_icons[cat])}{t[cat]}</h3>"
                      f"<form method='post' action='/entry'>"
                      f"<input type='hidden' name='category' value='{cat}'>"
                      f"<label>{t['vehicle']}</label><select name='vehicle_id'>{vopts}</select>"
                      f"<label>{t['date']}</label><input name='date' type='date' value='{today}'>")
            if cat == "km_entry":
                sheet += (f"<label>{t['daily_km']}</label>"
                          f"<input name='daily_km' type='number' step='any' min='0' required autofocus>"
                          f"<div class='hint'>{t['daily_hint']}</div>")
            elif cat == "fuel":
                sheet += (f"<label>{t['fuel_type']}</label><select name='fuel_type'>"
                          f"<option>Pertalite</option><option>Pertamax</option><option>Pertamax Turbo</option>"
                          f"<option>Solar</option><option>Dexlite</option><option>Pertamina Dex</option><option>Lainnya</option></select>"
                          f"<label class='check-row'><input type='checkbox' name='full_tank'><span class='grow'>{t['full_tank']}</span></label>"
                          f"<label>{t['liters']}</label>"
                          f"<input name='liters' type='number' step='any' min='0' autofocus>"
                          f"<label>{t['cost']}</label><input name='cost' type='number' step='any' min='0'>"
                          f"<label>{t['latest_km']} ({t['optional']})</label>"
                          f"<input name='odometer' type='number' step='any' min='0'>"
                          f"<div class='hint'>{t['fuel_odo_hint']}</div>")
            elif cat in ("service", "oil"):
                def_unit, def_val = ("months", "6") if cat == "service" else ("km", "2000")
                sheet += (f"<label>{t['latest_km']}</label>"
                          f"<input name='odometer' type='number' step='any' min='0' required autofocus>"
                          f"<div class='hint'>{t['latest_km_hint']}</div>"
                          f"<label>{t['cost']}</label><input name='cost' type='number' step='any' min='0'>"
                          f"<label class='check-row'><input type='checkbox' name='make_reminder' checked>"
                          f"<span class='grow'>{t['make_reminder']}</span></label>"
                          f"<label>{t['interval_km']}</label>"
                          f"<input name='interval_km' type='number' step='any' min='0' placeholder='{t['example']} {'2000' if cat=='oil' else '5000'}'>"
                          f"<label>{t['interval_months']}</label>"
                          f"<input name='interval_months' type='number' step='any' min='0' placeholder='{t['example']} {'2' if cat=='oil' else '6'}'>"
                          f"<div class='hint'>{t['both_hint']}</div>")
            elif cat == "tax":
                sheet += (f"<label>{t['latest_km']} ({t['optional']})</label>"
                          f"<input name='odometer' type='number' step='any' min='0'>"
                          f"<label>{t['due_date']}</label><input name='due_date' type='date'>"
                          f"<label class='check-row'><input type='checkbox' name='make_reminder' checked>"
                          f"<span class='grow'>{t['make_reminder']}</span></label>"
                          f"<label>{t['cost']}</label>"
                          f"<input name='cost' type='number' step='any' min='0' autofocus>"
                          f"<label>{t['next_reminder']}</label><div class='interval-row'>"
                          f"<input name='interval_value' type='number' step='any' min='0' placeholder='{t['example']} 12'>"
                          f"<select name='unit'>{unit_opts('months')}</select></div>"
                          f"<div class='hint'>{t['next_hint']}</div>")
            else:  # other
                sheet += (f"<label>{t['subcategory']}</label><select name='subcategory'>"
                          f"<option>Tol</option><option>Parkir</option><option>Cuci</option><option>Asuransi</option>"
                          f"<option>Ban</option><option>Aki</option><option>Lainnya</option></select>"
                          f"<label>{t['latest_km']} ({t['optional']})</label>"
                          f"<input name='odometer' type='number' step='any' min='0'>"
                          f"<label>{t['cost']}</label>"
                          f"<input name='cost' type='number' step='any' min='0' required autofocus>")
            note_req = " required" if cat == "other" else ""
            note_ph = {"other": t['other_note_ph'], "service": t['service_hint'], "oil": t['service_hint'],
                       "fuel": t['fuel_note_ph'], "km_entry": t['km_note_ph'], "tax": t['tax_note_ph']}.get(cat, "")
            sheet += (f"<label>{t['note']}</label><input name='note'{note_req} placeholder='{note_ph}'>"
                      f"<button class='primary form-btn'>{t['save']}</button></form></div>")

        sheet += f"""<div class='act-form' id='form-vehicle'><button type='button' class='back-btn' onclick='showMenu()'>&larr; {t['back']}</button>
        <h3>{icon('car')}{t['add_vehicle']}</h3><form method='post' action='/vehicle'>
        <label>{t['name']}</label><input name='name' required autofocus><label>{t['plate']}</label><input name='plate'>
        <label>{t['vtype']}</label><select name='vtype'><option>Motor</option><option>Mobil</option></select>
        <label>{t['year']}</label><input name='year' type='number' min='1950' max='2100'>
        <label>{t['odometer']}</label><input name='odometer' type='number' step='any' value='0'>
        <label>{t['daily_usage']} ({t['per_day']})</label><input name='daily_usage' type='number' step='any' min='0' value='0'>
        <div class='hint'>{t['setup_reminders']}</div>
        <div class='check-row'><input type='checkbox' name='rem_oil' checked><span class='grow'>{t['engine_oil']}</span></div>
        <div class='check-row'><input type='checkbox' name='rem_gear' checked><span class='grow'>{t['trans_oil']}</span></div>
        <div class='check-row'><input type='checkbox' name='rem_tax' checked><span class='grow'>{t['tax']}</span></div>
        <button class='primary form-btn'>{t['save']}</button></form></div>"""

        sheet += f"""<div class='act-form' id='form-reminder'><button type='button' class='back-btn' onclick='showMenu()'>&larr; {t['back']}</button>
        <h3>{icon('bell')}{t['add_reminder']}</h3><form method='post' action='/reminder'>
        <label>{t['vehicle']}</label><select name='vehicle_id'>{vopts}</select>
        <label>{t['name']}</label><input name='title' required placeholder='{t['example']} Ganti oli / Pajak STNK'>
        <label>{t['category']}</label><select name='category'>{copts}</select>
        <label>{t['interval']}</label><input name='interval_value' type='number' step='any' required>
        <label>{t['unit']}</label><select name='unit'><option value='km'>{t['km']}</option>
        <option value='weeks'>{t['weeks']}</option><option value='months'>{t['months']}</option>
        <option value='days'>{t['days']}</option></select>
        <label>{t['last_done']} ({t['date']})</label><input name='start_date' type='date' value='{today}'>
        <label>{t['last_done']} (km)</label><input name='start_km' type='number' step='any'>
        <button class='primary form-btn'>{t['save']}</button></form></div>"""

        sheet += f"""<div class='act-form' id='form-odo'><button type='button' class='back-btn' onclick='showMenu()'>&larr; {t['back']}</button>
        <h3>{icon('road')}{t['update_odo']}</h3><form method='post' action='/vehicle/odo'>
        <label>{t['vehicle']}</label><select name='id' id='odoVehicle'>{vopts}</select>
        <label>{t['odometer']}</label><input name='odometer' id='odoValue' type='number' step='any' min='0' required>
        <div class='hint'>{t['odo_hint']}</div>
        <button class='primary form-btn'>{t['save']}</button></form></div>"""
        sheet += f"""<div class='act-form' id='form-edit'><button type='button' class='back-btn' onclick='closeSheet()'>&larr; {t['back']}</button>
        <h3>{icon('list')}{t['edit_entry']}</h3><form method='post' action='/entry/edit'>
        <input type='hidden' name='id' id='editId'>
        <label>{t['category']}</label><select name='category' id='editCat'>""" + "".join(f"<option value='{cat}'>{t[cat]}</option>" for cat in CATS + ["odo"]) + f"""</select>
        <label>{t['date']}</label><input name='date' id='editDate' type='date'>
        <label>{t['odometer']}</label><input name='odometer' id='editOdo' type='number' step='any'>
        <div class='edit-fuel'><label>{t['fuel_type']}</label><select name='fuel_type' id='editFuelType'>
        <option>Pertalite</option><option>Pertamax</option><option>Pertamax Turbo</option>
        <option>Solar</option><option>Dexlite</option><option>Pertamina Dex</option><option>Lainnya</option></select>
        <label class='check-row'><input type='checkbox' name='full_tank' id='editFull'><span class='grow'>{t['full_tank']}</span></label>
        <label>{t['liters']}</label><input name='liters' id='editLiters' type='number' step='any'></div>
        <div class='edit-other'><label>{t['subcategory']}</label><select name='subcategory' id='editSub'>
        <option>Tol</option><option>Parkir</option><option>Cuci</option><option>Asuransi</option>
        <option>Ban</option><option>Aki</option><option>Lainnya</option></select></div>
        <div class='edit-tax'><label>{t['due_date']}</label><input name='due_date' id='editDue' type='date'></div>
        <div class='edit-km'><label>{t['daily_km']}</label><input name='daily_km' id='editDaily' type='number' step='any'></div>
        <label>{t['cost']}</label><input name='cost' id='editCost' type='number' step='any'>
        <label>{t['note']}</label><input name='note' id='editNote'>
        <button class='primary form-btn'>{t['save_changes']}</button></form></div>"""
        sheet += "</div>"
        sheet += f"<button type='button' class='fab' aria-label=\"{t['add_activity']}\" title=\"{t['add_activity']}\" onclick='openSheet()'>+</button>"
        sheet += """<script>
        function openSheet(f){if(typeof closeDrawer==='function')closeDrawer();
          document.getElementById('sheet').classList.add('open');document.getElementById('sheetBack').classList.add('open');if(f)showForm(f);else showMenu()}
        function openOdo(id,val){openSheet('odo');document.getElementById('odoVehicle').value=id;document.getElementById('odoValue').value=val}
        function editFields(cat){document.querySelectorAll('.edit-fuel').forEach(function(x){x.style.display=cat==='fuel'?'':'none'});
          document.querySelectorAll('.edit-other').forEach(function(x){x.style.display=cat==='other'?'':'none'});
          document.querySelectorAll('.edit-tax').forEach(function(x){x.style.display=cat==='tax'?'':'none'});
          document.querySelectorAll('.edit-km').forEach(function(x){x.style.display=cat==='km_entry'?'':'none'})}
        function openEdit(b){openSheet('edit');var d=b.dataset;
          document.getElementById('editId').value=d.id;document.getElementById('editCat').value=d.cat;
          document.getElementById('editDate').value=d.date;document.getElementById('editOdo').value=d.odo;
          document.getElementById('editDaily').value=d.daily;document.getElementById('editLiters').value=d.liters;
          document.getElementById('editCost').value=d.cost;document.getElementById('editNote').value=d.note;
          if(d.fueltype)document.getElementById('editFuelType').value=d.fueltype;
          document.getElementById('editFull').checked=d.full==='1';
          if(d.sub)document.getElementById('editSub').value=d.sub;
          document.getElementById('editDue').value=d.due||'';
          editFields(d.cat)}
        document.getElementById('editCat').addEventListener('change',function(){editFields(this.value)});
        function closeSheet(){document.getElementById('sheet').classList.remove('open');document.getElementById('sheetBack').classList.remove('open')}
        function showMenu(){document.getElementById('actMenu').style.display='block';
          document.querySelectorAll('.act-form').forEach(function(f){f.classList.remove('open')})}
        function showForm(k){document.getElementById('actMenu').style.display='none';
          document.querySelectorAll('.act-form').forEach(function(f){f.classList.remove('open')});
          var f=document.getElementById('form-'+k);f.classList.add('open');
          var i=f.querySelector('[autofocus]');if(i)i.focus()}
        document.addEventListener('keydown',function(e){if(e.key==='Escape')closeSheet()});
        </script>"""
        entries = all_entries[:100]
        body += f"<h2 id='entries'>{t['timeline']}</h2><p class='muted'>{t['swipe_hint']}</p><div class='panel'>"
        if not entries: body += f"<p class='muted'>{t['no_entries']}</p>"
        else:
            body += (f"<div class='table-wrap'><table id='entries-table'><thead><tr><th>{t['date']}</th><th>{t['vehicle']}</th>"
                     f"<th>{t['category']}</th><th>km</th><th>{t['cost']}</th><th>{t['note']}</th><th></th></tr></thead><tbody>")
            for e in entries:
                v = vmap.get(e["vehicle_id"])
                extra_note = " · ".join(x for x in [(e["fuel_type"] if "fuel_type" in e.keys() else ""), (e["subcategory"] if "subcategory" in e.keys() else ""), e["note"]] if x)
                body += (f"<tr data-cat='{esc(e['category'])}'><td data-label='{t['date']}'>{fmt_date(e['date'], user['lang'])}</td>"
                         f"<td data-label='{t['vehicle']}'>{esc(v['name'] if v else '')}</td>"
                         f"<td data-label='{t['category']}'>{t.get(e['category'], e['category'])}</td>"
                         f"<td data-label='km'>{fmt(e['odometer']) if e['odometer'] else ''}{' (+'+fmt(e['daily_km'])+')' if e['daily_km'] else ''}</td>"
                         f"<td data-label='{t['cost']}'>Rp{fmt(e['cost'])}</td><td data-label='{t['note']}'>{esc(extra_note)}</td>"
                         f"<td><span class='entry-actions'><button type='button' onclick='openEdit(this)' "
                         f"data-id='{e['id']}' data-cat='{esc(e['category'])}' data-date='{esc(e['date'])}' "
                         f"data-odo='{e['odometer'] or 0}' data-daily='{e['daily_km'] or 0}' data-liters='{e['liters'] or 0}' "
                         f"data-cost='{e['cost'] or 0}' data-note='{esc(e['note'])}' "
                         f"data-fueltype='{esc(e['fuel_type'] or '')}' data-full='{e['full_tank'] or 0}' "
                         f"data-sub='{esc(e['subcategory'] or '')}' data-due='{esc(e['due_date'] or '')}'>{t['edit']}</button>"
                         f"<form method='post' action='/entry/delete' onsubmit=\"return confirm('{t['confirm_delete']}')\"><input type='hidden' name='id' value='{e['id']}'>"
                         f"<button class='danger'>{t['delete']}</button></form></span></td></tr>")
            body += "</tbody></table></div>"
        body += "</div></section>" + sheet
        q = parse_qs(urlparse(self.path).query)
        if "import_err" in q: body = f"<div class='saved-banner' id='savedBanner'>{t['import_err']}<button type='button' onclick='this.parentNode.remove()'>×</button></div>" + body
        if "imported" in q: body = f"<div class='saved-banner' id='savedBanner'>{t['imported']}<button type='button' onclick='this.parentNode.remove()'>×</button></div>" + body
        if "saved" in q: body = f"<div class='saved-banner' id='savedBanner'>{t['saved']}<button type='button' onclick='this.parentNode.remove()'>×</button></div>" + body
        if "deleted" in q:
            undo_btn = ""
            if q["deleted"][0].isdigit():
                undo_btn = (f"<form method='post' action='/entry/undo' style='display:inline'>"
                            f"<input type='hidden' name='id' value='{q['deleted'][0]}'>"
                            f"<button class='primary'>{t['undo']}</button></form>")
            body = f"<div class='saved-banner' id='savedBanner'>{t['deleted']}{undo_btn}<button type='button' onclick='this.parentNode.remove()'>×</button></div>" + body
        if "msg" in q:
            msg_text = {"pw_changed": t["pw_changed"], "done": t["done_saved"], "snoozed": t["snooze_saved"],
                        "invalid_entry": t["invalid_entry"], "wrong_current": t["wrong_current"], "mismatch": t["pw_mismatch"], "short": t["short_pw"]}.get(q["msg"][0], "")
            if msg_text:
                body = f"<div class='saved-banner' id='savedBanner'>{msg_text}<button type='button' onclick='this.parentNode.remove()'>×</button></div>" + body
        self.send_html(self.page(user, body, view=cur_view))

    def do_POST(self):
        c = db()
        try: self._post(c)
        except (ValueError, KeyError, IndexError):
            c.rollback(); self.send_html('Bad request', 400)
        finally: c.close()
    def _post(self, c):
        p = urlparse(self.path).path; user = self.user(c)
        if p in ("/login", "/register"):
            f = self.form()
            if p == "/register":
                if not f.get("username","").strip() or len(f.get("password","")) < 8:
                    return self.redirect("/register?err=short")
                if f.get("password") != f.get("password2"):
                    return self.redirect("/register?err=mismatch")
                try:
                    cur = c.execute("INSERT INTO users(username,pw) VALUES(?,?)", (f["username"].strip(), hash_pw(f["password"])))
                    c.commit(); uid = cur.lastrowid
                except sqlite3.IntegrityError:
                    return self.redirect("/register?err=exists")
            else:
                row = c.execute("SELECT * FROM users WHERE username=?", (f["username"].strip(),)).fetchone()
                if not row or not check_pw(f["password"], row["pw"]):
                    return self.redirect("/login?err=wrong")
                uid = row["id"]
            materialize_odometers(c, uid)
            token = secrets.token_hex(24)
            c.execute("INSERT INTO sessions VALUES(?,?)", (token, uid)); c.commit()
            secure = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
            return self.redirect("/", {"Set-Cookie": f"session={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000{secure}"})
        if not user: return self.redirect("/login")
        materialize_odometers(c, user["id"])
        if p == "/logout":
            m = re.search(r"session=([a-f0-9]+)", self.headers.get("Cookie", ""))
            if m: c.execute("DELETE FROM sessions WHERE token=?", (m.group(1),)); c.commit()
            return self.redirect("/", {"Set-Cookie": "session=; Path=/; Max-Age=0"})
        if p == "/import":
            raw = self.form()
            m = re.search(rb"\r\n\r\n(PK\x03\x04.*)\r\n--[A-Za-z0-9'()+_,\-./:=?]+--", raw, re.S)
            if not m:
                return self.redirect("/?import_err=1")
            try:
                sheets = xlsx_read(m.group(1))
                if not sheets: raise ValueError("empty")
                vids = {}
                if len(sheets) > 0:
                    for row in sheets[0][1:]:
                        if not row or not row[0]: continue
                        ex = c.execute("SELECT id FROM vehicles WHERE user_id=? AND name=?", (user["id"], row[0])).fetchone()
                        if ex: vids[row[0]] = ex["id"]
                        else:
                            cur = c.execute("INSERT INTO vehicles(user_id,name,plate,vtype,odometer,year,daily_usage,odo_date) VALUES(?,?,?,?,?,?,?,?)",
                                (user["id"], row[0], row[1] if len(row)>1 else "", row[2] if len(row)>2 else "", num(row[3]) if len(row)>3 else 0, row[4] if len(row)>4 else "", num(row[5]) if len(row)>5 else 0, today_jkt().isoformat()))
                            vids[row[0]] = cur.lastrowid
                if len(sheets) > 1:
                    for row in sheets[1][1:]:
                        if not row or row[0] not in vids: continue
                        row = row + [""] * (12 - len(row))
                        dup = c.execute("SELECT id FROM entries WHERE user_id=? AND vehicle_id=? AND category=? AND date=? AND odometer=? AND daily_km=? AND cost=? AND liters=? AND note=?",
                            (user["id"], vids[row[0]], row[1], row[2], num(row[3]), num(row[4]), num(row[5]), num(row[6]), row[7])).fetchone()
                        if not dup:
                            c.execute("INSERT INTO entries(user_id,vehicle_id,category,date,odometer,daily_km,cost,liters,note,fuel_type,full_tank,subcategory,due_date) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                (user["id"], vids[row[0]], row[1], row[2], num(row[3]), num(row[4]), num(row[5]), num(row[6]), row[7], row[8], int(num(row[9])), row[10], row[11]))
                if len(sheets) > 2:
                    for row in sheets[2][1:]:
                        if not row or row[0] not in vids: continue
                        row = row + [""] * (8 - len(row))
                        dup = c.execute("SELECT id FROM reminders WHERE user_id=? AND vehicle_id=? AND title=? AND category=? AND interval_value=? AND unit=? AND start_date=? AND start_km=?",
                            (user["id"], vids[row[0]], row[1], row[2], num(row[3]), row[4], row[5], num(row[6]))).fetchone()
                        if not dup:
                            c.execute("INSERT INTO reminders(user_id,vehicle_id,title,category,interval_value,unit,start_date,start_km,snoozed_until) VALUES(?,?,?,?,?,?,?,?,?)",
                                (user["id"], vids[row[0]], row[1], row[2], num(row[3]), row[4], row[5], num(row[6]), row[7]))
                c.commit()
            except Exception:
                c.rollback(); return self.redirect("/?import_err=1")
            return self.redirect("/?imported=1")
        f = self.form()
        if p == "/setup/skip":
            c.execute("UPDATE users SET setup_done=1 WHERE id=?", (user["id"],))
        elif p == "/setup":
            odo = num(f.get("odometer")); today = today_jkt().isoformat(); lang = user["lang"]
            cur = c.execute("INSERT INTO vehicles(user_id,name,plate,vtype,year,odometer,daily_usage,odo_date,created_at)"
                            " VALUES(?,?,?,?,?,?,?,?,?)",
                            (user["id"], f.get("name","").strip(), f.get("plate",""), f.get("vtype",""),
                             f.get("year",""), odo, num(f.get("daily_usage")), today, today))
            vid = cur.lastrowid
            c.execute("INSERT INTO entries(user_id,vehicle_id,category,date,odometer,note) VALUES(?,?,?,?,?,?)",
                      (user["id"], vid, "odo", today, odo, T[lang]["initial_odo"]))
            for key, title, cat in (("rem_oil", T[lang]["engine_oil"], "oil"),
                                    ("rem_gear", T[lang]["trans_oil"] if f.get("vtype")=="Mobil" else T[lang]["gear_oil"], "oil"),
                                    ("rem_tax", T[lang]["tax"], "tax")):
                if f.get(key) and num(f.get(key + "_value")) > 0:
                    c.execute("INSERT INTO reminders(user_id,vehicle_id,title,category,interval_value,unit,start_date,start_km)"
                              " VALUES(?,?,?,?,?,?,?,?)",
                              (user["id"], vid, title, cat, num(f.get(key + "_value")),
                               f.get(key + "_unit", "km"), today, odo))
            c.execute("UPDATE users SET setup_done=1 WHERE id=?", (user["id"],))
        elif p == "/vehicle":
            cur = c.execute("INSERT INTO vehicles(user_id,name,plate,vtype,year,odometer,daily_usage,odo_date,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                      (user["id"], f.get("name","").strip(), f.get("plate",""), f.get("vtype",""), f.get("year",""),
                       num(f.get("odometer")), num(f.get("daily_usage")), today_jkt().isoformat(), today_jkt().isoformat()))
            c.execute("INSERT INTO entries(user_id,vehicle_id,category,date,odometer,note) VALUES(?,?,?,?,?,?)",
                      (user["id"], cur.lastrowid, "odo", today_jkt().isoformat(), num(f.get("odometer")), T[user["lang"]]["initial_odo"]))
            car = f.get("vtype") == "Mobil"; lang = user["lang"]; today_s = today_jkt().isoformat()
            for key, title, cat, val, unit in (
                    ("rem_oil", T[lang]["engine_oil"], "oil", 5000 if car else 2000, "km"),
                    ("rem_gear", T[lang]["trans_oil"] if car else T[lang]["gear_oil"], "oil", 40000 if car else 10000, "km"),
                    ("rem_tax", T[lang]["tax"], "tax", 12, "months")):
                if f.get(key):
                    c.execute("INSERT INTO reminders(user_id,vehicle_id,title,category,interval_value,unit,start_date,start_km) VALUES(?,?,?,?,?,?,?,?)",
                              (user["id"], cur.lastrowid, title, cat, val, unit, today_s, num(f.get("odometer"))))
        elif p in ("/vehicle/update", "/vehicle/odo"):
            vid = int(f["id"]); v = c.execute("SELECT * FROM vehicles WHERE id=? AND user_id=?", (vid, user["id"])).fetchone()
            if v and num(f.get("odometer")) >= 0:
                changed = abs(num(f.get("odometer")) - est_odo(v)) > 0.01
                if p == "/vehicle/update":
                    c.execute("UPDATE vehicles SET odometer=?, daily_usage=?, odo_date=? WHERE id=? AND user_id=?",
                              (num(f.get("odometer")), max(0, num(f.get("daily_usage"))), today_jkt().isoformat(), vid, user["id"]))
                else:
                    c.execute("UPDATE vehicles SET odometer=?, odo_date=? WHERE id=? AND user_id=?",
                              (num(f.get("odometer")), today_jkt().isoformat(), vid, user["id"]))
                if changed:
                    c.execute("INSERT INTO entries(user_id,vehicle_id,category,date,odometer,note) VALUES(?,?,?,?,?,?)",
                              (user["id"], vid, "odo", today_jkt().isoformat(), num(f.get("odometer")), T[user["lang"]]["odo_manual"]))
        elif p == "/vehicle/usage":
            # New daily-usage rate applies from today, never retroactively
            # over days when no (or a different) rate was in effect.
            c.execute("UPDATE vehicles SET daily_usage=?, odo_date=? WHERE id=? AND user_id=?",
                      (max(0, num(f.get("daily_usage"))), today_jkt().isoformat(), int(f["id"]), user["id"]))
        elif p == "/vehicle/delete":
            vid = int(f["id"])
            c.execute("DELETE FROM entries WHERE vehicle_id=? AND user_id=?", (vid, user["id"]))
            c.execute("DELETE FROM reminders WHERE vehicle_id=? AND user_id=?", (vid, user["id"]))
            c.execute("DELETE FROM vehicles WHERE id=? AND user_id=?", (vid, user["id"]))
        elif p == "/entry":
            vid = int(f["vehicle_id"])
            v = c.execute("SELECT * FROM vehicles WHERE id=? AND user_id=?", (vid, user["id"])).fetchone()
            if not v or f.get("category") not in CATS or not all(num(f.get(k)) >= 0 for k in ("daily_km","cost","liters","odometer")):
                return self.redirect("/?msg=invalid_entry&view=entries")
            if v and f.get("category") in CATS and all(num(f.get(k)) >= 0 for k in ("daily_km","cost","liters","odometer")):
                try: day_d = min(date.fromisoformat(f.get("date") or today_jkt().isoformat()), today_jkt())
                except Exception: day_d = today_jkt()
                day = day_d.isoformat()
                daily = num(f.get("daily_km")); odo_in = f.get("odometer", "")
                explicit = odo_in not in ("", None) and num(odo_in) > 0
                if explicit:
                    new_odo = num(odo_in); odo_day = day
                elif daily > 0:
                    increment = daily
                    if day_d < today_jkt():
                        # Backdated manual km for a day the automatic rollover
                        # already estimated: replace that day's estimate with
                        # the actual distance instead of adding on top of it.
                        already_manual = c.execute(
                            "SELECT 1 FROM entries WHERE vehicle_id=? AND daily_km > 0 AND date=?",
                            (vid, day)).fetchone()
                        auto_covered = False
                        for r in c.execute(
                                "SELECT subcategory FROM entries WHERE vehicle_id=? AND category='odo'"
                                " AND subcategory LIKE 'auto:%'", (vid,)):
                            parts = (r[0] or "").split(":")
                            if len(parts) == 3 and parts[1] <= day <= parts[2]:
                                auto_covered = True
                                break
                        if auto_covered and not already_manual:
                            increment = daily - (v["daily_usage"] or 0)
                    new_odo = est_odo(v) + increment; odo_day = today_jkt().isoformat()
                else:
                    new_odo = est_odo(v); odo_day = today_jkt().isoformat()
                c.execute("UPDATE vehicles SET odometer=?, odo_date=? WHERE id=?", (new_odo, odo_day, vid))
                c.execute("INSERT INTO entries(user_id,vehicle_id,category,date,odometer,daily_km,cost,liters,note,fuel_type,full_tank,subcategory,due_date)"
                          " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (user["id"], vid, f["category"], day, new_odo,
                           daily, num(f.get("cost")), num(f.get("liters")), f.get("note",""),
                           f.get("fuel_type",""), 1 if f.get("full_tank") else 0,
                           f.get("subcategory",""), f.get("due_date","")))
                if f["category"] in ("service", "oil", "tax") and f.get("make_reminder"):
                    if f["category"] in ("service", "oil"):
                        if num(f.get("interval_km")) > 0:
                            refresh_reminders(c, user["id"], vid, f["category"], day, new_odo,
                                              num(f.get("interval_km")), "km", f.get("note",""), user["lang"])
                        if num(f.get("interval_months")) > 0:
                            # month reminder is a second reminder of same category; refresh by title suffix
                            rows = c.execute("SELECT * FROM reminders WHERE user_id=? AND vehicle_id=? AND category=? AND unit='months'",
                                             (user["id"], vid, f["category"])).fetchall()
                            if f["category"] == "oil":
                                gear = any(w in (f.get("note","")).lower() for w in ("gardan", "gear"))
                                rows = [r for r in rows if any(w in (r["title"] or "").lower() for w in ("gardan", "gear")) == gear]
                            if rows:
                                c.execute("UPDATE reminders SET interval_value=?, start_date=?, start_km=?, snoozed_until='' WHERE id=?",
                                          (num(f.get("interval_months")), day, new_odo, rows[0]["id"]))
                            else:
                                title = (T[user["lang"]]["engine_oil"] if f["category"]=="oil" else T[user["lang"]]["service"]) + f" ({T[user['lang']]['months']})"
                                c.execute("INSERT INTO reminders(user_id,vehicle_id,title,category,interval_value,unit,start_date,start_km) VALUES(?,?,?,?,?,?,?,?)",
                                          (user["id"], vid, title, f["category"], num(f.get("interval_months")), "months", day, new_odo))
                        if not num(f.get("interval_km")) and not num(f.get("interval_months")):
                            refresh_reminders(c, user["id"], vid, f["category"], day, new_odo, 0, "km", f.get("note",""), user["lang"])
                    else:
                        interval = num(f.get("interval_value")) or 12
                        start_day = day
                        if f.get("due_date"):
                            try:
                                due_d = date.fromisoformat(f["due_date"]); unit = f.get("unit", "months")
                                if unit == "days": start_day = (due_d - timedelta(days=int(interval))).isoformat()
                                elif unit == "weeks": start_day = (due_d - timedelta(weeks=int(interval))).isoformat()
                                elif unit == "months": start_day = add_months(due_d, -int(interval)).isoformat()
                            except Exception: pass
                        refresh_reminders(c, user["id"], vid, "tax", start_day, new_odo,
                                          interval, f.get("unit", "months"), f.get("note",""), user["lang"])
        elif p == "/entry/edit":
            old = c.execute("SELECT * FROM entries WHERE id=? AND user_id=?", (int(f["id"]), user["id"])).fetchone()
            if old and f.get("category") in CATS + ["odo"]:
                c.execute("UPDATE entries SET category=?, date=?, odometer=?, daily_km=?, cost=?, liters=?, note=?,"
                          " fuel_type=?, full_tank=?, subcategory=?, due_date=? WHERE id=? AND user_id=?",
                          (f["category"], f.get("date") or today_jkt().isoformat(), num(f.get("odometer")),
                           num(f.get("daily_km")), num(f.get("cost")), num(f.get("liters")), f.get("note",""),
                           f.get("fuel_type","") if f["category"]=="fuel" else (old["fuel_type"] or ""),
                           (1 if f.get("full_tank") else 0) if f["category"]=="fuel" else (old["full_tank"] or 0),
                           f.get("subcategory","") if f["category"]=="other" else (old["subcategory"] or ""),
                           f.get("due_date","") if f["category"]=="tax" else (old["due_date"] or ""),
                           int(f["id"]), user["id"]))
                if num(f.get("odometer")) > 0 and abs(num(f.get("odometer")) - (old["odometer"] or 0)) > 0.01:
                    c.execute("UPDATE vehicles SET odometer=?, odo_date=? WHERE id=? AND user_id=?",
                              (num(f.get("odometer")), today_jkt().isoformat(), old["vehicle_id"], user["id"]))
        elif p == "/entry/delete":
            old = c.execute("SELECT * FROM entries WHERE id=? AND user_id=?", (int(f["id"]), user["id"])).fetchone()
            if old:
                import json as _json
                cur = c.execute("INSERT INTO undo(user_id,payload) VALUES(?,?)",
                                (user["id"], _json.dumps({k: old[k] for k in old.keys()})))
                undo_id = cur.lastrowid
                if old["category"] == "km_entry" and (old["daily_km"] or 0) > 0:
                    c.execute("UPDATE vehicles SET odometer=MAX(0, odometer-?) WHERE id=? AND user_id=?",
                              (old["daily_km"], old["vehicle_id"], user["id"]))
                c.execute("DELETE FROM entries WHERE id=? AND user_id=?", (old["id"], user["id"]))
                c.commit()
                return self.redirect(f"/?deleted={undo_id}&view=entries")
        elif p == "/entry/undo":
            row = c.execute("SELECT * FROM undo WHERE id=? AND user_id=?", (int(f["id"]), user["id"])).fetchone()
            if row:
                import json as _json
                e = _json.loads(row["payload"])
                c.execute("INSERT INTO entries(user_id,vehicle_id,category,date,odometer,daily_km,cost,liters,note,fuel_type,full_tank,subcategory,due_date)"
                          " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (user["id"], e["vehicle_id"], e["category"], e["date"], e["odometer"], e["daily_km"],
                           e["cost"], e["liters"], e["note"], e.get("fuel_type",""), e.get("full_tank",0),
                           e.get("subcategory",""), e.get("due_date","")))
                if e["category"] == "km_entry" and (e["daily_km"] or 0) > 0:
                    c.execute("UPDATE vehicles SET odometer=odometer+? WHERE id=? AND user_id=?",
                              (e["daily_km"], e["vehicle_id"], user["id"]))
                c.execute("DELETE FROM undo WHERE id=?", (row["id"],))
        elif p == "/reminder":
            vid = int(f["vehicle_id"])
            v = c.execute("SELECT * FROM vehicles WHERE id=? AND user_id=?", (vid, user["id"])).fetchone()
            if v and f.get("category") in ("service","oil","tax","other") and f.get("unit") in ("km","days","weeks","months") and num(f.get("interval_value")) > 0:
                start_km = num(f["start_km"]) if f.get("start_km") else (v["odometer"] or 0)
                c.execute("INSERT INTO reminders(user_id,vehicle_id,title,category,interval_value,unit,start_date,start_km) VALUES(?,?,?,?,?,?,?,?)",
                          (user["id"], vid, f["title"], f["category"], num(f["interval_value"]), f["unit"],
                           f.get("start_date") or today_jkt().isoformat(), start_km))
        elif p == "/reminder/done":
            r = c.execute("SELECT * FROM reminders WHERE id=? AND user_id=?", (int(f["id"]), user["id"])).fetchone()
            if r:
                v = c.execute("SELECT * FROM vehicles WHERE id=? AND user_id=?", (r["vehicle_id"], user["id"])).fetchone()
                try: day_d = min(date.fromisoformat(f.get("date") or today_jkt().isoformat()), today_jkt())
                except Exception: day_d = today_jkt()
                odo = num(f.get("odometer")) if f.get("odometer") else (est_odo(v) if v else r["start_km"])
                if v and f.get("odometer"):
                    c.execute("UPDATE vehicles SET odometer=?, odo_date=? WHERE id=? AND user_id=?",
                              (odo, today_jkt().isoformat(), v["id"], user["id"]))
                cat = r["category"] if r["category"] in CATS else "other"
                c.execute("INSERT INTO entries(user_id,vehicle_id,category,date,odometer,cost,note) VALUES(?,?,?,?,?,?,?)",
                          (user["id"], r["vehicle_id"], cat, day_d.isoformat(), odo,
                           max(0, num(f.get("cost"))), f.get("note","") or r["title"]))
                c.execute("UPDATE reminders SET start_date=?, start_km=?, snoozed_until='' WHERE id=?",
                          (day_d.isoformat(), odo, r["id"]))
                c.commit()
                return self.redirect("/?msg=done&view=reminders")
        elif p == "/reminder/edit":
            if f.get("unit") in ("km","days","weeks","months") and num(f.get("interval_value")) > 0:
                c.execute("UPDATE reminders SET title=?, interval_value=?, unit=? WHERE id=? AND user_id=?",
                          (f.get("title",""), num(f["interval_value"]), f["unit"], int(f["id"]), user["id"]))
        elif p == "/reminder/snooze":
            r = c.execute("SELECT * FROM reminders WHERE id=? AND user_id=?", (int(f["id"]), user["id"])).fetchone()
            if r:
                due = reminder_due_date(r)
                base = max(today_jkt(), due) if due else today_jkt()
                until = (base + timedelta(days=int(num(f.get("days")) or 7))).isoformat()
                c.execute("UPDATE reminders SET snoozed_until=? WHERE id=? AND user_id=?", (until, r["id"], user["id"]))
                c.commit()
                return self.redirect("/?msg=snoozed&view=reminders")
        elif p == "/reminder/delete":
            c.execute("DELETE FROM reminders WHERE id=? AND user_id=?", (int(f["id"]), user["id"]))
        elif p == "/account/password":
            if not check_pw(f.get("current",""), user["pw"]):
                return self.redirect("/?msg=wrong_current&view=settings")
            if len(f.get("new","")) < 8:
                return self.redirect("/?msg=short&view=settings")
            if f.get("new") != f.get("new2"):
                return self.redirect("/?msg=mismatch&view=settings")
            c.execute("UPDATE users SET pw=? WHERE id=?", (hash_pw(f["new"]), user["id"]))
            c.commit()
            return self.redirect("/?msg=pw_changed&view=settings")
        elif p == "/account/delete":
            if not check_pw(f.get("password",""), user["pw"]):
                return self.redirect("/?msg=wrong_current&view=settings")
            c.execute("DELETE FROM entries WHERE user_id=?", (user["id"],))
            c.execute("DELETE FROM reminders WHERE user_id=?", (user["id"],))
            c.execute("DELETE FROM vehicles WHERE user_id=?", (user["id"],))
            c.execute("DELETE FROM undo WHERE user_id=?", (user["id"],))
            c.execute("DELETE FROM sessions WHERE user_id=?", (user["id"],))
            c.execute("DELETE FROM users WHERE id=?", (user["id"],))
            c.commit()
            return self.redirect("/register", {"Set-Cookie": "session=; Path=/; Max-Age=0"})
        elif p not in ("/setup/skip","/setup","/vehicle","/vehicle/usage","/vehicle/delete"):
            return self.send_html("Not found", 404)
        c.commit()
        view = {"vehicle":"vehicles","vehicle/delete":"vehicles","vehicle/update":"service","vehicle/odo":"odo","entry":"entries","entry/undo":"entries",
                "entry/edit":"entries","entry/delete":"entries","reminder":"reminders",
                "reminder/done":"reminders","reminder/edit":"reminders","reminder/snooze":"reminders",
                "reminder/delete":"reminders"}.get(p.strip("/"), "dashboard")
        return self.redirect(f"/?saved=1&view={view}")

if __name__ == "__main__":
    db().close()
    print(f"Vehicle Log on :{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
