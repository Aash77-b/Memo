"use client";

import { useEffect, useState } from "react";

export default function Home() {
  const [text, setText] = useState("");
  const [message, setMessage] = useState("");
  const [reminders, setReminders] = useState<any[]>([]);
  const [isListening, setIsListening] = useState(false);

  // Memory management
  const [memories, setMemories] = useState<any[]>([]);
  const [editingMemoryId, setEditingMemoryId] = useState<number | null>(null);
  const [editingMemoryContent, setEditingMemoryContent] = useState("");
  const [memoryMessage, setMemoryMessage] = useState("");
  const [isLoadingMemories, setIsLoadingMemories] = useState(false);
  // =========================
  // Notifications
  // =========================

  const requestNotificationPermission = async () => {
    if (!("Notification" in window)) {
      setMessage("Browser notifications are not supported.");
      return;
    }

    const permission = await Notification.requestPermission();

    if (permission === "granted") {
      setMessage("🔔 Notifications enabled!");
    } else {
      setMessage("Notifications are currently blocked.");
    }
  };

  const testNotification = () => {
    if (Notification.permission !== "granted") {
      setMessage("Please enable notifications first.");
      return;
    }

    new Notification("Memo", {
      body: "🔔 This is a test notification from Memo.",
    });
  };

  // =========================
  // Text-to-Speech
  // =========================

  const speak = (message: string) => {
    if (!("speechSynthesis" in window)) {
      return;
    }

    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(message);

    utterance.lang = "en-US";
    utterance.rate = 1;
    utterance.pitch = 1;

    window.speechSynthesis.speak(utterance);
  };

  // =========================
  // Reminder Lists
  // =========================

  const upcomingReminders = reminders.filter((reminder) => !reminder.completed);

  const completedReminders = reminders.filter((reminder) => reminder.completed);

  // =========================
  // Format Normal Reminder
  // =========================

  const formatReminderTime = (remindAt: string) => {
    const date = new Date(remindAt);
    const now = new Date();

    const dateOnly = new Date(
      date.getFullYear(),
      date.getMonth(),
      date.getDate(),
    );

    const todayOnly = new Date(
      now.getFullYear(),
      now.getMonth(),
      now.getDate(),
    );

    const differenceInDays = Math.round(
      (dateOnly.getTime() - todayOnly.getTime()) / (1000 * 60 * 60 * 24),
    );

    const time = date.toLocaleTimeString("en-US", {
      hour: "numeric",
      minute: "2-digit",
    });

    if (differenceInDays === 0) {
      return `Today at ${time}`;
    }

    if (differenceInDays === 1) {
      return `Tomorrow at ${time}`;
    }

    if (differenceInDays === -1) {
      return `Yesterday at ${time}`;
    }

    if (differenceInDays > 1 && differenceInDays < 7) {
      const weekday = date.toLocaleDateString("en-US", {
        weekday: "long",
      });

      return `${weekday} at ${time}`;
    }

    return date.toLocaleString("en-US", {
      year: "numeric",
      month: "long",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
    });
  };

  // =========================
  // Ordinal Helper
  // =========================

  const getOrdinal = (day: number) => {
    if (day >= 11 && day <= 13) {
      return "th";
    }

    switch (day % 10) {
      case 1:
        return "st";
      case 2:
        return "nd";
      case 3:
        return "rd";
      default:
        return "th";
    }
  };

  // =========================
  // Format Any Reminder
  // =========================

  const formatReminderDisplay = (reminder: any) => {
    const date = new Date(reminder.remind_at);

    const time = date.toLocaleTimeString("en-US", {
      hour: "numeric",
      minute: "2-digit",
    });

    // DAILY
    if (reminder.recurrence === "daily") {
      return `🔁 Every day at ${time}`;
    }

    // WEEKLY
    if (reminder.recurrence === "weekly") {
      const weekday = date.toLocaleDateString("en-US", {
        weekday: "long",
      });

      return `🔁 Every ${weekday} at ${time}`;
    }

    // MONTHLY
    if (reminder.recurrence === "monthly") {
      // Use recurrence_day because this represents
      // the day the user originally requested.
      //
      // Example:
      // recurrence_day = 31
      // February occurrence = February 28
      //
      // The UI should still say:
      // "Monthly on the 31st"
      const day = reminder.recurrence_day ?? date.getDate();

      return `🔁 Monthly on the ${day}${getOrdinal(day)} at ${time}`;
    }

    // ONE-TIME
    return formatReminderTime(reminder.remind_at);
  };

  // =========================
  // Load Reminders
  // =========================

  const loadReminders = async () => {
    try {
      const response = await fetch("http://127.0.0.1:8000/api/reminders");

      const data = await response.json();

      setReminders(data);
    } catch (error) {
      console.error("Failed to load reminders:", error);
    }
  };
  // =========================
  // Load Memories
  // =========================

  const loadMemories = async () => {
    setIsLoadingMemories(true);

    try {
      const response = await fetch("http://127.0.0.1:8000/api/notes");

      if (!response.ok) {
        throw new Error("Failed to load memories.");
      }

      const data = await response.json();
      setMemories(data);
    } catch (error) {
      console.error("Failed to load memories:", error);
      setMemoryMessage("Could not load memories. Please try again.");
    } finally {
      setIsLoadingMemories(false);
    }
  };
  // =========================
  // Edit Memory
  // =========================

  const saveMemoryEdit = async (id: number) => {
    if (!editingMemoryContent.trim()) {
      setMemoryMessage("Memory content cannot be empty.");
      return;
    }

    try {
      const response = await fetch(`http://127.0.0.1:8000/api/notes/${id}`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          content: editingMemoryContent,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        setMemoryMessage(data.detail || "Failed to update memory.");
        return;
      }

      setEditingMemoryId(null);
      setEditingMemoryContent("");
      setMemoryMessage("Memory updated successfully.");

      await loadMemories();
    } catch (error) {
      console.error("Failed to update memory:", error);
      setMemoryMessage("Could not update memory. Please try again.");
    }
  };

  // =========================
  // Delete Memory
  // =========================

  const deleteMemory = async (id: number) => {
    const confirmed = window.confirm(
      "Are you sure you want to delete this memory? This action cannot be undone.",
    );

    if (!confirmed) {
      return;
    }

    try {
      const response = await fetch(`http://127.0.0.1:8000/api/notes/${id}`, {
        method: "DELETE",
      });

      const data = await response.json();

      if (!response.ok) {
        setMemoryMessage(data.detail || "Failed to delete memory.");
        return;
      }

      if (editingMemoryId === id) {
        setEditingMemoryId(null);
        setEditingMemoryContent("");
      }

      setMemoryMessage("Memory deleted successfully.");

      await loadMemories();
    } catch (error) {
      console.error("Failed to delete memory:", error);
      setMemoryMessage("Could not delete memory. Please try again.");
    }
  };

  // =========================
  // Save Reminder
  // =========================

  const saveReminder = async (reminderText: string) => {
    if (!reminderText.trim()) {
      setMessage("Please enter a reminder.");
      return;
    }

    setMessage("🧠 Memo is understanding your reminder...");

    try {
      const response = await fetch(
        "http://127.0.0.1:8000/api/reminders/natural",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            text: reminderText,
          }),
        },
      );

      const data = await response.json();

      console.log("📦 Memo API response:", data);

      if (data.error) {
        setMessage(data.error);
        return;
      }

      const formattedReminder = formatReminderDisplay(data);

      // =========================
      // Confirmation Message
      // =========================

      setMessage(`Reminder saved: ${data.title} — ${formattedReminder}`);

      // =========================
      // Voice Confirmation
      // =========================

      const reminderDate = new Date(data.remind_at);

      const time = reminderDate.toLocaleTimeString("en-US", {
        hour: "numeric",
        minute: "2-digit",
      });

      if (data.recurrence === "daily") {
        speak(`Got it. I'll remind you to ${data.title} every day at ${time}.`);
      } else if (data.recurrence === "weekly") {
        const weekday = reminderDate.toLocaleDateString("en-US", {
          weekday: "long",
        });

        speak(
          `Got it. I'll remind you to ${data.title} every ${weekday} at ${time}.`,
        );
      } else if (data.recurrence === "monthly") {
        // Use the original requested day.
        const day = data.recurrence_day ?? reminderDate.getDate();

        speak(
          `Got it. I'll remind you to ${data.title} every month on the ${day}${getOrdinal(
            day,
          )} at ${time}.`,
        );
      } else {
        speak(
          `Got it. I'll remind you to ${data.title} at ${formattedReminder}.`,
        );
      }

      setText("");

      await loadReminders();
    } catch (error) {
      setMessage("Something went wrong.");
      console.error(error);
    }
  };

  // =========================
  // Voice Recognition
  // =========================

  const startListening = () => {
    const SpeechRecognition =
      (window as any).SpeechRecognition ||
      (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setMessage("Speech recognition is not supported in this browser.");
      return;
    }

    const recognition = new SpeechRecognition();

    recognition.lang = "en-US";
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    setIsListening(true);
    setMessage("🎙️ Listening... Speak now.");

    recognition.onstart = () => {
      setIsListening(true);
      setMessage("🎙️ Listening... Speak now.");
    };

    recognition.onresult = async (event: any) => {
      const spokenText = event.results[0][0].transcript;

      console.log("🎤 Voice transcript:", spokenText);

      setText(spokenText);

      setMessage(`I heard: "${spokenText}"`);

      setIsListening(false);

      // Automatically save the spoken reminder
      await saveReminder(spokenText);
    };

    recognition.onerror = (event: any) => {
      console.log("Speech recognition:", event.error);

      if (event.error === "no-speech") {
        setMessage(
          "I didn't hear anything. Click Speak to Memo and try again.",
        );
      } else if (event.error === "not-allowed") {
        setMessage(
          "Microphone access was blocked. Please allow microphone access in your browser.",
        );
      } else if (event.error === "audio-capture") {
        setMessage(
          "No microphone was found. Check that your microphone is connected.",
        );
      } else {
        setMessage(
          "Something went wrong with the microphone. Please try again.",
        );
      }

      setIsListening(false);
    };

    recognition.onend = () => {
      setIsListening(false);
    };

    recognition.start();
  };

  // =========================
  // Initial Load
  // =========================

  useEffect(() => {
    loadReminders();
    loadMemories();
  }, []);

  // =========================
  // Server Notifications
  // =========================

  useEffect(() => {
    const eventSource = new EventSource(
      "http://127.0.0.1:8000/api/notifications",
    );

    eventSource.onmessage = (event) => {
      const notification = JSON.parse(event.data);

      if (Notification.permission === "granted") {
        new Notification("Memo", {
          body: `🔔 It's time to ${notification.title}.`,
        });
      }

      speak(`It's time to ${notification.title}.`);

      // Refresh the reminder list so the frontend
      // always reflects the latest backend state.
      loadReminders();
    };

    eventSource.onerror = () => {
      console.log("Memo notification connection interrupted.");
    };

    return () => {
      eventSource.close();
    };
  }, []);

  // =========================
  // Complete Reminder
  // =========================

  const completeReminder = async (id: number) => {
    try {
      const response = await fetch(
        `http://127.0.0.1:8000/api/reminders/${id}/complete`,
        {
          method: "PATCH",
        },
      );

      const data = await response.json();

      if (data.error) {
        setMessage(data.error);
        return;
      }

      setMessage("Reminder completed!");

      await loadReminders();
    } catch (error) {
      setMessage("Failed to complete reminder.");
      console.error(error);
    }
  };

  // =========================
  // Add Typed Reminder
  // =========================

  const addReminder = async () => {
    await saveReminder(text);
  };

  // =========================
  // UI
  // =========================

  return (
    <main className="min-h-screen bg-gray-100 flex items-center justify-center p-6">
      <div className="w-full max-w-md bg-white rounded-2xl shadow-lg p-8">
        {/* Header */}

        <h1 className="text-3xl font-bold text-center">Memo</h1>

        <p className="text-center text-gray-500 mt-2">Your second brain.</p>

        {/* Reminder Input */}

        <div className="mt-8">
          <textarea
            placeholder="Tell Memo what you want to remember..."
            value={text}
            onChange={(e) => setText(e.target.value)}
            className="w-full h-32 border rounded-xl p-4 resize-none"
          />
        </div>

        {/* Voice Button */}

        <button
          onClick={startListening}
          disabled={isListening}
          className={`w-full mt-4 py-3 rounded-xl text-white ${
            isListening
              ? "bg-red-600 cursor-not-allowed"
              : "bg-gray-800 hover:bg-gray-700"
          }`}
        >
          {isListening ? "🎙️ Listening..." : "🎙️ Speak to Memo"}
        </button>

        {/* Notification Permission */}

        <button
          onClick={requestNotificationPermission}
          className="w-full mt-3 bg-gray-200 text-black py-3 rounded-xl hover:bg-gray-300"
        >
          🔔 Enable Notifications
        </button>

        {/* Test Notification */}

        <button
          onClick={testNotification}
          className="w-full mt-3 bg-gray-200 text-black py-3 rounded-xl hover:bg-gray-300"
        >
          🧪 Test Notification
        </button>

        {/* Add Reminder */}

        <button
          onClick={addReminder}
          className="w-full mt-3 bg-black text-white py-3 rounded-xl hover:bg-gray-800"
        >
          Add Reminder
        </button>

        {/* Message */}

        {message && <p className="mt-4 text-center text-gray-700">{message}</p>}

        {/* Upcoming Reminders */}

        <div className="mt-8">
          <h2 className="text-xl font-semibold">Upcoming Reminders</h2>

          <div className="mt-4 space-y-3">
            {upcomingReminders.map((reminder) => (
              <div key={reminder.id} className="border rounded-xl p-4">
                <p className="font-semibold">{reminder.title}</p>

                <p className="text-sm text-gray-500 mt-1">
                  {formatReminderDisplay(reminder)}
                </p>

                <button
                  onClick={() => completeReminder(reminder.id)}
                  className="mt-3 text-sm bg-gray-200 px-3 py-2 rounded-lg hover:bg-gray-300"
                >
                  ✓ Complete
                </button>
              </div>
            ))}

            {upcomingReminders.length === 0 && (
              <p className="text-sm text-gray-500">No upcoming reminders.</p>
            )}
          </div>
        </div>

        {/* Completed Reminders */}

        <div className="mt-8">
          <h2 className="text-xl font-semibold">Completed</h2>

          <div className="mt-4 space-y-3">
            {completedReminders.map((reminder) => (
              <div
                key={reminder.id}
                className="border rounded-xl p-4 bg-gray-50"
              >
                <p className="font-semibold">{reminder.title}</p>

                <p className="text-sm text-gray-500 mt-1">
                  {formatReminderDisplay(reminder)}
                </p>

                <button
                  disabled
                  className="mt-3 text-sm bg-gray-300 text-gray-600 px-3 py-2 rounded-lg cursor-not-allowed"
                >
                  ✓ Completed
                </button>
              </div>
            ))}

            {completedReminders.length === 0 && (
              <p className="text-sm text-gray-500">No completed reminders.</p>
            )}
          </div>
        </div>
        {/* Saved Memories */}

        <div className="mt-10 border-t pt-6">
          <h2 className="text-xl font-semibold">Saved Memories</h2>

          <p className="mt-1 text-sm text-gray-500">
            Things Memo remembers about you.
          </p>

          {memoryMessage && (
            <p className="mt-3 text-sm text-gray-700">{memoryMessage}</p>
          )}

          {isLoadingMemories && (
            <p className="mt-4 text-sm text-gray-500">Loading memories...</p>
          )}

          {!isLoadingMemories && memories.length === 0 && (
            <p className="mt-4 text-sm text-gray-500">No saved memories yet.</p>
          )}

          <div className="mt-4 space-y-3">
            {memories.map((memory) => (
              <div key={memory.id} className="border rounded-xl p-4">
                {editingMemoryId === memory.id ? (
                  <>
                    <textarea
                      value={editingMemoryContent}
                      onChange={(e) => setEditingMemoryContent(e.target.value)}
                      className="w-full border rounded-lg p-3 resize-y"
                      rows={3}
                      aria-label="Edit memory content"
                    />

                    <div className="mt-3 flex gap-2">
                      <button
                        onClick={() => saveMemoryEdit(memory.id)}
                        className="bg-black text-white px-3 py-2 rounded-lg hover:bg-gray-800"
                      >
                        Save
                      </button>

                      <button
                        onClick={() => {
                          setEditingMemoryId(null);
                          setEditingMemoryContent("");
                          setMemoryMessage("");
                        }}
                        className="bg-gray-200 px-3 py-2 rounded-lg hover:bg-gray-300"
                      >
                        Cancel
                      </button>
                    </div>
                  </>
                ) : (
                  <>
                    <p className="font-medium whitespace-pre-wrap break-words">
                      {memory.content}
                    </p>

                    <p className="mt-2 text-xs text-gray-500">
                      Type: {memory.memory_type}
                    </p>

                    <div className="mt-3 flex gap-2">
                      <button
                        onClick={() => {
                          setEditingMemoryId(memory.id);
                          setEditingMemoryContent(memory.content);
                          setMemoryMessage("");
                        }}
                        className="text-sm bg-gray-200 px-3 py-2 rounded-lg hover:bg-gray-300"
                      >
                        Edit
                      </button>

                      <button
                        onClick={() => deleteMemory(memory.id)}
                        className="text-sm bg-red-100 text-red-700 px-3 py-2 rounded-lg hover:bg-red-200"
                      >
                        Delete
                      </button>
                    </div>
                  </>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </main>
  );
}
