import json
from datetime import date, datetime
import db

with open("config.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

SESSION_KEY = "ACTIVE_SESSION"


def build_date_prompt(session_label: str = "Sesi Baru") -> str:
    return (
        f"Halo Dimas, waktunya isi Timesheet (*{session_label}*).\n"
        "Untuk tanggal berapa?\n\n"
        "Balas *`hari ini`* atau ketik format *`YYYY-MM-DD`* (contoh: `2026-12-15`)"
    )


def build_project_menu(target_date: str, session_label: str = "Input Timesheet") -> str:
    dt_label = datetime.strptime(target_date, "%Y-%m-%d").strftime("%d %b %Y")
    lines = [
        f"Timesheet *{session_label}* — Tanggal: *{dt_label}*",
        "Pilih Project:",
    ]
    for key, val in CONFIG["projects"].items():
        lines.append(f"{key}. {val['label']}")
    lines.append("\n_(Balas angka, atau ketik 'reset' untuk ganti tanggal)_")
    return "\n".join(lines)


def build_task_menu(project_key: str) -> str:
    proj = CONFIG["projects"][project_key]
    lines = [f"Project: *{proj['label']}*", "Pilih Task / Kategori:"]
    for key, val in proj["tasks"].items():
        lines.append(f"{key}. {val['label']}")
    lines.append("\n_(Balas angka, atau ketik 'batal' untuk ulang)_")
    return "\n".join(lines)


def parse_target_date(text: str) -> str | None:
    t = text.strip().lower()
    if t in ("hari ini", "today"):
        return date.today().isoformat()
    try:
        dt = datetime.strptime(t, "%Y-%m-%d")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        return None


def parse_notes_and_hours(text: str) -> tuple[str, int] | None:
    if "," not in text:
        return None
    notes_part, hours_part = text.rsplit(",", 1)
    notes = notes_part.strip()
    try:
        hours = int(hours_part.strip())
    except ValueError:
        return None

    if not notes or not (1 <= hours <= 8):
        return None
    return notes, hours


def handle_incoming_message(raw_text: str) -> tuple[str, bool, str | None]:
    """
    Return: (reply_text, ready_sync, target_date)
    """
    text = raw_text.strip()
    state = db.get_or_create_state(SESSION_KEY)
    step = state["step"]

    # Command global untuk mulai ulang dan pilih tanggal baru
    if text.lower() in ("reset", "batal", "mulai"):
        db.update_state(SESSION_KEY, "WAIT_DATE", None, None, None)
        return build_date_prompt("Sesi Baru"), False, None

    # Step 1: Tanya tanggal (hari ini atau YYYY-MM-DD)
    if step in ("IDLE", "WAIT_DATE"):
        parsed_date = parse_target_date(text)
        if not parsed_date:
            return (
                "Format tanggal belum sesuai.\n"
                "Balas *`hari ini`* atau ketik *`YYYY-MM-DD`* (contoh: `2026-12-15`)",
                False,
                None,
            )
        db.update_state(SESSION_KEY, "WAIT_PROJECT", None, None, target_date=parsed_date)
        return build_project_menu(parsed_date), False, parsed_date

    target_date = state.get("target_date") or date.today().isoformat()

    # Step 2: Pilih Project
    if step == "WAIT_PROJECT":
        if text not in CONFIG["projects"]:
            return (
                "Pilihan tidak valid. Silakan balas angka Project:\n\n"
                + build_project_menu(target_date),
                False,
                target_date,
            )
        db.update_state(SESSION_KEY, "WAIT_TASK", project_key=text, task_key=None, target_date=target_date)
        return build_task_menu(text), False, target_date

    # Step 3: Pilih Task
    if step == "WAIT_TASK":
        proj_key = state["selected_project_key"]
        tasks = CONFIG["projects"][proj_key]["tasks"]
        if text not in tasks:
            return (
                "Pilihan Task tidak valid. Balas angka yang sesuai:\n\n"
                + build_task_menu(proj_key),
                False,
                target_date,
            )
        db.update_state(SESSION_KEY, "WAIT_DETAIL", project_key=proj_key, task_key=text, target_date=target_date)
        return (
            "Ketik *Notes* & *Durasi (jam)* dipisah koma.\n"
            "Contoh: `[Mirae] Update progress Development & Discuss, 4`"
        ), False, target_date

    # Step 4: Input Notes & Jam
    if step == "WAIT_DETAIL":
        parsed = parse_notes_and_hours(text)
        if not parsed:
            return (
                "Format belum sesuai. Ketik: `Catatan aktivitas, angka_jam` (contoh: `CR Documentation, 2`)",
                False,
                target_date,
            )

        notes, duration = parsed
        proj_cfg = CONFIG["projects"][state["selected_project_key"]]
        task_cfg = proj_cfg["tasks"][state["selected_task_key"]]

        db.add_entry(
            log_date=target_date,
            business_unit=CONFIG["business_unit"],
            project=proj_cfg["d365_project"],
            module=task_cfg["d365_module"],
            project_task=task_cfg["d365_task"],
            notes=notes,
            duration=duration,
        )

        entries, total_hours = db.get_daily_summary(target_date)
        target = CONFIG["target_daily_hours"]

        if total_hours >= target:
            db.update_state(SESSION_KEY, "COMPLETED", None, None, target_date=target_date)
            summary_lines = [f"- [{e['project']}] {e['notes']} ({e['duration_hour']}j)" for e in entries]
            reply = (
                f"✅ *Tercatat! Total tanggal {target_date} sudah {total_hours}/{target} jam:*\n"
                + "\n".join(summary_lines)
                + "\n\n🚀 Memulai auto-input ke Dynamics 365..."
            )
            return reply, True, target_date
        else:
            db.update_state(SESSION_KEY, "WAIT_PROJECT", None, None, target_date=target_date)
            sisa = target - total_hours
            reply = (
                f"✅ *Tersimpan ({target_date}):* {notes} ({duration} jam)\n"
                f"Progress tanggal {target_date}: *{total_hours}/{target} jam* (kurang {sisa} jam lagi).\n\n"
                "Ketik angka Project jika mau tambah entri lagi, atau ketik `reset` untuk ganti tanggal."
            )
            return reply, False, target_date

    return "Ketik `reset` atau `mulai` untuk mencatat timesheet.", False, None