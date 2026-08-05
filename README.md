# 📬 Smart Email Management System (Django + Supabase PostgreSQL + Channels + AI)

A full-stack, enterprise-grade **Smart Email Management System** inspired by Gmail and Outlook, built using **Django**, **Django REST Framework**, **Supabase PostgreSQL**, **Django Channels (WebSockets)**, **Celery + Redis**, and **Docker/Kubernetes**.

---

## 🌟 Key Features & Architecture

### 1. 📊 Interactive Email Dashboard & Analytics
* **Metric Cards**: Real-time counters for Total Emails, Unread, Sent, Drafts, Spam, and Starred emails.
* **Visual Analytics**: Interactive **Chart.js** line charts for daily email volume trends and doughnut charts for category distributions (*Important*, *Social*, *Promotions*, *Spam*).

### 2. 🔑 Gmail Direct Login & Live IMAP Syncing
* **Direct Connect**: Sign in using any Gmail address and 16-character Google App Password.
* **Live IMAP Email Fetcher (`imap.gmail.com:993`)**: Pulls real, original live emails directly from Google IMAP servers over SSL into your Supabase PostgreSQL database.
* **Automatic Space Sanitization**: Automatically cleans 16-digit Google App Passwords (`xxxx xxxx xxxx xxxx` $\to$ `xxxxxxxxxxxxxxxx`).

### 3. ✉️ Real Live SMTP Email Composing & Dispatching
* **Live SMTP Delivery (`smtp.gmail.com:587`)**: Composed emails are delivered live to recipient inboxes using TLS encryption.
* **Rich Compose Features**: File attachments (PDF, DOCX, ZIP, Images), 1-click Reusable Email Templates (Leave Request, Job Application, Meeting Invitation), Scheduled Sending, and a **10-Second Undo Send** banner.

### 4. 🤖 AI Email Assistant & Machine Learning Spam Classifier
* **ML Categorization**: Scans email content to categorize as *Important*, *Social*, *Promotions*, or *Spam*.
* **AI Writing Helper**: Generate instant smart replies, summarize long threads, rewrite tone (Formal/Casual), and translate messages.
* **Automated Rule Engine**: Custom user-defined filtering rules (e.g. Move to folder, Mark Spam, Auto-delete).

### 5. 💬 Real-Time WebSockets Live Chat Panel
* **Django Channels & Daphne ASGI**: Built-in real-time WebSocket connection (`ws://127.0.0.1:8000/ws/notifications/`).
* **Live Chat Widget**: Glassmorphic floating chat window with connection indicator (`🟢 Live Online`) and instant broadcast messaging.

### 6. 🛡️ Custom Admin Control Portal & Navigation
* **Dedicated Navigation Routes**:
  * Mailbox Dashboard: `http://127.0.0.1:8000/`
  * Connect Gmail & Sign In: `http://127.0.0.1:8000/login/`
  * Custom Admin Portal: `http://127.0.0.1:8000/admin-portal/`
* **Role-Based Access Control (RBAC)**: Manage users and promote roles (*Admin*, *User*, *Moderator*) dynamically from the UI.
* **Dynamic Header Profile**: Interactive top-right user profile header displaying current user avatar, email, and role badge with edit profile support.

---

## 🛠️ Tech Stack

* **Backend**: Python 3.13, Django 6.0, Django REST Framework, Daphne ASGI
* **Database**: Supabase PostgreSQL (Cloud) / SQLite (Local Fallback)
* **Real-Time WebSockets**: Django Channels (`InMemoryChannelLayer` / `RedisChannelLayer`)
* **Task Queue & Caching**: Celery + Redis
* **Frontend**: HTML5, Vanilla CSS Design System, JavaScript ES6+, Bootstrap 5, Chart.js
* **API Documentation**: OpenAPI / Swagger (`drf-spectacular`) at `/api/docs/`
* **Containerization & Deployment**: Docker, Docker Compose, Kubernetes Manifests (`k8s/`)

---

## 🚀 Quickstart & Setup Guide

### 1. Prerequisites
Ensure you have the following installed:
* Python 3.10+
* Git
* Redis (Optional, for Celery/Channels scaling)
* Docker & Docker Compose (Optional)

---

### 2. Installation & Local Execution

```bash
# 1. Clone the repository
git clone https://github.com/nidigondashivani-code/email_app.git
cd email_app

# 2. Create and activate a virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# 3. Install required dependencies
pip install -r requirements.txt

# 4. Configure Environment Variables (.env)
cp .env.example .env
```

#### Sample `.env` Configuration:
```env
DEBUG=True
SECRET_KEY=your-django-secret-key

# Supabase PostgreSQL Configuration
DB_ENGINE=django.db.backends.postgresql
DB_NAME=postgres
DB_USER=postgres.gsnehcsohhepjyufkbsj
DB_PASSWORD=your_supabase_password
DB_HOST=aws-0-ap-south-1.pooler.supabase.com
DB_PORT=5432

# Email Credentials
EMAIL_HOST_USER=nidigondashivani@gmail.com
EMAIL_HOST_PASSWORD=zahh zawn bfpv mpdm
```

```bash
# 5. Apply Database Migrations
python manage.py migrate

# 6. Run the Development Server (with ASGI Daphne WebSockets)
python manage.py runserver
```

Open your browser and navigate to **`http://127.0.0.1:8000/`**.

---

## 🐳 Docker Deployment

To run the full stack (Django, PostgreSQL, Redis, Celery, Channels) via Docker Compose:

```bash
docker-compose up --build -d
```

---

## 🚢 Kubernetes Deployment (K8s)

Deploy manifests located in the `k8s/` directory:

```bash
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
```

---

## 📑 API Endpoints Summary

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/api/emails/` | GET / POST | List emails by folder/category or Compose new email |
| `/api/auth/gmail-login/` | POST | Direct Gmail authentication & live IMAP sync |
| `/api/auth/update-profile/` | POST | Update user display name, email, and system role |
| `/api/dashboard/` | GET | High-level inbox stats & Chart.js analytics data |
| `/api/admin/users/` | GET / POST | Custom Admin Portal user management & role changes |
| `/api/ai/` | POST | AI writing assistant (reply, summarize, translate) |
| `/api/docs/` | GET | Interactive Swagger / OpenAPI documentation |

---

## 🧪 Running Unit Tests

```bash
python manage.py test --keepdb
```

---

## 👩‍💻 Author & Acknowledgments

* **Author**: Shivani Nidigonda
* **Program**: 10000 Coders Python Full-Stack Engineering
* **Project**: Smart Email Management System
