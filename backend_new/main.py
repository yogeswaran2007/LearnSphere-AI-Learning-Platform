
import os
import re
from urllib.parse import urlparse, parse_qs

import pymysql
from pymysql.err import IntegrityError
from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
    BackgroundTasks,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from auth import (
    create_access_token,
    hash_password,
    verify_password,
    decode_access_token,
)
from database import get_db_connection
from schemas import LoginRequest, RegisterRequest
from assessment_routes import router as assessment_router
from learning_email_service import send_enrollment_email


# =====================================================
# APPLICATION CONFIGURATION
# =====================================================

app = FastAPI(
    title="LearnSphere API",
    description="AI-Based Online Learning Platform",
    version="2.0.0",
)


default_origins = [
    "http://localhost:5173",
    "https://yogeswaran2007.github.io",
]

extra_origins = [
    origin.strip().rstrip("/")
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
]

allowed_origins = list(
    dict.fromkeys(default_origins + extra_origins)
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=600,
)


app.include_router(assessment_router)

security = HTTPBearer(auto_error=False)


# =====================================================
# DATABASE HELPER
# =====================================================

def get_connection():
    return get_db_connection()


# =====================================================
# BACKGROUND EMAIL HELPER
# =====================================================

def send_enrollment_email_safely(
    email: str,
    full_name: str,
    course_title: str,
):
    """
    Send enrollment email in the background.
    Email failure must not affect course enrollment.
    """
    try:
        send_enrollment_email(
            email,
            full_name,
            course_title,
        )

        print(
            f"Enrollment email sent successfully to {email}",
            flush=True,
        )

    except Exception as email_error:
        print(
            f"Background enrollment email error: {email_error}",
            flush=True,
        )


# =====================================================
# JWT AUTHENTICATION
# =====================================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(credentials.credentials)

    if not payload:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    subject = payload.get("sub")
    role = payload.get("role")

    try:
        user_id = int(subject)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Invalid access token.",
        )

    if not role:
        raise HTTPException(
            status_code=401,
            detail="Invalid access token.",
        )

    return {
        "user_id": user_id,
        "role": role,
    }


# =====================================================
# YOUTUBE HELPERS
# =====================================================

def extract_youtube_video_id(video_url: str):
    if not video_url or not isinstance(video_url, str):
        return None

    raw_value = video_url.strip()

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
            parts = [
                part for part in parsed_url.path.split("/") if part
            ]

            if len(parts) >= 2 and parts[0] in {
                "embed", "shorts", "live", "v"
            }:
                video_id = parts[1]

    elif hostname in {
        "youtube-nocookie.com",
        "www.youtube-nocookie.com",
    }:
        parts = [
            part for part in parsed_url.path.split("/") if part
        ]

        if len(parts) >= 2 and parts[0] == "embed":
            video_id = parts[1]

    if not video_id:
        return None

    video_id = video_id.split("?")[0].split("&")[0].strip()

    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        return None

    return video_id


def build_youtube_embed_url(video_id: str):
    return (
        f"https://www.youtube.com/embed/{video_id}"
        "?enablejsapi=1&playsinline=1&rel=0"
    )


# =====================================================
# HOME AND HEALTH
# =====================================================

@app.get("/")
def home():
    return {
        "project": "LearnSphere",
        "message": "Welcome to LearnSphere API",
        "status": "Running",
    }


@app.get("/health")
@app.get("/api/health")
def health_check():
    return {
        "status": "success",
        "message": "LearnSphere API is working",
        "version": "2.0.0",
    }


@app.get("/api/status")
def api_status():
    return {
        "application": "LearnSphere",
        "backend": "FastAPI",
        "database": "TiDB Cloud",
        "authentication": "JWT + Argon2",
        "status": "Active",
    }


# =====================================================
# DATABASE CHECK
# =====================================================

@app.get("/database-check")
@app.get("/api/database-check")
def database_check():
    connection = None

    try:
        connection = get_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT DATABASE() AS db_name, VERSION() AS db_version"
            )
            result = cursor.fetchone()

        return {
            "status": "success",
            "message": "TiDB database connected successfully",
            "database": result["db_name"],
            "version": result["db_version"],
        }

    except Exception as exc:
        print(
            f"Database check error: {type(exc).__name__}: {exc}",
            flush=True,
        )
        raise HTTPException(
            status_code=500,
            detail="Database connection failed.",
        )

    finally:
        if connection:
            connection.close()


@app.get("/database-schema")
def database_schema():
    connection = None

    try:
        connection = get_connection()

        with connection.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()

        return {
            "status": "success",
            "tables": tables,
        }

    except Exception as exc:
        print(f"Schema error: {exc}", flush=True)
        raise HTTPException(
            status_code=500,
            detail="Unable to read database schema.",
        )

    finally:
        if connection:
            connection.close()


# =====================================================
# REGISTER
# =====================================================

@app.post("/api/register")
def register(data: RegisterRequest):
    connection = None
    email = str(data.email).strip().lower()

    try:
        connection = get_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT user_id
                FROM users
                WHERE LOWER(email) = %s
                """,
                (email,),
            )

            if cursor.fetchone():
                raise HTTPException(
                    status_code=409,
                    detail="This email is already registered.",
                )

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
                    data.full_name.strip(),
                    email,
                    hash_password(data.password),
                    data.role,
                ),
            )

            user_id = cursor.lastrowid

        connection.commit()

        return {
            "status": "success",
            "message": "Registration successful! Please login.",
            "user_id": user_id,
            "email": email,
            "verification_required": False,
        }

    except HTTPException:
        if connection:
            connection.rollback()
        raise

    except IntegrityError:
        if connection:
            connection.rollback()

        raise HTTPException(
            status_code=409,
            detail="This email is already registered.",
        )

    except Exception as exc:
        if connection:
            connection.rollback()

        print(f"Registration error: {exc}", flush=True)

        raise HTTPException(
            status_code=500,
            detail="Registration failed.",
        )

    finally:
        if connection:
            connection.close()


# =====================================================
# LOGIN
# =====================================================

@app.post("/api/login")
def login(data: LoginRequest):
    connection = None
    email = str(data.email).strip().lower()

    try:
        connection = get_connection()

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
                (email,),
            )

            user = cursor.fetchone()

        if not user:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password.",
            )

        if not user["is_active"]:
            raise HTTPException(
                status_code=403,
                detail="Your account is inactive.",
            )

        if not verify_password(
            data.password,
            user["password_hash"],
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password.",
            )

        access_token = create_access_token(
            user["user_id"],
            user["role"],
        )

        return {
            "status": "success",
            "message": "Login successful!",
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "user_id": user["user_id"],
                "full_name": user["full_name"],
                "email": user["email"],
                "role": user["role"],
            },
        }

    except HTTPException:
        raise

    except Exception as exc:
        print(f"Login error: {exc}", flush=True)

        raise HTTPException(
            status_code=500,
            detail="Login failed.",
        )

    finally:
        if connection:
            connection.close()


# =====================================================
# GET PUBLISHED COURSES
# =====================================================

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
            "courses": courses,
        }

    except Exception as exc:
        print(f"Get courses error: {exc}", flush=True)

        raise HTTPException(
            status_code=500,
            detail="Unable to fetch courses.",
        )

    finally:
        if connection:
            connection.close()


# =====================================================
# ENROLL IN COURSE
# =====================================================

@app.post("/api/courses/{course_id}/enroll")
def enroll_course(
    course_id: int,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
):
    connection = None

    try:
        if current_user["role"] != "student":
            raise HTTPException(
                status_code=403,
                detail="Only students can enroll in courses.",
            )

        student_id = current_user["user_id"]
        connection = get_connection()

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
                (course_id,),
            )

            course = cursor.fetchone()

            if not course:
                raise HTTPException(
                    status_code=404,
                    detail="Course not found or unavailable.",
                )

            cursor.execute(
                """
                SELECT enrollment_id
                FROM enrollments
                WHERE student_id = %s
                AND course_id = %s
                """,
                (student_id, course_id),
            )

            if cursor.fetchone():
                raise HTTPException(
                    status_code=409,
                    detail="You are already enrolled in this course.",
                )

            cursor.execute(
                """
                SELECT full_name, email
                FROM users
                WHERE user_id = %s
                """,
                (student_id,),
            )

            student = cursor.fetchone()

            cursor.execute(
                """
                INSERT INTO enrollments
                    (student_id, course_id, status)
                VALUES (%s, %s, 'Active')
                """,
                (student_id, course_id),
            )

            enrollment_id = cursor.lastrowid

        # Save enrollment before scheduling the email.
        connection.commit()

        email_queued = False

        if student and student.get("email"):
            background_tasks.add_task(
                send_enrollment_email_safely,
                student["email"],
                student.get("full_name") or "Learner",
                course["title"],
            )
            email_queued = True

        return {
            "status": "success",
            "message": "Course enrollment successful!",
            "email_notification_sent": False,
            "email_notification_queued": email_queued,
            "enrollment_id": enrollment_id,
            "student_id": student_id,
            "course_id": course_id,
            "course_title": course["title"],
            "enrollment_status": "Active",
        }

    except HTTPException:
        if connection:
            connection.rollback()
        raise

    except IntegrityError:
        if connection:
            connection.rollback()

        raise HTTPException(
            status_code=409,
            detail="You are already enrolled in this course.",
        )

    except Exception as exc:
        if connection:
            connection.rollback()

        print(f"Enrollment error: {exc}", flush=True)

        raise HTTPException(
            status_code=503,
            detail="Course enrollment failed.",
        )

    finally:
        if connection:
            connection.close()


# =====================================================
# GET COURSE LESSONS
# =====================================================

@app.get("/api/courses/{course_id}/lessons")
def get_course_lessons(
    course_id: int,
    current_user: dict = Depends(get_current_user),
):
    connection = None

    try:
        if current_user["role"] != "student":
            raise HTTPException(
                status_code=403,
                detail="Only students can access lessons.",
            )

        student_id = current_user["user_id"]
        connection = get_connection()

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
                (student_id, course_id),
            )

            if not cursor.fetchone():
                raise HTTPException(
                    status_code=403,
                    detail="Please enroll in this course first.",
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
                (course_id,),
            )

            lessons = cursor.fetchall()

            if not lessons:
                raise HTTPException(
                    status_code=404,
                    detail="No lessons found for this course.",
                )

            cursor.execute(
                """
                SELECT lesson_id
                FROM lesson_progress
                WHERE student_id = %s
                AND is_completed = 1
                """,
                (student_id,),
            )

            completed_ids = {
                row["lesson_id"]
                for row in cursor.fetchall()
            }

            results = []

            for index, lesson in enumerate(lessons):
                if index == 0:
                    unlocked = True
                else:
                    previous_id = lessons[index - 1]["lesson_id"]
                    unlocked = previous_id in completed_ids

                results.append({
                    **lesson,
                    "is_unlocked": unlocked,
                    "is_completed": (
                        lesson["lesson_id"] in completed_ids
                    ),
                })

        return {
            "status": "success",
            "course_id": course_id,
            "lessons": results,
        }

    except HTTPException:
        raise

    except Exception as exc:
        print(f"Get lessons error: {exc}", flush=True)

        raise HTTPException(
            status_code=503,
            detail="Unable to fetch lessons.",
        )

    finally:
        if connection:
            connection.close()


# =====================================================
# COMPLETE LESSON
# =====================================================

@app.post("/api/lessons/{lesson_id}/complete")
def complete_lesson(
    lesson_id: int,
    current_user: dict = Depends(get_current_user),
):
    connection = None

    try:
        if current_user["role"] != "student":
            raise HTTPException(
                status_code=403,
                detail="Only students can complete lessons.",
            )

        student_id = current_user["user_id"]
        connection = get_connection()

        with connection.cursor(
            pymysql.cursors.DictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT lesson_id, course_id, lesson_order
                FROM lessons
                WHERE lesson_id = %s
                """,
                (lesson_id,),
            )

            lesson = cursor.fetchone()

            if not lesson:
                raise HTTPException(
                    status_code=404,
                    detail="Lesson not found.",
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
                (student_id, course_id),
            )

            if not cursor.fetchone():
                raise HTTPException(
                    status_code=403,
                    detail="Please enroll in this course first.",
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
                (course_id, lesson["lesson_order"]),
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
                    (student_id, previous_lesson["lesson_id"]),
                )

                if not cursor.fetchone():
                    raise HTTPException(
                        status_code=403,
                        detail="Complete the previous lesson first.",
                    )

            cursor.execute(
                """
                SELECT progress_id, is_completed
                FROM lesson_progress
                WHERE student_id = %s
                AND lesson_id = %s
                LIMIT 1
                """,
                (student_id, lesson_id),
            )

            existing = cursor.fetchone()

            if existing:
                if existing["is_completed"]:
                    return {
                        "status": "success",
                        "message": "Lesson already completed.",
                        "lesson_id": lesson_id,
                    }

                cursor.execute(
                    """
                    UPDATE lesson_progress
                    SET is_completed = 1,
                        completed_at = CURRENT_TIMESTAMP
                    WHERE progress_id = %s
                    """,
                    (existing["progress_id"],),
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
                    (student_id, lesson_id),
                )

        connection.commit()

        return {
            "status": "success",
            "message": "Lesson completed successfully!",
            "lesson_id": lesson_id,
            "course_id": course_id,
            "next_lesson_unlocked": True,
        }

    except HTTPException:
        if connection:
            connection.rollback()
        raise

    except Exception as exc:
        if connection:
            connection.rollback()

        print(f"Complete lesson error: {exc}", flush=True)

        raise HTTPException(
            status_code=503,
            detail="Unable to complete lesson.",
        )

    finally:
        if connection:
            connection.close()


# =====================================================
# GET COURSE VIDEO
# =====================================================

@app.get("/api/courses/{course_id}/video")
def get_course_video(
    course_id: int,
    current_user: dict = Depends(get_current_user),
):
    connection = None

    try:
        if current_user["role"] != "student":
            raise HTTPException(
                status_code=403,
                detail="Only students can access course videos.",
            )

        student_id = current_user["user_id"]
        connection = get_connection()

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
                (student_id, course_id),
            )

            if not cursor.fetchone():
                raise HTTPException(
                    status_code=403,
                    detail="Please enroll in this course first.",
                )

            cursor.execute(
                """
                SELECT COUNT(*) AS total_lessons
                FROM lessons
                WHERE course_id = %s
                """,
                (course_id,),
            )

            total = cursor.fetchone()["total_lessons"]

            if total == 0:
                raise HTTPException(
                    status_code=404,
                    detail="No lessons found for this course.",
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
                (course_id, student_id),
            )

            completed = cursor.fetchone()["completed_lessons"]

            cursor.execute(
                """
                SELECT lesson_id, title, video_url
                FROM lessons
                WHERE course_id = %s
                AND video_url IS NOT NULL
                ORDER BY lesson_order ASC
                LIMIT 1
                """,
                (course_id,),
            )

            video = cursor.fetchone()

            if not video:
                raise HTTPException(
                    status_code=404,
                    detail="No video found for this course.",
                )

            if completed < total:
                return {
                    "status": "success",
                    "course_id": course_id,
                    "is_unlocked": False,
                    "completed_lessons": completed,
                    "total_lessons": total,
                    "message": "Complete all lessons to unlock the video.",
                }

            video_id = extract_youtube_video_id(video["video_url"])

            if not video_id:
                raise HTTPException(
                    status_code=500,
                    detail="Invalid YouTube video URL in database.",
                )

            cursor.execute(
                """
                SELECT is_completed, completed_at
                FROM video_progress
                WHERE student_id = %s
                AND course_id = %s
                """,
                (student_id, course_id),
            )

            progress = cursor.fetchone()

        return {
            "status": "success",
            "course_id": course_id,
            "is_unlocked": True,
            "video_id": video_id,
            "video_url": video["video_url"],
            "embed_url": build_youtube_embed_url(video_id),
            "video_title": video["title"],
            "is_completed": (
                bool(progress["is_completed"]) if progress else False
            ),
            "completed_at": (
                str(progress["completed_at"])
                if progress and progress["completed_at"]
                else None
            ),
        }

    except HTTPException:
        raise

    except Exception as exc:
        print(f"Get video error: {exc}", flush=True)

        raise HTTPException(
            status_code=503,
            detail="Unable to fetch course video.",
        )

    finally:
        if connection:
            connection.close()



# =====================================================
# COMPLETE COURSE VIDEO
# =====================================================

@app.post("/api/courses/{course_id}/video/complete")
def complete_course_video(
    course_id: int,
    current_user: dict = Depends(get_current_user),
):
    connection = None

    try:
        if current_user["role"] != "student":
            raise HTTPException(
                status_code=403,
                detail="Only students can complete course videos.",
            )

        student_id = current_user["user_id"]
        connection = get_connection()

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
                (student_id, course_id),
            )

            if not cursor.fetchone():
                raise HTTPException(
                    status_code=403,
                    detail="Please enroll in this course first.",
                )

            cursor.execute(
                """
                SELECT COUNT(*) AS total_lessons
                FROM lessons
                WHERE course_id = %s
                """,
                (course_id,),
            )

            total = cursor.fetchone()["total_lessons"]

            if total == 0:
                raise HTTPException(
                    status_code=404,
                    detail="No lessons found for this course.",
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
                (course_id, student_id),
            )

            completed = cursor.fetchone()["completed_lessons"]

            if completed < total:
                raise HTTPException(
                    status_code=403,
                    detail="Complete all lessons before completing the video.",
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
                (course_id,),
            )

            video = cursor.fetchone()

            if not video:
                raise HTTPException(
                    status_code=404,
                    detail="No video found for this course.",
                )

            video_id = extract_youtube_video_id(video["video_url"])

            if not video_id:
                raise HTTPException(
                    status_code=500,
                    detail="Invalid YouTube video URL.",
                )

            cursor.execute(
                """
                SELECT video_progress_id
                FROM video_progress
                WHERE student_id = %s
                AND course_id = %s
                LIMIT 1
                """,
                (student_id, course_id),
            )

            existing = cursor.fetchone()

            if existing:
                cursor.execute(
                    """
                    UPDATE video_progress
                    SET video_id = %s,
                        is_completed = 1,
                        completed_at = CURRENT_TIMESTAMP
                    WHERE video_progress_id = %s
                    """,
                    (video_id, existing["video_progress_id"]),
                )

            else:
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
                    """,
                    (student_id, course_id, video_id),
                )

        connection.commit()

        return {
            "status": "success",
            "message": "Course video completed successfully!",
            "student_id": student_id,
            "course_id": course_id,
            "video_id": video_id,
            "is_completed": True,
            "assessment_unlocked": True,
        }

    except HTTPException:
        if connection:
            connection.rollback()
        raise

    except Exception as exc:
        if connection:
            connection.rollback()

        print(f"Complete video error: {exc}", flush=True)

        raise HTTPException(
            status_code=503,
            detail="Unable to save video completion.",
        )

    finally:
        if connection:
            connection.close()
