# app/main.py
import json
import os
from typing import Any, Dict, List, Optional
from fastapi import BackgroundTasks, FastAPI, HTTPException, Query
from app.models import Book
from app.scraper import (
    BOOKS_OUTPUT_FILE,
    REPORT_OUTPUT_FILE,
    run_pipeline,
    save_data_and_report,
)

app = FastAPI(
    title="FlyRank Polite Scraper API",
    description="Production-grade scraper and query service for Books to Scrape",
    version="1.0.0",
)

# Global scraping state to prevent concurrent overlapping jobs
scrape_status = {
    "is_running": False,
    "last_run": None,
    "message": "Idle",
}


def background_scrape_task(total_pages: int = 3):
    """Worker task executed in the background."""
    global scrape_status
    scrape_status["is_running"] = True
    scrape_status["message"] = f"Scraping {total_pages} catalogue pages..."
    try:
        books, logs, report = run_pipeline(total_pages=total_pages)
        save_data_and_report(books, report)
        scrape_status["last_run"] = report["metadata"]["timestamp_utc"]
        scrape_status["message"] = f"Completed successfully. {len(books)} books validated."
    except Exception as e:
        scrape_status["message"] = f"Scraping failed: {str(e)}"
    finally:
        scrape_status["is_running"] = False


@app.get("/", tags=["Health"])
def health_check() -> Dict[str, Any]:
    """Health & service status endpoint."""
    return {
        "status": "healthy",
        "service": "FlyRank Polite Scraper",
        "version": "1.0.0",
        "scraper_state": scrape_status,
    }


@app.post("/scrape", status_code=202, tags=["Scraper Operations"])
def trigger_scrape(
    background_tasks: BackgroundTasks,
    pages: int = Query(default=3, ge=1, le=50, description="Catalogue pages to scrape"),
) -> Dict[str, Any]:
    """Triggers the polite scraping pipeline as a background task."""
    global scrape_status
    if scrape_status["is_running"]:
        raise HTTPException(
            status_code=409,
            detail="A scraping job is already running. Please wait for it to complete.",
        )

    background_tasks.add_task(background_scrape_task, total_pages=pages)
    return {
        "message": f"Scrape job for {pages} pages accepted and started in background.",
        "status": "in_progress",
    }


@app.get("/books", response_model=List[Book], tags=["Books Data"])
def get_books(
    category: Optional[str] = Query(None, description="Filter by genre (case-insensitive)"),
    min_rating: Optional[int] = Query(None, ge=1, le=5, description="Filter by minimum star rating"),
    limit: int = Query(default=60, ge=1, le=100, description="Pagination limit"),
    skip: int = Query(default=0, ge=0, description="Pagination offset"),
) -> List[Dict[str, Any]]:
    """Returns stored books from data/books.json with optional filters."""
    if not os.path.exists(BOOKS_OUTPUT_FILE):
        raise HTTPException(
            status_code=404,
            detail="Dataset not found. Please run the scraper first via POST /scrape.",
        )

    with open(BOOKS_OUTPUT_FILE, "r", encoding="utf-8") as f:
        books_data = json.load(f)

    # Filtering
    filtered_books = books_data
    if category:
        filtered_books = [
            b for b in filtered_books if b["category"].lower() == category.lower()
        ]
    if min_rating:
        filtered_books = [
            b for b in filtered_books if b["rating"] >= min_rating
        ]

    return filtered_books[skip : skip + limit]


@app.get("/report", tags=["Scraper Operations"])
def get_run_report() -> Dict[str, Any]:
    """Returns the most recent scraper run report and telemetry."""
    if not os.path.exists(REPORT_OUTPUT_FILE):
        raise HTTPException(
            status_code=404,
            detail="Run report not found. Run the scraper first via POST /scrape.",
        )

    with open(REPORT_OUTPUT_FILE, "r", encoding="utf-8") as f:
        return json.load(f)