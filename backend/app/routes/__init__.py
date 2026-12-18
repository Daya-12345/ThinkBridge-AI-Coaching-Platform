"""API router aggregation."""

from fastapi import APIRouter

from app.routes import (
    activities,
    auth,
    enrollments,
    evaluations,
    health,
    learner,
    mentor,
    programs,
    progress,
    responses,
    users,
)

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(mentor.router)
api_router.include_router(learner.router)
api_router.include_router(users.router)
api_router.include_router(programs.router)
api_router.include_router(enrollments.router)
api_router.include_router(activities.router)
api_router.include_router(responses.router)
api_router.include_router(evaluations.router)
api_router.include_router(progress.router)
