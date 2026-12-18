import sqlite3
from pathlib import Path

db_path = Path(__file__).parent / "memo.db"

updates = {
    1: {
        "content": "My A2SV interview preparation starts next month.",
        "memory_type": "plan",
    },
    2: {
        "content": "I want to learn JavaScript from zero to advanced.",
        "memory_type": "plan",
    },
    10: {
        "content": "I enjoy building software projects.",
        "memory_type": "preference",
    },
}

connection = sqlite3.connect(db_path)

try:
    connection.execute("BEGIN IMMEDIATE")

    for note_id, expected in updates.items():
        row = connection.execute(
            "SELECT content, memory_type FROM notes WHERE id = ?",
            (note_id,),
        ).fetchone()

        if row is None:
            raise RuntimeError(f"Memory ID {note_id} was not found.")

        if row[0] != expected["content"]:
            raise RuntimeError(
                f"Memory ID {note_id} has unexpected content. "
                "No changes will be committed."
            )

    for note_id, expected in updates.items():
        connection.execute(
            "UPDATE notes SET memory_type = ? WHERE id = ?",
            (expected["memory_type"], note_id),
        )

    connection.commit()

    print("Memory classifications updated successfully.\n")

    for note_id in updates:
        row = connection.execute(
            "SELECT id, content, memory_type FROM notes WHERE id = ?",
            (note_id,),
        ).fetchone()

        print(f"ID {row[0]} | {row[2]} | {row[1]}")

except Exception as error:
    connection.rollback()
    print(f"Update cancelled: {error}")
    print("All changes were rolled back.")

finally:
    connection.close()
