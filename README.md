# FlyRank Polite Scraper

Backend Track · Week 5 · Assignment A9

A small, resilient scraping pipeline for the public [Books to Scrape](https://books.toscrape.com/) practice sandbox. It discovers books from the first three catalogue pages, visits each book page, extracts and normalizes the HTML, validates every record with Pydantic, and writes both the dataset and an honest run report.

## Results

The checked-in run report records:

- 3 catalogue pages processed
- 60 book URLs discovered
- 60 books successfully scraped and validated
- 0 failed book pages
- 176.22 seconds total duration

The live site is used only as a practice target. The scraper identifies itself, applies a delay between requests, uses timeouts, retries transient failures, and records failures instead of stopping the complete run.

## Features

- Catalogue discovery for a configurable number of pages
- Relative-to-absolute URL resolution
- Detail-page extraction with Beautiful Soup
- Normalization of prices, availability, ratings, categories, and descriptions
- Pydantic validation for every book record
- Provenance metadata containing the source URL and fetch timestamp
- Retry handling for request failures and HTTP `429`/`503` responses
- Exponential backoff and `Retry-After` support
- Structured per-URL run logs
- JSON output suitable for inspection or downstream processing
- FastAPI endpoints for triggering scrapes and querying the stored dataset
- Tests using saved HTML fixtures and mocked network responses

## Project Structure

```text
.
├── app/
│   ├── config.py       # Target URL and polite-fetch settings
│   ├── main.py         # FastAPI application and HTTP endpoints
│   ├── models.py       # Pydantic Book and Provenance schemas
│   ├── parser.py       # HTML extraction and normalization helpers
│   └── scraper.py      # Fetch, retry, pipeline, and JSON persistence logic
├── data/
│   ├── books.json      # Validated book records from the latest run
│   └── run_report.json # Metrics and structured logs from the latest run
├── tests/
│   ├── conftest.py     # Deterministic HTML fixtures
│   └── test_scraper.py # Parser, validation, retry, and resilience tests
└── requirements.txt
```

## Quick Start

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Windows Command Prompt:

```bat
python -m venv venv
venv\Scripts\activate
```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Run the tests

Run from the repository root:

```bash
python -m pytest -q
```

The suite contains seven tests and does not make live network requests.

### 4. Run the scraper

```bash
python -m app.scraper
```

The command processes three catalogue pages and writes:

- `data/books.json`
- `data/run_report.json`

The command also prints a summary containing the number of catalogue pages, discovered URLs, successful records, failures, validated records, and the output path.

## Configuration

Scraping behavior is centralized in `app/config.py`:

| Setting | Current value | Purpose |
| --- | ---: | --- |
| `CATALOGUE_URL_TEMPLATE` | `page-{page_num}.html` | Catalogue page pattern |
| `REQUEST_TIMEOUT` | `10` seconds | Maximum wait for one request |
| `POLITE_DELAY_SECONDS` | `0.5` seconds | Delay between requests |
| `MAX_RETRIES` | `3` | Maximum attempts per URL |
| `BACKOFF_FACTOR` | `1.5` | Exponential retry multiplier |

The command-line entry point runs three pages by default. The pipeline can also be called directly with another page count:

```python
from app.scraper import run_pipeline, save_data_and_report

books, logs, report = run_pipeline(total_pages=3)
save_data_and_report(books, report)
```

## Data Contract

Each validated book contains:

| Field | Type | Description |
| --- | --- | --- |
| `title` | string | Book title |
| `price` | number | Normalized price without the currency symbol |
| `availability` | integer | Number available, or `0` when unavailable |
| `rating` | integer | Rating from 1 to 5 |
| `category` | string | Catalogue category |
| `upc` | string | Product UPC |
| `url` | URL | Canonical detail-page URL |
| `description` | string or null | Product description when present |
| `provenance` | object | Source URL and UTC fetch timestamp |

Pydantic rejects invalid URLs, missing required values, negative prices or availability, and ratings outside the range 1–5. Invalid pages are logged with `stage: "validation"` and do not prevent other pages from completing.

## Run Report

`data/run_report.json` contains:

- UTC timestamp and total duration
- Catalogue-page count
- Number of discovered book URLs
- Successful, failed, and validated record counts
- Output path
- Structured logs with URL, status, attempt count, stage, and error details

Failure stages include catalogue discovery, fetch, parsing, and validation. This makes a partial run observable instead of presenting incomplete data as a successful full scrape.

## API

Start the service with:

```bash
uvicorn app.main:app --reload
```

The interactive API documentation is available at `http://127.0.0.1:8000/docs`.

### `GET /`

Returns the service health and current scraper state.

### `POST /scrape`

Starts a background scrape and returns HTTP `202`.

```bash
curl -X POST "http://127.0.0.1:8000/scrape?pages=3"
```

The `pages` query parameter accepts values from 1 to 50. A second simultaneous job returns HTTP `409`.

### `GET /books`

Returns validated records from `data/books.json`.

Supported query parameters:

- `category`: case-insensitive exact category filter
- `min_rating`: minimum rating from 1 to 5
- `limit`: page size from 1 to 100
- `skip`: pagination offset

Examples:

```text
GET /books?category=Poetry&min_rating=3
GET /books?limit=10&skip=20
```

### `GET /report`

Returns the latest run report. Both `/books` and `/report` return HTTP `404` when their output file has not been created yet.

## Politeness and Resilience

The fetch layer uses an explicit User-Agent, a ten-second timeout, a half-second delay between requests, and up to three attempts per URL. HTTP `429` and `503` responses are retried with `Retry-After` when the server provides it; other request exceptions use exponential backoff.

Parsing and validation are isolated per book. A broken detail page is recorded in the structured logs and skipped, while the remaining books continue through the pipeline.

## Assignment Coverage

| Assignment requirement | Implementation |
| --- | --- |
| Target classification | Uses the Books to Scrape public practice sandbox |
| Polite fetching | User-Agent, timeout, delay, retry, backoff, and `Retry-After` handling |
| HTML extraction | Beautiful Soup selectors in `app/parser.py` |
| Normalization | Price, stock availability, star rating, URLs, and category normalization |
| Schema validation | Pydantic `Book` and `Provenance` models |
| Surviving failures | Per-page fetch, parse, and validation error handling |
| Run report | Metrics plus structured logs in `data/run_report.json` |
| API access | FastAPI health, scrape, books, and report endpoints |
| Automated checks | Seven tests covering parsing, validation, serialization, and resilience |

## Review Notes

The current implementation passes all seven tests and the checked-in run report confirms a complete 60-book run. A production follow-up should replace the placeholder contact URL and email in the configured User-Agent with a real project contact, and should consider deduplicating discovered URLs plus making concurrent-job state process-safe if the API is deployed with multiple workers.

## License and Data Source

This project is an educational assignment. The scraper targets only the public Books to Scrape practice sandbox. Review the target site's terms and robots guidance before adapting the code to another website.# FlyRank Polite Scraper

Backend Track | Week 5 | Assignment A9

A small, polite web-scraping pipeline for the [Books to Scrape](https://books.toscrape.com/) practice sandbox. The application discovers books from catalogue pages, fetches each detail page, extracts and normalizes the relevant fields, validates every record with Pydantic, and writes clean JSON plus a run report.

The project also exposes the saved dataset and the latest run report through a lightweight FastAPI service.

## What It Does

- Scrapes the first three catalogue pages by default.
- Discovers book detail URLs from catalogue HTML.
- Visits all discovered book pages individually.
- Uses a descriptive User-Agent, request timeouts, throttling, retries, and exponential backoff.
- Handles fetch, parsing, and validation failures per page so one broken page does not stop the complete run.
- Stores validated book records in `data/books.json`.
- Stores run metrics and structured per-URL logs in `data/run_report.json`.
- Provides health, scrape, book-query, and report API endpoints.

## Technology

- Python 3.10+
- Requests for HTTP fetching
- Beautiful Soup 4 for HTML parsing
- Pydantic 2 for schema validation
- FastAPI and Uvicorn for the API
- Pytest for automated tests

## Project Structure

```text
.
├── app/
│   ├── config.py      # URLs and polite request settings
│   ├── main.py        # FastAPI application and endpoints
│   ├── models.py      # Pydantic data models
│   ├── parser.py      # HTML extraction and normalization
│   └── scraper.py     # Fetch, retry, pipeline, and persistence logic
├── data/
│   ├── books.json     # Validated output records
│   └── run_report.json# Latest execution report
├── tests/
│   ├── conftest.py    # HTML fixtures
│   └── test_scraper.py# Parser, validation, and resilience tests
└── requirements.txt
```

## Quick Start

### 1. Create and activate a virtual environment

PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Command Prompt:

```bat
python -m venv venv
venv\Scripts\activate
```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Run the scraper

From the repository root:

```bash
python -m app.scraper
```

The default run processes three catalogue pages and writes:

- `data/books.json`
- `data/run_report.json`

To run the pipeline from Python with a different number of catalogue pages:

```python
from app.scraper import run_pipeline, save_data_and_report

books, logs, report = run_pipeline(total_pages=3)
save_data_and_report(books, report)
```

The assignment target is three pages, which normally produces 60 discovered books.

## Run the API

Start the development server from the repository root:

```bash
python -m uvicorn app.main:app --reload
```

Open the interactive API documentation at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

### Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/` | Health check and scraper state |
| `POST` | `/scrape?pages=3` | Start a background scraping job |
| `GET` | `/books` | Return stored validated books |
| `GET` | `/books?category=Poetry` | Filter books by category |
| `GET` | `/books?min_rating=4` | Filter by minimum star rating |
| `GET` | `/books?skip=0&limit=20` | Paginate stored records |
| `GET` | `/report` | Return the latest run report |

`POST /scrape` returns `409 Conflict` when another scrape is already running. The dataset and report must exist before `/books` and `/report` can return data.

Example request:

```bash
curl -X POST "http://127.0.0.1:8000/scrape?pages=3"
curl "http://127.0.0.1:8000/books?min_rating=4&limit=10"
curl "http://127.0.0.1:8000/report"
```

## Data Contract

Each validated book contains:

| Field | Type | Description |
| --- | --- | --- |
| `title` | string | Book title |
| `price` | number | Normalized price value |
| `availability` | integer | Number available, or zero when unavailable |
| `rating` | integer | Star rating from 1 to 5 |
| `category` | string | Catalogue category |
| `upc` | string | Product identifier |
| `url` | URL | Canonical detail-page URL |
| `description` | string or null | Product description |
| `provenance.source_url` | URL | Source page for the record |
| `provenance.fetched_at` | ISO timestamp | Record fetch timestamp |

Pydantic rejects invalid URLs, empty required strings, negative prices or availability values, and ratings outside the 1-to-5 range.

## Polite Fetching

The scraper is configured in `app/config.py` with:

- A descriptive User-Agent.
- A 10-second request timeout.
- A 0.5-second delay between page requests.
- Up to three attempts per request.
- Exponential backoff for request errors.
- `Retry-After` support for numeric responses from rate-limited or temporarily unavailable pages (`429` and `503`).

Please use this project only against the provided practice sandbox and keep the request settings respectful.

## Run Tests

Run the suite from the repository root:

```bash
python -m pytest -q
```

The tests cover price, availability, and rating normalization; relative URL resolution; successful and failed Pydantic validation; parser/model integration; and resilience when a detail page cannot be fetched.

On Windows PowerShell, if the standalone `pytest` command cannot import `app`, use the module form above or set the import path explicitly:

```powershell
$env:PYTHONPATH = "."
pytest -q
```

## Example Run

The included run report records a completed three-page run with:

```text
Catalogue pages:       3
Book URLs discovered: 60
Successful:            60
Failed:                 0
Validated:             60
```

The duration and timestamp in `data/run_report.json` describe the specific captured run and will change on future executions.

## Scope and Notes

This is an educational scraper for a controlled practice site. It is intentionally focused on the assignment workflow: discovery, polite fetching, extraction, normalization, validation, failure isolation, and reporting. It is not intended to be a general-purpose crawler or a production distributed scraping system.

The repository contains no paid API, proxy, cloud service, or external database requirement.

## License

No license has been specified for this repository.
