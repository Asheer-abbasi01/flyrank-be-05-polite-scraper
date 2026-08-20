# app/scraper.py
import json
import os
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import requests
from pydantic import ValidationError

from app.config import (
    BACKOFF_FACTOR,
    CATALOGUE_URL_TEMPLATE,
    HEADERS,
    MAX_RETRIES,
    POLITE_DELAY_SECONDS,
    REQUEST_TIMEOUT,
)
from app.models import Book
from app.parser import extract_book_urls, parse_book_detail

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
BOOKS_OUTPUT_FILE = os.path.join(DATA_DIR, "books.json")
REPORT_OUTPUT_FILE = os.path.join(DATA_DIR, "run_report.json")


def fetch_with_retry(url: str, max_retries: int = MAX_RETRIES) -> Tuple[Optional[str], int, Optional[str]]:
    """
    Fetches HTML content with retry logic.
    Returns: (html_text, total_attempts_made, error_message_if_any)
    """
    last_error: Optional[str] = None
    for attempt in range(1, max_retries + 1):
        try:
            response = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)

            if response.status_code in [429, 503]:
                retry_after = response.headers.get("Retry-After")
                wait_time = int(retry_after) if (retry_after and retry_after.isdigit()) else (BACKOFF_FACTOR * (2 ** (attempt - 1)))
                time.sleep(wait_time)
                continue

            response.raise_for_status()
            return response.text, attempt, None

        except requests.RequestException as err:
            last_error = str(err)
            wait_time = BACKOFF_FACTOR * (2 ** (attempt - 1))
            if attempt < max_retries:
                time.sleep(wait_time)

    return None, max_retries, last_error


def run_pipeline(total_pages: int = 3) -> Tuple[List[Book], List[Dict[str, Any]], Dict[str, Any]]:
    """
    Executes the entire extraction loop.
    Survives broken books by recording errors in structured failure logs.
    """
    start_time = time.time()
    discovered_urls: List[str] = []
    validated_books: List[Book] = []
    structured_logs: List[Dict[str, Any]] = []

    print("=== Step 1: Discovering Book URLs ===")
    for page_num in range(1, total_pages + 1):
        page_url = CATALOGUE_URL_TEMPLATE.format(page_num=page_num)
        html, attempts, error = fetch_with_retry(page_url)
        
        if html:
            urls = extract_book_urls(html, base_url=page_url)
            discovered_urls.extend(urls)
            print(f"[Page {page_num}] Discovered {len(urls)} books")
        else:
            structured_logs.append({
                "url": page_url,
                "status": "FAILED",
                "attempt": attempts,
                "error": f"Catalogue page fetch failed: {error}",
                "stage": "catalogue_discovery"
            })
        time.sleep(POLITE_DELAY_SECONDS)

    print(f"\n=== Step 2: Scraping & Validating {len(discovered_urls)} Books ===")
    for idx, book_url in enumerate(discovered_urls, start=1):
        # 1. Fetch Stage (Isolated)
        html, attempts, fetch_error = fetch_with_retry(book_url)
        if not html:
            print(f"[{idx:02d}/{len(discovered_urls)}] [ERROR] HTTP Failed -> {book_url}")
            structured_logs.append({
                "url": book_url,
                "status": "FAILED",
                "attempt": attempts,
                "error": f"HTTP request failed: {fetch_error}",
                "stage": "fetch"
            })
            time.sleep(POLITE_DELAY_SECONDS)
            continue

        # 2. Parse Stage (Isolated)
        try:
            raw_data = parse_book_detail(html, url=book_url)
        except Exception as parse_err:
            print(f"[{idx:02d}/{len(discovered_urls)}] [ERROR] Parsing Failed -> {book_url}")
            structured_logs.append({
                "url": book_url,
                "status": "FAILED",
                "attempt": attempts,
                "error": f"DOM parsing error: {str(parse_err)}",
                "stage": "parsing"
            })
            time.sleep(POLITE_DELAY_SECONDS)
            continue

        # 3. Validation Stage (Isolated)
        try:
            book_obj = Book(**raw_data)
            validated_books.append(book_obj)
            print(f"[{idx:02d}/{len(discovered_urls)}] [SUCCESS] {book_obj.title[:28]}... (£{book_obj.price})")
            structured_logs.append({
                "url": book_url,
                "status": "SUCCESS",
                "attempt": attempts,
                "error": None,
                "stage": "complete"
            })
        except ValidationError as val_err:
            print(f"[{idx:02d}/{len(discovered_urls)}] [ERROR] Validation Failed -> {book_url}")
            structured_logs.append({
                "url": book_url,
                "status": "FAILED",
                "attempt": attempts,
                "error": val_err.errors(),
                "stage": "validation"
            })

        time.sleep(POLITE_DELAY_SECONDS)

    duration = round(time.time() - start_time, 2)
    failed_count = sum(1 for log in structured_logs if log["status"] == "FAILED" and log["stage"] != "catalogue_discovery")

    summary_report = {
        "metadata": {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "duration_seconds": duration,
        },
        "metrics": {
            "catalogue_pages": total_pages,
            "book_urls_discovered": len(discovered_urls),
            "successful": len(validated_books),
            "failed": failed_count,
            "validated": len(validated_books),
        },
        "output_file": "data/books.json",
        "logs": structured_logs
    }

    return validated_books, structured_logs, summary_report


def save_data_and_report(books: List[Book], report: Dict[str, Any]) -> None:
    """Saves data/books.json and data/run_report.json to disk."""
    os.makedirs(DATA_DIR, exist_ok=True)

    # 1. Save data/books.json
    books_data = [book.model_dump(mode="json") for book in books]
    with open(BOOKS_OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(books_data, f, indent=2, ensure_ascii=False)

    # 2. Save data/run_report.json
    with open(REPORT_OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    books, logs, report = run_pipeline(total_pages=3)
    save_data_and_report(books, report)

    # Print Scraper Run Report in exact requested format
    print("\n=== Scraper Run Report ===\n")
    print(f"Catalogue pages: {report['metrics']['catalogue_pages']}")
    print(f"Book URLs discovered: {report['metrics']['book_urls_discovered']}\n")
    print(f"Successful: {report['metrics']['successful']}")
    print(f"Failed: {report['metrics']['failed']}")
    print(f"Validated: {report['metrics']['validated']}\n")
    print(f"Output: {report['output_file']}\n")
    print("Run completed successfully.")