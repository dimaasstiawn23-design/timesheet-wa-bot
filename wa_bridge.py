import time
from playwright.sync_api import Page

WA_PROFILE_DIR = "./wa_profile"
# Masukkan nama kontak 'Message Yourself' yang tampil di daftar chat WhatsApp Web kamu
SELF_CHAT_NAME = "Dimas Setiawan"


def open_self_chat(page: Page):
    print("[WA] 1. Membuka WhatsApp Web...")
    for attempt in range(1, 6):
        try:
            page.goto("https://web.whatsapp.com", wait_until="commit", timeout=60000)
            break
        except Exception as e:
            print(f"[WA] Gagal memuat halaman ({attempt}/5): {e}")
            if attempt == 5:
                raise
            time.sleep(5)

    print("[WA] 2. Menunggu daftar chat muncul...")
    pane_side = page.locator("#pane-side")
    pane_side.wait_for(state="visible", timeout=120000)
    time.sleep(2)

    print(f"[WA] 3. Membuka ruang chat '{SELF_CHAT_NAME}'...")
    # Coba cari span title yang mengandung nama kamu (misal 'Dimas Setiawan' atau 'Dimas Setiawan (You)')
    self_chat = pane_side.locator(f'span[title*="{SELF_CHAT_NAME}"]').first
    if self_chat.count() > 0:
        self_chat.click()
    else:
        # Klik chat paling atas di dalam #pane-side berdasarkan posisi kotak (x+120, y+40)
        box = pane_side.bounding_box()
        if box:
            page.mouse.click(box["x"] + 120, box["y"] + 40)

    print("[WA] 4. Menunggu kotak ketik pesan siap...")
    msg_box = page.locator('footer div[contenteditable="true"], footer div[role="textbox"]').first
    msg_box.wait_for(state="visible", timeout=30000)
    time.sleep(1)


def send_wa_message(page: Page, text: str):
    """
    Mengirim pesan multi-baris ke chat yang sedang terbuka menggunakan Shift+Enter.
    """
    msg_box = page.locator('#main footer div[contenteditable="true"]').first
    msg_box.wait_for(state="visible", timeout=15000)
    msg_box.click()

    lines = text.split("\n")
    for idx, line in enumerate(lines):
        if line:
            page.keyboard.type(line)
        if idx < len(lines) - 1:
            page.keyboard.down("Shift")
            page.keyboard.press("Enter")
            page.keyboard.up("Shift")

    page.keyboard.press("Enter")
    time.sleep(0.8)


def get_latest_message_text(page: Page) -> str:
    """
    Membaca teks pesan paling akhir secara atomic menggunakan page.evaluate()
    agar tidak pernah terkena timeout akibat pergeseran index .nth() di DOM WhatsApp Web.
    """
    try:
        return page.evaluate("""
            () => {
                const bubbles = document.querySelectorAll('#main div[data-pre-plain-text]');
                if (!bubbles.length) return '';
                const last = bubbles[bubbles.length - 1];
                const span = last.querySelector('span[dir="ltr"], span[dir="auto"]');
                return (span ? span.innerText : last.innerText).trim();
            }
        """)
    except Exception:
        return ""

    latest_bubble = msg_containers.nth(count - 1)
    text_el = latest_bubble.locator('span[dir="ltr"], span[dir="auto"]').first
    if text_el.count() > 0:
        return text_el.inner_text().strip()
    return latest_bubble.inner_text().strip()