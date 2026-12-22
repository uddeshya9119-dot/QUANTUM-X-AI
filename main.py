
import os
import httpx
import re

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="UM AI", version="5.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_KEY = os.getenv("GROQ_API_KEY", "")

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/"
    "v1beta/models/gemini-3.8-flash:generateContent"
)

IMAGE_MODEL = "gemini-2.5-flash-image"

GROQ_URL = (
    "https://api.groq.com/openai/v1/chat/completions"
)


class ChatRequest(BaseModel):
    message: str


@app.get("/")
async def home():
    return {
        "status": "online",
        "name": "UM AI",
        "version": "5.0",
        "features": ["Chat", "Image Generation", "Voice Ready"]
    }


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "UM AI"}


def is_image_request(message):
    words = [
        "generate image", "create image", "make image",
        "draw", "image banao", "photo banao",
        "tasveer banao", "चित्र बनाओ", "तस्वीर बनाओ",
        "फोटो बनाओ", "इमेज बनाओ", "image bana",
        "photo bana", "tasveer bana"
    ]

    msg = message.lower()
    return any(word in msg for word in words)


async def generate_image(client, prompt):
    if not GEMINI_KEY:
        raise Exception("Gemini API key is missing.")

    url = (
        "https://generativelanguage.googleapis.com/"
        f"v1beta/models/{IMAGE_MODEL}:generateContent"
    )

    payload = {
        "contents": [{
            "parts": [{
                "text": (
                    "Create a beautiful, high-quality image. "
                    "Follow this description: " + prompt
                )
            }]
        }],
        "generationConfig": {
            "responseModalities": ["TEXT", "IMAGE"]
        }
    }

    response = await client.post(
        url,
        headers={
            "x-goog-api-key": GEMINI_KEY,
            "Content-Type": "application/json"
        },
        json=payload
    )

    if response.status_code != 200:
        raise Exception(
            f"Image service error: {response.status_code} "
            f"{response.text[:500]}"
        )

    data = response.json()

    parts = data["candidates"][0]["content"]["parts"]

    for part in parts:
        inline = part.get("inlineData") or part.get("inline_data")

        if inline:
            return {
                "status": "success",
                "type": "image",
                "assistant": "UM AI",
                "image_base64": inline["data"],
                "mime_type": inline.get("mimeType", "image/png"),
                "answer": "आपकी इमेज तैयार है!"
            }

    raise Exception("Image was not returned by the AI model.")


async def ask_gemini(client, message):
    if not GEMINI_KEY:
        raise Exception("Gemini API key missing")

    payload = {
        "contents": [{
            "role": "user",
            "parts": [{"text": message}]
        }],
        "systemInstruction": {
            "parts": [{
                "text": (
                    "You are UM AI, a smart and helpful AI assistant. "
                    "Reply in the user's language. "
                    "Be accurate, clear and concise."
                )
            }]
        },
        "generationConfig": {
            "maxOutputTokens": 2048
        }
    }

    response = await client.post(
        GEMINI_URL,
        headers={
            "x-goog-api-key": GEMINI_KEY,
            "Content-Type": "application/json"
        },
        json=payload
    )

    if response.status_code != 200:
        raise Exception(f"Gemini error: {response.status_code}")

    data = response.json()

    return data["candidates"][0]["content"]["parts"][0]["text"]


async def ask_groq(client, message):
    if not GROQ_KEY:
        raise Exception("Groq API key missing")

    payload = {
        "model": "openai/gpt-oss-20b",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are UM AI. Reply in the user's language. "
                    "Give helpful and clear answers."
                )
            },
            {"role": "user", "content": message}
        ],
        "max_completion_tokens": 2048
    }

    response = await client.post(
        GROQ_URL,
        headers={
            "Authorization": f"Bearer {GROQ_KEY}",
            "Content-Type": "application/json"
        },
        json=payload
    )

    if response.status_code != 200:
        raise Exception(f"Groq error: {response.status_code}")

    return response.json()["choices"][0]["message"]["content"]


@app.post("/chat")
async def chat(data: ChatRequest):
    message = data.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    async with httpx.AsyncClient(timeout=120) as client:

        if is_image_request(message):
            try:
                return await generate_image(client, message)
            except Exception as error:
                raise HTTPException(
                    status_code=503,
                    detail=str(error)
                )

        errors = []

        if GEMINI_KEY:
            try:
                answer = await ask_gemini(client, message)
                return {
                    "status": "success",
                    "type": "text",
                    "assistant": "UM AI",
                    "provider": "Gemini",
                    "answer": answer
                }
            except Exception as error:
                errors.append(str(error))

        if GROQ_KEY:
            try:
                answer = await ask_groq(client, message)
                return {
                    "status": "success",
                    "type": "text",
                    "assistant": "UM AI",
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
