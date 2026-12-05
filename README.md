<<<<<<< HEAD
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
=======
# puneri-khata-lens


**AI-Powered Digital Bookkeeping for Local Businesses**

Puneri Khata-Lens is a multimodal AI bookkeeping assistant built for Pune’s local businesses, including kirana stores, tapris, tiffin services, and small retailers. It helps shopkeepers digitise traditional records using Google Gemini.

---

## Overview

Many small shopkeepers still rely on handwritten udhaar notebooks, paper bills, and scattered WhatsApp orders. Tracking pending payments and managing daily records manually is difficult and time-consuming.

Puneri Khata-Lens turns everyday photos, screenshots, and voice notes into organised digital records without forcing shopkeepers to change how they work.

---

## Key Features

* **Smart Khata Digitisation:** Upload a photo of a handwritten credit notebook to extract customer names, amounts, and dates into a digital ledger.
* **Bill and Order Intelligence:** Convert paper supplier bills, WhatsApp order screenshots, and voice notes into structured business records.
* **AI Payment Assistant:** Identify pending payments and generate polite reminders in Marathi, Hindi, and English with UPI payment details.
* **Business Insights:** View total outstanding credit, recorded transactions, and daily activity on a simple dashboard.
* **Review Before Saving:** Verify and edit all AI-extracted entries before saving them to the ledger.

---

## How It Works

1. **Upload:** Capture a photo of a khata page, upload a bill or screenshot, or record a voice note.
2. **Extract:** Google Gemini processes the input and extracts structured transaction details.
3. **Verify:** The shopkeeper reviews and confirms the extracted information.
4. **Track:** Monitor pending balances and send payment reminders directly from the dashboard.

---

## Tech Stack

* **AI Engine:** Google Gemini
* **Frontend:** [Frontend Technology]
* **Backend:** [Backend Technology]
* **Database:** [Database Technology]
* **Deployment:** [Cloud Platform]

---

## Why It Matters

Small businesses do not need complicated accounting software or manual data entry. By working directly with existing notebooks, bills, and voice notes, Puneri Khata-Lens saves time, reduces missed entries, and helps shopkeepers track payments clearly.

---

## Future Scope

* Inventory management and low-stock alerts
* Automated financial reports
* Supplier payment tracking
* WhatsApp Business integration

---

*Puneri Khata-Lens: Turning traditional khatas into intelligent digital business assistants.*

>>>>>>> 8c6e7e412e442f503d50474c595e3cdfdafd646c

