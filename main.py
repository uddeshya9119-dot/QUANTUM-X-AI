
import os
import httpx

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(
    title="QUANTUM X AI",
    description="Advanced Mobile AI Brain",
    version="1.0.0"
)

API_URL = "https://openrouter.ai/api/v1/chat/completions"
API_KEY = os.getenv("OPENROUTER_API_KEY", "")

class ChatRequest(BaseModel):
    message: str

@app.get("/")
async def home():
    return {
        "status": "online",
        "name": "QUANTUM X AI",
        "brain": "Ready"
    }

@app.post("/chat")
async def chat(data: ChatRequest):

    if not API_KEY:
        raise HTTPException(
            status_code=500,
            detail="AI API key not configured"
        )

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "deepseek/deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": "You are QUANTUM X, an advanced helpful AI assistant. Reply clearly in the user's language."
            },
            {
                "role": "user",
                "content": data.message
            }
        ]
    }

    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(
            API_URL,
            headers=headers,
            json=payload
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=response.text
        )

    result = response.json()

    return {
        "status": "success",
        "answer": result["choices"][0]["message"]["content"]
    }
