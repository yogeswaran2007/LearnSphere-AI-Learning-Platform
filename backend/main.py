
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
import re
from urllib.parse import urlparse, parse_qs

from schemas import UserRegister, UserLogin
from auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)
from database import get_db_connection
from email_service import (
    send_registration_email,
    send_login_email,
    send_enrollment_email
)

# NEW: Assessment and Certificate router
from assessment_routes import router as assessment_router

import pymysql


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = FastAPI(
    title="LearnSphere API",
    description="AI-Based Online Learning Platform",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://yogeswaran2007.github.io",
    ],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1):\d+$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# NEW: Connect Assessment and Certificate APIs
app.include_router(assessment_router)


# ==========================================
# HELPER FUNCTION
# ==========================================

def extract_youtube_video_id(video_url: str):
    """
    Extract and validate a YouTube video ID from common YouTube URL formats.

    Supported:
    - https://www.youtube.com/watch?v=VIDEO_ID
    - https://youtu.be/VIDEO_ID
    - https://www.youtube.com/embed/VIDEO_ID
    - https://www.youtube.com/shorts/VIDEO_ID
    - https://www.youtube.com/live/VIDEO_ID
    - https://www.youtube-nocookie.com/embed/VIDEO_ID
    """

    if not video_url or not isinstance(video_url, str):
        return None

    raw_value = video_url.strip()

    # Accept a plain 11-character YouTube ID as well as a full URL.
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", raw_value):
        return raw_value

    if "://" not in raw_value:
        raw_value = "https://" + raw_value

    try:
        parsed_url = urlparse(raw_value)
    except ValueError:
        return None

    hostname = (parsed_url.hostname or "").lower()
    allowed_hosts = {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
        "youtu.be",
        "www.youtu.be",
        "youtube-nocookie.com",
        "www.youtube-nocookie.com",
    }

    if hostname not in allowed_hosts:
        return None

    video_id = None

    if hostname in {"youtu.be", "www.youtu.be"}:
        video_id = parsed_url.path.strip("/").split("/")[0]

    elif hostname in {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
    }:
        if parsed_url.path == "/watch":
            video_id = parse_qs(parsed_url.query).get("v", [None])[0]
        else:
            path_parts = [part for part in parsed_url.path.split("/") if part]
            if len(path_parts) >= 2 and path_parts[0] in {
                "embed", "shorts", "live", "v"
            }:
                video_id = path_parts[1]

    elif hostname in {"youtube-nocookie.com", "www.youtube-nocookie.com"}:
        path_parts = [part for part in parsed_url.path.split("/") if part]
        if len(path_parts) >= 2 and path_parts[0] == "embed":
            video_id = path_parts[1]

    if not video_id:
        return None

    video_id = video_id.split("?")[0].split("&")[0].strip()

    # YouTube video IDs are 11 characters. Reject playlists/channel URLs.
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        return None

    return video_id


def build_youtube_embed_url(video_id: str) -> str:
    """Build a standard YouTube embed URL from a validated video ID."""
    return (
        f"https://www.youtube.com/embed/{video_id}"
        "?enablejsapi=1&playsinline=1&rel=0"
    )


# ==========================================
# HOME AND HEALTH CHECK
# ==========================================

@app.get("/")
def home():
    return {
        "project": "LearnSphere",
        "message": "Welcome to LearnSphere Backend!",
        "status": "Running"
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "success",
        "message": "LearnSphere API is working"
    }


# ==========================================
# DATABASE CHECK
# ==========================================

@app.get("/api/database-check")
def database_check():
    connection = None

    try:
        connection = get_db_connection()

        with connection.cursor() as cursor:
            cursor.execute("SELECT DATABASE()")
            database_name = cursor.fetchone()[0]

        return {
            "status": "success",
            "database": database_name,
            "message": "MySQL Connected Successfully!"
        }

    except (pymysql.MySQLError, ValueError) as error:
        raise HTTPException(
            status_code=503,
            detail=f"MySQL connection failed: {error}"
        )

    finally:
        if connection:
            connection.close()


@app.get("/api/tables")
def get_tables():
    connection = None

    try:
        connection = get_db_connection()

        with connection.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            rows = cursor.fetchall()

        return {
            "status": "success",
            "tables": [row[0] for row in rows],
            "total_tables": len(rows)
        }

    except pymysql.MySQLError as error:
        raise HTTPException(
            status_code=503,
            detail=f"Database error: {error}"
        )

    finally:
        if connection:
            connection.close()


# ==========================================
# REGISTER USER
# ==========================================

@app.post("/api/register")
def register_user(user: UserRegister):
    connection = None

    try:
        connection = get_db_connection()

        email = str(user.email).strip().lower()
        full_name = user.full_name.strip()

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT user_id
                FROM users
                WHERE LOWER(email) = %s
                """,
                (email,)
            )

            if cursor.fetchone():
                raise HTTPException(
                    status_code=409,
                    detail="Email already registered. Please log in."
                )

            hashed_password = hash_password(user.password)

            cursor.execute(
                """
                INSERT INTO users
                (
                    full_name,
                    email,
                    password_hash,
                    role,
                    is_active,
                    is_verified
                )
                VALUES (%s, %s, %s, %s, 1, 1)
                """,
                (
                    full_name,
                    email,
                    hashed_password,
                    user.role
                )
            )

            user_id = cursor.lastrowid

        connection.commit()

        email_sent = False

        try:
            send_registration_email(email, full_name)
            email_sent = True
        except Exception as email_error:
            print("Registration email failed:", email_error)

        return {
            "status": "success",
            "message": "Registration successful! Welcome to LearnSphere.",
            "user_id": user_id,
            "email": email,
            "verification_required": False,
            "email_notification_sent": email_sent
        }

    except HTTPException:
        if connection:
            connection.rollback()
        raise

    except pymysql.err.IntegrityError:
        if connection:
            connection.rollback()

        raise HTTPException(
            status_code=409,
            detail="Email already registered. Please log in."
        )

    except pymysql.MySQLError as error:
        if connection:
            connection.rollback()

        raise HTTPException(
            status_code=503,
            detail=f"Registration failed: {error}"
        )

    except ValueError as error:
        if connection:
            connection.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Registration configuration error: {error}"
        )

    finally:
        if connection:
            connection.close()


# ==========================================
# LOGIN USER
# ==========================================

@app.post("/api/login")
def login_user(user: UserLogin):
    connection = None

    try:
        connection = get_db_connection()
        email = str(user.email).strip().lower()

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    user_id,
                    full_name,
                    email,
                    password_hash,
                    role,
                    is_active
                FROM users
                WHERE LOWER(email) = %s
                """,
                (email,)
            )

            db_user = cursor.fetchone()

        if not db_user:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password."
            )

        user_id = db_user[0]
        full_name = db_user[1]
        saved_email = db_user[2]
        password_hash_db = db_user[3]
        role = db_user[4]
        is_active = db_user[5]

        if not is_active:
            raise HTTPException(
                status_code=403,
                detail="Your account is inactive."
            )

        if not verify_password(user.password, password_hash_db):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password."
            )

        token = create_access_token(user_id, role)

        email_sent = False

        try:
            send_login_email(saved_email, full_name)
            email_sent = True
        except Exception as email_error:
            print("Login notification email failed:", email_error)

        return {
            "status": "success",
            "message": "Login successful! Welcome back to LearnSphere.",
            "access_token": token,
            "token_type": "bearer",
            "email_notification_sent": email_sent,
            "user": {
                "user_id": user_id,
                "full_name": full_name,
                "email": saved_email,
                "role": role
            }
        }

    except HTTPException:
        raise

    except (pymysql.MySQLError, ValueError) as error:
        raise HTTPException(
            status_code=503,
            detail=f"Login failed: {error}"
        )

    finally:
        if connection:
            connection.close()


# ==========================================
# PUBLISHED COURSES
# ==========================================

@app.get("/api/courses")
def get_courses():
    connection = None

    try:
        connection = get_db_connection()

        with connection.cursor(
            pymysql.cursors.DictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT
                    course_id,
                    title,
                    description,
                    category,
                    level,
                    thumbnail,
                    status
                FROM courses
                WHERE status = 'Published'
                ORDER BY course_id ASC
                """
            )

            courses = cursor.fetchall()

        return {
            "status": "success",
            "courses": courses
        }

    except pymysql.MySQLError:
        raise HTTPException(
            status_code=500,
            detail="Unable to fetch courses."
        )

    finally:
        if connection:
            connection.close()


# ==========================================
# STUDENT COURSE ENROLLMENT
# ==========================================

@app.post("/api/courses/{course_id}/enroll")
def enroll_course(
    course_id: int,
    current_user: dict = Depends(get_current_user)
):
    connection = None

    try:
        if current_user["role"] != "student":
            raise HTTPException(
                status_code=403,
                detail="Only students can enroll in courses."
            )

        student_id = current_user["user_id"]
        connection = get_db_connection()

        with connection.cursor(
            pymysql.cursors.DictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT course_id, title
                FROM courses
                WHERE course_id = %s
                AND status = 'Published'
                """,
                (course_id,)
            )

            course = cursor.fetchone()

            if not course:
                raise HTTPException(
                    status_code=404,
                    detail="Course not found or not available."
                )

            cursor.execute(
                """
                SELECT enrollment_id, status
                FROM enrollments
                WHERE student_id = %s
                AND course_id = %s
                """,
                (student_id, course_id)
            )

            if cursor.fetchone():
                raise HTTPException(
                    status_code=409,
                    detail="You are already enrolled in this course."
                )

            cursor.execute(
                """
                SELECT full_name, email
                FROM users
                WHERE user_id = %s
                AND is_active = 1
                AND role = 'student'
                """,
                (student_id,)
            )

            student = cursor.fetchone()

            if not student:
                raise HTTPException(
                    status_code=401,
                    detail="Student account not found or inactive."
                )

            cursor.execute(
                """
                INSERT INTO enrollments
                (
                    student_id,
                    course_id,
                    status
                )
                VALUES (%s, %s, 'Active')
                """,
                (student_id, course_id)
            )

            enrollment_id = cursor.lastrowid

        connection.commit()

        email_sent = False

        try:
            send_enrollment_email(
                student["email"],
                student["full_name"],
                course["title"]
            )
            email_sent = True
        except Exception as email_error:
            print("Enrollment email failed:", email_error)

        return {
            "status": "success",
            "message": "Course enrollment successful!",
            "enrollment_id": enrollment_id,
            "student_id": student_id,
            "course_id": course_id,
            "course_title": course["title"],
            "enrollment_status": "Active",
            "email_notification_sent": email_sent
        }

    except HTTPException:
        raise

    except pymysql.MySQLError as error:
        if connection:
            connection.rollback()

        raise HTTPException(
            status_code=503,
            detail=f"Course enrollment failed: {error}"
        )

    finally:
        if connection:
            connection.close()


# ==========================================
# GET COURSE LESSONS AND UNLOCK STATUS
# ==========================================

@app.get("/api/courses/{course_id}/lessons")
def get_course_lessons(
    course_id: int,
    current_user: dict = Depends(get_current_user)
):
    connection = None

    try:
        if current_user["role"] != "student":
            raise HTTPException(
                status_code=403,
                detail="Only students can access lessons."
            )

        student_id = current_user["user_id"]
        connection = get_db_connection()

        with connection.cursor(
            pymysql.cursors.DictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT enrollment_id
                FROM enrollments
                WHERE student_id = %s
                AND course_id = %s
                AND status IN ('Active', 'Completed')
                """,
                (student_id, course_id)
            )

            if not cursor.fetchone():
                raise HTTPException(
                    status_code=403,
                    detail="Please enroll in this course first."
                )

            cursor.execute(
                """
                SELECT
                    lesson_id,
                    course_id,
                    title,
                    content,
                    video_url,
                    lesson_order
                FROM lessons
                WHERE course_id = %s
                ORDER BY lesson_order ASC
                """,
                (course_id,)
            )

            lessons = cursor.fetchall()

            if not lessons:
                raise HTTPException(
                    status_code=404,
                    detail="No lessons found for this course."
                )

            cursor.execute(
                """
                SELECT lesson_id
                FROM lesson_progress
                WHERE student_id = %s
                AND is_completed = 1
                """,
                (student_id,)
            )

            completed_ids = {
                row["lesson_id"]
                for row in cursor.fetchall()
            }

            lesson_results = []

            for index, lesson in enumerate(lessons):

                if index == 0:
                    unlocked = True
                else:
                    previous_id = lessons[index - 1]["lesson_id"]
                    unlocked = previous_id in completed_ids

                lesson_results.append({
                    **lesson,
                    "is_unlocked": unlocked,
                    "is_completed": lesson["lesson_id"] in completed_ids
                })

        return {
            "status": "success",
            "course_id": course_id,
            "lessons": lesson_results
        }

    except HTTPException:
        raise

    except pymysql.MySQLError as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to fetch lessons: {error}"
        )

    finally:
        if connection:
            connection.close()


# ==========================================
# MARK LESSON AS COMPLETED
# ==========================================

@app.post("/api/lessons/{lesson_id}/complete")
def complete_lesson(
    lesson_id: int,
    current_user: dict = Depends(get_current_user)
):
    connection = None

    try:
        if current_user["role"] != "student":
            raise HTTPException(
                status_code=403,
                detail="Only students can complete lessons."
            )

        student_id = current_user["user_id"]
        connection = get_db_connection()

        with connection.cursor(
            pymysql.cursors.DictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT lesson_id, course_id, title, lesson_order
                FROM lessons
                WHERE lesson_id = %s
                """,
                (lesson_id,)
            )

            lesson = cursor.fetchone()

            if not lesson:
                raise HTTPException(
                    status_code=404,
                    detail="Lesson not found."
                )

            course_id = lesson["course_id"]

            cursor.execute(
                """
                SELECT enrollment_id
                FROM enrollments
                WHERE student_id = %s
                AND course_id = %s
                AND status IN ('Active', 'Completed')
                """,
                (student_id, course_id)
            )

            if not cursor.fetchone():
                raise HTTPException(
                    status_code=403,
                    detail="Please enroll in this course first."
                )

            cursor.execute(
                """
                SELECT lesson_id
                FROM lessons
                WHERE course_id = %s
                AND lesson_order < %s
                ORDER BY lesson_order DESC
                LIMIT 1
                """,
                (course_id, lesson["lesson_order"])
            )

            previous_lesson = cursor.fetchone()

            if previous_lesson:
                cursor.execute(
                    """
                    SELECT progress_id
                    FROM lesson_progress
                    WHERE student_id = %s
                    AND lesson_id = %s
                    AND is_completed = 1
                    """,
                    (student_id, previous_lesson["lesson_id"])
                )

                if not cursor.fetchone():
                    raise HTTPException(
                        status_code=403,
                        detail="Complete the previous lesson first."
                    )

            cursor.execute(
                """
                SELECT progress_id, is_completed
                FROM lesson_progress
                WHERE student_id = %s
                AND lesson_id = %s
                LIMIT 1
                """,
                (student_id, lesson_id)
            )

            existing_progress = cursor.fetchone()

            if existing_progress:

                if existing_progress["is_completed"]:
                    return {
                        "status": "success",
                        "message": "Lesson already completed.",
                        "lesson_id": lesson_id
                    }

                cursor.execute(
                    """
                    UPDATE lesson_progress
                    SET is_completed = 1,
                        completed_at = CURRENT_TIMESTAMP
                    WHERE progress_id = %s
                    """,
                    (existing_progress["progress_id"],)
                )

            else:
                cursor.execute(
                    """
                    INSERT INTO lesson_progress
                    (
                        student_id,
                        lesson_id,
                        is_completed,
                        completed_at
                    )
                    VALUES (%s, %s, 1, CURRENT_TIMESTAMP)
                    """,
                    (student_id, lesson_id)
                )

        connection.commit()

        return {
            "status": "success",
            "message": "Lesson completed successfully!",
            "lesson_id": lesson_id,
            "course_id": course_id,
            "next_lesson_unlocked": True
        }

    except HTTPException:
        raise

    except pymysql.MySQLError as error:
        if connection:
            connection.rollback()

        raise HTTPException(
            status_code=503,
            detail=f"Unable to complete lesson: {error}"
        )

    finally:
        if connection:
            connection.close()


# ==========================================
# GET COURSE VIDEO AND UNLOCK STATUS
# ==========================================

@app.get("/api/courses/{course_id}/video")
def get_course_video(
    course_id: int,
    current_user: dict = Depends(get_current_user)
):
    connection = None

    try:
        if current_user["role"] != "student":
            raise HTTPException(
                status_code=403,
                detail="Only students can access course videos."
            )

        student_id = current_user["user_id"]
        connection = get_db_connection()

        with connection.cursor(
            pymysql.cursors.DictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT enrollment_id
                FROM enrollments
                WHERE student_id = %s
                AND course_id = %s
                AND status IN ('Active', 'Completed')
                """,
                (student_id, course_id)
            )

            if not cursor.fetchone():
                raise HTTPException(
                    status_code=403,
                    detail="Please enroll in this course first."
                )

            cursor.execute(
                """
                SELECT COUNT(*) AS total_lessons
                FROM lessons
                WHERE course_id = %s
                """,
                (course_id,)
            )

            total_lessons = cursor.fetchone()["total_lessons"]

            if total_lessons == 0:
                raise HTTPException(
                    status_code=404,
                    detail="No lessons found for this course."
                )

            cursor.execute(
                """
                SELECT COUNT(DISTINCT l.lesson_id) AS completed_lessons
                FROM lessons l
                INNER JOIN lesson_progress lp
                    ON lp.lesson_id = l.lesson_id
                WHERE l.course_id = %s
                AND lp.student_id = %s
                AND lp.is_completed = 1
                """,
                (course_id, student_id)
            )

            completed_lessons = cursor.fetchone()["completed_lessons"]

            cursor.execute(
                """
                SELECT lesson_id, title, video_url
                FROM lessons
                WHERE course_id = %s
                AND video_url IS NOT NULL
                ORDER BY lesson_order ASC
                LIMIT 1
                """,
                (course_id,)
            )

            video = cursor.fetchone()

            if not video:
                raise HTTPException(
                    status_code=404,
                    detail="No video found for this course."
                )

            if completed_lessons < total_lessons:
                return {
                    "status": "success",
                    "course_id": course_id,
                    "is_unlocked": False,
                    "completed_lessons": completed_lessons,
                    "total_lessons": total_lessons,
                    "message": "Complete all lessons to unlock the video."
                }

            video_id = extract_youtube_video_id(video["video_url"])

            if not video_id:
                raise HTTPException(
                    status_code=500,
                    detail="Invalid YouTube video URL in database."
                )

            cursor.execute(
                """
                SELECT is_completed, completed_at
                FROM video_progress
                WHERE student_id = %s
                AND course_id = %s
                """,
                (student_id, course_id)
            )

            video_progress = cursor.fetchone()

        return {
            "status": "success",
            "course_id": course_id,
            "is_unlocked": True,
            "video_id": video_id,
            "video_url": video["video_url"],
            "embed_url": build_youtube_embed_url(video_id),
            "video_title": video["title"],
            "is_completed": (
                bool(video_progress["is_completed"])
                if video_progress else False
            ),
            "completed_at": (
                str(video_progress["completed_at"])
                if video_progress and video_progress["completed_at"]
                else None
            )
        }

    except HTTPException:
        raise

    except pymysql.MySQLError as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to fetch course video: {error}"
        )

    finally:
        if connection:
            connection.close()


# ==========================================
# MARK COURSE VIDEO AS COMPLETED
# ==========================================

@app.post("/api/courses/{course_id}/video/complete")
def complete_course_video(
    course_id: int,
    current_user: dict = Depends(get_current_user)
):
    connection = None

    try:
        if current_user["role"] != "student":
            raise HTTPException(
                status_code=403,
                detail="Only students can complete course videos."
            )

        student_id = current_user["user_id"]
        connection = get_db_connection()

        with connection.cursor(
            pymysql.cursors.DictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT enrollment_id
                FROM enrollments
                WHERE student_id = %s
                AND course_id = %s
                AND status IN ('Active', 'Completed')
                """,
                (student_id, course_id)
            )

            if not cursor.fetchone():
                raise HTTPException(
                    status_code=403,
                    detail="Please enroll in this course first."
                )

            cursor.execute(
                """
                SELECT COUNT(*) AS total_lessons
                FROM lessons
                WHERE course_id = %s
                """,
                (course_id,)
            )

            total_lessons = cursor.fetchone()["total_lessons"]

            if total_lessons == 0:
                raise HTTPException(
                    status_code=404,
                    detail="No lessons found for this course."
                )

            cursor.execute(
                """
                SELECT COUNT(DISTINCT l.lesson_id) AS completed_lessons
                FROM lessons l
                INNER JOIN lesson_progress lp
                    ON lp.lesson_id = l.lesson_id
                WHERE l.course_id = %s
                AND lp.student_id = %s
                AND lp.is_completed = 1
                """,
                (course_id, student_id)
            )

            completed_lessons = cursor.fetchone()["completed_lessons"]

            if completed_lessons < total_lessons:
                raise HTTPException(
                    status_code=403,
                    detail="Complete all lessons before completing the video."
                )

            cursor.execute(
                """
                SELECT video_url
                FROM lessons
                WHERE course_id = %s
                AND video_url IS NOT NULL
                ORDER BY lesson_order ASC
                LIMIT 1
                """,
                (course_id,)
            )

            video = cursor.fetchone()

            if not video:
                raise HTTPException(
                    status_code=404,
                    detail="No video found for this course."
                )

            video_id = extract_youtube_video_id(video["video_url"])

            if not video_id:
                raise HTTPException(
                    status_code=500,
                    detail="Invalid YouTube video URL in database."
                )

            cursor.execute(
                """
                INSERT INTO video_progress
                (
                    student_id,
                    course_id,
                    video_id,
                    is_completed,
                    completed_at
                )
                VALUES (%s, %s, %s, 1, CURRENT_TIMESTAMP)
                ON DUPLICATE KEY UPDATE
                    video_id = VALUES(video_id),
                    is_completed = 1,
                    completed_at = CURRENT_TIMESTAMP
                """,
                (student_id, course_id, video_id)
            )

        connection.commit()

        return {
            "status": "success",
            "message": "Course video completed successfully!",
            "student_id": student_id,
            "course_id": course_id,
            "video_id": video_id,
            "is_completed": True,
            "assessment_unlocked": True
        }

    except HTTPException:
        raise

    except pymysql.MySQLError as error:
        if connection:
            connection.rollback()

        raise HTTPException(
            status_code=503,
            detail=f"Unable to save video completion: {error}"
        )

    finally:
        if connection:
            connection.close()
