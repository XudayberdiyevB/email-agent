import asyncio

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.models.models import Base
from app.services.email_monitor import EmailMonitorService
from config.database import engine
from config.logging import get_logger, setup_logging
from config.settings import settings

setup_logging()
logger = get_logger(__name__)

app = FastAPI(
    title="Customer Support Email Agent",
    description="AI-powered email agent for customer support with Gmail integration",
    version="0.1.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(router)

email_monitor = None


@app.on_event("startup")
async def startup_event():
    try:
        logger.info("Starting Email Agent application...")

        logger.info("Creating database tables...")
        Base.metadata.create_all(bind=engine)

        logger.info("Initializing email monitoring service...")
        global email_monitor
        email_monitor = EmailMonitorService()

        logger.info("Starting email monitoring in background...")
        asyncio.create_task(email_monitor.start_monitoring())

        logger.info("Email Agent application started successfully")

    except Exception as e:
        logger.error(f"Failed to start Email Agent application: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    try:
        logger.info("Shutting down Email Agent application...")
        global email_monitor
        if email_monitor:
            await email_monitor.stop_monitoring()
        logger.info("Email Agent application shut down successfully")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "email-agent"}


@app.get("/monitor/status")
async def monitor_status():
    global email_monitor
    if email_monitor:
        return {
            "monitoring": email_monitor.is_monitoring,
            "accounts_monitored": len(email_monitor.monitored_accounts)
            if hasattr(email_monitor, "monitored_accounts")
            else 0,
        }
    return {"monitoring": False, "accounts_monitored": 0}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)
