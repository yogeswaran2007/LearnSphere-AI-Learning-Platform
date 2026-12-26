from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pymysql.err import IntegrityError

from auth import create_access_token, hash_password, verify_password
from database import get_db_connection
from schemas import LoginRequest, RegisterRequest

app = FastAPI(
    title="LearnSphere API",
    description="AI-Based Online Learning Platform",
    version="1.0.1",
)

# Add any additional frontend origins through the CORS_ORIGINS environment variable.
import os

default_origins = [
    "http://localhost:5173",
    "https://yogeswaran2007.github.io",
]
extra_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(dict.fromkeys(default_origins + extra_origins)),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Welcome to LearnSphere API", "status": "Running"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "backend": "LearnSphere", "version": "1.0.1"}


@app.get("/database-check")
def database_check():
    connection = None
    try:
        connection = get_db_connection()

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
            f"TiDB connection error: {type(exc).__name__}: {exc}",
            flush=True
        )
        raise HTTPException(
            status_code=500,
            detail="Database connection failed."
        )

    finally:
        if connection:
            connection.close()


@app.get("/database-schema")
def database_schema():
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            cursor.execute("DESCRIBE users")
            users_columns = cursor.fetchall()
        return {
            "status": "success",
            "tables": tables,
            "users_table_columns": users_columns,
        }
    except Exception:
        raise HTTPException(status_code=500, detail="Unable to read database schema.")
    finally:
        if connection:
            connection.close()


@app.post("/api/register")
def register(data: RegisterRequest):
    connection = None
    normalized_email = str(data.email).lower().strip()
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO users
                    (full_name, email, password_hash, role, is_active, is_verified)
                VALUES (%s, %s, %s, %s, 1, 1)
                """,
                (
                    data.full_name.strip(),
                    normalized_email,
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
            "email": normalized_email,
            "verification_required": False,
        }
    except IntegrityError:
        if connection:
            connection.rollback()
        raise HTTPException(
            status_code=409,
            detail="This email is already registered.",
        )
    except HTTPException:
        if connection:
            connection.rollback()
        raise
    except Exception:
        if connection:
            connection.rollback()
        raise HTTPException(status_code=500, detail="Registration failed.")
    finally:
        if connection:
            connection.close()


@app.post("/api/login")
def login(data: LoginRequest):
    connection = None
    normalized_email = str(data.email).lower().strip()
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT user_id, full_name, email, password_hash, role, is_active
                FROM users
                WHERE email = %s
                """,
                (normalized_email,),
            )
            user = cursor.fetchone()

        if not user:
            raise HTTPException(status_code=401, detail="Invalid email or password.")
        if not user["is_active"]:
            raise HTTPException(status_code=403, detail="Your account is inactive.")
        if not verify_password(data.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid email or password.")

        access_token = create_access_token(user["user_id"], user["role"])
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
    except Exception:
        raise HTTPException(status_code=500, detail="Login failed.")
    finally:
        if connection:
            connection.close()


@app.get("/api/status")
def api_status():
    return {
        "application": "LearnSphere",
        "backend": "FastAPI",
        "database": "TiDB Cloud",
        "authentication": "JWT + Argon2",
        "status": "Active",
    }
