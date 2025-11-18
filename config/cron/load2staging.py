# pip install pandas

import mysql.connector
import pandas as pd
import os
from datetime import datetime

import sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(BASE_DIR)
from sql.utils_mysql.connect_DBstaging import get_staging_connection

# Cấu hình các nguồn và bảng tương ứng
SOURCES = {
    "PNJ": "pnj_gold_prices_raw",
    "SJC": "sjc_gold_prices_raw"
}

def load_source(source_name, table_name):
    today_str = datetime.now().strftime("%d%m%Y")
    today = datetime.now().date()
    file_path = f"/Hoang/gold_dw/data/raw/{source_name}_{today_str}_craw.csv"

    if not os.path.exists(file_path):
        print(f"Không tìm thấy file: {file_path}")
        return

    conn = get_staging_connection()
    cursor = conn.cursor()

    try:
        print(f"\n=== ĐANG XỬ LÝ: {source_name} ===")
        print(f"Xoá toàn bộ dữ liệu trong {table_name}")
        cursor.execute(f"TRUNCATE TABLE {table_name}") # xóa bảng reset auto_increment
        conn.commit()


        print("Đang đọc CSV...")
        df = pd.read_csv(file_path)

        print(f"Insert {len(df)} dòng vào {table_name} ...")
        insert_sql = f"""
            INSERT INTO {table_name} (
                id, source_name, source_url, location_raw, product_name_raw,
                buy_price_raw, sell_price_raw, unit_raw,
                updated_at_raw, scraped_at, run_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor.executemany(insert_sql, df.values.tolist())
        conn.commit()
        print("Insert thành công.")

    except mysql.connector.Error as err:
        print(f"Lỗi: {err}")
        conn.rollback()
    finally:
        cursor.close()
        conn.close()

def main():
    for src, table in SOURCES.items():
        load_source(src, table)

if __name__ == "__main__":
    main()
