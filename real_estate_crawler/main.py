# from crawlers.dispatcher import CrawlerDispatcher
# from loguru import logger
# import csv

# if __name__ == "__main__":
#     logger.info("Khởi tạo trình duyệt")
#     dispatcher = CrawlerDispatcher.build().register_re()
#     crawler = dispatcher.get_crawler("https://batdongsan.com.vn")
#     if crawler: 
#         crawler.extract(
#             url="https://batdongsan.com.vn/nha-dat-ban-ha-noi", output_file="ketqua.csv", num_page=60)
#         # crawler.close()
#         logger.info("Đã lưu dữ liệu vào ketqua.csv")

import csv
import time
import random
import os
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions
from selenium.common.exceptions import TimeoutException
from loguru import logger
import undetected_chromedriver as uc


def create_driver():
    options = uc.ChromeOptions()
    # Tối ưu tốc độ & tránh bị chặn bot
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-popup-blocking")
    options.add_argument("--disable-notifications")
    options.add_argument("--disable-extensions")
    options.add_argument("--window-size=1400,900")
    options.add_argument("--lang=vi-VN")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument(
        'user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/128.0.6613.137 Safari/537.36'
    )
    return uc.Chrome(options=options, use_subprocess=True)


def get_list_links(driver, url):
    logger.info(f"Lấy danh sách link từ: {url}")
    driver.get(url)
    try:
        WebDriverWait(driver, 15).until(
            expected_conditions.visibility_of_element_located(
                (By.CSS_SELECTOR, "div.pr-container a.js__product-link-for-product-id")
            )
        )
        soup = BeautifulSoup(driver.page_source, "lxml")
        all_links = [
            "https://batdongsan.com.vn" + a["href"]
            for a in soup.select("div.pr-container a.js__product-link-for-product-id[href]")
        ]
        logger.info(f"Tìm thấy {len(all_links)} link bài đăng.")
        return list(set(all_links))
    except Exception as e:
        logger.error(f"Lỗi khi lấy danh sách link: {e}")
        return []


def get_property_details(driver, url):
    logger.info(f"Đang lấy nội dung: {url}")
    try:
        driver.get(url)
        time.sleep(random.uniform(1.5, 3.5))
        WebDriverWait(driver, 15).until(
            expected_conditions.visibility_of_element_located((By.CSS_SELECTOR, "h1.re__pr-title"))
        )
        soup = BeautifulSoup(driver.page_source, "lxml")
        details = {}

        title = soup.find("h1", class_="re__pr-title")
        if title:
            details["Tiêu đề"] = title.get_text(strip=True)

        breadcrumb = soup.find("a", attrs={"level": "4"})
        if breadcrumb and breadcrumb.get("title"):
            details["Loại hình căn hộ"] = breadcrumb.get("title")

        for item in soup.select("div.re__pr-short-info-item"):
            t = item.find("span", class_="title")
            v = item.find("span", class_="value")
            if t and "Ngày đăng" in t.get_text(strip=True):
                details["Ngày đăng"] = v.get_text(strip=True)
                break

        for prop in soup.select("div.re__pr-specs-content-item"):
            t = prop.find("span", class_="re__pr-specs-content-item-title")
            v = prop.find("span", class_="re__pr-specs-content-item-value")
            if t and v:
                details[t.get_text(strip=True)] = v.get_text(strip=True)

        details["URL"] = url
        return details
    except TimeoutException:
        logger.warning(f"Timeout khi lấy chi tiết bài đăng: {url}")
        return None
    except Exception as e:
        logger.error(f"Lỗi khi lấy chi tiết bài đăng: {e}")
        return None


def crawl_batdongsan(base_url, output_file="ketqua.csv", num_page=10):
    driver = create_driver()
    all_data = []
    try:
        for page in range(1, num_page + 1):
            page_url = f"{base_url}/p{page}"
            links = get_list_links(driver, page_url)
            if not links:
                continue

            for idx, link in enumerate(links, 1):
                logger.info(f"Xử lý {idx}/{len(links)}: {link}")
                data = get_property_details(driver, link)
                if data:
                    all_data.append(data)
    finally:
        driver.quit()

    if not all_data:
        logger.warning("Không có dữ liệu để ghi.")
        return

    fieldnames = [
        "URL", "Tiêu đề", "Loại hình căn hộ", "Ngày đăng",
        "Pháp lý", "Mặt tiền", "Nội thất", "Số phòng ngủ",
        "Khoảng giá", "Số tầng", "Đường vào", "Hướng nhà",
        "Hướng ban công", "Diện tích", "Số phòng tắm, vệ sinh"
    ]

    file_exists = os.path.isfile(output_file)
    with open(output_file, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        for d in all_data:
            writer.writerow({k: d.get(k, "") for k in fieldnames})
    logger.success(f"Đã lưu {len(all_data)} bài đăng vào {output_file}")


if __name__ == "__main__":
    crawl_batdongsan(
        base_url="https://batdongsan.com.vn/nha-dat-ban-ha-noi",
        output_file="ketqua.csv",
        num_page=1
    )
