#!/usr/bin/env python3
"""
scribd-dl-tool: Download documents from Scribd as PDF.

Uses Selenium to render the JavaScript-heavy page, extracts page image URLs,
downloads them, and falls back to element screenshots for pages behind soft
paywalls. Outputs a single PDF.
"""

import argparse
import io
import os
import re
import sys
import time

import img2pdf
import requests
from PIL import Image
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager


def create_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1200,1600")
    options.add_argument(
        "--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


def extract_jsonp_urls(page_source):
    urls = re.findall(r'https://html[^"]*?\.jsonp', page_source)
    seen = set()
    unique = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            unique.append(u)
    return unique


def download_image(img_url, headers):
    resp = requests.get(img_url, headers=headers, timeout=30)
    if resp.status_code == 200 and len(resp.content) > 100:
        return resp.content
    return None


def screenshot_page(driver, page_num):
    driver.execute_script(
        f"document.getElementById('outer_page_{page_num}').scrollIntoView();"
    )
    time.sleep(2)
    elem = driver.find_element(By.ID, f"outer_page_{page_num}")
    png_data = elem.screenshot_as_png
    img = Image.open(io.BytesIO(png_data))
    if img.mode == "RGBA":
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90)
    return buf.getvalue()


def sanitize_filename(name):
    return re.sub(r'[\\/*?:"<>|]', "_", name)


def get_document_title(driver):
    try:
        title_el = driver.find_element(By.CSS_SELECTOR, "h1")
        title = title_el.text.strip()
        if title:
            return title
    except Exception:
        pass
    title = driver.title.replace(" | PDF", "").replace(" - Scribd", "").strip()
    return title or "scribd_document"


def download_document(url, output_dir, wait_time=8):
    os.makedirs(output_dir, exist_ok=True)

    print(f"Loading: {url}")
    driver = create_driver()

    try:
        driver.get(url)
        time.sleep(wait_time)

        title = get_document_title(driver)
        print(f"Title: {title}")

        page_source = driver.page_source
        jsonp_urls = extract_jsonp_urls(page_source)
        total_pages = len(jsonp_urls)

        if total_pages == 0:
            print("Error: No pages found. The URL may be invalid or require login.")
            return None

        print(f"Found {total_pages} pages")

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        }

        image_data = {}
        failed_pages = []

        for i, jsonp_url in enumerate(jsonp_urls, 1):
            img_url = jsonp_url.replace("/pages/", "/images/").replace(".jsonp", ".jpg")
            data = download_image(img_url, headers)
            if data:
                image_data[i] = data
            else:
                failed_pages.append(i)

            if i % 30 == 0 or i == total_pages:
                print(f"  Progress: {i}/{total_pages}")

        if failed_pages:
            print(
                f"  {len(failed_pages)} pages need screenshot fallback: {failed_pages}"
            )
            for p in failed_pages:
                data = screenshot_page(driver, p)
                if data:
                    image_data[p] = data

        print(f"Captured {len(image_data)}/{total_pages} pages")

    finally:
        driver.quit()

    # Write temporary images and build PDF
    temp_files = []
    try:
        for i in sorted(image_data.keys()):
            path = os.path.join(output_dir, f"_tmp_page_{i:04d}.jpg")
            with open(path, "wb") as f:
                f.write(image_data[i])
            temp_files.append(path)

        filename = sanitize_filename(title) + ".pdf"
        pdf_path = os.path.join(output_dir, filename)
        with open(pdf_path, "wb") as f:
            f.write(img2pdf.convert(temp_files))

        file_size = os.path.getsize(pdf_path) / 1024 / 1024
        print(f"\nSaved: {pdf_path}")
        print(f"Pages: {len(temp_files)}/{total_pages}, Size: {file_size:.1f} MB")
        return pdf_path

    finally:
        for path in temp_files:
            os.remove(path)


def main():
    parser = argparse.ArgumentParser(
        prog="scribd-dl",
        description="Download Scribd documents as PDF",
    )
    parser.add_argument("url", help="Scribd document URL")
    parser.add_argument(
        "-o",
        "--output",
        default=".",
        help="Output directory (default: current directory)",
    )
    parser.add_argument(
        "-w",
        "--wait",
        type=int,
        default=8,
        help="Seconds to wait for page load (default: 8)",
    )
    args = parser.parse_args()

    if "scribd.com" not in args.url:
        print("Error: URL must be a scribd.com document link", file=sys.stderr)
        sys.exit(1)

    result = download_document(args.url, args.output, args.wait)
    if not result:
        sys.exit(1)


if __name__ == "__main__":
    main()
