import json
import time
from datetime import datetime
from playwright.sync_api import Playwright, Page
import db

with open("config.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

D365_PROFILE_DIR = "./d365_profile"


def select_d365_lookup(page: Page, combobox_name: str, exact_text: str):
    combo = page.get_by_role("combobox", name=combobox_name)
    combo.click()
    combo.fill(exact_text)
    combo.press("Enter")

    option = page.get_by_text(exact_text, exact=False).first
    option.wait_for(state="visible", timeout=10000)
    option.click()
    time.sleep(0.8)


def sync_entries_to_d365(p: Playwright, log_date: str) -> bool:
    entries, total_hours = db.get_daily_summary(log_date)
    pending = [e for e in entries if e["is_synced"] == 0]

    if not pending:
        print("[D365] Tidak ada entri pending untuk di-sync.")
        return True

    dt_obj = datetime.strptime(log_date, "%Y-%m-%d")
    d365_date_str = dt_obj.strftime("%m/%d/%Y")

    context = p.chromium.launch_persistent_context(
        user_data_dir=D365_PROFILE_DIR,
        headless=False,
        viewport={"width": 1366, "height": 768},
    )
    page = context.pages[0] if context.pages else context.new_page()

    for idx, item in enumerate(pending, start=1):
        print(f"[D365] ({idx}/{len(pending)}) Menginput: {item['notes']} ({item['duration_hour']}j)...")
        page.goto(CONFIG["d365_new_url"], wait_until="domcontentloaded")

        notes_box = page.get_by_role("textbox", name="Notes")
        notes_box.wait_for(state="visible", timeout=60000)

        select_d365_lookup(page, "Business Unit, Lookup", item["business_unit"])
        select_d365_lookup(page, "Project, Lookup", item["project"])
        select_d365_lookup(page, "Module, Lookup", item["module"])
        select_d365_lookup(page, "Project Task, Lookup", item["project_task"])

        date_combo = page.get_by_role("combobox", name="Date")
        date_combo.click()
        date_combo.press("Control+a")
        date_combo.type(d365_date_str)
        date_combo.press("Enter")

        dur_box = page.get_by_role("textbox", name="Duration (Hour)")
        dur_box.click()
        dur_box.fill(str(item["duration_hour"]))

        notes_box.click()
        notes_box.fill(item["notes"])

        page.get_by_role("menuitem", name="Save & Close Save and close").click()
        time.sleep(3)

    db.mark_entries_synced(log_date)
    page.screenshot(path=f"proof_{log_date}.png")
    context.close()
    print(f"[D365] Selesai! Bukti screenshot disimpan di proof_{log_date}.png")
    return True