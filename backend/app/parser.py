from datetime import datetime, timedelta
import re

def extract_task(text: str):
    task = text.strip()

    # Remove common reminder phrases.
    prefixes = [
        "remind me to ",
        "remind me ",
        "i need to ",
        "i need ",
    ]

    task_lower = task.lower()

    for prefix in prefixes:
        if task_lower.startswith(prefix):
            task = task[len(prefix):]
            break

    # Remove date words.
    date_words = [
        "today",
        "tomorrow",
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday",
    ]

    for word in date_words:
        task = re.sub(
            rf"\b{word}\b",
            "",
            task,
            flags=re.IGNORECASE
        )

    # Remove AM/PM time.
    task = re.sub(
        r"\b\d{1,2}(?::\d{2})?\s*(AM|PM)\b",
        "",
        task,
        flags=re.IGNORECASE
    )

    # Remove 24-hour time.
    task = re.sub(
        r"\b([01]?\d|2[0-3]):[0-5]\d\b",
        "",
        task
    )

    # Remove "in the morning/evening".
    task = re.sub(
        r"\bin the (morning|evening)\b",
        "",
        task,
        flags=re.IGNORECASE
    )
    # Clean up punctuation first.
    task = task.strip(" .!?")

    # Remove leftover "at" from date/time phrases.
    task = re.sub(
    	r"\bat\s*$",
    	"",
    	task,
    	flags=re.IGNORECASE
    )

    # Clean up extra spaces.
    task = re.sub(r"\s+", " ", task)

    return task.strip(" .!?")
def extract_date(text: str):
    text_lower = text.lower()
    today = datetime.now()

    if "today" in text_lower:
        return today.date()

    if "tomorrow" in text_lower:
        return (today + timedelta(days=1)).date()

    weekdays = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6
    }

    for day_name, day_number in weekdays.items():
        if day_name in text_lower:
            days_ahead = (day_number - today.weekday()) % 7

            if days_ahead == 0:
                days_ahead = 7

            return (today + timedelta(days=days_ahead)).date()

    return None
def extract_time(text: str):
    text_lower = text.lower()

    # 1. Try AM/PM format.
    match = re.search(
        r"(\d{1,2})(?::(\d{2}))?\s*(AM|PM)",
        text,
        re.IGNORECASE
    )

    if match:
        hour = int(match.group(1))
        minute = int(match.group(2) or 0)
        period = match.group(3).upper()

        if period == "PM" and hour != 12:
            hour += 12

        if period == "AM" and hour == 12:
            hour = 0

        return f"{hour:02d}:{minute:02d}"

    # 2. Try 24-hour format.
    match = re.search(
        r"\b([01]?\d|2[0-3]):([0-5]\d)\b",
        text
    )

    if match:
        hour = int(match.group(1))
        minute = int(match.group(2))

        return f"{hour:02d}:{minute:02d}"

    # 3. Try "in the morning".
    match = re.search(
        r"\b(\d{1,2})(?::(\d{2}))?\s+in the morning\b",
        text_lower
    )

    if match:
        hour = int(match.group(1))
        minute = int(match.group(2) or 0)

        if hour == 12:
            hour = 0

        return f"{hour:02d}:{minute:02d}"

    # 4. Try "in the evening".
    match = re.search(
        r"\b(\d{1,2})(?::(\d{2}))?\s+in the evening\b",
        text_lower
    )

    if match:
        hour = int(match.group(1))
        minute = int(match.group(2) or 0)

        if hour != 12:
            hour += 12

        return f"{hour:02d}:{minute:02d}"

    return None
def parse_reminder(text: str):
    task = extract_task(text)
    date = extract_date(text)
    time = extract_time(text)

    remind_at = None

    if date and time:
        hour, minute = map(int, time.split(":"))

        remind_at = datetime.combine(
            date,
            datetime.min.time().replace(
                hour=hour,
                minute=minute
            )
        )

    return {
        "title": task,
        "remind_at": remind_at
    }