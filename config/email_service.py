# config/email_service.py
# Production Email Dispatcher for OTPs and notifications via SMTP (Gmail, Sendgrid, SES, custom SMTP).

from __future__ import annotations

import os
import smtplib
import asyncio
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict, Any

from config.logger import logger

# Configuration from environment
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", SMTP_USER)
SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "Gujarat Exam Practice Portal")

def _send_smtp_sync(to_email: str, subject: str, html_content: str, text_content: str) -> bool:
    """Synchronous SMTP email delivery."""
    if not SMTP_USER or not SMTP_PASS:
        logger.warning(
            f"[EmailService] SMTP credentials not configured in .env (SMTP_USER / SMTP_PASS). "
            f"Email to {to_email} was not sent via network. To send real emails, add SMTP_USER & SMTP_PASS in .env."
        )
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{SMTP_FROM_NAME} <{SMTP_FROM_EMAIL or SMTP_USER}>"
        msg["To"] = to_email

        part1 = MIMEText(text_content, "plain", "utf-8")
        part2 = MIMEText(html_content, "html", "utf-8")

        msg.attach(part1)
        msg.attach(part2)

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.ehlo()
            if SMTP_PORT in (587, 25):
                server.starttls()
                server.ehlo()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_FROM_EMAIL or SMTP_USER, [to_email], msg.as_string())

        logger.info(f"[EmailService] Real email successfully sent to {to_email}")
        return True
    except Exception as e:
        logger.error(f"[EmailService] Failed to send email to {to_email}: {e}")
        return False

async def send_otp_email(to_email: str, otp_code: str, candidate_name: Optional[str] = None) -> bool:
    """
    Asynchronously sends a formatted 6-digit password reset OTP email to candidate.
    """
    subject = f"🔐 {otp_code} is your Gujarat Exam Practice Reset Code"
    name = candidate_name or "Candidate"

    text_body = f"""Hello {name},

You requested a password reset for your Gujarat Exam Practice Portal account.

Your 6-Digit Password Reset OTP is: {otp_code}

This OTP is valid for 15 minutes. Please enter this code on the password reset page.

If you did not request this password reset, please ignore this email.

Best regards,
Gujarat Exam Practice Support Team
"""

    html_body = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {{ font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #0f172a; color: #f8fafc; margin: 0; padding: 20px; }}
  .container {{ max-width: 560px; margin: 0 auto; background: #1e293b; border-radius: 12px; padding: 32px; border: 1px solid #334155; }}
  .header {{ text-align: center; margin-bottom: 24px; }}
  .title {{ font-size: 22px; font-weight: bold; color: #38bdf8; margin-top: 8px; }}
  .otp-box {{ background: #0f172a; border: 2px dashed #38bdf8; border-radius: 8px; text-align: center; padding: 18px; margin: 24px 0; }}
  .otp-code {{ font-size: 36px; font-weight: 800; letter-spacing: 8px; color: #10b981; font-family: monospace; }}
  .info {{ font-size: 14px; color: #94a3b8; line-height: 1.6; margin-bottom: 16px; }}
  .footer {{ text-align: center; font-size: 12px; color: #64748b; margin-top: 32px; border-top: 1px solid #334155; padding-top: 16px; }}
</style>
</head>
<body>
  <div class="container">
    <div class="header">
      <div style="font-size: 36px;">🩺</div>
      <div class="title">Gujarat Exam Practice Portal</div>
    </div>
    <p style="font-size: 16px; font-weight: 600; color: #f8fafc;">Hello {name},</p>
    <p class="info">
      We received a request to reset the password for your candidate account associated with <strong>{to_email}</strong>.
    </p>
    <div class="otp-box">
      <div style="font-size: 12px; color: #94a3b8; text-transform: uppercase; margin-bottom: 6px; letter-spacing: 1px;">Your Password Reset Code</div>
      <div class="otp-code">{otp_code}</div>
      <div style="font-size: 12px; color: #ef4444; margin-top: 6px;">⏱️ Valid for 15 minutes only</div>
    </div>
    <p class="info">
      Enter this 6-digit code on the reset screen to set a new password. If you didn't request a password reset, you can safely ignore this email.
    </p>
    <div class="footer">
      Gujarat State Government Exam Practice & AI Drill Engine<br>
      Automated System Message · Do not reply
    </div>
  </div>
</body>
</html>
"""

    return await asyncio.to_thread(_send_smtp_sync, to_email, subject, html_body, text_body)
