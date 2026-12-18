from datetime import datetime, timedelta
from queue import Queue

from apscheduler.schedulers.background import BackgroundScheduler

from app.database import SessionLocal
from app.models import Reminder
import calendar


notification_queue = Queue()



def check_due_reminders():
    db = SessionLocal()
    pending_notifications = []

    try:
        now = datetime.now()

        reminders = (
            db.query(Reminder)
            .filter(
                Reminder.completed == False,
                Reminder.notified == False,
                Reminder.remind_at <= now
            )
            .all()
        )

        for reminder in reminders:
            # Preserve the time that originally became due.
            pending_notifications.append({
                "id": reminder.id,
                "title": reminder.title,
                "remind_at": reminder.remind_at.isoformat(),
            })

            # DAILY: advance past any missed occurrences.
            if reminder.recurrence == "daily":
                while reminder.remind_at <= now:
                    reminder.remind_at += timedelta(days=1)

                reminder.notified = False

            # WEEKLY: advance past any missed occurrences.
            elif reminder.recurrence == "weekly":
                while reminder.remind_at <= now:
                    reminder.remind_at += timedelta(days=7)

                reminder.notified = False

            # MONTHLY: preserve the requested day where possible.
            elif reminder.recurrence == "monthly":
                current = reminder.remind_at
                desired_day = reminder.recurrence_day or current.day

                while current <= now:
                    if current.month == 12:
                        next_year = current.year + 1
                        next_month = 1
                    else:
                        next_year = current.year
                        next_month = current.month + 1

                    last_day = calendar.monthrange(
                        next_year, next_month
                    )[1]

                    current = current.replace(
                        year=next_year,
                        month=next_month,
                        day=min(desired_day, last_day)
                    )

                reminder.remind_at = current
                reminder.notified = False

            # ONE-TIME REMINDER
            else:
                reminder.notified = True

        # Save changes before publishing notifications.
        db.commit()

        for notification in pending_notifications:
            notification_queue.put(notification)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()



scheduler = BackgroundScheduler()


def start_scheduler():
    if scheduler.running:
        print("⏰ Memo scheduler is already running.")
        return

    scheduler.add_job(
        check_due_reminders,
        "interval",
        seconds=5,
        id="memo_reminder_checker",
        replace_existing=True,
    )

    scheduler.start()

    print("⏰ Memo scheduler started.")


def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown()

        print("⏰ Memo scheduler stopped.")