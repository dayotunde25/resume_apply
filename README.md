# AI Resume & Job Application Assistant

A comprehensive web application that helps users optimize their resumes, generate AI-powered cover letters, and track job applications. Built with Flask, MongoDB, and modern AI APIs.

## Features

- ✅ **Resume Upload & Parsing**: Upload PDF/Word CVs and extract key information
- ✅ **ATS Optimization**: Restructure resumes for Applicant Tracking Systems
- ✅ **AI Cover Letters**: Generate personalized cover letters from job descriptions
- ✅ **Job Application Tracker**: Track applications, statuses, and follow-ups
- ✅ **Export Functionality**: Export optimized resumes to PDF/Word
- ✅ **Freemium Model**: 1 CV + 1 cover letter free, premium for unlimited use
- ✅ **Payment Integration**: Paystack/Flutterwave support (₦ and $)
- ✅ **Referral System**: Invite 5 friends = 1 free month
- ✅ **Responsive Design**: Mobile-first Bootstrap 5 interface
- ✅ **User Authentication**: Secure login/registration system
- ✅ **Analytics Dashboard**: Track application success rates

## Tech Stack

- **Backend**: Python Flask
- **Frontend**: Bootstrap 5, HTML5, CSS3, JavaScript
- **Database**: MongoDB (primary) + MySQL (relational data)
- **AI Services**: Gemini, Openrouter, Groq APIs
- **Payments**: Paystack, Flutterwave, Stripe
- **Deployment**: Ready for Docker/Heroku/AWS

## Quick Start

### Prerequisites

- Python 3.8+
- MongoDB
- MySQL (optional)
- Redis (for background tasks)
- Git

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/ai-resume-assistant.git
   cd ai-resume-assistant
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys and configuration
   ```

5. **Set up databases**
   ```bash
   # MongoDB should be running on default port
   # Create MySQL database if using MySQL
   ```

6. **Run the application**
   ```bash
   python run.py
   ```

7. **Open in browser**
   ```
   http://localhost:5000
   ```

## Configuration

### Environment Variables

Copy `.env.example` to `.env` and configure:

```env
# Flask
SECRET_KEY=your-secret-key
DEBUG=True

# Databases
MONGODB_URI=mongodb://localhost:27017/resumeapp
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=password
MYSQL_DB=resumeapp

# AI APIs
GEMINI_API_KEY=your-gemini-key
OPENROUTER_API_KEY=your-openrouter-key
GROQ_API_KEY=your-groq-key

# Payments
PAYSTACK_SECRET_KEY=your-paystack-secret
PAYSTACK_PUBLIC_KEY=your-paystack-public
FLUTTERWAVE_SECRET_KEY=your-flutterwave-secret
FLUTTERWAVE_PUBLIC_KEY=your-flutterwave-public

# Email
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-email-password
```

### Database Setup

#### MongoDB Collections
- `users` - User accounts and profiles
- `resumes` - Uploaded CVs and parsed data
- `job_applications` - Job application tracking
- `payments` - Payment transactions
- `referrals` - Referral program data

#### MySQL Tables (Optional)
- Analytics and reporting data
- Complex relational queries

## API Endpoints

### Authentication
- `POST /auth/login` - User login
- `POST /auth/register` - User registration
- `POST /auth/logout` - User logout

### Main Features
- `POST /upload-cv` - Upload and parse CV
- `POST /generate-cover-letter` - Generate AI cover letter
- `GET/POST /job-tracker` - Job application management
- `GET /dashboard` - User dashboard

### API Endpoints
- `PUT /api/job-applications/{id}/status` - Update job status
- `POST /api/payments/paystack/initialize` - Initialize Paystack payment
- `POST /api/payments/flutterwave/initialize` - Initialize Flutterwave payment

## Project Structure

```
ai-resume-assistant/
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── models.py            # Database models
│   ├── auth.py              # Authentication blueprint
│   ├── main.py              # Main application routes
│   ├── api.py               # API endpoints
│   └── ai.py                # AI service integrations
├── templates/               # Jinja2 templates
│   ├── base.html
│   ├── index.html
│   ├── dashboard.html
│   └── auth/
├── static/                  # Static assets
│   ├── css/
│   ├── js/
│   └── images/
├── uploads/                 # File uploads directory
├── config.py                # Configuration
├── run.py                   # Application entry point
├── requirements.txt         # Python dependencies
├── .env.example            # Environment template
└── README.md
```

## Development

### Running Tests
```bash
python -m pytest
```

### Code Formatting
```bash
black .
flake8 .
```

### Database Migrations
```bash
# MongoDB doesn't require migrations
# For MySQL, use Alembic or similar
```

## Deployment

### Docker Deployment
```bash
docker build -t ai-resume-assistant .
docker run -p 5000:5000 ai-resume-assistant
```

### Heroku Deployment
```bash
heroku create your-app-name
git push heroku main
```

### Environment Setup for Production
- Set `DEBUG=False`
- Use production database URLs
- Configure proper SSL certificates
- Set up monitoring and logging

## Business Model

### Freemium Features
- 1 CV upload per month
- 1 AI cover letter per month
- Basic job tracking (5 applications)
- Email notifications

### Premium Features ($15/month or ₦2,000/month)
- Unlimited CV uploads
- Unlimited AI cover letters
- Advanced job tracking
- Priority support
- Resume templates library
- Analytics dashboard

### Referral Program
- Invite 5 friends = 1 free month
- Friends get 20% discount on first month
- Track referrals in dashboard

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support, email support@airesumeassistant.com or join our Discord community.

## Roadmap

- [ ] Mobile app (React Native)
- [ ] Integration with LinkedIn
- [ ] Advanced analytics and reporting
- [ ] Resume templates marketplace
- [ ] Interview preparation module
- [ ] Bulk CV processing for HR
- [ ] Multi-language support

---

Made with ❤️ for job seekers worldwide