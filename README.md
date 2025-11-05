# 🎓 Tutoring Platform

This is a comprehensive tutoring platform connecting parents, learners, and tutors with integrated Google Workspace features and payment processing.

## 🌟 Features

### Core Functionality
- ✅ **User Management** - Multi-role authentication (Parents, Tutors, Learners, Admins)
- ✅ **Enrollment System** - Request, review, and approval workflow
- ✅ **Session Scheduling** - Full calendar integration with reminders
- ✅ **Payment Processing** - Stripe integration with subscriptions
- ✅ **Progress Tracking** - Real-time updates and feedback
- ✅ **Assignment Management** - Create, submit, and grade assignments

### Google Integrations
- ✅ **Google Classroom** - Automatic classroom creation and management
- ✅ **Google Meet** - Instant video conference link generation
- ✅ **Google Calendar** - Session scheduling and sync
- ✅ **OAuth 2.0** - Secure user authentication

### Advanced Features
- ✅ **JWT Authentication** - Secure token-based auth
- ✅ **Role-Based Access Control** - Fine-grained permissions
- ✅ **Webhook Integration** - Real-time payment notifications
- ✅ **Background Tasks** - Celery for async operations
- ✅ **Admin Dashboard** - Comprehensive management interface

## 📊 Technical Stack

- **Backend**: Django 5.0.1 + Django REST Framework
- **Frontend**: HTML/CSS/JS with TailwindCSS
- **Database**: PostgreSQL 15+
- **Cache/Queue**: Redis + Celery
- **Authentication**: JWT (SimpleJWT)
- **APIs**: Google Classroom, Calendar, Meet
- **Payments**: Stripe

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- PostgreSQL 15+
- Redis
- Google Cloud Platform account
- Stripe account (for payments)

### Installation

1. **Clone and Setup**
```bash
git clone <repository-url>
cd tutoring-platform
```

2. **Backend Setup**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

3. **Environment Configuration**
```bash
cp .env.example .env
# Edit .env with your credentials
```

4. **Database Setup**
```bash
# Create PostgreSQL database
createdb tutoring_platform

# Run migrations
python manage.py makemigrations
python manage.py migrate
```

5. **Create Superuser**
```bash
python manage.py createsuperuser
```

6. **Google Cloud Setup**
- Create project in Google Cloud Console
- Enable APIs: Classroom, Calendar, Meet, People
- Create service account and download JSON
- Create OAuth 2.0 credentials
- Place `service-account.json` in backend/

7. **Start Services**
```bash
# Terminal 1 - Django
python manage.py runserver

# Terminal 2 - Celery Worker
celery -A tutoring_platform worker -l info

# Terminal 3 - Celery Beat (optional)
celery -A tutoring_platform beat -l info
```

### Frontend Setup

The frontend is built with HTML, CSS, and JavaScript. It uses TailwindCSS for styling. To view the frontend, open the `index.html` file in the `frontend` directory in your browser.

## 📖 API Documentation

### Base URL
```
http://localhost:8000/api/
```

### Authentication

**Login**
```bash
POST /api/users/login/
{
  "email": "user@example.com",
  "password": "password"
}
```

**Register**
```bash
POST /api/users/register/
{
  "email": "user@example.com",
  "password": "password",
  "password_confirm": "password",
  "first_name": "John",
  "last_name": "Doe",
  "role": "parent"
}
```

### Main Endpoints

| Module | Endpoint | Methods | Description |
|--------|----------|---------|-------------|
| Users | `/api/users/` | GET, POST | User management |
| Tutors | `/api/users/tutors/` | GET, POST | Tutor profiles |
| Learners | `/api/users/learners/` | GET, POST | Learner profiles |
| Enrollments | `/api/enrollments/requests/` | GET, POST | Enrollment requests |
| Sessions | `/api/sessions/sessions/` | GET, POST | Session scheduling |
| Assignments | `/api/sessions/assignments/` | GET, POST | Assignment management |
| Payments | `/api/payments/payments/` | GET, POST | Payment processing |
| Classroom | `/api/integrations/classroom/` | POST | Google Classroom |
| Calendar | `/api/integrations/calendar/` | POST | Google Calendar |

## 🧪 Testing

### Run API Tests
```bash
cd backend
python manage.py test
```

## 🏗️ Project Structure

```
tutoring-platform/
├── backend/                  # Django backend
│   ├── tutoring_platform/    # Main Django project
│   ├── users/                # User management
│   ├── enrollments/          # Enrollment system
│   ├── sessions/             # Session management
│   ├── payments/             # Payment processing
│   └── integrations/         # Google APIs
├── frontend/                 # Frontend application
│   ├── index.html
│   ├── assets/
│   ├── css/
│   ├── js/
│   └── pages/
└── .gitignore
```

## 🔒 Security

- ✅ JWT token authentication
- ✅ Password hashing (PBKDF2)
- ✅ CSRF protection
- ✅ SQL injection prevention
- ✅ XSS protection
- ✅ Rate limiting ready
- ✅ Environment-based secrets
- ✅ HTTPS enforcement (production)

## 🚢 Deployment

### Docker Deployment

```bash
docker-compose up -d
```

### Manual Deployment

1. Set `DEBUG=False` in production
2. Configure proper `ALLOWED_HOSTS`
3. Use production database
4. Set up HTTPS
5. Configure static file serving
6. Set up monitoring (Sentry)
7. Configure backup system

## 📞 Support

- Documentation: See `/docs` folder
- Issues: Create GitHub issue
- Email: support@tutoringplatform.com

## 📝 License

MIT License - See LICENSE file
