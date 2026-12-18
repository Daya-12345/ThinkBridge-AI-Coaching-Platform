"""Pagination dependency helpers."""

from dataclasses import dataclass
from fastapi import Query


@dataclass(frozen=True)
class PaginationParams:
    """Standard offset/limit pagination parameters."""

    skip: int = 0
    limit: int = 20


def get_pagination_params(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of records to return"),
) -> PaginationParams:
    """FastAPI dependency returning validated pagination parameters."""
    return PaginationParams(skip=skip, limit=limit)
