"""Vercel ASGI entrypoint for the structured voting search API."""

from fastapi import FastAPI, HTTPException, Query

from src.api.search import search_campaigns


app = FastAPI(title="Monstiez Voting Intelligence API", version="1.0.0")


@app.get("/api/search")
def search(
    q: str = Query(default=""),
    status: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    try:
        return search_campaigns(q, status=status, limit=limit, offset=offset)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

