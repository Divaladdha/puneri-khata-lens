import os
from typing import List, Literal
from pydantic import BaseModel
from google import genai
from google.genai import types
from PIL import Image
import io

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

# 1. Define exact JSON schema for Khata extraction
class KhataEntry(BaseModel):
    customer_name: str
    amount: float
    date: str  # YYYY-MM-DD or "Unknown"
    status: Literal["Pending", "Paid"]

class KhataResponse(BaseModel):
    entries: List[KhataEntry]

def scan_khata_image(image_bytes: bytes) -> dict:
    """Takes raw image bytes and returns structured ledger entries."""
    image = Image.open(io.BytesIO(image_bytes))
    
    prompt = """
    You are an expert Indian bookkeeping assistant for a Pune local shop.
    Analyze this handwritten khata (credit notebook), bill, or WhatsApp order screenshot.
    Extract all customer transactions.
    - Translate Marathi/Hindi names into clean English script (e.g., 'रमेश' -> 'Ramesh').
    - If a line is crossed out or marked 'paid'/'जमा', set status to 'Paid'; otherwise 'Pending'.
    - If the date is missing, use '2026-12-05'.
    - Extract only numeric values for amount.
    """
    
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[image, prompt],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=KhataResponse,
            temperature=0.1, # Low temperature for factual accuracy
        ),
    )
    return response.parsed.model_dump()

def generate_payment_reminder(
    customer_name: str, 
    amount: float, 
    language: str = "Marathi", 
    shop_name: str = "Puneri Kirana"
) -> str:
    """Generates a polite, culturally natural payment reminder."""
    prompt = f"""
    Write a short, polite, friendly WhatsApp payment reminder from a local Pune shopkeeper ({shop_name}) 
    to a regular customer named {customer_name} for a pending udhaar balance of ₹{amount}.
    Language: {language} (use natural local tone—e.g., respectful Marathi like 'नमस्कार ... जी').
    Keep it under 30 words. Do NOT include a UPI link in the text (we will append it separately).
    """
    
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return response.text.strip()

# Quick local test before handing off to Person 2
if __name__ == "__main__":
    print(generate_payment_reminder("Ramesh Kulkarni", 450, "Marathi"))
    # Uncomment below once you have a test photo:
    # with open("sample_khata.jpg", "rb") as f:
    #     print(scan_khata_image(f.read()))