
import os
from pathlib import Path
import pymysql
from dotenv import load_dotenv

# Load .env file from backend folder
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# MySQL / TiDB configuration
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_NAME = os.getenv("DB_NAME", "learnsphere")

# CA certificate path for Render / TiDB Cloud
DB_SSL_CA = os.getenv(
    "DB_SSL_CA",
    "/etc/ssl/certs/ca-certificates.crt"
)


def get_db_connection():

    if not DB_PASSWORD:
        raise ValueError(
            "MySQL password is missing. Check environment variables."
        )

    connection_options = {}

    # Enable verified TLS for cloud database connections
    if DB_HOST not in ("localhost", "127.0.0.1"):
        connection_options.update({
            "ssl_ca": DB_SSL_CA,
            "ssl_verify_cert": True,
            "ssl_verify_identity": True
        })

    connection = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        port=DB_PORT,
        database=DB_NAME,
        charset="utf8mb4",
        connect_timeout=10,
        read_timeout=10,
        write_timeout=10,
        autocommit=True,
        **connection_options
    )

    return connection
