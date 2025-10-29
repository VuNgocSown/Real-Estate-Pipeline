import time
from abc import ABC, abstractmethod
import undetected_chromedriver as uc
from selenium.webdriver.chrome.options import Options

class BaseCrawler(ABC):
    
    @abstractmethod
    def extract(self, link: str, **kwargs) -> None: 
        pass
class BaseSeleniumCrawler(BaseCrawler, ABC): 
    def __init__(self, scroll_limit: int = 5) -> None: 
        options = uc.ChromeOptions()
        
        # options.add_argument("headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-popup-blocking")
        options.add_argument("--disable-notifications")
        options.add_argument("--disable-extensions")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--lang=vi-VN")

        # ⚠️ Bắt buộc để tránh bị anti-bot
        options.add_argument("--disable-blink-features=AutomationControlled")
        # options.add_experimental_option("excludeSwitches", ["enable-automation"])
        # options.add_experimental_option("useAutomationExtension", False)
        
        self.set_extra_driver_options(options)
        self.driver = uc.Chrome(options=options, use_subprocess=True)
        self.scroll_limit = scroll_limit
    def set_extra_driver_options(self, options: Options) -> None:
        pass
    #scroll tự động xuống cuối trang
    def scroll_page(self) -> None: 
        current_scroll = 0
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        while True: 
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);") #cuộn xuống cuối trang
            time.sleep(3)
            new_height = self.driver.execute_script("return document.body.scrollHeight") #lấy chiều cao của trang
            if new_height == last_height or (self.scroll_limit and current_scroll >= self.scroll_limit):
                break
            last_height = new_height
            current_scroll += 1
            
        