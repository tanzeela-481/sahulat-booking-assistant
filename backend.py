import os
import smtplib
from email.mime.text import MIMEText
import pandas as pd
from dotenv import load_dotenv
from google import genai

load_dotenv()

def get_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    return genai.Client(api_key=api_key)

# TOOL: Search matching providers and slots from CSV files
def search_slots_tool(service_name, area, date_str):
    try:
        services = pd.read_csv("services.csv")
        providers = pd.read_csv("providers.csv")
        availability = pd.read_csv("provider_availability.csv")

        srv = services[services["service_name"] == service_name]
        if srv.empty:
            return pd.DataFrame(), "Service not found."
        srv_id = srv.iloc[0]["service_id"]

        prov = providers[
            (providers["service_id"] == srv_id) &
            (providers["areas_served"].str.contains(area, case=False, na=False))
        ]
        if prov.empty:
            return pd.DataFrame(), "No providers found in this area."

        merged = pd.merge(prov, availability, on="provider_id")
        slots = merged[merged["date"] == date_str]
        if slots.empty:
            return pd.DataFrame(), "No free slots available on this date."

        top_slots = slots[["provider_id", "provider_name", "date", "slot", "rating_avg"]].head(5)
        return top_slots, top_slots.to_string(index=False)
    except Exception:
        return pd.DataFrame(), "Some issues found while reading service records."


# LLM AGENT: Generate natural reply from tool output
def get_agent_reply(service_name, area, date_str):
    try:
        slots_df, tool_text = search_slots_tool(service_name, area, date_str)
        client = get_client()
        if not client:
            return slots_df, tool_text, "Some issues found with AI configuration. Please try again later."

        prompt = f"""
        You are Sahulat Booking Assistant.
        User is looking for {service_name} in {area} on {date_str}.
        CSV Tool Output:
        {tool_text}
        Give a short, helpful summary based ONLY on the data above.
        """
        res = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )
        return slots_df, tool_text, res.text
    except Exception:
        return pd.DataFrame(), "Unavailable", "Some issues found while checking availability. Please try again."


# HELPER: Send clean HTML booking confirmation email via Gmail SMTP
def send_booking_email(to_email, service_name, area, slot_info):
    sender = os.getenv("SENDER_EMAIL")
    password = os.getenv("SENDER_APP_PASSWORD")
    booking_ref = f"SHL-{slot_info['provider_id']}-{slot_info['slot'].replace(':', '')}"

    html_body = f"""
    <!DOCTYPE html>
    <html>
      <body style="margin: 0; padding: 24px; background-color: #f1f5f9; font-family: 'Segoe UI', Arial, sans-serif;">
        <div style="max-width: 540px; margin: auto; background: #ffffff; border-radius: 12px; overflow: hidden; border: 1px solid #e2e8f0;">
          
          <div style="background: linear-gradient(135deg, #0f766e, #14b8a6); color: #ffffff; padding: 24px; text-align: center;">
            <span style="background: rgba(255,255,255,0.2); padding: 4px 12px; border-radius: 20px; font-size: 12px; letter-spacing: 1px;">BOOKING CONFIRMED</span>
            <h2 style="margin: 10px 0 4px; font-size: 22px;">Sahulat Service Receipt</h2>
            <p style="margin: 0; font-size: 13px; opacity: 0.9;">Booking Reference: <strong>{booking_ref}</strong></p>
          </div>

          <div style="padding: 24px; color: #1e293b;">
            <p style="margin-top: 0; font-size: 15px;">Assalam-o-Alaikum,</p>
            <p style="font-size: 14px; color: #475569; line-height: 1.6;">
              Your home service appointment has been successfully scheduled. Please review your booking summary below:
            </p>

            <table style="width: 100%; border-collapse: collapse; margin: 18px 0; font-size: 14px;">
              <tr style="background-color: #f8fafc;">
                <td style="padding: 12px; border: 1px solid #e2e8f0; color: #64748b; width: 38%;">Service</td>
                <td style="padding: 12px; border: 1px solid #e2e8f0; font-weight: 600;">{service_name}</td>
              </tr>
              <tr>
                <td style="padding: 12px; border: 1px solid #e2e8f0; color: #64748b;">Assigned Provider</td>
                <td style="padding: 12px; border: 1px solid #e2e8f0; font-weight: 600;">{slot_info['provider_name']} ({slot_info['provider_id']})</td>
              </tr>
              <tr style="background-color: #f8fafc;">
                <td style="padding: 12px; border: 1px solid #e2e8f0; color: #64748b;">Service Area</td>
                <td style="padding: 12px; border: 1px solid #e2e8f0;">{area}</td>
              </tr>
              <tr>
                <td style="padding: 12px; border: 1px solid #e2e8f0; color: #64748b;">Date &amp; Time Slot</td>
                <td style="padding: 12px; border: 1px solid #e2e8f0; color: #0f766e; font-weight: 700;">{slot_info['date']} at {slot_info['slot']}</td>
              </tr>
              <tr style="background-color: #f8fafc;">
                <td style="padding: 12px; border: 1px solid #e2e8f0; color: #64748b;">Provider Rating</td>
                <td style="padding: 12px; border: 1px solid #e2e8f0;">&#11088; {slot_info['rating_avg']} / 5.0</td>
              </tr>
            </table>

            <div style="background-color: #f0fdfa; border-left: 4px solid #0d9488; padding: 12px 14px; font-size: 13px; color: #115e59; border-radius: 4px;">
              Our verified Sahulat professional will reach your location on time. Keep this email for reference.
            </div>
          </div>

          <div style="background-color: #f8fafc; padding: 14px 24px; text-align: center; font-size: 12px; color: #94a3b8; border-top: 1px solid #e2e8f0;">
            Sahulat Super App • Karachi Household Services
          </div>
        </div>
      </body>
    </html>
    """

    try:
        if not sender or not password:
            return False, "Booking saved, but some issues found sending confirmation email."

        msg = MIMEText(html_body, "html")
        msg["Subject"] = f"Sahulat Booking Confirmed [{booking_ref}] - {service_name}"
        msg["From"] = sender
        msg["To"] = to_email

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, password)
            server.send_message(msg)
        return True, "Booking confirmed & receipt sent to your Gmail!"
    except Exception:
        return False, "Booking saved, but some issues found sending the email."