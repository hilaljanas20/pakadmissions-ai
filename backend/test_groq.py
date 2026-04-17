import os
import ssl
import certifi
from dotenv import load_dotenv
import requests

load_dotenv()

key = os.getenv("GROQ_API_KEY", "")
print("Key found:", key[:15] + "...")

# Fix SSL on Windows
resp = requests.post(
    "https://api.groq.com/openai/v1/chat/completions",
    headers={
        "Authorization": "Bearer " + key,
        "Content-Type": "application/json"
    },
    json={
        "model": "llama-3.1-8b-instant",
        "messages": [{"role": "user", "content": "Say hello in one sentence"}],
        "max_tokens": 30
    },
    timeout=15,
    verify=False   # bypass SSL for testing
)

print("Status:", resp.status_code)
print("Response:", resp.json())