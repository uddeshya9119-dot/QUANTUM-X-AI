
import os
import httpx

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(
    title="QUANTUM X AI",
    version="3.0"
)

GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_KEY = os.getenv("GROQ_API_KEY", "")

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/"
    "v1beta/models/gemini-3.8-flash:generateContent"
)

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

class ChatRequest(BaseModel):
    message: str

@app.get("/")
async def home():
    return {
        "status": "online",
        "name": "QUANTUM X",
        "version": "3.0",
        "brains": ["Gemini", "Groq"]
    }

async def ask_gemini(client, message):
    headers = {
        "x-goog-api-key": GEMINI_KEY,
        "Content-Type": "application/json"
    }

    payload = {
        "contents": [{
            "role": "user",
            "parts": [{"text": message}]
        }],
        "systemInstruction": {
            "parts": [{
                "text": "You are QUANTUM X, an advanced helpful AI. Reply in the user's language."
            }]
        },
        "generationConfig": {
            "maxOutputTokens": 2048
        }
    }

    response = await client.post(
        GEMINI_URL,
        headers=headers,
        json=payload
    )

    if response.status_code != 200:
        raise Exception(
            f"Gemini error {response.status_code}"
        )

    data = response.json()

    return data["candidates"][0]["content"]["parts"][0]["text"]


async def ask_groq(client, message):
    headers = {
        "Authorization": f"Bearer {GROQ_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "openai/gpt-oss-20b",
        "messages": [
            {
                "role": "system",
                "content": "You are QUANTUM X, an advanced helpful AI. Reply in the user's language."
            },
            {
                "role": "user",
                "content": message
            }
        ],
        "max_completion_tokens": 2048
    }

    response = await client.post(
        GROQ_URL,
        headers=headers,
        json=payload
    )

    if response.status_code != 200:
        raise Exception(
            f"Groq error {response.status_code}"
        )

    data = response.json()

    return data["choices"][0]["message"]["content"]


@app.post("/chat")
async def chat(data: ChatRequest):

    if not data.message.strip():
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    errors = []

    async with httpx.AsyncClient(timeout=90) as client:

        if GEMINI_KEY:
            try:
                answer = await ask_gemini(
                    client, data.message
                )

                return {
                    "status": "success",
                    "assistant": "QUANTUM X",
                    "provider": "Gemini",
                    "answer": answer
                }

            except Exception as error:
                errors.append(str(error))

        if GROQ_KEY:
            try:
                answer = await ask_groq(
                    client, data.message
                )

                return {
                    "status": "success",
                    "assistant": "QUANTUM X",
                    "provider": "Groq",
                    "answer": answer
                }

            except Exception as error:
                errors.append(str(error))

    raise HTTPException(
        status_code=503,
        detail={
            "message": "All AI providers are unavailable",
            "errors": errors
        }
    )
