"""MediPal FastAPI application entrypoint."""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.routes import (
    ai_assistant,
    analytics,
    auth,
    caregivers,
    cron,
    history,
    medicines,
    notifications,
    patients,
    prescriptions,
    reminders,
    users,
)

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    description="MediPal – Smart Medicine Reminder REST API for patients, elderly users, and caregivers.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX or None,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(Exception)
async def safe_unhandled_exception_handler(_request: Request, _exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected server error occurred. Please try again."},
    )


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "environment": settings.APP_ENV,
    }


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(patients.router)
app.include_router(caregivers.router)
app.include_router(medicines.router)
app.include_router(prescriptions.router)
app.include_router(reminders.router)
app.include_router(notifications.router)
app.include_router(history.router)
app.include_router(analytics.router)
app.include_router(ai_assistant.router)
app.include_router(cron.router)
