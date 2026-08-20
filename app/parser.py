# app/parser.py (ensure parse_book_detail returns provenance dictionary)
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin
from bs4 import BeautifulSoup

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def normalize_price(price_raw: Optional[str]) -> float:
    if not price_raw:
        return 0.0
    cleaned = re.sub(r"[^\d.]", "", price_raw)
    return float(cleaned) if cleaned else 0.0


def normalize_availability(avail_raw: Optional[str]) -> int:
    if not avail_raw:
        return 0
    match = re.search(r"\((\d+)\s+available\)", avail_raw)
    if match:
        return int(match.group(1))
    return 1 if "in stock" in avail_raw.lower() else 0


def normalize_rating(rating_classes: List[str]) -> int:
    for cls in rating_classes:
        if cls in RATING_MAP:
            return RATING_MAP[cls]
    return 1


def extract_book_urls(page_html: str, base_url: str) -> List[str]:
    soup = BeautifulSoup(page_html, "html.parser")
    book_urls: List[str] = []
    articles = soup.find_all("article", class_="product_pod")
    for article in articles:
        link_tag = article.find("h3").find("a") if article.find("h3") else None
        if link_tag and link_tag.get("href"):
            book_urls.append(urljoin(base_url, link_tag["href"]))
    return book_urls


def parse_book_detail(html: str, url: str) -> Dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")

    # Title
    title_el = soup.find("div", class_="product_main")
    title = title_el.find("h1").get_text(strip=True) if (title_el and title_el.find("h1")) else "Unknown"

    # Price
    price_tag = soup.find("p", class_="price_color")
    price = normalize_price(price_tag.get_text(strip=True) if price_tag else None)

    # Rating
    rating_tag = soup.find("p", class_="star-rating")
    rating_classes = rating_tag.get("class", []) if rating_tag else []
    rating = normalize_rating(rating_classes)

    # Product Table (UPC, Availability)
    product_table: Dict[str, str] = {}
    for row in soup.find_all("tr"):
        th, td = row.find("th"), row.find("td")
        if th and td:
            product_table[th.get_text(strip=True)] = td.get_text(strip=True)

    upc = product_table.get("UPC", "N/A")
    availability = normalize_availability(product_table.get("Availability"))

    # Description
    desc_tag = soup.find("div", id="product_description")
    description = None
    if desc_tag:
        p_desc = desc_tag.find_next_sibling("p")
        if p_desc:
            description = p_desc.get_text(strip=True)

    # Category
    breadcrumb = soup.find("ul", class_="breadcrumb")
    category = "General"
    if breadcrumb:
        crumbs = breadcrumb.find_all("li")
        if len(crumbs) >= 3:
            category = crumbs[2].get_text(strip=True)

    return {
        "title": title,
        "price": price,
        "availability": availability,
        "rating": rating,
        "category": category,
        "upc": upc,
        "url": url,
        "description": description,
        "provenance": {
            "source_url": url
        }
    }