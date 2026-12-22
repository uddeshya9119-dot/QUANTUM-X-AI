
import os
import httpx

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="UM AI", version="6.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_KEY = os.getenv("GROQ_API_KEY", "")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL", "gemini-3.8-flash"
)

IMAGE_MODEL = os.getenv(
    "IMAGE_MODEL", "gemini-nano-banana-2.1"
)

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/"
    f"v1beta/models/{GEMINI_MODEL}:generateContent"
)

IMAGE_URL = (
    "https://generativelanguage.googleapis.com/"
    f"v1beta/models/{IMAGE_MODEL}:generateContent"
)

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
        "version": "6.0",
        "primary": "Groq",
        "backup": "Gemini"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "UM AI"
    }


def is_image_request(message):
    words = [
        "generate image", "create image",
        "make image", "draw an image",
        "draw a picture", "create a picture",
        "image banao", "photo banao",
        "tasveer banao", "picture banao",
        "इमेज बनाओ", "तस्वीर बनाओ",
        "फोटो बनाओ", "चित्र बनाओ",
        "फोटो तैयार करो", "तस्वीर तैयार करो",
        "इमेज तैयार करो"
    ]

    msg = message.lower()
    return any(word in msg for word in words)


async def generate_image(client, prompt):
    if not GEMINI_KEY:
        raise Exception("Gemini API key missing")

    payload = {
        "contents": [{
            "parts": [{
                "text": (
                    "Generate a beautiful high-quality image. "
                    "Follow this user prompt: " + prompt
                )
            }]
        }],
        "generationConfig": {
            "responseModalities": ["TEXT", "IMAGE"]
        }
    }

    response = await client.post(
        IMAGE_URL,
        headers={
            "x-goog-api-key": GEMINI_KEY,
            "Content-Type": "application/json"
        },
        json=payload
    )

    if response.status_code != 200:
        raise Exception(
            f"Image API error {response.status_code}: "
            f"{response.text[:400]}"
        )

    data = response.json()

    parts = data["candidates"][0]["content"]["parts"]

    for part in parts:
        image_data = (
            part.get("inlineData")
            or part.get("inline_data")
        )

        if image_data:
            return {
                "status": "success",
                "type": "image",
                "assistant": "UM AI",
                "image_base64": image_data["data"],
                "mime_type": image_data.get(
                    "mimeType", "image/png"
                ),
                "answer": "आपकी इमेज तैयार है!"
            }

    raise Exception("Image not found in AI response")


async def ask_groq(client, message):
    if not GROQ_KEY:
        raise Exception("Groq API key missing")

    payload = {
        "model": "openai/gpt-oss-20b",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are UM AI, a helpful and fast AI assistant. "
                    "Reply in the user's language. "
                    "Keep answers clear, useful and direct. "
                    "Avoid unnecessary long explanations."
                )
            },
            {
                "role": "user",
                "content": message
            }
        ],
        "max_completion_tokens": 1024,
        "temperature": 0.5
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
        raise Exception(
            f"Groq error {response.status_code}: "
            f"{response.text[:300]}"
        )

    result = response.json()

    return result["choices"][0]["message"]["content"]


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
                    "You are UM AI. "
                    "Reply in the user's language. "
                    "Be helpful, accurate and concise."
                )
            }]
        },
        "generationConfig": {
            "maxOutputTokens": 1024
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
        raise Exception(
            f"Gemini error {response.status_code}: "
            f"{response.text[:300]}"
        )

    result = response.json()

    return result["candidates"][0]["content"]["parts"][0]["text"]


@app.post("/chat")
async def chat(data: ChatRequest):
    message = data.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    timeout = httpx.Timeout(60.0, connect=10.0)

    async with httpx.AsyncClient(
        timeout=timeout
    ) as client:

        # IMAGE GENERATION
        if is_image_request(message):
            try:
                return await generate_image(
                    client, message
                )
            except Exception as error:
                raise HTTPException(
                    status_code=503,
                    detail=str(error)
                )

        errors = []

        # PRIMARY AI: GROQ
        if GROQ_KEY:
            try:
                answer = await ask_groq(
                    client, message
                )

                return {
                    "status": "success",
                    "type": "text",
                    "assistant": "UM AI",
                    "provider": "Groq",
                    "answer": answer
                }

            except Exception as error:
                errors.append(str(error))

        # BACKUP AI: GEMINI
        if GEMINI_KEY:
            try:
                answer = await ask_gemini(
                    client, message
                )

                return {
                    "status": "success",
                    "type": "text",
                    "assistant": "UM AI",
                    "provider": "Gemini",
                    "answer": answer
                }

            except Exception as error:
                errors.append(str(error))

    raise HTTPException(
        status_code=503,
        detail={
            "message": "All AI providers unavailable",
            "errors": errors
        }
    )
