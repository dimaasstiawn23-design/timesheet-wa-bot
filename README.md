# Timesheet WA Bot (Dynamics 365 Automation)

Bot otomatisasi pengisian timesheet **Dynamics 365** melalui antarmuka **WhatsApp Web** menggunakan Python, Playwright (Sync API), dan SQLite.

## Fitur Utama
- **Interaksi WhatsApp Web (`wa_bridge.py`):** Membaca perintah dari chat *Message Yourself* secara atomic (`page.evaluate()`) dan mengirim balasan interaktif.
- **Manajemen State & Backdate (`state_machine.py` & `db.py`):** Mendukung input tanggal hari ini maupun tanggal mundur (`YYYY-MM-DD`) dengan alur `WAIT_DATE` → `WAIT_PROJECT` → `WAIT_TASK` → `WAIT_DETAIL`.
- **Auto-Sync Dynamics 365 (`d365_executor.py`):** Otomatis mengisi form timesheet saat total akumulasi harian mencapai 8 jam, menyimpan sebagai *Draft*, dan mengambil bukti screenshot (`proof_YYYY-MM-DD.png`).
- **Pengingat Otomatis:** Mengirim menu timesheet otomatis pada jam **12:00** dan **17:15**.
- **Error Handling & Logging:** Dilengkapi `try...except` dan pencatatan ke `bot.log` agar browser tidak langsung tertutup saat terjadi kendala.

## Struktur Project
- `main.py` — Entry point, loop pemantauan WA, penjadwalan otomatis, dan logging.
- `wa_bridge.py` — Automasi Playwright untuk WhatsApp Web.
- `state_machine.py` — Logika alur percakapan dan parsing tanggal/jam.
- `db.py` — Pengelolaan database SQLite (`timesheet_bot.db`).
- `d365_executor.py` — Automasi pengisian form Dynamics 365.

## Prasyarat
- **Python 3.11+** (disarankan menggunakan [`uv`](https://docs.astral.sh/uv/) untuk manajemen package)
- Akun **WhatsApp** aktif (HP + akses WhatsApp Web)
- Akun **Microsoft / Dynamics 365** yang memiliki akses ke form Timesheet
- OS **Windows** (jika ingin menggunakan *Task Scheduler* agar otomatis jalan saat *log on*)

## Panduan Instalasi & Setup

### 1. Clone Repository & Install Dependencies
```powershell
git clone [https://github.com/USERNAME_KAMU/timesheet-wa-bot.git](https://github.com/USERNAME_KAMU/timesheet-wa-bot.git)
cd timesheet-wa-bot
uv sync
uv run playwright install chromium
2. Konfigurasi File (config.json & wa_bridge.py)
Salin config.example.json menjadi config.json:

PowerShell
copy config.example.json config.json
Buka config.json lalu sesuaikan isinya:

d365_new_url: URL halaman New Timesheet di Dynamics 365.

business_unit: Nama Business Unit kamu di D365.

target_daily_hours: Target jam kerja harian (default: 8).

projects: Daftar Project, Module, dan Project Task sesuai yang tampil di lookup D365 kamu.

Buka wa_bridge.py, ubah variabel SELF_CHAT_NAME sesuai nama kontak Message Yourself yang tampil di WhatsApp Web kamu:

Python
SELF_CHAT_NAME = "Nama Anda"
3. Login Pertama Kali (Satu Kali Saja)
Sebelum menjalankan bot, kirim 1 pesan apa saja (misal ping) ke chat Message Yourself di HP kamu agar posisinya berada di paling atas daftar chat.

Jalankan bot dari terminal:

PowerShell
uv run python .\main.py
Jendela Chromium WhatsApp Web akan terbuka — silakan scan QR Code dari HP kamu sampai daftar chat muncul dan terminal menampilkan [BOT AKTIF].

Login Dynamics 365: Saat pertama kali total jam mencapai 8 jam dan bot membuka browser D365, selesaikan login akun Microsoft + MFA kamu, lalu pilih Yes pada Stay signed in?.

Sesi login tersimpan otomatis di folder wa_profile/ dan d365_profile/ sehingga kamu tidak perlu login ulang di hari berikutnya.

Cara Penggunaan Harian (Lewat WhatsApp)
Selama bot aktif di laptop (jendela Chromium boleh di-minimize), kirim pesan ke ruang chat Message Yourself di HP:

Mulai Sesi Baru: Ketik reset atau mulai.

Pilih Tanggal: Balas hari ini atau ketik tanggal mundur dengan format YYYY-MM-DD (contoh: 2026-12-15).

Pilih Project: Balas dengan angka sesuai menu yang dikirim bot.

Pilih Task / Kategori: Balas dengan angka task yang sesuai.

Input Notes & Durasi: Ketik catatan aktivitas dan jumlah jam dipisah koma:

Plaintext
[Mirae] Update progress Development & Discuss, 4
Auto-Sync ke Dynamics 365:

Jika total jam belum mencapai target (misal baru 4/8 jam), bot akan menyimpan sementara di SQLite dan meminta entri berikutnya.

Begitu total jam mencapai 8 jam, bot otomatis membuka Dynamics 365, mengisi semua entri sebagai Draft, menyimpan bukti screenshot (proof_YYYY-MM-DD.png), dan mengirim notifikasi selesai ke WhatsApp.

(Catatan: Bot juga otomatis mengirim pengingat menu Project untuk tanggal hari ini setiap pukul 12:00 dan 17:15).

Menjalankan Otomatis di Background (Opsional - Windows)
Agar bot otomatis aktif setiap kali laptop dinyalakan tanpa perlu membuka terminal:

Buka Task Scheduler → klik Create Basic Task → beri nama Timesheet WA Bot.

Trigger: pilih When I log on.

Action: pilih Start a program, lalu isi:

Program/script: C:\path\ke\timesheet-wa-bot\.venv\Scripts\python.exe

Add arguments: main.py

Start in: C:\path\ke\timesheet-wa-bot

Untuk menghentikan bot kapan saja: klik kanan task di Task Scheduler Library → pilih End (atau tekan Ctrl + C jika dijalankan dari terminal).

Troubleshooting Singkat
Cek Log Error: Jika bot tidak merespons, buka file bot.log di folder project untuk melihat detail error terakhir.

Browser Tidak Terbuka / Bentrok Sesi: Pastikan tidak ada dua instance main.py yang berjalan bersamaan (misalnya di VS Code sekaligus di Task Scheduler) karena folder wa_profile/ hanya bisa dipakai satu proses.

Perubahan Struktur Database: Jika mengubah skema tabel di db.py, hapus file timesheet_bot.db lama lalu jalankan ulang bot agar database dibuat ulang secara bersih.

## Cara Menjalankan
1. Install dependencies: `uv sync`
2. Salin `config.example.json` menjadi `config.json` dan sesuaikan isinya.
3. Jalankan bot:
   ```powershell
   uv run python .\main.py

(Opsional) Daftarkan .venv\Scripts\python.exe dengan argumen main.py ke Windows Task Scheduler dengan trigger At log on.

reset / mulai — Memulai sesi pencatatan baru dan memilih tanggal.

hari ini atau YYYY-MM-DD — Menentukan tanggal timesheet.

[Catatan], [jam] — Contoh: [Mirae] Update progress dev, 4