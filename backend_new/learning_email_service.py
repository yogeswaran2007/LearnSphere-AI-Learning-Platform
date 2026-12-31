import os
import smtplib
import html
from email.message import EmailMessage
from pathlib import Path
from dotenv import load_dotenv
import json
import base64
import urllib.request
import urllib.error
import urllib.parse


# Load SMTP settings from backend/.env
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

SMTP_EMAIL = os.getenv("SMTP_EMAIL")
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD")
EMAIL_PROVIDER = os.getenv("EMAIL_PROVIDER", "smtp").lower()
BREVO_API_KEY = os.getenv("BREVO_API_KEY")
SENDER_EMAIL = os.getenv("SENDER_EMAIL") or SMTP_EMAIL
# Gmail API OAuth settings for Render
GMAIL_CLIENT_ID = os.getenv("GMAIL_CLIENT_ID")
GMAIL_CLIENT_SECRET = os.getenv("GMAIL_CLIENT_SECRET")
GMAIL_REFRESH_TOKEN = os.getenv("GMAIL_REFRESH_TOKEN")

def _get_gmail_access_token() -> str:
    """Generate a fresh Gmail API access token using OAuth refresh token."""

    if not all([
        GMAIL_CLIENT_ID,
        GMAIL_CLIENT_SECRET,
        GMAIL_REFRESH_TOKEN,
    ]):
        raise ValueError("Gmail API OAuth settings are missing")

    token_data = urllib.parse.urlencode({
        "client_id": GMAIL_CLIENT_ID,
        "client_secret": GMAIL_CLIENT_SECRET,
        "refresh_token": GMAIL_REFRESH_TOKEN,
        "grant_type": "refresh_token",
    }).encode("utf-8")

    request = urllib.request.Request(
        "https://oauth2.googleapis.com/token",
        data=token_data,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))

        access_token = result.get("access_token")

        if not access_token:
            raise RuntimeError("Google did not return an access token")

        return access_token

    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Gmail OAuth token error {exc.code}: {error_body}"
        ) from exc
def _send_gmail_api(
    to_email: str,
    subject: str,
    plain_text: str,
    html_content: str,
    attachments=None,
) -> bool:
    """Send email using Gmail API over HTTPS."""

    access_token = _get_gmail_access_token()

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = f"LearnSphere Team <{SENDER_EMAIL}>"
    message["To"] = to_email

    message.set_content(plain_text)
    message.add_alternative(html_content, subtype="html")

    for attachment in attachments or []:
        filename, content, maintype, subtype = attachment

        message.add_attachment(
            content,
            maintype=maintype,
            subtype=subtype,
            filename=filename,
        )

    raw_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode("ascii")

    payload = json.dumps({
        "raw": raw_message
    }).encode("utf-8")

    request = urllib.request.Request(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        data=payload,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

        print(
            f"Gmail API email sent successfully: {result.get('id')}",
            flush=True,
        )

        return True

    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Gmail API error {exc.code}: {error_body}"
        ) from exc
def send_email(to_email: str, subject: str, plain_text: str, html_content: str,
               attachments=None) -> bool:
    """Send email through Gmail SMTP locally or Brevo API on Render."""

    if not SENDER_EMAIL:
        raise ValueError("SENDER_EMAIL is missing in .env")
        # Gmail API over HTTPS (Render)
    if EMAIL_PROVIDER == "gmail_api":
        return _send_gmail_api(
            to_email=to_email,
            subject=subject,
            plain_text=plain_text,
            html_content=html_content,
            attachments=attachments,
        )
    # Brevo HTTPS API
    if EMAIL_PROVIDER == "brevo":

        if not BREVO_API_KEY:
            raise ValueError("BREVO_API_KEY is missing")

        payload = {
            "sender": {
                "name": "LearnSphere Team",
                "email": SENDER_EMAIL,
            },
            "to": [{"email": to_email}],
            "subject": subject,
            "textContent": plain_text,
            "htmlContent": html_content,
        }

        # Preserve PDF and other attachments
        if attachments:
            payload["attachment"] = []

            for filename, content, maintype, subtype in attachments:
                payload["attachment"].append({
                    "name": filename,
                    "content": base64.b64encode(content).decode("ascii"),
                })

        data = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            "https://api.brevo.com/v3/smtp/email",
            data=data,
            headers={
                "accept": "application/json",
                "api-key": BREVO_API_KEY,
                "content-type": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                response_body = response.read().decode("utf-8")
                print(
                    f"Brevo email accepted: {response_body}",
                    flush=True,
                )

            return True

        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"Brevo API error {exc.code}: {error_body}"
            ) from exc

    # Existing Gmail SMTP method for local development
    if EMAIL_PROVIDER == "smtp":

        if not SMTP_EMAIL or not SMTP_APP_PASSWORD:
            raise ValueError("SMTP email settings are missing in .env")

        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = f"LearnSphere Team <{SMTP_EMAIL}>"
        message["To"] = to_email
        message.set_content(plain_text)
        message.add_alternative(html_content, subtype="html")

        for attachment in attachments or []:
            filename, content, maintype, subtype = attachment
            message.add_attachment(
                content,
                maintype=maintype,
                subtype=subtype,
                filename=filename,
            )

        with smtplib.SMTP_SSL(
            "smtp.gmail.com", 465, timeout=30
        ) as server:
            server.login(
                SMTP_EMAIL,
                SMTP_APP_PASSWORD.replace(" ", ""),
            )
            server.send_message(message)

        return True

    raise ValueError(f"Unsupported EMAIL_PROVIDER: {EMAIL_PROVIDER}")



def _email_shell(title: str, accent: str, body: str) -> str:
    safe_title = html.escape(title)
    return f"""<!doctype html>
<html><body style="margin:0;padding:24px;background:#f1f5f9;font-family:Arial,Helvetica,sans-serif;color:#1e293b;">
  <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="max-width:620px;margin:0 auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:14px;overflow:hidden;">
    <tr><td style="padding:24px 30px;background:#17365d;color:#ffffff;">
      <div style="font-size:13px;letter-spacing:2px;font-weight:bold;">LEARNSPHERE</div>
      <h1 style="font-size:23px;margin:12px 0 0;">{safe_title}</h1>
    </td></tr>
    <tr><td style="padding:28px 30px;">{body}</td></tr>
    <tr><td style="padding:18px 30px;background:#f8fafc;color:#64748b;font-size:12px;line-height:1.6;">
      Learn today, lead tomorrow.<br><strong style="color:#334155;">LearnSphere Team</strong><br>
      This is an automated notification from LearnSphere. Please do not reply to this email.
    </td></tr>
  </table>
</body></html>"""


def send_registration_email(to_email: str, full_name: str):
    name = html.escape(full_name)
    subject = "Welcome to LearnSphere - Registration Successful"
    plain = f"""Hello {full_name},

Welcome to LearnSphere! Your account has been created successfully.
You can now log in and explore our learning platform.

Best regards,
LearnSphere Team"""
    body = f"""<p style="font-size:15px;">Hello <strong>{name}</strong>,</p>
<p>Welcome to LearnSphere! Your account has been created successfully.</p>
<p>You can now log in, explore courses and begin your learning journey.</p>"""
    return send_email(to_email, subject, plain, _email_shell("Welcome to LearnSphere", "#2563eb", body))


def send_login_email(to_email: str, full_name: str):
    name = html.escape(full_name)
    subject = "LearnSphere - Successful Login Notification"
    plain = f"""Hello {full_name},

Your LearnSphere account was successfully accessed.
If you did not perform this login, please secure your account.

Best regards,
LearnSphere Team"""
    body = f"""<p>Hello <strong>{name}</strong>,</p>
<p>Your LearnSphere account was successfully accessed.</p>
<p>If you did not perform this login, please secure your account.</p>"""
    return send_email(to_email, subject, plain, _email_shell("Successful Login", "#2563eb", body))


def send_enrollment_email(to_email: str, full_name: str, course_title: str):
    name = html.escape(full_name)
    course = html.escape(course_title)
    subject = "Course Enrollment Successful - LearnSphere"
    plain = f"""Hello {full_name},

Your enrollment in {course_title} is successful.
Enrollment status: Active

Best regards,
LearnSphere Team"""
    body = f"""<p>Hello <strong>{name}</strong>,</p>
<p>Your enrollment has been confirmed successfully.</p>
<div style="padding:16px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;">
  <div style="font-size:12px;color:#64748b;">ENROLLED COURSE</div>
  <div style="font-size:18px;font-weight:bold;margin-top:6px;">{course}</div>
  <div style="margin-top:12px;color:#15803d;font-weight:bold;">Enrollment Status: Active</div>
</div>
<p>You can now continue to your course from your LearnSphere dashboard.</p>"""
    return send_email(to_email, subject, plain, _email_shell("Enrollment Confirmed", "#2563eb", body))


def send_assessment_result_email(
    to_email: str,
    full_name: str,
    course_title: str,
    score: int,
    passed: bool,
):
    """Send a professional PASS or FAIL assessment result email."""
    name = html.escape(full_name)
    course = html.escape(course_title)
    result = "PASS" if passed else "FAIL"
    result_color = "#15803d" if passed else "#b91c1c"
    result_bg = "#ecfdf5" if passed else "#fef2f2"

    subject = (
        "Congratulations! You Passed - LearnSphere Assessment"
        if passed
        else "Your LearnSphere Assessment Result - Keep Learning"
    )

    if passed:
        message = "Congratulations! You have achieved the required passing score. Keep building your skills and moving forward."
        plain_message = "Congratulations! You have successfully passed the assessment."
    else:
        message = "You did not reach the required passing score on this attempt. Do not be discouraged: review the lessons and try again."
        plain_message = "You have not reached the passing score this time. Please review the lessons and try again."

    plain = f"""Hello {full_name},

Your LearnSphere assessment result is ready.
Course: {course_title}
Score: {score}/100
Result: {result}
Passing score: 50/100

{plain_message}

Best regards,
LearnSphere Team"""

    body = f"""<p>Hello <strong>{name}</strong>,</p>
<p>Your assessment for the following course has been evaluated.</p>
<div style="padding:18px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;">
  <div style="font-size:12px;color:#64748b;letter-spacing:1px;">COURSE</div>
  <div style="font-size:18px;font-weight:bold;margin:6px 0 16px;">{course}</div>
  <table role="presentation" width="100%" style="font-size:14px;">
    <tr><td style="padding:7px 0;color:#64748b;">Your Score</td><td align="right" style="padding:7px 0;font-weight:bold;">{int(score)}/100</td></tr>
    <tr><td style="padding:7px 0;color:#64748b;">Passing Score</td><td align="right" style="padding:7px 0;font-weight:bold;">50/100</td></tr>
    <tr><td style="padding:7px 0;color:#64748b;">Result</td><td align="right" style="padding:7px 0;"><span style="display:inline-block;padding:6px 12px;border-radius:20px;background:{result_bg};color:{result_color};font-weight:bold;">{result}</span></td></tr>
  </table>
</div>
<p style="line-height:1.7;">{html.escape(message)}</p>
<p>{'Your course certificate has been issued. Please check the separate certificate email and attachment.' if passed else 'Take time to revise the course material, then return when you are ready to try again.'}</p>"""
    return send_email(to_email, subject, plain, _email_shell("Assessment Result", result_color, body))


def send_certificate_email(
    to_email: str,
    full_name: str,
    course_title: str,
    certificate_code: str,
    completion_date: str,
    pdf_bytes: bytes | None = None,
    assessment_score=None,
):
    """Send certificate details and attach the generated PDF when provided."""
    name = html.escape(full_name)
    course = html.escape(course_title)
    code = html.escape(certificate_code)
    date = html.escape(completion_date)
    score_text = (
          f"{int(assessment_score)}%"
        if assessment_score is not None
        else "Not available"
    )
    subject = "Congratulations! Your LearnSphere Certificate Has Been Issued"

    plain = f"""Hello {full_name},

Congratulations! You have successfully completed {course_title}.
Your LearnSphere certificate has been issued.
Certificate ID: {certificate_code}
Completion Date: {completion_date}
Assessment Score: {score_text}

Your PDF certificate is attached to this email.

Best regards,
LearnSphere Team"""

    body = f"""<p>Hello <strong>{name}</strong>,</p>
<p>Congratulations on successfully completing your course!</p>
<div style="padding:18px;background:#f0fdf4;border:1px solid #bbf7d0;border-radius:10px;">
  <div style="font-size:18px;font-weight:bold;color:#166534;">{course}</div>
  <p style="margin:14px 0 6px;"><strong>Certificate ID:</strong> {code}</p>
  <p style="margin:6px 0;"><strong>Completion Date:</strong> {date}</p>
  <p style="margin:6px 0;"><strong>Assessment Score:</strong> {html.escape(score_text)}</p>
  <p style="margin:6px 0;color:#15803d;font-weight:bold;">Status: Issued</p>
</div>
<p>Your PDF certificate is attached to this email for your records.</p>"""

    attachments = []
    if pdf_bytes:
        attachments.append((
            f"LearnSphere-Certificate-{certificate_code}.pdf",
            pdf_bytes,
            "application",
            "pdf",
        ))

    return send_email(
        to_email,
        subject,
        plain,
        _email_shell("Your Certificate Is Ready", "#15803d", body),
        attachments=attachments,
    )
