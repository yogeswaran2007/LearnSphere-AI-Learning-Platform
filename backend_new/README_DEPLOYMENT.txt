LearnSphere backend_new deployment package

Files:
- main.py
- auth.py
- database.py
- schemas.py
- requirements.txt
- .gitignore
- .env.example

Local setup (run inside backend_new):
1. python -m venv .venv
2. .\.venv\Scripts\Activate.ps1
3. python -m pip install -r requirements.txt
4. Create .env using .env.example and fill in secrets locally.
5. python -m uvicorn main:app --host 127.0.0.1 --port 8002

Render:
- Root Directory: backend_new (if this folder is inside repository root)
- Build Command: pip install -r requirements.txt
- Start Command: uvicorn main:app --host 0.0.0.0 --port $PORT
- Add DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME, JWT_SECRET_KEY as Render environment variables.
- Do not upload .env or .venv to GitHub.

Important:
- This version keeps the provided simplified registration behavior: is_verified is set to 1 and email verification is bypassed.
- It only implements the routes shown in the supplied code (register/login/health/database checks/status).
- It does not yet implement courses, lessons, enrollments, assessments, progress, reviews, certificates, email OTP, or protected-user endpoints. Do not replace the existing live backend until the frontend's required API routes and response formats have been checked.
