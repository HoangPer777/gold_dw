# pip install selenium Cài đặt selenium trong môi trường ảo của server
# jobs/scrape_sjc.py
# pip install selenium
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
import time
import csv
import uuid
from datetime import datetime
import os

def scrape_gold_table(path_source: str, path_des: str, source_name="SJC", run_id: str = None) -> int:
    """
    Trích xuất dữ liệu giá vàng từ trang SJC và lưu thành CSV có tên động:
        SJC_DDMMYYYY_craw.csv
        
    Args:
        path_source (str): URL nguồn (ví dụ: 'https://sjc.com.vn/gia-vang-online')
        path_des (str): Thư mục đích (ví dụ: 'D:/data/craw')
        source_name (str): Tên nguồn dữ liệu (mặc định là 'SJC')
        run_id (str): Mã phiên chạy đồng bộ với DB, nếu None sẽ tự sinh mới
    Returns: record_count (int). Trả về 0 nếu thất bại.
    """

    driver = None
    try:
        # --- Cấu hình headless cho server (Linux/Windows đều chạy được) ---
        chrome_options = Options()
        chrome_options.add_argument("--headless")           # Không mở cửa sổ trình duyệt
        chrome_options.add_argument("--no-sandbox")         # Cho phép chạy trong môi trường hạn chế
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")

        # Khởi tạo driver
        driver = webdriver.Chrome(options=chrome_options)
        driver.get(path_source)

        # Đợi trang load hoàn tất
        time.sleep(5)

        # --- Lấy thời gian cập nhật ---
        updated_at_raw = driver.find_element(By.CLASS_NAME, "sjc-gold-price-real-time").text.strip()
        # Ví dụ: "08:28 04/11/2025"

        # --- Lấy đơn vị (VD: "VNĐ / lượng") ---
        try:
            unit_raw = driver.find_element(By.XPATH, "//ul[@class='gold-price-flex']//span[contains(text(),'VNĐ')]").text.strip()
        except Exception:
            unit_raw = "VNĐ / lượng"

        # --- Lấy bảng giá ---
        table = driver.find_element(By.CLASS_NAME, "sjc-table-show-price-online")
        tbody = table.find_element(By.TAG_NAME, "tbody")
        rows = tbody.find_elements(By.TAG_NAME, "tr")

        # --- Chuẩn bị dữ liệu ---
        if not run_id:
            run_id = str(uuid.uuid4())

        scraped_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        location_raw = "TPHCM"  # Cố định, vì trang này là giá tại SJC HCM

        data = []
        row_id = 1

        for row in rows:
            cols = row.find_elements(By.TAG_NAME, "td")
            if len(cols) == 3:
                product_name_raw = cols[0].text.strip()
                buy_price_raw = cols[1].text.strip()
                sell_price_raw = cols[2].text.strip()

                record = {
                    "id": row_id,
                    "source_name": source_name,
                    "source_url": path_source,
                    "location_raw": location_raw,
                    "product_name_raw": product_name_raw,
                    "buy_price_raw": buy_price_raw,
                    "sell_price_raw": sell_price_raw,
                    "unit_raw": unit_raw,
                    "updated_at_raw": updated_at_raw,
                    "scraped_at": scraped_at,
                    "run_id": run_id
                }
                data.append(record)
                row_id += 1

        # --- Ghi dữ liệu ra CSV ---
        today_str = datetime.now().strftime("%d%m%Y")
        filename = f"{source_name.upper()}_{today_str}_craw.csv"
        full_path = os.path.join(path_des, filename)
        os.makedirs(path_des, exist_ok=True)

    # 7. Write CSV file SOURCE_ddmmyyyy_craw.csv
        with open(full_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=[
                "id", "source_name", "source_url", "location_raw",
                "product_name_raw", "buy_price_raw", "sell_price_raw",
                "unit_raw", "updated_at_raw", "scraped_at", "run_id"
            ])
            writer.writeheader()
            writer.writerows(data)

        # 8. Return number of rows
        print(f"Đã lưu {len(data)} bản ghi vào file: {full_path}")
        return len(data)

    except Exception as e:
        print(f"Lỗi khi xử lý SJC: {e}")
        return 0

    finally:
        if driver:
            driver.quit()


# Cho phép test độc lập khi chạy file riêng
if __name__ == "__main__":
    path_source = "https://sjc.com.vn/gia-vang-online"
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # Default test path: data/raw so transformer picks it up
    path_des = os.path.join(base_dir, "data", "raw")
    os.makedirs(path_des, exist_ok=True)
    count = scrape_gold_table(path_source, path_des, "SJC")
    print(f"Số bản ghi lấy được: {count}")
