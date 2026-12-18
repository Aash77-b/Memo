import re
from datetime import datetime, timedelta
from openai import OpenAI
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

WEEKDAYS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}


def extract_time(text: str):
    """
    Extract times such as:
    5 PM
    5:30 PM
    8 AM
    18:00
    """

    # 12-hour format: 5 PM, 5:30 PM
    match = re.search(
        r"\b(\d{1,2})(?::(\d{2}))?\s*(AM|PM)\b",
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

    # 24-hour format: 18:00
    match = re.search(
        r"\b([01]?\d|2[0-3]):([0-5]\d)\b",
        text
    )

    if match:
        hour = int(match.group(1))
        minute = int(match.group(2))

        return f"{hour:02d}:{minute:02d}"

    return None


def extract_weekday(text: str):
    """
    Return Python weekday number:
    Monday = 0
    Sunday = 6
    """

    text_lower = text.lower()

    for day, number in WEEKDAYS.items():
        if re.search(rf"\b{day}\b", text_lower):
            return number

    return None


def extract_monthly_day(text: str):
    """
    Extract an explicitly stated monthly day.

    Examples:
    on the 1st
    on the 2nd
    on the 3rd
    on the 25th
    on the 31st
    on 25
    """

    match = re.search(
        r"\bon\s+(?:the\s+)?(\d{1,2})(?:st|nd|rd|th)?\b",
        text.lower()
    )

    if not match:
        return None

    day = int(match.group(1))

    if 1 <= day <= 31:
        return day

    return None


def extract_date(text: str):
    """
    Extract one-time dates.
    """

    text_lower = text.lower()
    today = datetime.now().date()

    if re.search(r"\btoday\b", text_lower):
        return today

    if re.search(r"\btomorrow\b", text_lower):
        return today + timedelta(days=1)

    weekday = extract_weekday(text)

    if weekday is not None:

        days_ahead = (
            weekday - today.weekday()
        ) % 7

        # If today is mentioned explicitly,
        # keep today.
        if days_ahead == 0 and not re.search(
            r"\btoday\b",
            text_lower
        ):
            days_ahead = 7

        return today + timedelta(days=days_ahead)

    return None


def extract_recurrence(text: str):
    """
    Detect daily, weekly, and monthly recurrence.
    """

    text_lower = text.lower()

    # DAILY
    if (
        re.search(r"\bevery\s+day\b", text_lower)
        or re.search(r"\beveryday\b", text_lower)
        or re.search(r"\beach\s+day\b", text_lower)
        or re.search(r"\bdaily\b", text_lower)
    ):
        return "daily"

    # MONTHLY
    if (
        re.search(r"\bevery\s+month\b", text_lower)
        or re.search(r"\bmonthly\b", text_lower)
    ):
        return "monthly"

    # WEEKLY
    if (
        re.search(r"\bevery\s+week\b", text_lower)
        or re.search(r"\bweekly\b", text_lower)
        or re.search(
            r"\bevery\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
            text_lower
        )
    ):
        return "weekly"

    return None


def extract_title(text: str, recurrence: str | None):
    """
    Extract only the actual task from the reminder sentence.
    """

    title = text.strip()

    # --------------------------------------------------
    # 1. Remove "Hey Memo" / "Memo"
    # --------------------------------------------------

    title = re.sub(
        r"^\s*hey\s+memo[,!]?\s*",
        "",
        title,
        flags=re.IGNORECASE
    )

    title = re.sub(
        r"\beveryday\b",
        "",
        title,
        flags=re.IGNORECASE
    )

    title = re.sub(
        r"^\s*memo[,!]?\s*",
        "",
        title,
        flags=re.IGNORECASE
    )

    # --------------------------------------------------
    # 2. Remove common reminder prefixes
    # --------------------------------------------------

    title = re.sub(
        r"^\s*remind\s+me\s*",
        "",
        title,
        flags=re.IGNORECASE
    )

    title = re.sub(
        r"^\s*reminder\s*",
        "",
        title,
        flags=re.IGNORECASE
    )

    title = re.sub(
        r"^\s*please\s+",
        "",
        title,
        flags=re.IGNORECASE
    )

    title = re.sub(
        r"^\s*can\s+you\s+",
        "",
        title,
        flags=re.IGNORECASE
    )

    title = re.sub(
        r"^\s*i\s+(?:need|want)\s+to\s+",
        "",
        title,
        flags=re.IGNORECASE
    )

    # --------------------------------------------------
    # 3. Remove recurrence phrases
    # --------------------------------------------------

    title = re.sub(
        r"\bevery\s+(?:day|week|month)\b",
        "",
        title,
        flags=re.IGNORECASE
    )

    title = re.sub(
        r"\b(?:daily|weekly|monthly)\b",
        "",
        title,
        flags=re.IGNORECASE
    )

    title = re.sub(
        r"\bevery\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
        "",
        title,
        flags=re.IGNORECASE
    )

    # --------------------------------------------------
    # 4. Remove weekdays
    # --------------------------------------------------

    title = re.sub(
        r"\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
        "",
        title,
        flags=re.IGNORECASE
    )

    # --------------------------------------------------
    # 5. Remove dates
    # --------------------------------------------------

    title = re.sub(
        r"\btoday\b",
        "",
        title,
        flags=re.IGNORECASE
    )

    title = re.sub(
        r"\btomorrow\b",
        "",
        title,
        flags=re.IGNORECASE
    )

    # Monthly dates: "on the 25th" / "on 25"
    title = re.sub(
        r"\bon\s+(?:the\s+)?\d{1,2}(?:st|nd|rd|th)?\b",
        "",
        title,
        flags=re.IGNORECASE
    )

    # --------------------------------------------------
    # 6. Remove time
    # --------------------------------------------------

    title = re.sub(
        r"\b\d{1,2}(?::\d{2})?\s*(?:AM|PM)\b",
        "",
        title,
        flags=re.IGNORECASE
    )

    title = re.sub(
        r"\b(?:[01]?\d|2[0-3]):[0-5]\d\b",
        "",
        title
    )

    # --------------------------------------------------
    # 7. Remove "at" left behind by time
    # --------------------------------------------------

    title = re.sub(
        r"\bat\b",
        "",
        title,
        flags=re.IGNORECASE
    )

    # --------------------------------------------------
    # 8. Remove "remind me" if it occurs in the middle
    # --------------------------------------------------

    title = re.sub(
        r"\bremind\s+me\b",
        "",
        title,
        flags=re.IGNORECASE
    )

    # --------------------------------------------------
    # 9. Remove "to" only when it introduces the task
    # --------------------------------------------------

    title = re.sub(
        r"^\s*to\s+",
        "",
        title,
        flags=re.IGNORECASE
    )

    # --------------------------------------------------
    # 10. Clean punctuation and spaces
    # --------------------------------------------------

    title = re.sub(
        r"[,\?!]+",
        " ",
        title
    )

    title = re.sub(
        r"\s+",
        " ",
        title
    ).strip()

    return title


def parse_with_ai(text: str):
    """
    Local parser.

    The function keeps the same name so the rest of Memo
    does not need to change.
    """

    recurrence = extract_recurrence(text)

    time = extract_time(text)

    recurrence_day = None

    # Weekly recurrence with a specific weekday
    if recurrence == "weekly":
        recurrence_day = extract_weekday(text)

    # Monthly recurrence with a specific day
    elif recurrence == "monthly":
        recurrence_day = extract_monthly_day(text)

    date = None

    # Recurring reminders normally don't need a date.
    if recurrence is None:
        date = extract_date(text)

    remind_at = None

    if date and time:
        remind_at = datetime.strptime(
            f"{date} {time}",
            "%Y-%m-%d %H:%M"
        )

    title = extract_title(
        text,
        recurrence
    )

    return {
        "title": title,
        "date": date,
        "time": time,
        "recurrence": recurrence,
        "recurrence_day": recurrence_day,
        "remind_at": remind_at
    }
def extract_memory_search(message: str):
    client = genai.Client(
        api_key=os.getenv("GEMINI_API_KEY")
    )

    
    prompt = f"""
You are the search query generator for Memo, a personal memory app.

Extract the shortest useful search phrase from the user's question.
Return 1 to 3 important keywords, not a complete question.

Rules:
- Remove question words such as "what", "when", and "how".
- Remove generic words such as "goal", "goals", "memory", and "remember".
- Preserve the specific subject, person, project, or topic.
- If the user asks about a startup goal, return "startup".
- If the user asks about programming preferences, return "programming".
- If the question asks broadly about all goals, return "all".
- Return ONLY the search phrase.

User question:
{message}
"""


    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    return response.text.strip()

def answer_from_memories(message: str, notes: list):
    client = genai.Client(
        api_key=os.getenv("GEMINI_API_KEY")
    )

    memories = "\n".join(
        f"- {note.content}"
        for note in notes
    )

    prompt = f"""
You are Memo, a personal memory assistant.

Answer the user's question using ONLY the memories provided below.

If the memories contain the answer, answer naturally and clearly.

If the memories do not contain enough information to answer the question,
say that you don't have enough information in your memory.

Do not invent information.

User question:
{message}

Memories:
{memories}
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    return response.text.strip()
def classify_memory(content: str):
    text = " ".join(content.casefold().split())

    # Recognize clear categories locally before calling Gemini.
    if "startup idea" in text or "business idea" in text:
        return "idea"

    if text.startswith("my goal is") or "my goal is to" in text:
        return "goal"

    if (
        "i want to build my own startup" in text
        or "i want to achieve" in text
        or "my goal" in text
    ):
        return "goal"

    if (
        "i want to learn" in text
        or "i am preparing for" in text
        or "i'm preparing for" in text
        or "i plan to" in text
        or "i am planning to" in text
        or "i'm planning to" in text
        or "i intend to" in text
    ):
        return "plan"

    client = genai.Client(
        api_key=os.getenv("GEMINI_API_KEY")
    )

    prompt = f"""
You are the memory classification system for an app called Memo.

Classify the following memory into exactly ONE category:

fact
goal
plan
preference
idea

Definitions:

fact = information about the user that is generally true.
goal = something the user wants to achieve.
plan = something the user intends to do or is preparing to do.
preference = something the user likes, prefers, or dislikes.
idea = a business idea, startup concept, product concept, or invention.

Important distinctions:
- "I want to build my own startup this year" = goal
- "My startup idea is a localization API for Ethiopia" = idea
- "I want to learn JavaScript from zero to advanced" = plan
- "My A2SV interview preparation starts next month" = plan
- "I enjoy building software projects" = preference

Return ONLY the category name.
Do not explain your answer.

Memory:
{content}
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    result = (response.text or "").strip().casefold()

    allowed_types = {
        "fact",
        "goal",
        "plan",
        "preference",
        "idea",
    }

    if result not in allowed_types:
        return "fact"

    return result
def classify_memory_query(message: str):
    text = message.lower().strip()

    # Handle clear idea questions without calling Gemini
    idea_phrases = (
        "startup idea",
        "business idea",
        "product idea",
        "my idea",
        "my ideas",
        "my startup ideas",
        "what ideas"
    )

    if any(phrase in text for phrase in idea_phrases):
        return "idea"

    client = genai.Client(
        api_key=os.getenv("GEMINI_API_KEY")
    )

    prompt = f"""
You are the memory retrieval classifier for an app called Memo.

Classify the user's question into exactly ONE of these categories:

goal
plan
preference
fact
idea
general

Definitions:

goal = the user is asking about things they want to achieve.
plan = the user is asking about things they intend or are preparing to do.
preference = the user is asking about things they like, prefer, or dislike.
fact = the user is asking for general information Memo knows about the user.
idea = the user is asking about a business, startup, product, or project idea they have.
general = the question does not clearly belong to one category.

Examples:
"What are my goals?" = goal
"What am I planning to do?" = plan
"What do I prefer?" = preference
"What is my startup idea?" = idea
"Tell me about my business idea" = idea

Return ONLY the category name.
Do not explain your answer.

User question:
{message}
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    result = response.text.strip().lower()

    allowed_types = {
        "goal",
        "plan",
        "preference",
        "fact",
        "idea",
        "general"
    }

    if result not in allowed_types:
        return "general"

    return result