from openai import OpenAI

client = OpenAI()

response = client.responses.create(
    model="gpt-5.6-luna",
    input="Say hello to Memo in one short sentence."
)

print(response.output_text)