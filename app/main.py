from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.auth import auth_router
from app.database.models import Base
from app.database.connection import engine

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Microsoft OAuth Authentication Service with FastAPI",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS - Allow frontend origins from settings
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix=settings.API_V1_STR)

# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Create database tables on startup"""
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables created successfully")
    print("✅ Server started - API docs available at: http://127.0.0.1:8000/docs")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    print("🔴 Server shutting down...")


@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Microsoft Authentication Service",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check with available endpoints"""
    return {
        "status": "healthy",
        "endpoints": {
            "login": f"{settings.API_V1_STR}/auth/login",
            "callback": f"{settings.API_V1_STR}/auth/callback",
            "profile": f"{settings.API_V1_STR}/user/profile",
            "get_user_data": f"{settings.API_V1_STR}/get-user-data"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )