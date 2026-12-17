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