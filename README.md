# Sahulat AI — Smart Booking Assistant

## Overview
An end-to-end AI Booking Assistant for **Sahulat** (Agentic AI Track — Option B). Users select a service, area in Karachi, and date via calendar; the agent queries real CSV availability, generates a grounded summary using Gemini (`gemini-3.5-flash-lite`), sends an HTML booking receipt via Gmail SMTP, and logs bookings in `history.csv`.

## Setup & Run
1. Install dependencies:
   `pip install -r requirements.txt`
2. Add `GEMINI_API_KEY`, `SENDER_EMAIL`, and `SENDER_APP_PASSWORD` in `.env`.
3. Run the app:
   `streamlit run front.py`

## Test Cases
- **TC-1 (Valid Search & Booking):** Selected `AC Repair`, Area `DHA`, Date `2026-12-06` -> Retrieved real CSV slots, booked slot, received HTML receipt on Gmail, and logged in `history.csv`.
- **TC-2 (No Available Slots):** Selected unavailable area/date -> Politely reported no free slots without hallucinating.
- **TC-3 (Empty Input / Error Handling):** Submitted empty area -> Displayed clean warning without crashing.

## AI Tools Disclosure
- **LLM Model:** Google Gemini (`gemini-3.5-flash-lite`) for natural-language slot summaries.
- **Coding Assistant:** Google Gemini was used for code structuring, debugging, and documentation assistance.