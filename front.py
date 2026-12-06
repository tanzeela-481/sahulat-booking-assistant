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

                # Auto-limit: Sirf latest 10 bookings rakhega, extra purani delete ho jayengi
                if os.path.exists("history.csv"):
                    old_df = pd.read_csv("history.csv", on_bad_lines="skip")
                    updated_df = pd.concat([old_df, history_row], ignore_index=True).tail(10)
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
        st.dataframe(pd.read_csv("history.csv", on_bad_lines="skip"), width="stretch")
        if st.button("Clear History"):
            os.remove("history.csv")
            st.rerun()
    except Exception:
        st.info("Some issues found loading history records.")