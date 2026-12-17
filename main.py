import time
import traceback
from datetime import datetime, date
from playwright.sync_api import sync_playwright
import db
from state_machine import (
    SESSION_KEY,
    handle_incoming_message,
    build_project_menu,
)
from wa_bridge import (
    WA_PROFILE_DIR,
    open_self_chat,
    send_wa_message,
    get_latest_message_text,
)
from d365_executor import sync_entries_to_d365

BOT_PREFIXES = (
    "Halo Dimas",
    "Timesheet *",
    "Project:",
    "Ketik *Notes*",
    "Format tanggal",
    "Format belum sesuai",
    "Pilihan",
    "✅",
    "🎉",
)


def log_message(msg: str):
    """Mencetak log ke terminal sekaligus menyimpannya ke bot.log."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    with open("bot.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def run_bot():
    db.init_db()
    sent_morning_date = None
    sent_evening_date = None

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=WA_PROFILE_DIR,
            headless=False,
            viewport={"width": 1280, "height": 720},
        )
        page = context.pages[0] if context.pages else context.new_page()
        open_self_chat(page)

        last_seen_msg = get_latest_message_text(page)
        log_message(f"[BOT AKTIF] WhatsApp Web terhubung. Pesan terakhir terdeteksi: {repr(last_seen_msg)}")

        while True:
            try:
                now = datetime.now()
                today_str = date.today().isoformat()

                # 1. Notifikasi First Half otomatis jam 12:00 (langsung set ke tanggal hari ini)
                if now.hour == 12 and now.minute == 0 and sent_morning_date != today_str:
                    db.update_state(SESSION_KEY, "WAIT_PROJECT", None, None, target_date=today_str)
                    prompt = build_project_menu(today_str, "First Half")
                    send_wa_message(page, prompt)
                    last_seen_msg = get_latest_message_text(page)
                    sent_morning_date = today_str
                    log_message(f"[AUTO] Mengirim notifikasi First Half ({today_str})")

                # 2. Notifikasi Second Half otomatis jam 17:15 (langsung set ke tanggal hari ini)
                if now.hour == 17 and now.minute == 15 and sent_evening_date != today_str:
                    db.update_state(SESSION_KEY, "WAIT_PROJECT", None, None, target_date=today_str)
                    prompt = build_project_menu(today_str, "Second Half")
                    send_wa_message(page, prompt)
                    last_seen_msg = get_latest_message_text(page)
                    sent_evening_date = today_str
                    log_message(f"[AUTO] Mengirim notifikasi Second Half ({today_str})")

                # 3. Pantau pesan balasan baru dari HP
                current_msg = get_latest_message_text(page)
                if current_msg and current_msg != last_seen_msg:
                    log_message(f"[DEBUG TERBACA]: {repr(current_msg)}")
                    last_seen_msg = current_msg

                    # Pastikan bukan pesan yang dikirim oleh bot sendiri
                    if not current_msg.startswith(BOT_PREFIXES):
                        log_message(f"[HP -> BOT] {current_msg}")
                        reply, ready_sync, target_date = handle_incoming_message(current_msg)
                        send_wa_message(page, reply)
                        last_seen_msg = get_latest_message_text(page)

                        # Jika total sudah 8 jam, jalankan Playwright Dynamics 365
                        if ready_sync and target_date:
                            log_message(f"[BOT -> D365] Memulai sinkronisasi tanggal {target_date} ke Dynamics 365...")
                            success = sync_entries_to_d365(p, target_date)
                            if success:
                                done_msg = f"🎉 Timesheet tanggal {target_date} (8 jam) berhasil disimpan ke Dynamics 365!"
                                send_wa_message(page, done_msg)
                                last_seen_msg = get_latest_message_text(page)
                                log_message(f"[D365 SUKSES] Timesheet {target_date} selesai disimpan.")

            except Exception:
                # Error tertangkap di sini agar browser WA Web tidak langsung tertutup
                log_message("[ERROR DI LOOP]\n" + traceback.format_exc())
                time.sleep(5)

            time.sleep(3)


if __name__ == "__main__":
    try:
        run_bot()
    except Exception:
        log_message("[FATAL ERROR]\n" + traceback.format_exc())