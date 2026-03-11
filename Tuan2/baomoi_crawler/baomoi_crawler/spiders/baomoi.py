import scrapy
import json
from datetime import datetime

class BaomoiSpider(scrapy.Spider):
    name = "baomoi"
    allowed_domains = ["baomoi.com"]
    start_urls = [
        "https://baomoi.com/the-gioi.epi",
        "https://baomoi.com/kinh-te.epi",
        "https://baomoi.com/xa-hoi.epi",
        "https://baomoi.com/giao-duc.epi",
        "https://baomoi.com/suc-khoe.epi",
    ]

    def parse(self, response):
        # Lấy JSON từ __NEXT_DATA__
        raw = response.css("script#__NEXT_DATA__::text").get()
        if not raw:
            self.logger.warning(f"Không tìm thấy __NEXT_DATA__ tại {response.url}")
            return

        data = json.loads(raw)

        # Đường dẫn vào danh sách bài viết
        try:
            sections = data["props"]["pageProps"]["resp"]["data"]["content"]["sections"]
        except KeyError:
            self.logger.warning(f"Không tìm thấy sections tại {response.url}")
            return

        for section in sections:
            for item in section.get("items", []):
                # Chuyển timestamp → ngày đăng dạng đọc được
                timestamp = item.get("date", 0)
                ngay_dang = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S") if timestamp else ""

                # Chỉ lấy bài từ 2025 trở đi
                if timestamp and datetime.fromtimestamp(timestamp).year < 2025:
                    continue

                yield {
                    "tieu_de":   item.get("title", "").strip(),
                    "ngay_dang": ngay_dang,
                    "tac_gia":   item.get("publisher", {}).get("name", "").strip(),
                    "link":      "https://baomoi.com" + item.get("url", "").split("#")[0],
                    "tom_tat":   item.get("description", "").strip(),
                    "chu_de":    response.url.split("/")[-1].replace(".epi", ""),
                }

        # Phân trang — thử lấy trang tiếp theo
        try:
            category_url = data["props"]["pageProps"]["resp"]["data"]["categoryShortUrl"]
            # Baomoi dùng query param `page` hoặc path khác nhau
            current_page = response.meta.get("page", 1)
            next_page = current_page + 1

            if current_page < 10:  # Giới hạn 10 trang mỗi chuyên mục
                next_url = f"https://baomoi.com/{category_url}/trang-{next_page}.epi"
                yield response.follow(
                    next_url,
                    callback=self.parse,
                    meta={"page": next_page}
                )
        except Exception as e:
            self.logger.debug(f"Không phân trang được: {e}")