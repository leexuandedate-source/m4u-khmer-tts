import asyncio
import base64
import html
import re
import edge_tts
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI()
APP_SECRET = "M4U_VIP_2026"

class TtsRequest(BaseModel):
    ssml: str = ""
    lines: list[str] = []
    voice: str = "km-KH-PisethNeural"

def extract_lines_from_ssml(ssml: str) -> list[str]:
    cleaned = re.sub(r"<\/?(speak|voice|prosody)[^>]*>", "", ssml, flags=re.IGNORECASE)
    parts = re.split(r"<break[^>]*\/?>", cleaned, flags=re.IGNORECASE)
    return [html.unescape(p).strip() for p in parts if html.unescape(p).strip()]

async def synth_line(text: str, voice: str):
    communicate = edge_tts.Communicate(text, voice)
    audio_buf = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_buf.extend(chunk["data"])
    return bytes(audio_buf)

@app.get("/")
async def health():
    return {"ok": True, "service": "M4U Railway Khmer TTS"}

@app.post("/")
async def synthesize(req: TtsRequest, x_m4u_secret: str = Header(default="")):
    if x_m4u_secret != APP_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    if not req.voice.lower().startswith("km-kh"):
        raise HTTPException(status_code=400, detail="Khmer voice (km-KH) only")

    lines = req.lines if req.lines else extract_lines_from_ssml(req.ssml)
    if not lines:
        raise HTTPException(status_code=400, detail="No text lines found")

    try:
        clips = await asyncio.gather(*(synth_line(line, req.voice) for line in lines))
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))

    return {
        "clipsBase64": [base64.b64encode(c).decode("ascii") for c in clips],
        "lineCount": len(clips),
    }
