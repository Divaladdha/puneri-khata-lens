import logging
import os
from typing import Any, Literal, Optional

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field, ValidationError

# Load environment variables from .env file into os.environ
load_dotenv()

logger = logging.getLogger(__name__)

# Current recommended general-purpose multimodal model (supports images + structured JSON)
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-4-hydrogen")

ALLOWED_IMAGE_MIME_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "image/heic",
    "image/heif",
}

SUPPORTED_LANGUAGES = {
    "marathi": "Marathi (मराठी)",
    "mr": "Marathi (मराठी)",
    "hindi": "Hindi (हिन्दी)",
    "hi": "Hindi (हिन्दी)",
    "english": "English",
    "en": "English",
}


class GeminiServiceError(Exception):
    """Custom exception raised when Gemini API calls or response parsing fail."""


# ---------------------------------------------------------------------------
# Structured Output Schema for Khata Entries
# ---------------------------------------------------------------------------
# Note: Do NOT add `= None` default values to Optional fields here.
# The Gemini structured output schema converter expects fields without defaults
# and uses Optional[...] to allow `null` when a field is unreadable.
class KhataEntry(BaseModel):
    customer_name: Optional[str] = Field(
        description=(
            "Name of the customer written in the khata entry. "
            "Set to null if missing, cropped, or unreadable."
        )
    )
    amount: Optional[float] = Field(
        description=(
            "Transaction amount in INR as a plain number (no currency symbols). "
            "Set to null if missing, ambiguous, or unreadable."
        )
    )
    date: Optional[str] = Field(
        description=(
            "Transaction date in YYYY-MM-DD format if clearly readable, or the exact "
            "written date string if year/month is partial. Set to null if missing or unreadable."
        )
    )
    transaction_type: Optional[Literal["credit_given", "payment_received"]] = Field(
        description=(
            "'credit_given' if goods/money were given on udhar/credit (e.g., उधार, नावे, बाकी, debit). "
            "'payment_received' if the customer paid money back (e.g., जमा, paid, received). "
            "Set to null if unclear or unreadable."
        )
    )
    description: Optional[str] = Field(
        description=(
            "Short summary of items purchased or payment notes (can be English, Marathi, or Hindi). "
            "Set to null if no description is written or if it is unreadable."
        )
    )


# Cached SDK client instance
_client: Optional[genai.Client] = None


def _get_client() -> genai.Client:
    """Initializes and returns a cached Google Gen AI client using .env credentials."""
    global _client
    if _client is not None:
        return _client

    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise GeminiServiceError(
            "Missing API key. Please set GEMINI_API_KEY in your .env file."
        )

    _client = genai.Client(api_key=api_key)
    return _client


def scan_khata_image(image_bytes: bytes, mime_type: str) -> dict[str, Any]:
    """
    Sends a handwritten khata (ledger) image to Gemini and extracts structured fields.

    Args:
        image_bytes: Raw bytes of the uploaded image.
        mime_type: Image MIME type (e.g., 'image/jpeg', 'image/png').

    Returns:
        A JSON-serializable dict with keys:
        customer_name, amount, date, transaction_type, description.
        Any unreadable or missing field is returned as None (JSON null).

    Raises:
        ValueError: If image_bytes is empty or mime_type is unsupported.
        GeminiServiceError: If the Gemini API fails or returns invalid data.
    """
    if not image_bytes:
        raise ValueError("image_bytes cannot be empty.")

    normalized_mime = mime_type.strip().lower()
    if normalized_mime == "image/jpg":
        normalized_mime = "image/jpeg"

    if normalized_mime not in ALLOWED_IMAGE_MIME_TYPES:
        raise ValueError(
            f"Unsupported mime_type '{mime_type}'. "
            f"Allowed types: {', '.join(sorted(ALLOWED_IMAGE_MIME_TYPES))}"
        )

    client = _get_client()

    system_instruction = (
        "You are an accurate bookkeeping OCR assistant for small businesses in Pune, India. "
        "Your job is to read handwritten khata (ledger) entries, which may be written in "
        "English, Marathi (Devanagari), Hindi, or Hinglish/Marathinglish.\n\n"
        "STRICT RULES:\n"
        "1. NEVER guess, assume, or invent information that is blurry, smudged, cut off, or missing.\n"
        "2. If any field cannot be read with high confidence, you MUST return null for that field.\n"
        "3. Do not convert or guess an unclear digit in an amount—if digits are illegible, return null.\n"
        "4. For transaction_type, look for cues like 'उधार'/'नावे'/'बाकी'/'udhar' -> 'credit_given', "
        "or 'जमा'/'jama'/'paid'/'received' -> 'payment_received'. If no cue is visible, return null."
    )

    user_prompt = (
        "Extract the handwritten khata entry from this image into the required JSON schema. "
        "Return null for any unreadable or missing field."
    )

    try:
        response = client.models.generate_content(
            model=DEFAULT_MODEL,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=normalized_mime),
                user_prompt,
            ],
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.0,  # Low randomness to prevent hallucination
                response_mime_type="application/json",
                response_schema=KhataEntry,
            ),
        )
    except errors.APIError as exc:
        logger.error("Gemini API error during khata scan (status=%s): %s", exc.code, exc.message)
        if exc.code == 429:
            raise GeminiServiceError("Gemini rate limit reached. Please try again shortly.") from exc
        if exc.code in (401, 403):
            raise GeminiServiceError("Invalid or unauthorized Gemini API key.") from exc
        raise GeminiServiceError(f"Gemini API request failed: {exc.message}") from exc
    except Exception as exc:
        logger.exception("Unexpected error calling Gemini API during khata scan.")
        raise GeminiServiceError(f"Failed to scan khata image: {exc}") from exc

    # Parse structured response into our Pydantic model
    try:
        if response.parsed is not None and isinstance(response.parsed, KhataEntry):
            return response.parsed.model_dump()

        if not response.text:
            raise GeminiServiceError(
                "Gemini returned an empty response (the image may have been blocked or unreadable)."
            )

        parsed_entry = KhataEntry.model_validate_json(response.text)
        return parsed_entry.model_dump()
    except ValidationError as exc:
        logger.error("Structured output validation failed: %s", exc)
        raise GeminiServiceError("AI response did not match the expected khata JSON format.") from exc


def generate_reminder(name: str, amount: float, language: str = "marathi") -> str:
    """
    Generates a polite payment reminder message in Marathi, Hindi, or English.

    Args:
        name: Customer's name.
        amount: Pending amount in INR (must be > 0).
        language: 'marathi' (or 'mr'), 'hindi' (or 'hi'), or 'english' (or 'en').

    Returns:
        A ready-to-send reminder message string suitable for WhatsApp/SMS.

    Raises:
        ValueError: If name is empty, amount <= 0, or language is unsupported.
        GeminiServiceError: If the Gemini API fails or returns an empty message.
    """
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Customer name cannot be empty.")

    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")

    lang_key = language.strip().lower()
    if lang_key not in SUPPORTED_LANGUAGES:
        raise ValueError(
            f"Unsupported language '{language}'. Supported options: marathi, hindi, english."
        )

    target_language = SUPPORTED_LANGUAGES[lang_key]
    formatted_amount = f"{amount:,.2f}".rstrip("0").rstrip(".")

    client = _get_client()

    system_instruction = (
        "You write polite, warm, and respectful payment reminder messages for small "
        "local businesses in Pune, India (to be sent via WhatsApp or SMS). "
        "Keep messages short (2-3 sentences), courteous, and culturally natural. "
        "Never sound rude or threatening."
    )

    prompt = (
        f"Write a single polite payment reminder message in {target_language}.\n"
        f"- Customer Name: {clean_name}\n"
        f"- Pending Amount: ₹{formatted_amount}\n\n"
        "Requirements:\n"
        "1. Greet the customer respectfully (e.g., 'नमस्कार' in Marathi, 'नमस्ते' in Hindi, 'Hello' in English).\n"
        "2. Mention the exact name and amount (₹" + formatted_amount + ").\n"
        "3. Request payment at their convenience.\n"
        "4. Output ONLY the message text—no quotes, no explanations, no placeholders like [Shop Name]."
    )

    try:
        response = client.models.generate_content(
            model=DEFAULT_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.4,
            ),
        )
    except errors.APIError as exc:
        logger.error("Gemini API error during reminder generation (status=%s): %s", exc.code, exc.message)
        if exc.code == 429:
            raise GeminiServiceError("Gemini rate limit reached. Please try again shortly.") from exc
        raise GeminiServiceError(f"Gemini API request failed: {exc.message}") from exc
    except Exception as exc:
        logger.exception("Unexpected error calling Gemini API during reminder generation.")
        raise GeminiServiceError(f"Failed to generate reminder: {exc}") from exc

    if not response.text or not response.text.strip():
        raise GeminiServiceError("Gemini returned an empty reminder message.")

    return response.text.strip()