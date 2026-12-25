# 🎓 LearnSphere – AI-Based Online Learning Platform

LearnSphere is a web-based online learning platform designed to provide students with an interactive and structured learning experience. It allows users to explore courses, enroll in courses, complete lessons, attend assessments, and earn certificates.

## 🚀 Features

- **User Authentication** – Secure registration and login using JWT authentication.
- **Password Security** – Password hashing using Argon2.
- **Email Notifications** – Automated emails for registration, login, and course enrollment.
- **Course Management** – Browse and explore available courses.
- **Course Enrollment** – Students can enroll in courses.
- **Sequential Learning** – Complete lessons in order to unlock the next lesson.
- **Video Learning** – YouTube-based learning resources.
- **Assessments** – Take 10-question assessments after completing lessons.
- **Pass/Fail Evaluation** – Assessment results are calculated automatically. Students need 50% or above to pass.
- **PDF Certificates** – Generate certificates after successful completion.
- **Student Dashboard** – Track learning progress and course activities.

## 🛠️ Technologies Used

### Frontend
- React.js
- Vite
- HTML
- CSS
- JavaScript

### Backend
- Python
- FastAPI
- JWT Authentication
- Argon2 Password Hashing

### Database
- MySQL

### Tools
- Visual Studio Code
- Git & GitHub
- Swagger UI
- Gmail SMTP

## 📂 Project Structure

```text
LearnSphere/
│
├── backend/
│   ├── main.py
│   ├── auth.py
│   ├── database.py
│   ├── schemas.py
│   ├── email_service.py
│   ├── learning_email_service.py
│   ├── assessment_routes.py
│   ├── requirements.txt
│   └── *.sql
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── Dashboard.jsx
│   │   ├── Dashboard.css
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
│
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/yogeswaran2007/LearnSphere-AI-Learning-Platform.git
cd LearnSphere-AI-Learning-Platform
```

### 2. Backend Setup

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment on Windows:

```powershell
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file inside the `backend` folder.

Configure the following variables with your own local credentials:

```env
DB_HOST=localhost
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
DB_PORT=3306
DB_NAME=learnsphere

JWT_SECRET_KEY=your_secret_key

SMTP_EMAIL=your_gmail_address
SMTP_APP_PASSWORD=your_gmail_app_password
```

**Important:** Never upload your actual `.env` file or passwords to GitHub.

### 4. Database Setup

1. Start MySQL Server.
2. Create a database named `learnsphere`.
3. Execute the required SQL setup and seed files from the `backend` folder.
4. Ensure the database connection settings match your `.env` file.

### 5. Run the Backend

From the `backend` directory:

```bash
python -m uvicorn main:app --reload
```

Backend URL:

http://127.0.0.1:8000

API Documentation:

http://127.0.0.1:8000/docs

### 6. Frontend Setup

Open a new terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend URL:

http://localhost:5173

## 🎯 Project Objective

The main objective of LearnSphere is to make online education more accessible and organized through a structured learning environment. It combines course management, sequential lessons, assessments, progress tracking, and certificate generation in one platform.

## 👨‍💻 Developer

**Yogeswaran S**

B.Tech – Artificial Intelligence and Data Science

VSB Engineering College

## 🔗 GitHub Repository

https://github.com/yogeswaran2007/LearnSphere-AI-Learning-Platform

---

⭐ If you find this project useful, feel free to explore the repository!
