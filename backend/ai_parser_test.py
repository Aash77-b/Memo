from app.ai_parser import parse_with_ai


result = parse_with_ai(
    "Remind me to study tomorrow."
)
print(result)
print(type(result["remind_at"]))