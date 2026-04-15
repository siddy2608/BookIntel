"""Scrape books.toscrape.com and upsert each book into the Book model.

Idempotent: running twice will not duplicate rows — it updates them in place,
keyed on source_url.
"""
from __future__ import annotations

import logging
import re
from decimal import Decimal
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .models import Book

log = logging.getLogger(__name__)

BASE_URL = "http://books.toscrape.com/"
START_URL = urljoin(BASE_URL, "catalogue/page-1.html")
USER_AGENT = "BookIntelBot/0.1 (learning project)"
RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def _fetch(url: str, timeout: int = 15) -> str:
    resp = requests.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT})
    resp.raise_for_status()
    # books.toscrape.com is UTF-8 but doesn't declare charset in the HTTP header,
    # so `requests` falls back to ISO-8859-1 and mangles accented text. Force UTF-8.
    resp.encoding = "utf-8"
    return resp.text


def _parse_detail(detail_url: str, html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")

    title = soup.find("h1").get_text(strip=True)

    # "£51.77" → 51.77
    price_text = soup.find("p", class_="price_color").get_text(strip=True)
    price = Decimal(re.sub(r"[^\d.]", "", price_text))

    # rating is encoded in a class name: <p class="star-rating Three">
    rating_tag = soup.find("p", class_="star-rating")
    rating_word = next(
        (c for c in rating_tag.get("class", []) if c != "star-rating"),
        "Zero",
    )
    rating = RATING_MAP.get(rating_word, 0)

    # "In stock (22 available)"
    stock_text = soup.find("p", class_="instock availability").get_text(strip=True)
    stock_match = re.search(r"(\d+)", stock_text)
    stock = int(stock_match.group(1)) if stock_match else 0

    # description sits in a <p> that is the next sibling of #product_description.
    # The sandbox site stores it as "short ...more full ...more" inside one <p>,
    # so after extraction we split on "...more" and keep the longest chunk.
    desc_tag = soup.find("div", id="product_description")
    description = ""
    if desc_tag:
        next_p = desc_tag.find_next_sibling("p")
        if next_p:
            raw = next_p.get_text(strip=True)
            # books.toscrape.com sometimes returns "TRUNCATED_HALF FULL_HALF" with no
            # visible marker (the "...more" link is rendered via CSS, not in the text).
            # Detect: if the first ~100 chars recur later, the FULL version starts there.
            description = raw
            if len(raw) > 200:
                prefix = raw[:100]
                second = raw.find(prefix, 1)
                if second > 0:
                    description = raw[second:].strip()
            # Trailing "...more" left over from the hidden link element.
            description = re.sub(r"\s*\.{3,}\s*more\s*$", "", description).strip()

    img = soup.select_one("#product_gallery img")
    cover_url = urljoin(detail_url, img.get("src")) if img else ""

    return {
        "title": title,
        "price": price,
        "rating": rating,
        "stock": stock,
        "description": description,
        "cover_url": cover_url,
    }


def scrape_books(limit: int | None = None) -> dict:
    """Walk paginated catalog and upsert books.

    Args:
        limit: stop after this many books (None = scrape everything, ~1000 books).

    Returns:
        dict with counts: {"created": N, "updated": M, "total": T}
    """
    created = updated = total = 0
    url: str | None = START_URL

    while url:
        log.info("Fetching catalog page: %s", url)
        html = _fetch(url)
        soup = BeautifulSoup(html, "html.parser")

        for article in soup.select("article.product_pod"):
            rel = article.h3.a.get("href")
            detail_url = urljoin(url, rel)

            detail_html = _fetch(detail_url)
            data = _parse_detail(detail_url, detail_html)

            _, was_created = Book.objects.update_or_create(
                source_url=detail_url,
                defaults=data,
            )
            if was_created:
                created += 1
            else:
                updated += 1
            total += 1

            if limit is not None and total >= limit:
                return {"created": created, "updated": updated, "total": total}

        next_a = soup.select_one("li.next a")
        url = urljoin(url, next_a.get("href")) if next_a else None

    return {"created": created, "updated": updated, "total": total}
