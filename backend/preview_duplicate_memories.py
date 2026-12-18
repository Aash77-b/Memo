import sqlite3
from collections import defaultdict
from pathlib import Path

DB_PATH = Path(__file__).parent / "memo.db"

def normalize(content):
    return " ".join((content or "").split()).casefold()

if not DB_PATH.exists():
    print(f"ERROR: Database not found: {DB_PATH}")
    raise SystemExit(1)

connection = sqlite3.connect(DB_PATH)
connection.row_factory = sqlite3.Row

try:
    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(notes)")
    }

    required_columns = {"id", "content"}
    if not required_columns.issubset(columns):
        print("ERROR: The notes table does not have the expected columns.")
        print("Found columns:", sorted(columns))
        raise SystemExit(1)

    select_columns = ["id", "content"]
    if "memory_type" in columns:
        select_columns.append("memory_type")

    query = f"SELECT {', '.join(select_columns)} FROM notes ORDER BY id"
    rows = connection.execute(query).fetchall()

    groups = defaultdict(list)

    for row in rows:
        key = normalize(row["content"])
        if key:
            groups[key].append(row)

    duplicates = [
        group for group in groups.values()
        if len(group) > 1
    ]

    print("\n=== DUPLICATE MEMORY PREVIEW ===")
    print("This script does NOT delete or modify anything.")
    print(f"Total memories: {len(rows)}")
    print(f"Duplicate groups: {len(duplicates)}")

    if not duplicates:
        print("\nNo duplicate memories found.")
    else:
        for number, group in enumerate(duplicates, start=1):
            print(f"\nGroup {number}:")
            print(f"  Content: {group[0]['content']}")

            for row in group:
                memory_type = (
                    row["memory_type"]
                    if "memory_type" in columns
                    else "not available"
                )
                print(
                    f"  ID: {row['id']} | "
                    f"Type: {memory_type} | "
                    f"Content: {row['content']}"
                )

            print(f"  Suggested keeper ID: {group[0]['id']}")
            print(
                "  Other IDs that could be removed after your approval: "
                + ", ".join(str(row["id"]) for row in group[1:])
            )

    print("\n=== END OF PREVIEW ===")
    print("No database changes were made.")

finally:
    connection.close()
