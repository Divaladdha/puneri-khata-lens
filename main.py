import json
import re
import uuid
from datetime import date, datetime
from pathlib import Path
from typing import Any, Literal, Optional
from urllib.parse import quote, urlencode

from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

# Import your AI helper functions from gemini_service.py
from gemini_services import generate_reminder, scan_khata_image

# -------------------------------------------------------------------
# 1. App Setup & CORS Configuration
# -------------------------------------------------------------------
app = FastAPI(
    title="Puneri Khata-Lens API",
    description="Backend API for scanning khata books, managing ledger entries, generating reminders, and creating UPI links.",
    version="1.0.0",
)

# CORS allows your frontend (e.g., React, HTML/JS, Vite) to talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace "*" with your frontend URL (e.g., ["http://localhost:5173"])
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Path to the JSON file used as our simple database
LEDGER_FILE = Path("ledger.json")

# Allowed image formats and max upload size (10 MB)
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


# -------------------------------------------------------------------
# 2. Helper Functions for ledger.json Storage
# -------------------------------------------------------------------
def load_ledger() -> list[dict[str, Any]]:
    """Read all ledger entries from ledger.json safely."""
    if not LEDGER_FILE.exists():
        # Create an empty JSON array file on first run
        LEDGER_FILE.write_text("[]", encoding="utf-8")
        return []

    try:
        content = LEDGER_FILE.read_text(encoding="utf-8").strip()
        if not content:
            return []
        data = json.loads(content)
        if not isinstance(data, list):
            raise ValueError("ledger.json must contain a JSON list.")
        return data
    except (json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to read ledger.json: {exc}",
        )


def save_ledger(entries: list[dict[str, Any]]) -> None:
    """Write all ledger entries back to ledger.json."""
    try:
        # ensure_ascii=False preserves Marathi/Hindi Devanagari text cleanly
        LEDGER_FILE.write_text(
            json.dumps(entries, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save to ledger.json: {exc}",
        )


# -------------------------------------------------------------------
# 3. Pydantic Models (Input Validation)
# -------------------------------------------------------------------
class LedgerEntryCreate(BaseModel):
    customer_name: str = Field(..., min_length=1, max_length=100, description="Customer's full name")
    phone: Optional[str] = Field(None, description="Optional 10-digit Indian mobile number")
    amount: float = Field(..., gt=0, description="Amount in INR (must be greater than 0)")
    transaction_type: Literal["udhar", "jama"] = Field(
        default="udhar",
        description="'udhar' (credit given / customer owes you) or 'jama' (payment received)",
    )
    note: Optional[str] = Field(default="", max_length=250, description="Items bought or extra note")
    entry_date: Optional[str] = Field(
        default=None,
        description="Date in YYYY-MM-DD format (defaults to today)",
    )

    @field_validator("customer_name")
    @classmethod
    def clean_customer_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("customer_name cannot be blank.")
        return cleaned

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: Optional[str]) -> Optional[str]:
        if value is None or value.strip() == "":
            return None
        cleaned = value.strip()
        if not re.fullmatch(r"[6-9]\d{9}", cleaned):
            raise ValueError("phone must be a valid 10-digit Indian mobile number.")
        return cleaned

    @field_validator("entry_date")
    @classmethod
    def validate_entry_date(cls, value: Optional[str]) -> str:
        if value is None or value.strip() == "":
            return date.today().isoformat()
        try:
            # Verify valid YYYY-MM-DD format
            datetime.strptime(value.strip(), "%Y-%m-%d")
            return value.strip()
        except ValueError:
            raise ValueError("entry_date must be in YYYY-MM-DD format.")


class ReminderRequest(BaseModel):
    customer_name: str = Field(..., min_length=1, max_length=100)
    amount: float = Field(..., gt=0, description="Pending amount in INR")
    language: str = Field(default="puneri", min_length=2, max_length=30)
    tone: str = Field(default="polite", min_length=2, max_length=30)

    @field_validator("customer_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("customer_name cannot be blank.")
        return cleaned


class UPILinkRequest(BaseModel):
    upi_id: str = Field(..., description="Merchant UPI ID, e.g., shopkeeper@okicici")
    payee_name: str = Field(..., min_length=1, max_length=100, description="Shop or merchant name")
    amount: float = Field(..., gt=0, description="Amount to collect in INR")
    note: str = Field(default="Khata Payment", max_length=100, description="Payment remark")

    @field_validator("upi_id")
    @classmethod
    def validate_upi_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not re.fullmatch(r"[\w.\-]+@[\w.\-]+", cleaned):
            raise ValueError("Invalid UPI ID format. Example: name@bank")
        return cleaned

    @field_validator("payee_name")
    @classmethod
    def clean_payee_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("payee_name cannot be blank.")
        return cleaned


# -------------------------------------------------------------------
# 4. API Routes / Endpoints
# -------------------------------------------------------------------
@app.get("/")
def health_check():
    """Simple endpoint to verify the server is running."""
    return {"status": "ok", "app": "Puneri Khata-Lens"}


@app.get("/ledger")
def get_ledger():
    """Return all saved ledger entries and a quick summary."""
    entries = load_ledger()
    total_udhar = sum(e["amount"] for e in entries if e.get("transaction_type") == "udhar")
    total_jama = sum(e["amount"] for e in entries if e.get("transaction_type") == "jama")

    return {
        "count": len(entries),
        "total_udhar": round(total_udhar, 2),
        "total_jama": round(total_jama, 2),
        "net_pending": round(total_udhar - total_jama, 2),
        "entries": entries,
    }


@app.post("/ledger", status_code=status.HTTP_201_CREATED)
def add_ledger_entry(entry: LedgerEntryCreate):
    """
    Save a verified ledger entry to ledger.json.
    Call this ONLY after the user reviews/confirms AI-scanned data or enters it manually.
    """
    entries = load_ledger()

    new_entry = {
        "id": str(uuid.uuid4()),
        "customer_name": entry.customer_name,
        "phone": entry.phone,
        "amount": round(entry.amount, 2),
        "transaction_type": entry.transaction_type,
        "note": entry.note or "",
        "entry_date": entry.entry_date,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }

    entries.append(new_entry)
    save_ledger(entries)

    return {
        "message": "Ledger entry saved successfully.",
        "entry": new_entry,
    }


@app.post("/scan-khata")
async def scan_khata(file: UploadFile = File(...)):
    """
    Accept an uploaded khata image, send it to Gemini for extraction,
    and return the extracted entries for USER VERIFICATION.
    IMPORTANT: Nothing is saved to ledger.json here.
    """
    # 1. Validate file type
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Please upload a JPG, PNG, or WEBP image.",
        )

    # 2. Read image bytes and validate size
    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )

    if len(image_bytes) > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Image is too large. Maximum allowed size is 10 MB.",
        )

    # 3. Call Gemini service (without saving to ledger.json)
    try:
        extracted_data = scan_khata_image(image_bytes=image_bytes, mime_type=file.content_type)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI image scanning failed: {exc}",
        )

    return {
        "message": "Khata scanned successfully. Please review and verify before saving.",
        "saved": False,
        "filename": file.filename,
        "extracted_entries": extracted_data,
    }


@app.post("/generate-reminder")
def create_reminder(payload: ReminderRequest):
    """Generate a personalized payment reminder message using Gemini."""
    try:
        reminder_text = generate_reminder(
            customer_name=payload.customer_name,
            amount=payload.amount,
            language=payload.language,
            tone=payload.tone,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to generate reminder: {exc}",
        )

    return {
        "customer_name": payload.customer_name,
        "amount": round(payload.amount, 2),
        "language": payload.language,
        "reminder": reminder_text,
    }


@app.post("/upi-link")
def create_upi_link(payload: UPILinkRequest):
    """Generate a standard Indian UPI payment deep link."""
    params = {
        "pa": payload.upi_id,              # Payee VPA (UPI ID)
        "pn": payload.payee_name,          # Payee Name
        "am": f"{payload.amount:.2f}",     # Amount formatted to 2 decimal places
        "cu": "INR",                       # Currency
        "tn": payload.note,                # Transaction Note
    }

    # quote_via=quote encodes spaces as %20 instead of +, which UPI apps prefer
    query_string = urlencode(params, quote_via=quote)
    upi_url = f"upi://pay?{query_string}"

    return {
        "upi_link": upi_url,
        "amount": round(payload.amount, 2),
        "payee_name": payload.payee_name,
        "upi_id": payload.upi_id,
    }