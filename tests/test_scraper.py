# tests/test_scraper.py
import pytest
from pydantic import ValidationError
from unittest.mock import patch

from app.parser import (
    normalize_price,
    normalize_availability,
    normalize_rating,
    extract_book_urls,
    parse_book_detail,
)
from app.models import Book, Provenance
from app.scraper import fetch_with_retry, run_pipeline


# 1. Price Normalization Test
def test_price_normalization():
    assert normalize_price("£51.77") == 51.77
    assert normalize_price("£0.00") == 0.00
    assert normalize_price("$19.99") == 19.99
    assert normalize_price(None) == 0.0
    assert normalize_price("") == 0.0


# 2. Availability Normalization Test
def test_availability_normalization():
    assert normalize_availability("In stock (22 available)") == 22
    assert normalize_availability("In stock (1 available)") == 1
    assert normalize_availability("In stock") == 1
    assert normalize_availability("Out of stock") == 0
    assert normalize_availability(None) == 0


# 3. Relative to Absolute URL Test
def test_relative_to_absolute_url(sample_catalogue_html):
    base_url = "https://books.toscrape.com/index.html"
    urls = extract_book_urls(sample_catalogue_html, base_url=base_url)
    assert len(urls) == 2
    assert urls[0] == "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
    assert urls[1] == "https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html"


# 4. Pydantic Validation (Pass and Failure Cases)
def test_pydantic_validation_success():
    valid_payload = {
        "title": "A Light in the Attic",
        "price": 51.77,
        "availability": 22,
        "rating": 3,
        "category": "Poetry",
        "upc": "a897fe39b1053632",
        "url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
        "description": "A book of poetry.",
        "provenance": {
            "source_url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
        },
    }
    book = Book(**valid_payload)
    assert book.title == "A Light in the Attic"
    assert book.price == 51.77
    assert book.rating == 3


def test_pydantic_validation_failure():
    invalid_payload = {
        "title": "Broken Book",
        "price": "not_a_number",  # Invalid float
        "availability": -5,       # Invalid negative
        "rating": 7,              # Above max of 5
        "category": "Poetry",
        "upc": "123",
        "url": "not-a-url",       # Invalid URL format
        "provenance": {"source_url": "not-a-url"},
    }
    with pytest.raises(ValidationError):
        Book(**invalid_payload)


# 5. Broken Page Doesn't Crash Pipeline Test
@patch("app.scraper.fetch_with_retry")
def test_broken_page_pipeline_resilience(mock_fetch, sample_catalogue_html, sample_book_html):
    # Mocking: Page 1 catalogue succeeds, Book 1 succeeds, Book 2 throws an error
    mock_fetch.side_effect = [
        (sample_catalogue_html, 1, None),  # Catalogue page
        (sample_book_html, 1, None),        # Book 1 (Valid)
        (None, 3, "Connection Timed Out"),  # Book 2 (Broken/Failed)
    ]

    books, logs, report = run_pipeline(total_pages=1)
    
    assert len(books) == 1
    assert report["metrics"]["successful"] == 1
    assert report["metrics"]["failed"] == 1
    assert any(log["status"] == "FAILED" for log in logs)


# 6. Full Parsing & Model Dump Serialization
def test_book_detail_parser_integration(sample_book_html):
    url = "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
    raw_dict = parse_book_detail(sample_book_html, url=url)
    book = Book(**raw_dict)
    
    dumped = book.model_dump(mode="json")
    assert dumped["title"] == "A Light in the Attic"
    assert dumped["price"] == 51.77
    assert dumped["availability"] == 22
    assert dumped["rating"] == 3
    assert dumped["category"] == "Poetry"
    assert dumped["upc"] == "a897fe39b1053632"
    assert str(dumped["url"]) == url