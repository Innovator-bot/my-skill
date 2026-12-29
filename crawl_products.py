import csv
import json
import time
import urllib.robotparser
import xml.etree.ElementTree as ET

import requests
from bs4 import BeautifulSoup

BASE = "https://thesirona.com"
# Set to a real contact address before running, e.g. product-crawler/1.0 (contact: you@yourcompany.com)
USER_AGENT = "product-crawler/1.0 (contact: ashwani.singh@thesirona.com)"
HEADERS = {"User-Agent": USER_AGENT}
DELAY = 1.5
RETRY_WAIT = 60
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}

rp = urllib.robotparser.RobotFileParser()
rp.set_url(f"{BASE}/robots.txt")
rp.read()


def fetch(url):
    """GET a URL. On HTTP 429 or 503, wait 60 seconds and retry once, then raise."""
    r = requests.get(url, headers=HEADERS, timeout=20)
    if r.status_code in (429, 503):
        print(f"HTTP {r.status_code} on {url}; waiting {RETRY_WAIT}s before one retry")
        time.sleep(RETRY_WAIT)
        r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return r


def get_product_urls():
    urls = set()
    r = fetch(f"{BASE}/sitemap.xml")
    root = ET.fromstring(r.content)
    for loc in root.findall(".//s:loc", NS):
        sub = loc.text.strip()
        if "product" not in sub:
            continue
        time.sleep(DELAY)
        sr = fetch(sub)
        for p in ET.fromstring(sr.content).findall(".//s:loc", NS):
            if "/products/" in p.text:
                urls.add(p.text.strip())
    return sorted(urls)


def parse_product(url):
    r = fetch(url)
    soup = BeautifulSoup(r.text, "html.parser")
    data = {"url": url, "name": "", "price": "", "currency": "", "availability": "", "sku": ""}

    for script in soup.find_all("script", type="application/ld+json"):
        try:
            obj = json.loads(script.string or "")
        except json.JSONDecodeError:
            continue
        for item in (obj if isinstance(obj, list) else [obj]):
            if isinstance(item, dict) and item.get("@type") == "Product":
                data["name"] = item.get("name", "")
                data["sku"] = item.get("sku", "")
                offers = item.get("offers", {})
                if isinstance(offers, list):
                    offers = offers[0] if offers else {}
                data["price"] = offers.get("price", "")
                data["currency"] = offers.get("priceCurrency", "")
                data["availability"] = offers.get("availability", "")
                break
        if data["name"]:
            break

    if not data["name"] and soup.title and soup.title.string:
        data["name"] = soup.title.string.strip()
    return data


def main():
    product_urls = get_product_urls()
    print(f"Found {len(product_urls)} product URLs")
    rows, failed = [], []
    for url in product_urls:
        if not rp.can_fetch(USER_AGENT, url):
            print(f"Skipped (robots.txt): {url}")
            continue
        try:
            rows.append(parse_product(url))
            print(f"OK: {url}")
        except Exception as e:
            failed.append(url)
            print(f"Failed: {url} ({e})")
        time.sleep(DELAY)

    with open("products.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["url", "name", "price", "currency", "availability", "sku"])
        w.writeheader()
        w.writerows(rows)
    print(f"Saved {len(rows)} products to products.csv; {len(failed)} failed")


if __name__ == "__main__":
    main()
