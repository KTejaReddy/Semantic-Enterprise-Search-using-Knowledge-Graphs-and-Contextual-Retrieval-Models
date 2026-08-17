"""Celery task registrations (imported by celery_app include)."""

from app.workers.celery_app import celery_app  # noqa: F401
