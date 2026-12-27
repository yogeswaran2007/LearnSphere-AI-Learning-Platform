LearnSphere deployment update

Keep the original backend folder unchanged. This package is intended for backend_new and the frontend deployment.

Backend files:
- main.py: current login/register/courses/enrollment/lessons/video APIs, plus assessment router.
- auth.py: JWT helpers and shared bearer dependency.
- assessment_routes.py: 10-question assessment, PASS/FAIL result, PDF certificate and protected download.
- learning_email_service.py: enrollment/result/certificate emails.
- assessment_setup.sql: creates certificates, assessment tables and seeds course questions.
- database.py / schemas.py / requirements.txt: deployment configuration.

Render service:
Root Directory: backend_new
Build Command: pip install -r requirements.txt
Start Command: uvicorn main:app --host 0.0.0.0 --port $PORT

Keep existing DB_* and JWT_SECRET_KEY Render variables. Add:
SMTP_EMAIL = Gmail address used to send LearnSphere emails
SMTP_APP_PASSWORD = Google App Password (not normal Gmail password)
CORS_ORIGINS = https://yogeswaran2007.github.io

Never commit .env or share SMTP/database secrets.

Database:
Select the TiDB database/schema `learnsphere`, then run backend_new/assessment_setup.sql once.
This script creates certificates/assessment tables and replaces assessment question rows with the supplied 10 questions for each of courses 1-6. It does not delete users, courses, enrollments, lesson progress, video progress, attempts or certificates.

Frontend:
The frontend files are in frontend/src. Dashboard now uses the Render API. App includes the dashboard entry, assessment form, result display and certificate download.

After deploying:
1. Log out of the website and log in again to obtain a fresh token.
2. Test enrollment and confirm the enrollment email arrives.
3. Complete all lessons and the course video.
4. Submit all 10 assessment answers.
5. Verify PASS at 50/100 or higher, FAIL below 50, result email, and certificate email attachment on PASS.
6. Check My Dashboard for enrolled/progress/completed courses and certificates.

Important:
Gmail email delivery requires SMTP_EMAIL and SMTP_APP_PASSWORD to be configured in Render. If those are missing, enrollment still saves, but the email_notification_sent response will be false and Render logs will show the mail error.
