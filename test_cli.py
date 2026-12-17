import db
from state_machine import handle_incoming_message, build_project_menu

db.init_db()
today = db.date.today().isoformat()
db.update_state(today, "WAIT_PROJECT")

print("--- SIMULASI BOT WA TIMESHEET ---")
print("Bot:\n" + build_project_menu("First Half"))

while True:
    user_msg = input("\nKamu (HP): ")
    if user_msg.lower() == "exit":
        break
    reply, ready_sync = handle_incoming_message(user_msg, today)
    print(f"\nBot:\n{reply}")
    if ready_sync:
        print("\n[SYSTEM] >>> Trigger Playwright Dynamics 365 siap dijalankan! <<<")
        break