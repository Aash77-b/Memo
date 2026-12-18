import os
import tempfile
import unittest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Reminder
import app.scheduler as scheduler_module


class FixedDateTime(datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 3, 15, 10, 0, 0)


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = os.path.join(self.temp_dir.name, "test.db")

        self.engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(bind=self.engine)

        self.TestSession = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
        )

        self.original_session = scheduler_module.SessionLocal
        self.original_datetime = scheduler_module.datetime

        scheduler_module.SessionLocal = self.TestSession
        scheduler_module.datetime = FixedDateTime

        while not scheduler_module.notification_queue.empty():
            scheduler_module.notification_queue.get_nowait()

    def tearDown(self):
        scheduler_module.SessionLocal = self.original_session
        scheduler_module.datetime = self.original_datetime

        while not scheduler_module.notification_queue.empty():
            scheduler_module.notification_queue.get_nowait()

        self.engine.dispose()
        self.temp_dir.cleanup()

    def test_reminder_scheduling(self):
        db = self.TestSession()

        reminders = [
            Reminder(
                title="One-time",
                remind_at=datetime(2026, 3, 15, 9),
            ),
            Reminder(
                title="Daily",
                remind_at=datetime(2026, 3, 14, 9),
                recurrence="daily",
            ),
            Reminder(
                title="Weekly",
                remind_at=datetime(2026, 3, 1, 9),
                recurrence="weekly",
            ),
            Reminder(
                title="Monthly",
                remind_at=datetime(2026, 1, 31, 9),
                recurrence="monthly",
                recurrence_day=31,
            ),
        ]

        db.add_all(reminders)
        db.commit()
        db.close()

        scheduler_module.check_due_reminders()

        db = self.TestSession()
        results = {
            reminder.title: reminder
            for reminder in db.query(Reminder).all()
        }

        self.assertTrue(results["One-time"].notified)
        self.assertEqual(
            results["Daily"].remind_at,
            datetime(2026, 3, 16, 9),
        )
        self.assertEqual(
            results["Weekly"].remind_at,
            datetime(2026, 3, 22, 9),
        )
        self.assertEqual(
            results["Monthly"].remind_at,
            datetime(2026, 3, 31, 9),
        )

        db.close()

        self.assertEqual(scheduler_module.notification_queue.qsize(), 4)

        # Running the checker again must not notify these reminders twice.
        scheduler_module.check_due_reminders()
        self.assertEqual(scheduler_module.notification_queue.qsize(), 4)


if __name__ == "__main__":
    unittest.main()
