import json
import os
import re
import google.generativeai as genai
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

from schema import SYSTEM_PROMPT
from validator import validate_response
from logger import log_token_usage

load_dotenv()

# ── Load all API keys from .env ──
API_KEYS = [
    os.getenv("GEMINI_API_KEY_1"),
    os.getenv("GEMINI_API_KEY_2"),
    os.getenv("GEMINI_API_KEY_3"),
    os.getenv("GEMINI_API_KEY_4"),
]
# Remove any None values in case some keys are not set
API_KEYS = [k for k in API_KEYS if k]

if not API_KEYS:
    raise ValueError("No API keys found in .env file!")

print(f"[STARTUP] Loaded {len(API_KEYS)} API key(s)")

# ── Key rotation tracker ──
current_key_index = 0

def get_model(key_index: int):
    """Create a Gemini model instance with the given key index"""
    genai.configure(api_key=API_KEYS[key_index])
    return genai.GenerativeModel(
        model_name="gemini-2.5-flash-lite",
        generation_config=genai.GenerationConfig(
            temperature=0,
            response_mime_type="application/json"
        ),
        system_instruction=SYSTEM_PROMPT
    )

app = FastAPI(title="Day 2 – Structured JSON Extractor (Gemini)")

MAX_TEXT_LENGTH = 3000

class ExtractRequest(BaseModel):
    text: str

class ExtractResponse(BaseModel):
    name: str | None
    email: str | None
    summary: str
    sentiment: str


def clean_json(raw: str) -> str:
    """Strip markdown code fences if Gemini wraps response in ```json ... ```"""
    raw = raw.strip()
    raw = re.sub(r"^```json\s*", "", raw)
    raw = re.sub(r"^```\s*",     "", raw)
    raw = re.sub(r"```$",        "", raw)
    return raw.strip()


@app.post("/extract", response_model=ExtractResponse)
async def extract(request: ExtractRequest):
    global current_key_index

    text = request.text.strip()

    if not text:
        raise HTTPException(status_code=400, detail="Text cannot be empty.")

    if len(text) > MAX_TEXT_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"Text too long. Max {MAX_TEXT_LENGTH} chars. Got {len(text)}."
        )

    # ── Try each API key until one works ──
    last_error = None

    for attempt in range(len(API_KEYS)):
        key_index = (current_key_index + attempt) % len(API_KEYS)

        try:
            print(f"[KEY] Trying key {key_index + 1} of {len(API_KEYS)}")
            model = get_model(key_index)
            response = model.generate_content(text)

            # ── If successful, update current key index ──
            current_key_index = key_index

            # ── Token logging ──
            usage = response.usage_metadata
            log_token_usage(
                endpoint="/extract",
                prompt_tokens=usage.prompt_token_count,
                completion_tokens=usage.candidates_token_count,
                total_tokens=usage.total_token_count
            )

            # ── Parse JSON ──
            raw_text = response.text
            cleaned  = clean_json(raw_text)
            parsed   = json.loads(cleaned)

            # ── Validate ──
            is_valid, error_msg = validate_response(parsed)
            if not is_valid:
                raise HTTPException(
                    status_code=500,
                    detail=f"Schema validation failed: {error_msg}"
                )

            return ExtractResponse(**parsed)

        except Exception as e:
            error_str = str(e)

            # ── If quota exceeded, try next key ──
            if "429" in error_str or "quota" in error_str.lower():
                print(f"[KEY] Key {key_index + 1} quota exceeded, switching to next key...")
                last_error = error_str
                continue  # try next key

            # ── If leaked key, try next key ──
            elif "403" in error_str or "leaked" in error_str.lower():
                print(f"[KEY] Key {key_index + 1} is blocked/leaked, switching to next key...")
                last_error = error_str
                continue  # try next key

            # ── Any other error, raise immediately ──
            else:
                raise HTTPException(status_code=500, detail=error_str)

    # ── All keys exhausted ──
    raise HTTPException(
        status_code=429,
        detail=f"All {len(API_KEYS)} API keys have exceeded their quota. Add more keys to .env"
    )


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "day": 2,
        "model": "gemini-2.5-flash",
        "total_keys": len(API_KEYS),
        "current_key": current_key_index + 1
    }