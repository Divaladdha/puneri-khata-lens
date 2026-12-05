# 📒 Puneri Khata-Lens
**AI-Powered Digital Bookkeeping for Local Businesses**

Puneri Khata-Lens is a multimodal AI bookkeeping assistant built for Pune’s local businesses—including kirana stores, tapris, tiffin services, and small retailers. Instead of forcing shopkeepers to abandon their traditional handwritten *udhaar* notebooks or manually type every transaction, Khata-Lens turns everyday photos, paper bills, and WhatsApp order screenshots into structured digital ledgers using **Google Gemini**.

---

## ✨ Key Features

- **📸 Smart Khata Digitisation:** Upload a photo of a handwritten credit notebook (in English, Hindi, or Marathi). Gemini extracts customer names, amounts, dates, and Paid/Pending status into clean JSON ledger entries.
- **🧾 Bill & Order Intelligence:** Processes supplier bills and WhatsApp order screenshots using the same multimodal pipeline.
- **✏️ Human-in-the-Loop Verification:** Shopkeepers can review and edit AI-extracted entries in an interactive table before saving them to the ledger.
- **💬 Multilingual AI Payment Assistant:** Generates polite, culturally natural payment reminders in **Marathi, Hindi, and English**, complete with a formatted **UPI payment link** and 1-click **WhatsApp (`wa.me`)** redirect.
- **📊 Business Insights Dashboard:** Real-time overview of Total Udhaar, Paid amounts, Pending dues, and recent transactions.

---

## 🛠️ Tech Stack

- **AI Engine:** Google Gemini API (`gemini-2.5-flash` via `google-genai` Python SDK with Pydantic Structured Outputs)
- **Backend:** Python, FastAPI, Uvicorn
- **Frontend:** HTML5, Tailwind CSS, JavaScript *(update if using React or Streamlit)*
- **Storage:** JSON (`ledger.json`) / SQLite
- **Deployment / Cloud:** Google Cloud Platform (GCP) / Localhost

---

## 🏗️ Project Architecture

```text
[Shopkeeper Uploads Khata Photo / Screenshot]
                     │
                     ▼
        [Frontend Web Dashboard]
                     │  POST /scan-khata
                     ▼
          [FastAPI Backend] ──► [ai_engine.py (Gemini 2.5 Flash)]
                     │                        │
                     │◄── Structured JSON ────┘
                     ▼
   [Editable Verification Table in UI]
                     │  POST /ledger
                     ▼
           [ledger.json / SQLite]
                     │
                     ▼
   [1-Click Marathi/Hindi/English Reminder + UPI + WhatsApp]

