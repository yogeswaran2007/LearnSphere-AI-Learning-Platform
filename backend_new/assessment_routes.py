from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from datetime import datetime
from io import BytesIO
import json
import secrets
import pymysql
import os

from database import get_db_connection
from auth import get_current_user
from learning_email_service import (
    send_assessment_result_email,
    send_certificate_email
)

router = APIRouter()


# ==================================================
# 1. STUDENT AUTHENTICATION HELPERS
# ==================================================

def _student_id(user):
    if user.get("role") != "student":
        raise HTTPException(
            status_code=403,
            detail="Only student accounts can use the assessment."
        )

    student_id = user.get("user_id") or user.get("id")

    if not student_id:
        raise HTTPException(
            status_code=401,
            detail="Student ID not found. Please login again."
        )

    return student_id


def _cursor():
    connection = get_db_connection()
    cursor = connection.cursor(pymysql.cursors.DictCursor)
    return connection, cursor


def _get_student_details(cursor, student_id):
    cursor.execute(
        """
        SELECT user_id, full_name, email, role
        FROM users
        WHERE user_id = %s
        """,
        (student_id,)
    )

    student = cursor.fetchone()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student account not found."
        )

    return student


def _check_enrollment(cursor, student_id, course_id):
    cursor.execute(
        """
        SELECT enrollment_id
        FROM enrollments
        WHERE student_id = %s AND course_id = %s
        """,
        (student_id, course_id)
    )

    if not cursor.fetchone():
        raise HTTPException(
            status_code=403,
            detail="Please enroll in this course first."
        )


def _get_course(cursor, course_id):
    cursor.execute(
        """
        SELECT course_id, title
        FROM courses
        WHERE course_id = %s
        """,
        (course_id,)
    )

    course = cursor.fetchone()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found."
        )

    return course


def _format_date(value):
    if hasattr(value, "strftime"):
        return value.strftime("%d %B %Y")

    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value)
            return parsed.strftime("%d %B %Y")
        except ValueError:
            return value

    return datetime.now().strftime("%d %B %Y")


# ==================================================
# 2. PREMIUM CERTIFICATE PDF GENERATION
# ==================================================

def create_certificate_pdf(
    full_name,
    course_title,
    certificate_code,
    completion_date
):
    from reportlab.lib.pagesizes import landscape, A4
    from reportlab.lib import colors
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.lib.utils import simpleSplit

    buffer = BytesIO()
    width, height = landscape(A4)

    pdf = canvas.Canvas(buffer, pagesize=(width, height))

    # Exact navy / gold / cream colour theme
    NAVY = colors.HexColor("#08264B")
    DEEP_BLUE = colors.HexColor("#123B67")
    GOLD = colors.HexColor("#D6A43A")
    LIGHT_GOLD = colors.HexColor("#F4D98E")
    CREAM = colors.HexColor("#FFFEFA")
    TEXT = colors.HexColor("#192D49")
    MUTED = colors.HexColor("#68758A")
    WHITE = colors.white

    # --------------------------------------------------
    # FONT SETUP
    # Participant name: clean professional bold font.
    # Signature: Segoe Script where available.
    # --------------------------------------------------

    signature_font = "Times-Italic"
    signature_font_path = r"C:\Windows\Fonts\segoesc.ttf"

    if os.path.exists(signature_font_path):
        try:
            if "LearnSphereSignature" not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(
                    TTFont("LearnSphereSignature", signature_font_path)
                )
            signature_font = "LearnSphereSignature"
        except Exception as exc:
            print("Signature font could not be loaded:", exc)

    # --------------------------------------------------
    # BACKGROUND AND BORDER
    # --------------------------------------------------

    pdf.setFillColor(CREAM)
    pdf.rect(0, 0, width, height, fill=1, stroke=0)

    # Navy outer frame
    pdf.setFillColor(NAVY)
    pdf.rect(0, 0, width, 13, fill=1, stroke=0)
    pdf.rect(0, height - 13, width, 13, fill=1, stroke=0)
    pdf.rect(0, 0, 13, height, fill=1, stroke=0)
    pdf.rect(width - 13, 0, 13, height, fill=1, stroke=0)

    # Gold and fine inner borders
    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(2)
    pdf.rect(23, 23, width - 46, height - 46, fill=0, stroke=1)

    pdf.setStrokeColor(LIGHT_GOLD)
    pdf.setLineWidth(0.8)
    pdf.rect(31, 31, width - 62, height - 62, fill=0, stroke=1)

    # --------------------------------------------------
    # DIAGONAL CORNER DECORATIONS
    # --------------------------------------------------

    path = pdf.beginPath()
    path.moveTo(13, height - 13)
    path.lineTo(185, height - 13)
    path.lineTo(13, height - 140)
    path.close()
    pdf.setFillColor(NAVY)
    pdf.drawPath(path, fill=1, stroke=0)

    path = pdf.beginPath()
    path.moveTo(13, height - 78)
    path.lineTo(115, height - 13)
    path.lineTo(165, height - 13)
    path.lineTo(13, height - 122)
    path.close()
    pdf.setFillColor(GOLD)
    pdf.drawPath(path, fill=1, stroke=0)

    path = pdf.beginPath()
    path.moveTo(width - 13, 13)
    path.lineTo(width - 190, 13)
    path.lineTo(width - 13, 145)
    path.close()
    pdf.setFillColor(NAVY)
    pdf.drawPath(path, fill=1, stroke=0)

    path = pdf.beginPath()
    path.moveTo(width - 13, 78)
    path.lineTo(width - 115, 13)
    path.lineTo(width - 165, 13)
    path.lineTo(width - 13, 122)
    path.close()
    pdf.setFillColor(GOLD)
    pdf.drawPath(path, fill=1, stroke=0)

    # Corner ornaments
    corners = [
        (40, 40, 1, 1),
        (width - 40, 40, -1, 1),
        (40, height - 40, 1, -1),
        (width - 40, height - 40, -1, -1)
    ]

    for x, y, sx, sy in corners:
        path = pdf.beginPath()
        path.moveTo(x, y + sy * 25)
        path.lineTo(x, y)
        path.lineTo(x + sx * 25, y)
        pdf.setStrokeColor(GOLD)
        pdf.setLineWidth(1.8)
        pdf.drawPath(path, fill=0, stroke=1)

    # --------------------------------------------------
    # LEARNSPHERE BRANDING
    # --------------------------------------------------

    logo_x = width / 2 - 135
    logo_y = height - 76

    pdf.setFillColor(NAVY)
    pdf.circle(logo_x, logo_y, 34, fill=1, stroke=0)

    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(2.5)
    pdf.circle(logo_x, logo_y, 30, fill=0, stroke=1)

    pdf.setFillColor(WHITE)
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawCentredString(logo_x, logo_y - 7, "LS")

    # Laurel decoration
    for side in (-1, 1):
        for i in range(7):
            y = logo_y - 23 + i * 8
            x = logo_x + side * 38
            pdf.setStrokeColor(GOLD)
            pdf.setLineWidth(1.5)
            pdf.line(x, y, x + side * 6, y + 5)

    brand_x = width / 2 + 55

    pdf.setFillColor(NAVY)
    pdf.setFont("Helvetica-Bold", 30)
    pdf.drawCentredString(brand_x, height - 78, "LearnSphere")

    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawCentredString(
        brand_x,
        height - 99,
        "L E A R N   |   G R O W   |   A C H I E V E"
    )

    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(1.5)
    pdf.line(
        width / 2 - 100, height - 119,
        width / 2 + 100, height - 119
    )

    # --------------------------------------------------
    # CERTIFICATE HEADING RIBBON
    # --------------------------------------------------

    ribbon_left = 105
    ribbon_right = width - 105
    ribbon_bottom = height - 211
    ribbon_height = 57

    # Gold ribbon tails
    for side in (-1, 1):
        path = pdf.beginPath()

        if side == -1:
            path.moveTo(ribbon_left, ribbon_bottom + 42)
            path.lineTo(ribbon_left - 52, ribbon_bottom + 28)
            path.lineTo(ribbon_left - 28, ribbon_bottom + 7)
            path.lineTo(ribbon_left, ribbon_bottom + 7)
        else:
            path.moveTo(ribbon_right, ribbon_bottom + 42)
            path.lineTo(ribbon_right + 52, ribbon_bottom + 28)
            path.lineTo(ribbon_right + 28, ribbon_bottom + 7)
            path.lineTo(ribbon_right, ribbon_bottom + 7)

        path.close()
        pdf.setFillColor(GOLD)
        pdf.drawPath(path, fill=1, stroke=0)

    pdf.setFillColor(NAVY)
    pdf.roundRect(
        ribbon_left, ribbon_bottom,
        ribbon_right - ribbon_left, ribbon_height,
        7, fill=1, stroke=0
    )

    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(2.5)
    pdf.roundRect(
        ribbon_left, ribbon_bottom,
        ribbon_right - ribbon_left, ribbon_height,
        7, fill=0, stroke=1
    )

    heading = "CERTIFICATE OF ACHIEVEMENT"
    heading_size = 29

    while (
        stringWidth(heading, "Times-Bold", heading_size)
        > ribbon_right - ribbon_left - 35
        and heading_size > 18
    ):
        heading_size -= 1

    pdf.setFillColor(LIGHT_GOLD)
    pdf.setFont("Times-Bold", heading_size)
    pdf.drawCentredString(width / 2, ribbon_bottom + 18, heading)

    # --------------------------------------------------
    # PROUDLY PRESENTED TO
    # --------------------------------------------------

    pdf.setFillColor(GOLD)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawCentredString(
        width / 2,
        height - 246,
        "P R O U D L Y   P R E S E N T E D   T O"
    )

    # --------------------------------------------------
    # PARTICIPANT NAME - CLEAR, NOT HANDWRITTEN
    # --------------------------------------------------

    participant_name = str(full_name or "Student").strip()
    participant_font = "Helvetica-Bold"
    participant_size = 30

    while (
        stringWidth(participant_name, participant_font, participant_size)
        > width - 250
        and participant_size > 19
    ):
        participant_size -= 1

    pdf.setFillColor(NAVY)
    pdf.setFont(participant_font, participant_size)
    pdf.drawCentredString(
        width / 2,
        height - 300,
        participant_name
    )

    # Gold underline
    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(1.5)
    pdf.line(
        width / 2 - 145, height - 312,
        width / 2 + 145, height - 312
    )

    # Completion statement
    pdf.setFillColor(TEXT)
    pdf.setFont("Times-Italic", 14)
    pdf.drawCentredString(
        width / 2,
        height - 342,
        "has successfully completed the course"
    )

    # --------------------------------------------------
    # COURSE TITLE BANNER
    # --------------------------------------------------

    course = str(course_title or "Course").strip()
    course_size = 20
    max_course_width = width - 300

    while (
        stringWidth(course, "Times-Bold", course_size) > max_course_width
        and course_size > 13
    ):
        course_size -= 1

    course_lines = simpleSplit(
        course,
        "Times-Bold",
        course_size,
        max_course_width
    )

    course_lines = course_lines[:2]
    widest_line = max(
        stringWidth(line, "Times-Bold", course_size)
        for line in course_lines
    )

    banner_width = min(width - 300, max(330, widest_line + 58))
    banner_height = 48 if len(course_lines) == 1 else 56
    banner_x = (width - banner_width) / 2
    banner_y = height - 411

    pdf.setFillColor(GOLD)
    pdf.roundRect(
        banner_x - 4, banner_y - 4,
        banner_width + 8, banner_height + 8,
        10, fill=1, stroke=0
    )

    pdf.setFillColor(NAVY)
    pdf.roundRect(
        banner_x, banner_y,
        banner_width, banner_height,
        8, fill=1, stroke=0
    )

    pdf.setFillColor(WHITE)

    if len(course_lines) == 1:
        pdf.setFont("Times-Bold", course_size)
        pdf.drawCentredString(
            width / 2,
            banner_y + 16,
            course_lines[0]
        )
    else:
        pdf.setFont("Times-Bold", min(course_size, 16))
        pdf.drawCentredString(
            width / 2,
            banner_y + 33,
            course_lines[0]
        )
        pdf.drawCentredString(
            width / 2,
            banner_y + 13,
            course_lines[1]
        )

    pdf.setFillColor(TEXT)
    pdf.setFont("Times-Italic", 10.5)
    pdf.drawCentredString(
        width / 2,
        height - 448,
        "in recognition of successful learning and assessment completion."
    )

    # --------------------------------------------------
    # ACHIEVEMENT SEAL - MOVED TO UPPER RIGHT
    # This prevents overlap with certificate ID/date.
    # --------------------------------------------------

    seal_x = width - 105
    seal_y = height - 295

    pdf.setFillColor(GOLD)
    pdf.circle(seal_x, seal_y, 43, fill=1, stroke=0)

    pdf.setFillColor(LIGHT_GOLD)
    pdf.circle(seal_x, seal_y, 36, fill=1, stroke=0)

    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(2)
    pdf.circle(seal_x, seal_y, 31, fill=0, stroke=1)

    pdf.setFillColor(NAVY)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawCentredString(seal_x, seal_y + 5, "COURSE")
    pdf.drawCentredString(seal_x, seal_y - 7, "ACHIEVED")

    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawCentredString(seal_x, seal_y + 20, "*")
    pdf.drawCentredString(seal_x, seal_y - 22, "*")

    # Short seal ribbons, kept above the metadata row
    for offset in (-13, 13):
        path = pdf.beginPath()
        path.moveTo(seal_x + offset - 7, seal_y - 34)
        path.lineTo(seal_x + offset + 7, seal_y - 34)
        path.lineTo(seal_x + offset + 9, seal_y - 62)
        path.lineTo(seal_x + offset, seal_y - 55)
        path.lineTo(seal_x + offset - 9, seal_y - 62)
        path.close()

        pdf.setFillColor(NAVY)
        pdf.drawPath(path, fill=1, stroke=0)
        pdf.setStrokeColor(GOLD)
        pdf.setLineWidth(0.8)
        pdf.drawPath(path, fill=0, stroke=1)

    # --------------------------------------------------
    # BOTTOM DETAILS - THREE CLEAN, ALIGNED COLUMNS
    # --------------------------------------------------

    # Vertical separators
    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(1)
    pdf.line(285, 66, 285, 137)
    pdf.line(555, 66, 555, 137)

    # Signature column
    # This is a decorative typed signature for the project signatory.
    signature_text = "Yogeswaran"
    signature_size = 25

    while (
        stringWidth(signature_text, signature_font, signature_size) > 205
        and signature_size > 16
    ):
        signature_size -= 1

    pdf.setFillColor(NAVY)
    pdf.setFont(signature_font, signature_size)
    pdf.drawCentredString(150, 111, signature_text)

    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(1.2)
    pdf.line(72, 101, 228, 101)

    pdf.setFillColor(NAVY)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawCentredString(150, 84, "AUTHORIZED SIGNATORY")

    pdf.setFillColor(MUTED)
    pdf.setFont("Times-Italic", 9)
    pdf.drawCentredString(150, 71, "LearnSphere")

    # Completion date column
    pdf.setFillColor(MUTED)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawCentredString(420, 119, "DATE OF COMPLETION")

    date_text = str(completion_date)
    date_size = 13
    while stringWidth(date_text, "Times-Bold", date_size) > 235 and date_size > 9:
        date_size -= 1

    pdf.setFillColor(NAVY)
    pdf.setFont("Times-Bold", date_size)
    pdf.drawCentredString(420, 96, date_text)

    # Certificate ID column
    pdf.setFillColor(MUTED)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawCentredString(690, 119, "CERTIFICATE ID")

    cert_id = str(certificate_code)
    cert_size = 10
    while stringWidth(cert_id, "Times-Bold", cert_size) > 235 and cert_size > 7:
        cert_size -= 1

    pdf.setFillColor(NAVY)
    pdf.setFont("Times-Bold", cert_size)
    pdf.drawCentredString(690, 96, cert_id)

    # --------------------------------------------------
    # FOOTER
    # --------------------------------------------------

    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(1)
    pdf.line(315, 49, 365, 49)
    pdf.line(477, 49, 527, 49)

    pdf.setFillColor(NAVY)
    pdf.setFont("Times-BoldItalic", 12)
    pdf.drawCentredString(
        width / 2,
        44,
        "Learn today, lead tomorrow."
    )

    pdf.save()
    buffer.seek(0)
    return buffer.getvalue()


# ==================================================
# 3. GET ASSESSMENT QUESTIONS
# ==================================================

@router.get("/api/courses/{course_id}/assessment")
def get_assessment(
    course_id: int,
    current_user=Depends(get_current_user)
):
    sid = _student_id(current_user)
    connection, cursor = _cursor()

    try:
        _get_student_details(cursor, sid)
        _check_enrollment(cursor, sid, course_id)

        cursor.execute(
            """
            SELECT is_completed
            FROM video_progress
            WHERE student_id = %s AND course_id = %s
            """,
            (sid, course_id)
        )
        video = cursor.fetchone()

        if not video or not video["is_completed"]:
            raise HTTPException(
                status_code=403,
                detail="Complete the course video to unlock the assessment."
            )

        cursor.execute(
            """
            SELECT
                question_id,
                question_text,
                option_a,
                option_b,
                option_c,
                option_d
            FROM assessment_questions
            WHERE course_id = %s
            ORDER BY question_id
            LIMIT 10
            """,
            (course_id,)
        )
        questions = cursor.fetchall()

        if len(questions) != 10:
            raise HTTPException(
                status_code=500,
                detail="Assessment questions are missing. Run assessment_setup.sql."
            )

        return {
            "questions": questions,
            "total_questions": 10,
            "marks_per_question": 10,
            "pass_mark": 50
        }

    finally:
        cursor.close()
        connection.close()


# ==================================================
# 4. SUBMIT ASSESSMENT
# ==================================================

@router.post("/api/courses/{course_id}/assessment/submit")
def submit_assessment(
    course_id: int,
    payload: dict,
    current_user=Depends(get_current_user)
):
    sid = _student_id(current_user)
    answers = payload.get("answers") if isinstance(payload, dict) else None

    if not isinstance(answers, dict):
        raise HTTPException(
            status_code=422,
            detail="Expected {answers: {question_id: 'A'/'B'/'C'/'D'}}."
        )

    connection, cursor = _cursor()

    try:
        student = _get_student_details(cursor, sid)
        _check_enrollment(cursor, sid, course_id)
        course = _get_course(cursor, course_id)

        cursor.execute(
            """
            SELECT is_completed
            FROM video_progress
            WHERE student_id = %s AND course_id = %s
            """,
            (sid, course_id)
        )
        video = cursor.fetchone()

        if not video or not video["is_completed"]:
            raise HTTPException(
                status_code=403,
                detail="Complete the course video first."
            )

        cursor.execute(
            """
            SELECT question_id, correct_option
            FROM assessment_questions
            WHERE course_id = %s
            ORDER BY question_id
            LIMIT 10
            """,
            (course_id,)
        )
        questions = cursor.fetchall()

        if len(questions) != 10:
            raise HTTPException(
                status_code=500,
                detail="Assessment questions are missing."
            )

        expected_ids = {str(q["question_id"]) for q in questions}
        supplied_ids = {str(k) for k in answers.keys()}

        if supplied_ids != expected_ids:
            raise HTTPException(
                status_code=422,
                detail="Answer all 10 questions before submitting."
            )

        if any(
            str(value).strip().upper() not in {"A", "B", "C", "D"}
            for value in answers.values()
        ):
            raise HTTPException(
                status_code=422,
                detail="Each answer must be A, B, C or D."
            )

        correct = 0

        for question in questions:
            question_id = question["question_id"]
            selected_answer = answers.get(
                str(question_id),
                answers.get(question_id, "")
            )
            selected_answer = str(selected_answer).strip().upper()

            if selected_answer == question["correct_option"]:
                correct += 1

        score = correct * 10
        passed = score >= 50

        cursor.execute(
            """
            INSERT INTO assessment_attempts
            (
                student_id,
                course_id,
                score,
                passed,
                answers_json
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                sid,
                course_id,
                score,
                int(passed),
                json.dumps(answers)
            )
        )
        connection.commit()

        result = {
            "score": score,
            "correct_answers": correct,
            "total_questions": 10,
            "marks_per_question": 10,
            "email_notification_sent": False,
            "passed": passed,
            "result": "PASS" if passed else "FAIL",
            "message": (
                "Congratulations! You passed."
                if passed
                else "You did not pass. Please review and try again."
            )
        }

        try:
            send_assessment_result_email(
                student["email"],
                student["full_name"],
                course["title"],
                score,
                passed
            )
            result["email_notification_sent"] = True
            print("Assessment result email sent successfully.")
        except Exception as exc:
            print("Assessment result email error:", exc)

        # Create or reuse certificate after passing
        if passed:
            cursor.execute(
                """
                SELECT certificate_code, issued_at
                FROM certificates
                WHERE student_id = %s AND course_id = %s
                ORDER BY certificate_id DESC
                LIMIT 1
                """,
                (sid, course_id)
            )
            cert = cursor.fetchone()

            if cert:
                code = cert["certificate_code"]
                issued = cert["issued_at"]
            else:
                code = (
                    "LS-"
                    + datetime.now().strftime("%Y%m%d")
                    + "-"
                    + secrets.token_hex(4).upper()
                )

                cursor.execute(
                    """
                    INSERT INTO certificates
                    (
                        student_id,
                        course_id,
                        certificate_code
                    )
                    VALUES (%s, %s, %s)
                    """,
                    (sid, course_id, code)
                )

                cursor.execute(
                    """
                    SELECT issued_at
                    FROM certificates
                    WHERE certificate_code = %s
                    """,
                    (code,)
                )
                cert_date = cursor.fetchone()
                issued = cert_date["issued_at"]
                connection.commit()

            date_text = _format_date(issued)

            pdf_bytes = create_certificate_pdf(
                student["full_name"],
                course["title"],
                code,
                date_text
            )

            try:
                send_certificate_email(
                    student["email"],
                    student["full_name"],
                    course["title"],
                    code,
                    date_text,
                    pdf_bytes
                )
                print("Certificate email sent successfully.")
            except Exception as exc:
                print("Certificate email error:", exc)

            result["certificate"] = {
                "certificate_code": code,
                "download_url": f"/api/certificates/{code}/download"
            }

        return result

    except HTTPException:
        connection.rollback()
        raise

    except Exception as exc:
        connection.rollback()
        print("Assessment submission error:", repr(exc))
        raise HTTPException(status_code=500, detail=str(exc))

    finally:
        cursor.close()
        connection.close()


# ==================================================
# 5. GET EXISTING CERTIFICATE
# ==================================================

@router.get("/api/courses/{course_id}/certificate")
def get_course_certificate(
    course_id: int,
    current_user=Depends(get_current_user)
):
    sid = _student_id(current_user)
    connection, cursor = _cursor()

    try:
        _get_student_details(cursor, sid)
        _check_enrollment(cursor, sid, course_id)

        cursor.execute(
            """
            SELECT certificate_code, issued_at
            FROM certificates
            WHERE student_id = %s
            AND course_id = %s
            ORDER BY certificate_id DESC
            LIMIT 1
            """,
            (sid, course_id)
        )
        cert = cursor.fetchone()

        if not cert:
            return {"certificate": None}

        return {
            "certificate": {
                "certificate_code": cert["certificate_code"],
                "download_url": (
                    f"/api/certificates/{cert['certificate_code']}/download"
                ),
                "issued_at": _format_date(cert["issued_at"])
            }
        }

    finally:
        cursor.close()
        connection.close()


# ==================================================
# 6. DOWNLOAD CERTIFICATE
# ==================================================

@router.get("/api/certificates/{certificate_code}/download")
def download_certificate(
    certificate_code: str,
    current_user=Depends(get_current_user)
):
    sid = _student_id(current_user)
    connection, cursor = _cursor()

    try:
        student = _get_student_details(cursor, sid)

        cursor.execute(
            """
            SELECT
                c.certificate_code,
                c.issued_at,
                co.title
            FROM certificates c
            JOIN courses co
                ON co.course_id = c.course_id
            WHERE
                c.certificate_code = %s
                AND c.student_id = %s
            """,
            (certificate_code, sid)
        )
        cert = cursor.fetchone()

        if not cert:
            raise HTTPException(
                status_code=404,
                detail="Certificate not found."
            )

        date_text = _format_date(cert["issued_at"])

        pdf = create_certificate_pdf(
            student["full_name"],
            cert["title"],
            cert["certificate_code"],
            date_text
        )

        return Response(
            content=pdf,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="LearnSphere-{certificate_code}.pdf"'
                )
            }
        )

    finally:
        cursor.close()
        connection.close()
