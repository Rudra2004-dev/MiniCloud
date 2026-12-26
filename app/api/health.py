from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import check_database

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "minicloud",
    }


@router.get("/health/ready")
def readiness_check():
    try:
        check_database()

        return {
            "status": "ready",
            "database": "connected",
        }

    except SQLAlchemyError as err:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "not_ready",
                "database": "disconnected",
            },
        ) from err
