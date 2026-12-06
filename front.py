import os
import datetime
import pandas as pd
import streamlit as st
from backend import get_agent_reply, send_booking_email

st.set_page_config(page_title="Sahulat AI Booking Assistant", page_icon="🛠️")
st.title("Sahulat AI — Smart Booking Assistant")

if "slots_df" not in st.session_state:
    st.session_state.slots_df = pd.DataFrame()
if "tool_text" not in st.session_state:
    st.session_state.tool_text = ""
if "bot_reply" not in st.session_state:
    st.session_state.bot_reply = ""
if "selected_slot" not in st.session_state:
    st.session_state.selected_slot = None

# 1. Load services safely
try:
    services_df = pd.read_csv("services.csv")
    service_options = services_df["service_name"].tolist()
except Exception:
    service_options = ["AC Repair", "Electrician", "Plumber"]

# 2. Search Inputs
service = st.selectbox("Select Service:", service_options)
area = st.text_input("Enter Area (e.g., DHA, Clifton, Gulshan-e-Iqbal):")
picked_date = st.date_input("Select Date from Calendar:", value=datetime.date(2026, 12, 6))

if st.button("Search Available Slots"):
    if not area.strip():
        st.warning("Please enter an area name to search.")
    else:
        try:
            date_str = picked_date.strftime("%Y-%m-%d")
            slots_df, tool_text, reply = get_agent_reply(service, area.strip(), date_str)
            st.session_state.slots_df = slots_df
            st.session_state.tool_text = tool_text
            st.session_state.bot_reply = reply
            st.session_state.selected_slot = None
        except Exception:
            st.warning("Some issues found while searching. Please try again.")

# 3. Display Search Results & "Book Now" Buttons
if st.session_state.bot_reply:
    st.subheader("Assistant Summary")
    st.success(st.session_state.bot_reply)

    with st.expander("View Raw Tool Output (CSV Lookup Evidence)"):
        st.code(st.session_state.tool_text)

    if not st.session_state.slots_df.empty:
        st.subheader("Available Providers — Click 'Book Now'")
        for idx, row in st.session_state.slots_df.iterrows():
            col1, col2 = st.columns([4, 1])
            with col1:
                st.write(f"**{row['provider_name']}** (ID: {row['provider_id']}) | ⭐ {row['rating_avg']} | 📅 {row['date']} at ⏰ **{row['slot']}**")
            with col2:
                if st.button("Book Now", key=f"book_{idx}"):
                    st.session_state.selected_slot = row.to_dict()

# 4. Booking Confirmation & HTML Email Trigger (Including Auto-Limit)
if st.session_state.selected_slot is not None:
    slot = st.session_state.selected_slot
    st.divider()
    st.subheader(f"Confirm Booking with {slot['provider_name']} ({slot['date']} at {slot['slot']})")
    user_gmail = st.text_input("Enter Your Gmail to Confirm Booking:", placeholder="example@gmail.com")

    if st.button("Confirm & Send Gmail"):
        if not user_gmail.strip() or "@" not in user_gmail:
            st.warning("Please enter a valid Gmail address.")
        else:
            try:
                sent_ok, status_msg = send_booking_email(user_gmail.strip(), service, area.strip(), slot)
                if sent_ok:
                    st.success(f"{status_msg} ({user_gmail.strip()})")
                else:
                    st.warning(status_msg)

                history_row = pd.DataFrame([{
                    "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "service": service,
                    "area": area.strip(),
                    "provider": slot["provider_name"],
                    "date": slot["date"],
                    "slot": slot["slot"],
                    "gmail": user_gmail.strip(),
                    "status": "Booked"
                }])

                # Auto-limit: Sirf latest 10 bookings rakhega, extra purani delete ho jayegi
                if os.path.exists("history.csv"):
                    try:
                        old_df = pd.read_csv("history.csv", on_bad_lines="skip")
                        updated_df = pd.concat([old_df, history_row], ignore_index=True).tail(10)
                    except Exception:
                        updated_df = history_row
                else:
                    updated_df = history_row

                updated_df.to_csv("history.csv", index=False)
                st.session_state.selected_slot = None
            except Exception:
                st.warning("Some issues found while confirming your booking. Please try again.")

# 5. Stored History Table + Clear Button
st.divider()
st.subheader("Booking & Search History (Latest 10)")
if os.path.exists("history.csv"):
    try:
        st.dataframe(pd.read_csv("history.csv", on_bad_lines="skip"), use_container_width=True)
        if st.button("Clear History"):
            os.remove("history.csv")
            st.rerun()
    except Exception:
        st.info("Some issues found loading history records.")