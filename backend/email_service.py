
import os
import smtplib
import html

from email.message import EmailMessage
from pathlib import Path
from dotenv import load_dotenv


# Load environment variables
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

SMTP_EMAIL = os.getenv("SMTP_EMAIL")
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD")


# Common email sending function
def send_email(to_email: str, subject: str, plain_text: str, html_content: str):

    if not SMTP_EMAIL or not SMTP_APP_PASSWORD:
        raise ValueError("SMTP email settings are missing in .env")

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = f"LearnSphere Team <{SMTP_EMAIL}>"
    message["To"] = to_email

    message.set_content(plain_text)
    message.add_alternative(html_content, subtype="html")

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(
            SMTP_EMAIL,
            SMTP_APP_PASSWORD.replace(" ", "")
        )
        server.send_message(message)

    return True


# REGISTRATION SUCCESS EMAIL
def send_registration_email(to_email: str, full_name: str):

    name = html.escape(full_name)

    subject = "Welcome to LearnSphere - Registration Successful"

    plain_text = f"""
Hello {full_name},

Welcome to LearnSphere!

Your account has been successfully created.

You can now log in and explore our learning platform.

We are excited to support your learning journey.

Best Regards,
LearnSphere Team
"""

    html_content = f"""
    <html>
    <body style="font-family:Arial,sans-serif;color:#333;">
        <h2>Welcome to LearnSphere!</h2>
        <p>Hello {name},</p>
        <p>Your account has been successfully created.</p>
        <p>You can now log in and explore our learning platform.</p>
        <p>We are excited to support your learning journey.</p>
        <br>
        <p>Best Regards,<br><strong>LearnSphere Team</strong></p>
    </body>
    </html>
    """

    return send_email(to_email, subject, plain_text, html_content)


# LOGIN SUCCESS EMAIL
def send_login_email(to_email: str, full_name: str):

    name = html.escape(full_name)

    subject = "LearnSphere - Successful Login Notification"

    plain_text = f"""
Hello {full_name},

Your LearnSphere account was successfully accessed.

Thank you for learning with LearnSphere!

If you did not perform this login, please secure your account.

Best Regards,
LearnSphere Team
"""

    html_content = f"""
    <html>
    <body style="font-family:Arial,sans-serif;color:#333;">
        <h2>Successful Login</h2>
        <p>Hello {name},</p>
        <p>Your LearnSphere account was successfully accessed.</p>
        <p>Thank you for learning with LearnSphere!</p>
        <p>If you did not perform this login, please secure your account.</p>
        <br>
        <p>Best Regards,<br><strong>LearnSphere Team</strong></p>
    </body>
    </html>
    """

    return send_email(to_email, subject, plain_text, html_content)


# COURSE ENROLLMENT SUCCESS EMAIL
def send_enrollment_email(
    to_email: str,
    full_name: str,
    course_title: str
):

    name = html.escape(full_name)
    course = html.escape(course_title)

    subject = "Course Enrollment Successful - LearnSphere"

    plain_text = f"""
Hello {full_name},

Congratulations!

Your enrollment in the course "{course_title}" has been successful.

Enrollment Status: Active

Thank you for learning with LearnSphere!

Regards,
Team LearnSphere
"""

    html_content = f"""
    <html>
    <body style="font-family:Arial,sans-serif;color:#333;">
        <h2>Congratulations, {name}!</h2>
        <p>Your enrollment has been successful.</p>
        <h3>{course}</h3>
        <p><strong>Enrollment Status:</strong> Active</p>
        <p>Thank you for learning with LearnSphere!</p>
        <br>
        <p>Regards,<br><strong>LearnSphere Team</strong></p>
    </body>
    </html>
    """

    return send_email(to_email, subject, plain_text, html_content)


# ASSESSMENT RESULT EMAIL
def send_assessment_result_email(
    to_email: str,
    full_name: str,
    course_title: str,
    score: int,
    passed: bool
):

    name = html.escape(full_name)
    course = html.escape(course_title)

    result = "PASSED" if passed else "NOT PASSED"
    result_color = "#16a34a" if passed else "#dc2626"

    subject = f"LearnSphere - Assessment Result: {result}"

    plain_text = f"""
Hello {full_name},

Your assessment for "{course_title}" has been evaluated.

Your Score: {score}/100
Result: {result}

{"Congratulations! You have successfully completed the assessment." if passed else "You have not reached the passing score. Please continue learning and try again."}

Regards,
LearnSphere Team
"""

    html_content = f"""
    <html>
    <body style="font-family:Arial,sans-serif;color:#333;">
        <h2>Assessment Result</h2>
        <p>Hello {name},</p>
        <p>Your assessment for the following course has been evaluated:</p>
        <h3>{course}</h3>

        <div style="padding:15px;background:#f5f5f5;border-radius:8px;">
            <p><strong>Your Score:</strong> {score}/100</p>
            <p>
                <strong>Result:</strong>
                <span style="color:{result_color};font-weight:bold;">
                    {result}
                </span>
            </p>
        </div>

        <p>
            {"Congratulations! You have successfully completed the assessment." if passed else "Keep learning and try again. You can achieve your goal!"}
        </p>

        <br>
        <p>Regards,<br><strong>LearnSphere Team</strong></p>
    </body>
    </html>
    """

    return send_email(to_email, subject, plain_text, html_content)


# COURSE COMPLETION AND CERTIFICATE EMAIL
def send_certificate_email(
    to_email: str,
    full_name: str,
    course_title: str,
    certificate_code: str,
    completion_date: str
):

    name = html.escape(full_name)
    course = html.escape(course_title)
    code = html.escape(certificate_code)
    date = html.escape(completion_date)

    subject = "Congratulations! Your LearnSphere Certificate is Issued"

    plain_text = f"""
Hello {full_name},

Congratulations!

You have successfully completed the course:

{course_title}

Your certificate has been issued successfully.

Certificate ID: {certificate_code}
Completion Date: {completion_date}

You can access your certificate through your LearnSphere account.

Best Regards,
LearnSphere Team
"""

    html_content = f"""
    <html>
    <body style="font-family:Arial,sans-serif;color:#333;">
        <h2 style="color:#16a34a;">Congratulations, {name}!</h2>

        <p>You have successfully completed the course:</p>

        <h3>{course}</h3>

        <p>Your LearnSphere certificate has been issued successfully.</p>

        <div style="padding:15px;background:#f5f5f5;border-radius:8px;">
            <p><strong>Certificate ID:</strong> {code}</p>
            <p><strong>Completion Date:</strong> {date}</p>
            <p><strong>Status:</strong>
                <span style="color:#16a34a;font-weight:bold;">Issued</span>
            </p>
        </div>

        <p>You can access your certificate through your LearnSphere account.</p>

        <br>
        <p>Best Regards,<br><strong>LearnSphere Team</strong></p>
    </body>
    </html>
    """

    return send_email(to_email, subject, plain_text, html_content)
