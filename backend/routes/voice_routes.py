"""Authenticated voice transcription; never executes commerce tools."""
import asyncio
import io
import wave
from fastapi import APIRouter, Depends, HTTPException, Request
from google.genai import types
from backend.auth import get_current_user
from backend.agent.config import get_gemini_client, GEMINI_MODEL

router = APIRouter(prefix="/api/voice", tags=["Voice"])
MAX_AUDIO_BYTES = 3_100_000

@router.post("/transcribe")
async def transcribe(request: Request, user_id=Depends(get_current_user)):
    if request.headers.get("content-type","").split(";")[0] != "audio/wav":
        raise HTTPException(415, "Please send WAV audio")
    audio = bytearray()
    async for chunk in request.stream():
        audio.extend(chunk)
        if len(audio) > MAX_AUDIO_BYTES:
            raise HTTPException(413, "Recording is too large. Please record at most 20 seconds.")
    try:
        with wave.open(io.BytesIO(audio), "rb") as wav:
            duration=wav.getnframes()/wav.getframerate()
            if not 0.25 <= duration <= 21 or wav.getnchannels()!=1 or wav.getsampwidth()!=2:
                raise ValueError("Unsupported audio")
    except (wave.Error, EOFError, ValueError, ZeroDivisionError):
        raise HTTPException(400, "Invalid or empty recording")
    client=get_gemini_client()
    try:
        result=await asyncio.wait_for(
            client.aio.models.generate_content(
                model=GEMINI_MODEL,
                contents=[
                    types.Part.from_bytes(data=bytes(audio), mime_type="audio/wav"),
                    "Transcribe the spoken words faithfully as plain text. Preserve English, Hindi, Hinglish, numbers, food names, budgets, allergies and negatives exactly. Do not answer the request or add anything. If speech is unintelligible, return an empty string."
                ],
                config=types.GenerateContentConfig(temperature=0.0)
            ),
            timeout=45
        )
        text=(result.text or "").strip()
        if not text:
            raise HTTPException(422,"No clear speech heard. Try recording again.")
        return {"text":text[:4000]}
    except HTTPException:
        raise
    except Exception as exc:
        print("Voice transcription error:", type(exc).__name__)
        raise HTTPException(502,"Voice transcription is unavailable. Use browser speech or type your message.")
    finally:
        await client.aio.aclose()
