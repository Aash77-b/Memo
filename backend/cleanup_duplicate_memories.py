import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "memo.db"
BACKUP_PATH = Path(__file__).parent / "memo_backup_2026-10-18.db"

# Only delete these seven reviewed duplicate records.
duplicates_to_delete = {
    3: "My A2SV interview preparation starts next month.",
    4: "I want to learn JavaScript from zero to advanced.",
    6: "I want to build my own startup this year.",
    7: "I want to build my own startup this year.",
    11: "I enjoy building software projects.",
    12: "I enjoy building software projects.",
    13: "I enjoy building software projects.",
}

# Records that must remain.
keepers = {
    1: "My A2SV interview preparation starts next month.",
    2: "I want to learn JavaScript from zero to advanced.",
    5: "I want to build my own startup this year.",
    8: "My startup idea is a localization API for Ethiopia.",
    10: "I enjoy building software projects.",
}

def normalize(value):
    return " ".join((value or "").split()).casefold()

if not BACKUP_PATH.is_file():
    raise SystemExit(
        f"STOP: Backup not found: {BACKUP_PATH}\n"
        "No database changes were made."
    )

if not DB_PATH.is_file():
    raise SystemExit(
        f"STOP: Database not found: {DB_PATH}\n"
        "No database changes were made."
    )

connection = sqlite3.connect(DB_PATH)

try:
    connection.execute("BEGIN IMMEDIATE")

    columns = {
        row[1] for row in connection.execute("PRAGMA table_info(notes)")
    }

    if not {"id", "content"}.issubset(columns):
        raise RuntimeError("Unexpected notes table structure.")

    # Verify every record marked for deletion has the expected content.
    for note_id, expected_content in duplicates_to_delete.items():
        row = connection.execute(
            "SELECT content FROM notes WHERE id = ?", (note_id,)
        ).fetchone()

        if row is None or normalize(row[0]) != normalize(expected_content):
            raise RuntimeError(
                f"Safety check failed for ID {note_id}. "
                "Nothing was deleted."
            )

    # Verify every original record we intend to preserve.
    for note_id, expected_content in keepers.items():
        row = connection.execute(
            "SELECT content FROM notes WHERE id = ?", (note_id,)
        ).fetchone()

        if row is None or normalize(row[0]) != normalize(expected_content):
            raise RuntimeError(
                f"Keeper verification failed for ID {note_id}. "
                "Nothing was deleted."
            )

    print("Safety checks passed.")
    print(f"Backup found: {BACKUP_PATH.name}")
    print("Deleting only the seven approved duplicate IDs...")

    for note_id in duplicates_to_delete:
        connection.execute(
            "DELETE FROM notes WHERE id = ?", (note_id,)
        )

    remaining = connection.execute(
        "SELECT COUNT(*) FROM notes"
    ).fetchone()[0]

    connection.commit()

    print("\n=== CLEANUP SUCCESSFUL ===")
    print("Deleted IDs:", ", ".join(map(str, duplicates_to_delete)))
    print("Kept IDs:", ", ".join(map(str, keepers)))
    print(f"Remaining memories: {remaining}")
    print("Unique memories and reminders were not targeted.")

except Exception as error:
    connection.rollback()
    print(f"\nCLEANUP ABORTED: {error}")
    print("Changes were rolled back; no partial cleanup was committed.")
    raise SystemExit(1)

finally:
    connection.close()
