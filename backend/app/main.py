from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import asyncio
import json
from datetime import datetime, timedelta
from app.ai_parser import (
    extract_memory_search,
    answer_from_memories,
    classify_memory,
    classify_memory_query
)
from app.database import Base, engine, SessionLocal
from app.models import Reminder, Note
from app.schemas import (
    ReminderCreate,
    ReminderUpdate,
    NaturalReminderCreate,
    NoteCreate,
)
from app.schemas import MemoryRequest
from app.ai_parser import parse_with_ai
from app.scheduler import (
    start_scheduler,
    stop_scheduler,
    notification_queue,
)

Base.metadata.create_all(bind=engine)


app = FastAPI()
@app.on_event("startup")
def startup_event():
    start_scheduler()


@app.on_event("shutdown")
def shutdown_event():
    stop_scheduler()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()

async def notification_stream():
    while True:
        if not notification_queue.empty():
            notification = notification_queue.get()

            yield f"data: {json.dumps(notification)}\n\n"

        await asyncio.sleep(1)


@app.get("/api/notifications")
async def notifications():
    return StreamingResponse(
        notification_stream(),
        media_type="text/event-stream",
    )
@app.get("/")
def home():
    return {"status": "ok"}
@app.get("/api/notes/{note_id}")
def get_note(note_id: int, db: Session = Depends(get_db)):
    note = db.query(Note).filter(Note.id == note_id).first()

    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    return note
@app.put("/api/notes/{note_id}")
def update_note(
    note_id: int,
    note_data: NoteCreate,
    db: Session = Depends(get_db)
):
    note = db.query(Note).filter(Note.id == note_id).first()

    if not note:
        raise HTTPException(
            status_code=404,
            detail="Note not found"
        )

    # Normalize the updated memory.
    content = " ".join(note_data.content.split())

    # Prevent updating to the same content as another memory.
    existing_notes = db.query(Note).filter(
        Note.id != note_id
    ).all()

    for existing_note in existing_notes:
        existing_content = " ".join(
            existing_note.content.split()
        )

        if existing_content.casefold() == content.casefold():
            raise HTTPException(
                status_code=409,
                detail="This memory already exists."
            )

    # Update the content and its category.
    note.content = content
    note.memory_type = classify_memory(content)

    db.commit()
    db.refresh(note)

    return note
@app.delete("/api/notes/{note_id}")
def delete_note(
    note_id: int,
    db: Session = Depends(get_db)
):
    note = db.query(Note).filter(Note.id == note_id).first()

    if not note:
        raise HTTPException(
            status_code=404,
            detail="Note not found"
        )

    db.delete(note)
    db.commit()

    return {
        "message": "Memory deleted successfully",
        "id": note_id
    }
@app.delete("/api/notes/{note_id}")
def delete_note(
    note_id: int,
    db: Session = Depends(get_db)
):
    note = db.query(Note).filter(Note.id == note_id).first()

    if not note:
        raise HTTPException(
            status_code=404,
            detail="Note not found"
        )

    db.delete(note)
    db.commit()

    return {
        "message": "Memory deleted successfully",
        "id": note_id
    }
@app.post("/api/notes")
def create_note(
    note_data: NoteCreate,
    db: Session = Depends(get_db)
):
    # Normalize whitespace and capitalization.
    content = " ".join(note_data.content.split())
    normalized_content = content.casefold()

    # Check for an existing memory.
    existing_notes = db.query(Note).all()

    for existing_note in existing_notes:
        existing_content = " ".join(
            existing_note.content.split()
        )

        if existing_content.casefold() == normalized_content:
            return existing_note

    # Classify the memory before saving it.
    memory_type = classify_memory(content)

    # Save the new memory.
    new_note = Note(
        content=content,
        memory_type=memory_type
    )

    db.add(new_note)
    db.commit()
    db.refresh(new_note)

    return new_note
@app.get("/api/notes")
def get_notes(
    db: Session = Depends(get_db)
):
    notes = (
        db.query(Note)
        .order_by(Note.created_at.desc())
        .all()
    )

    return notes
@app.get("/api/notes/search")
def search_notes(
    q: str,
    db: Session = Depends(get_db)
):
    notes = (
        db.query(Note)
        .filter(Note.content.ilike(f"%{q}%"))
        .order_by(Note.created_at.desc())
        .all()
    )

    return notes
@app.post("/api/memory")
def memory(request: MemoryRequest, db: Session = Depends(get_db)):
    memory_type = classify_memory_query(request.message)

    search_term = extract_memory_search(request.message)

    
    if memory_type == "general":
        if search_term.strip().lower() == "all":
            notes = (
                db.query(Note)
                .order_by(Note.created_at.desc())
                .all()
            )
        else:
            notes = (
                db.query(Note)
                .filter(Note.content.ilike(f"%{search_term}%"))
                .order_by(Note.created_at.desc())
                .all()
            )

    else:
        if search_term.strip().lower() == "all":
            notes = (
                db.query(Note)
                .filter(Note.memory_type == memory_type)
                .order_by(Note.created_at.desc())
                .all()
            )
        else:
            notes = (
                db.query(Note)
                .filter(
                    Note.memory_type == memory_type,
                    Note.content.ilike(f"%{search_term}%")
                )
                .order_by(Note.created_at.desc())
                .all()
            )


        # If the category search finds nothing, broaden it carefully.
        if not notes:
            if memory_type == "plan":
                # Plans may have been saved as facts.
                query = db.query(Note).filter(
                    Note.memory_type.in_(["plan", "fact"])
                )

                if search_term.strip().lower() != "all":
                    query = query.filter(
                        Note.content.ilike(f"%{search_term}%")
                    )

                notes = query.order_by(
                    Note.created_at.desc()
                ).all()

            elif search_term.strip().lower() == "all":
                notes = (
                    db.query(Note)
                    .order_by(Note.created_at.desc())
                    .all()
                )

            else:
                notes = (
                    db.query(Note)
                    .filter(
                        Note.content.ilike(f"%{search_term}%")
                    )
                    .order_by(Note.created_at.desc())
                    .all()
                )

    # Remove duplicate memory content before generating the answer.
    unique_notes = []
    seen_content = set()

    for note in notes:
        normalized_content = " ".join(note.content.lower().split())

        if normalized_content not in seen_content:
            seen_content.add(normalized_content)
            unique_notes.append(note)

    answer = answer_from_memories(
        request.message,
        unique_notes
    )
    return {
        "answer": answer,
        "memory_type": memory_type,
        "search_term": search_term,
        "notes": unique_notes
    }
@app.post("/api/reminders")
def create_reminder(
    reminder: ReminderCreate,
    db: Session = Depends(get_db)
):
    new_reminder = Reminder(
        title=reminder.title,
        remind_at=reminder.remind_at,
        recurrence=reminder.recurrence
    )

    db.add(new_reminder)
    db.commit()
    db.refresh(new_reminder)

    return new_reminder
@app.get("/api/reminders")
def get_reminders(db: Session = Depends(get_db)):
    reminders = db.query(Reminder).all()

    return reminders
@app.get("/api/reminders/{reminder_id}")
def get_reminder(
    reminder_id: int,
    db: Session = Depends(get_db)
):
    reminder = db.query(Reminder).filter(
        Reminder.id == reminder_id
    ).first()

    return reminder
@app.put("/api/reminders/{reminder_id}")
def update_reminder(
    reminder_id: int,
    reminder_data: ReminderUpdate,
    db: Session = Depends(get_db)
):
    reminder = db.query(Reminder).filter(
        Reminder.id == reminder_id
    ).first()

    if not reminder:
        return {"error": "Reminder not found"}

    reminder.title = reminder_data.title
    reminder.remind_at = reminder_data.remind_at
    reminder.completed = reminder_data.completed
    reminder.recurrence = reminder_data.recurrence

    db.commit()
    db.refresh(reminder)

    return reminder
@app.delete("/api/reminders/{reminder_id}")
def delete_reminder(
    reminder_id: int,
    db: Session = Depends(get_db)
):
    reminder = db.query(Reminder).filter(
        Reminder.id == reminder_id
    ).first()

    if not reminder:
        return {"error": "Reminder not found"}

    db.delete(reminder)
    db.commit()

    return {"message": "Reminder deleted successfully"}
@app.patch("/api/reminders/{reminder_id}/complete")
def complete_reminder(
    reminder_id: int,
    db: Session = Depends(get_db)
):
    reminder = db.query(Reminder).filter(
        Reminder.id == reminder_id
    ).first()

    if not reminder:
        return {"error": "Reminder not found"}

    reminder.completed = True

    db.commit()
    db.refresh(reminder)

    return reminder
@app.post("/api/reminders/natural")
def create_natural_reminder(
    reminder_data: NaturalReminderCreate,
    db: Session = Depends(get_db)
):
    parsed = parse_with_ai(reminder_data.text)

    # Recurring reminders
    if parsed["recurrence"]:

        if not parsed["time"]:
            return {
                "error": "What time should I remind you?"
            }

        # DAILY
        if parsed["recurrence"] == "daily":

            now = datetime.now()

            reminder_time = datetime.strptime(
                parsed["time"],
                "%H:%M"
            ).time()

            remind_at = datetime.combine(
                now.date(),
                reminder_time
            )

            # If today's time has already passed,
            # schedule it for tomorrow.
            if remind_at <= now:
                remind_at += timedelta(days=1)

        # WEEKLY
        elif parsed["recurrence"] == "weekly":

            if parsed["recurrence_day"] is None:
                return {
                    "error": "Which day of the week should I remind you?"
                }

            now = datetime.now()

            reminder_time = datetime.strptime(
                parsed["time"],
                "%H:%M"
            ).time()

            days_ahead = (
                parsed["recurrence_day"] - now.weekday()
            ) % 7

            remind_at = datetime.combine(
                now.date(),
                reminder_time
            )

            remind_at += timedelta(days=days_ahead)

            # If it is today but the time has already passed,
            # schedule it for next week.
            if remind_at <= now:
                remind_at += timedelta(days=7)
        
	        # MONTHLY
        elif parsed["recurrence"] == "monthly":

            if parsed["recurrence_day"] is None:
                return {
                    "error": "What day of the month should I remind you?"
                }

            now = datetime.now()

            reminder_time = datetime.strptime(
                parsed["time"],
                "%H:%M"
            ).time()

            day = parsed["recurrence_day"]

            # Try this month first.
            try:
                remind_at = datetime(
                    now.year,
                    now.month,
                    day,
                    reminder_time.hour,
                    reminder_time.minute
                )
            except ValueError:
                # The requested day doesn't exist in this month.
                # Use the last day of the month.
                if now.month == 12:
                    next_month = datetime(
                        now.year + 1,
                        1,
                        1
                    )
                else:
                    next_month = datetime(
                        now.year,
                        now.month + 1,
                        1
                    )

                last_day = (
                    next_month - timedelta(days=1)
                ).day

                remind_at = datetime(
                    now.year,
                    now.month,
                    last_day,
                    reminder_time.hour,
                    reminder_time.minute
                )

            # If this month's occurrence has already passed,
            # move it to next month.
            if remind_at <= now:

                if now.month == 12:
                    next_year = now.year + 1
                    next_month_number = 1
                else:
                    next_year = now.year
                    next_month_number = now.month + 1

                try:
                    remind_at = datetime(
                        next_year,
                        next_month_number,
                        day,
                        reminder_time.hour,
                        reminder_time.minute
                    )
                except ValueError:
                    # Requested day doesn't exist next month.
                    if next_month_number == 12:
                        following_month = datetime(
                            next_year + 1,
                            1,
                            1
                        )
                    else:
                        following_month = datetime(
                            next_year,
                            next_month_number + 1,
                            1
                        )

                    last_day = (
                        following_month - timedelta(days=1)
                    ).day

                    remind_at = datetime(
                        next_year,
                        next_month_number,
                        last_day,
                        reminder_time.hour,
                        reminder_time.minute
                    )
        else:
            return {
                "error": "This recurrence type is not supported yet."
            }

        new_reminder = Reminder(
            title=parsed["title"],
            remind_at=remind_at,
            recurrence=parsed["recurrence"],
            recurrence_day=parsed["recurrence_day"]
        )

        db.add(new_reminder)
        db.commit()
        db.refresh(new_reminder)

        return new_reminder

    # One-time reminder
    if not parsed["date"] and not parsed["time"]:
        return {
            "error": "Please provide a date and time for the reminder."
        }

    if not parsed["date"]:
        return {
            "error": "What date should I remind you?"
        }

    if not parsed["time"]:
        return {
            "error": "What time should I remind you?"
        }

    new_reminder = Reminder(
        title=parsed["title"],
        remind_at=parsed["remind_at"],
        recurrence=None,
        recurrence_day=None
    )

    db.add(new_reminder)
    db.commit()
    db.refresh(new_reminder)

    return new_reminder