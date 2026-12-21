
import os
import httpx

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(
    title="QUANTUM X AI",
    version="2.0"
)

GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/"
    "v1beta/models/gemini-3.8-flash:generateContent"
)

class ChatRequest(BaseModel):
    message: str

@app.get("/")
async def home():
    return {
        "status": "online",
        "name": "QUANTUM X",
        "brain": "Ready",
        "version": "2.0"
    }

@app.post("/chat")
async def chat(data: ChatRequest):

    if not GEMINI_KEY:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key missing"
        )

    headers = {
        "x-goog-api-key": GEMINI_KEY,
        "Content-Type": "application/json"
    }

    payload = {
        "contents": [{
            "role": "user",
            "parts": [{
                "text": data.message
            }]
        }],
        "systemInstruction": {
            "parts": [{
                "text": (
                    "You are QUANTUM X, an advanced "
                    "AI assistant. Think carefully, "
                    "solve problems step by step, "
                    "and reply in the user's language."
                )
            }]
        },
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 2048
        }
    }

    try:
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                GEMINI_URL,
                headers=headers,
                json=payload
            )

        if response.status_code != 200:
            raise HTTPException(
                status_code=502,
                detail=response.text
            )

        result = response.json()

        answer = result["candidates"][0]["content"]["parts"][0]["text"]

        return {
            "status": "success",
            "assistant": "QUANTUM X",
            "provider": "Gemini",
            "answer": answer
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
