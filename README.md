# FastAPI Microsoft OAuth Authentication Service

A production-ready FastAPI application with Microsoft OAuth 2.0 integration for secure user authentication using Azure AD.

## 🏗️ Project Structure

```
fastapi_microsoft_oauth/
├── app/
│   ├── api/
│   │   ├── __init__.py
│   │   ├── auth.py              # Authentication endpoints
│   │   └── dependencies.py      # Dependency injection functions
│   ├── core/
│   │   ├── __init__.py
│   │   └── config.py            # Application configuration
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py        # Database connection setup
│   │   └── models.py            # SQLAlchemy models
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── auth_schema.py       # Pydantic schemas for validation
│   ├── services/
│   │   ├── __init__.py
│   │   └── auth_service.py      # Business logic for authentication
│   ├── __init__.py
│   └── main.py                  # FastAPI application entry point
├── .env.example                 # Environment variables template
├── .gitignore                   # Git ignore file
├── README.md                    # This file
└── requirements.txt             # Python dependencies
```

## ✨ Features

- **Microsoft OAuth 2.0** authentication with Azure AD
- **JWT token** generation and validation
- **Role-based access control** with authorized user verification
- **Database integration** with SQLAlchemy (MySQL/MariaDB)
- **CORS** support for frontend integration
- **Dependency injection** for database sessions
- **Environment-based configuration**
- **Comprehensive API documentation** with Swagger UI
- **Health check endpoints**

## 🚀 Setup Instructions

### 1. Prerequisites

- Python 3.8+
- MySQL/MariaDB database
- Microsoft Azure AD application (for OAuth)

### 2. Clone the Repository

```bash
git clone <repository-url>
cd fastapi_microsoft_oauth
```

### 3. Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/macOS:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a `.env` file in the project root by copying the example:

```bash
cp .env.example .env
```

Update the `.env` file with your configuration:

```env
# Project Settings
PROJECT_NAME=FastAPI Microsoft OAuth
API_V1_STR=/api/v1

# JWT Configuration
JWT_SECRET_KEY=your-super-secret-key-change-in-production
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_HOURS=24

# Allowed Email Domains (comma-separated)
ALLOWED_EMAIL_DOMAINS=bilvantis.io,example.com

# Microsoft Azure OAuth Configuration
AZURE_TENANT_ID=your-azure-tenant-id
AZURE_CLIENT_ID=your-azure-client-id
AZURE_CLIENT_SECRET=your-azure-client-secret

# OAuth URLs
REDIRECT_URI=http://localhost:8000/api/v1/auth/callback

# Database Configuration
DATABASE_URL=mysql+pymysql://username:password@localhost:3306/database_name

# CORS Origins (comma-separated)
CORS_ORIGINS=http://localhost:3000,http://localhost:3001
```

### 6. Configure Azure AD Application

1. Go to [Azure Portal](https://portal.azure.com/)
2. Navigate to **Azure Active Directory** > **App registrations**
3. Create a new registration or use an existing one
4. Under **Authentication**, add a redirect URI: `http://localhost:8000/api/v1/auth/callback`
5. Under **Certificates & secrets**, create a new client secret
6. Copy the **Application (client) ID**, **Directory (tenant) ID**, and **client secret** to your `.env` file

### 7. Set Up Database

Make sure your MySQL/MariaDB database is running:

```bash
# Example: Create database
mysql -u root -p
CREATE DATABASE user_data;
```

The application will automatically create tables on startup.

### 8. Run the Application

```bash
# Development mode with auto-reload
uvicorn app.main:app --reload

# Or run directly
python app/main.py
```

The server will start at: **http://127.0.0.1:8000**

## 📚 API Documentation

Once the server is running, access the interactive API documentation:

- **Swagger UI**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc

## 🔑 API Endpoints

### Health Check
- `GET /` - Basic health check
- `GET /health` - Detailed health check with endpoints

### Authentication
- `POST /api/v1/auth/login` - Generate Microsoft OAuth URL
- `GET /api/v1/auth/callback` - OAuth callback handler
- `GET /api/v1/user/profile` - Get user profile (requires JWT token)
- `GET /api/v1/get-user-data` - Get user data from Microsoft token
- `POST /api/v1/get-user-data` - Legacy POST endpoint for user data

## 🗄️ Database Models

### Users Table (`users_tbl`)
- User profile information from Microsoft Graph API
- Stores display name, email, job title, etc.

### OAuth Tokens Table (`oauth_tokens_tbl`)
- Stores OAuth access and refresh tokens

### Authorized Users Table (`authorized_users_tbl`)
- Whitelist of authorized users with roles

## 🔒 Security Features

- JWT-based authentication
- Email domain restriction
- Authorized user verification
- Secure password hashing with bcrypt
- CORS configuration
- Environment-based secrets management

## 🛠️ Development

### Code Structure Best Practices

- **Dependency Injection**: Database sessions use FastAPI's dependency injection
- **Configuration Management**: All settings in `config.py` using pydantic-settings
- **Service Layer**: Business logic separated in `services/`
- **Schema Validation**: Pydantic models for request/response validation
- **Error Handling**: Proper HTTP exceptions and error responses

### Adding New Endpoints

1. Create route in `app/api/`
2. Add business logic to `app/services/`
3. Define schemas in `app/schemas/`
4. Update router registration in `app/main.py`

## 📝 Environment Variables Reference

| Variable | Description | Required |
|----------|-------------|----------|
| `JWT_SECRET_KEY` | Secret key for JWT signing | Yes |
| `AZURE_TENANT_ID` | Azure AD tenant ID | Yes |
| `AZURE_CLIENT_ID` | Azure AD application client ID | Yes |
| `AZURE_CLIENT_SECRET` | Azure AD application client secret | Yes |
| `DATABASE_URL` | Database connection URL | Yes |
| `ALLOWED_EMAIL_DOMAINS` | Comma-separated allowed email domains | No (default: bilvantis.io) |
| `CORS_ORIGINS` | Comma-separated CORS origins | No (default: localhost:3000,3001) |
| `REDIRECT_URI` | OAuth callback URL | No (default: localhost:8000/api/v1/auth/callback) |

## 🤝 Contributing

1. Follow PEP 8 style guide
2. Add docstrings to functions and classes
3. Update tests for new features
4. Update documentation as needed

## 📄 License

This project is licensed under the MIT License.

## 🐛 Troubleshooting

### Common Issues

1. **Database Connection Error**
   - Verify MySQL/MariaDB is running
   - Check `DATABASE_URL` in `.env`
   - Ensure database exists

2. **OAuth Redirect Error**
   - Verify redirect URI in Azure AD matches `REDIRECT_URI` in `.env`
   - Check Azure AD application configuration

3. **JWT Token Invalid**
   - Ensure `JWT_SECRET_KEY` is set and consistent
   - Check token expiration time

4. **User Not Authorized**
   - Verify user email domain is in `ALLOWED_EMAIL_DOMAINS`
   - Check if user exists in `authorized_users_tbl`

## 📞 Support

For issues and questions, please open an issue in the repository.
