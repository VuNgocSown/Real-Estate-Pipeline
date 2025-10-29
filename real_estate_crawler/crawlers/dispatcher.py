import re
from urllib.parse import urlparse
from loguru import logger
from .base import BaseCrawler
from .crawler import BatDongSanCrawler

class CrawlerDispatcher:
    def __init__(self) -> None: 
        self._crawlers = {}
    @classmethod
    def build(cls) -> "CrawlerDispatcher":
        dispatcher = cls()
        return dispatcher
    def register_re(self) -> "CrawlerDispatcher":
        self.register("https://batdongsan.com.vn", BatDongSanCrawler)
        return self
    def register(self, domain: str, crawler: type[BaseCrawler]) -> None:
        parsed_domain = urlparse(domain)
        domain_netloc = parsed_domain.netloc
        pattern = r"https?://(www\.)?{}.*".format(re.escape(domain_netloc))
        self._crawlers[pattern] = crawler
        logger.info(f"Đã đăng ký crawler cho domain: {domain_netloc}")
    def get_crawler(self, url: str) -> BaseCrawler | None: 
        for pattern, crawler in self._crawlers.items(): 
            if re.match(pattern, url):
                logger.info(f"Tìm thấy crawler {crawler} cho URL: {url}")
                return crawler()
        logger.warning(f"Không tìm thấy crawler nào cho URL: {url}")
        return None