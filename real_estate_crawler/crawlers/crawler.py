import csv
import time
import random
import os

from loguru import logger
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException

from .base import BaseSeleniumCrawler


class BatDongSanCrawler(BaseSeleniumCrawler):
    def set_extra_driver_options(self, options: Options) -> None:
        options.add_argument(
            'user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
            'AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/128.0.6613.137 Safari/537.36'
        )
        options.add_argument("--disable-infobars")
        options.add_argument("--window-size=1400,900")
        options.add_argument("--lang=vi-VN")

    def get_list_links(self, url: str) -> list[str]:
        logger.info(f"Tiến hành lấy danh sách link từ: {url}")
        self.driver.get(url)
        all_links = []
        try:
            wait = WebDriverWait(self.driver, 30)
            wait.until(expected_conditions.visibility_of_element_located(
                (By.CSS_SELECTOR, "div.pr-container a.js__product-link-for-product-id")
            ))
            soup = BeautifulSoup(self.driver.page_source, "lxml")
            list_cards = soup.find_all("div", class_="pr-container")
            for card in list_cards:
                a_tag = card.find("a", class_="js__product-link-for-product-id")
                if a_tag and a_tag.get("href"):
                    link = "https://batdongsan.com.vn" + a_tag.get("href")
                    if link not in all_links:
                        all_links.append(link)
                        print(link)
                        print("-----------------")
            logger.info(f"Tìm thấy {len(all_links)} link bài đăng.")
            return all_links
        except Exception as e:
            logger.error(f"Lỗi khi lấy danh sách link trong trang: {e}")
            return []

    def human_like_delay(self, min_seconds=2, max_seconds=4):
        time.sleep(random.uniform(min_seconds, max_seconds))

    def get_property_details(self, url: str) -> dict | None:
        logger.info(f"Tiến hành lấy nội dung trong trang: {url}")
        try:
            self.driver.get(url)
            self.human_like_delay()
            wait = WebDriverWait(self.driver, 30)
            wait.until(expected_conditions.visibility_of_element_located(
                (By.CSS_SELECTOR, "h1.re__pr-title")
            ))

            soup = BeautifulSoup(self.driver.page_source, "lxml")
            details = {}

            title = soup.find("h1", class_="re__pr-title")
            details["Tiêu đề"] = title.get_text(strip=True) if title else None

            breadcrumb = soup.find("a", attrs={"level": "4"})
            if breadcrumb and breadcrumb.get("title"):
                details["Loại hình căn hộ"] = breadcrumb.get("title")

            all_short_info = soup.find_all("div", class_="re__pr-short-info-item")
            for item in all_short_info:
                t = item.find("span", class_="title")
                v = item.find("span", class_="value")
                if t and "Ngày đăng" in t.get_text(strip=True):
                    details["Ngày đăng"] = v.get_text(strip=True)
                    break

            property_all = soup.find_all("div", class_="re__pr-specs-content-item")
            for property_one in property_all:
                t = property_one.find("span", class_="re__pr-specs-content-item-title")
                v = property_one.find("span", class_="re__pr-specs-content-item-value")
                if (t and v) and t.get_text(strip=True) not in details:
                    details[t.get_text(strip=True)] = v.get_text(strip=True)

            details["URL"] = url
            return details

        except TimeoutException:
            logger.error(f"Lỗi timeout khi lấy chi tiết bài đăng: {url}")
            return None
        except Exception as e:
            logger.error(f"Lỗi khi lấy chi tiết bài đăng: {e}")
            return None

    def extract(self, url: str, output_file: str | None, num_page: int = 60) -> list[dict] | None:
        datas = []
        for page in range(1, num_page + 1):
            page_url = f"{url}/p{page}"
            links = self.get_list_links(page_url)
            if not links:
                logger.warning(f"Không tìm thấy link nào trong trang {page}")
                continue

            for idx, link in enumerate(links, start=1):
                logger.info(f"Tiến hành xử lý bài viết thứ {idx}/{len(links)}: {link}")
                details = self.get_property_details(link)
                if details:
                    datas.append(details)
                else:
                    logger.warning(f"Không tìm được thông tin từ bài viết: {link}")

        if datas and output_file:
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
                for data in datas:
                    row = {k: data.get(k, None) for k in fieldnames}
                    writer.writerow(row)

            logger.info(f"Đã nối thêm {len(datas)} mẫu vào file {output_file}")
            return datas
