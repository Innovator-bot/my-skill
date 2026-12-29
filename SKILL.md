---
name: crawl-product-pages
description: Crawls all product pages of the Sirona Shopify store (thesirona.com) and exports name, price, currency, availability, and SKU to CSV. Use when the user asks to crawl, scrape, collect, or export product pages, product listings, prices, or catalog data from thesirona.com.
---

# Crawl Product Pages

## Purpose

Collect every product page from thesirona.com and save the key product fields to `products.csv`.

## When to use this skill

- The user asks to crawl, scrape, or export all product pages from thesirona.com
- The user wants a price list, catalog, or product spreadsheet from the site
- The user asks to refresh product data that was collected earlier

## Instructions

1. Confirm the site is thesirona.com and that the user is allowed to collect this data.
2. Check `https://thesirona.com/robots.txt`. Skip any URL it disallows for the crawler's user agent.
3. Load the product URLs from `https://thesirona.com/sitemap.xml`. Shopify sitemaps are an index that links to sub-sitemaps. Use only the sub-sitemaps whose names contain "product". Keep URLs that contain `/products/`.
4. For each product URL, request the page and read the `application/ld+json` block with `"@type": "Product"`. Take `name`, `sku`, and from `offers`: `price`, `priceCurrency`, and `availability`. If that block is missing, fall back to the page `<title>` for the name.
5. Wait about 1.5 seconds between requests.
6. Write one row per product to `products.csv` with the columns `url, name, price, currency, availability, sku`.
7. Report the total number of products found, how many were saved, and the URLs that failed.

The script that does this is at `scripts/crawl_products.py`. Run it from the skill folder:

```bash
pip install requests beautifulsoup4
python scripts/crawl_products.py
```

## Rules

- Never crawl faster than one request every 1.5 seconds.
- Always identify the crawler in the User-Agent header with a contact address.
- Do not collect customer data, reviewer names, or account pages. Only product fields.
- If a request returns HTTP 429 or 503, stop, wait 60 seconds, and retry once. If it fails again, stop and report.
- If the sitemap returns no product URLs, do not guess URLs. Report the problem and ask the user for the product list.

## Output

- `products.csv` in the working folder
- A short summary: total products found, total saved, and any failures
