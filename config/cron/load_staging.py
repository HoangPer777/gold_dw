import os, sys, platform, getpass
from datetime import datetime
from mysql.connector import Error


BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(BASE_DIR)
from sql.utils_mysql.connect_DBstaging import get_staging_connection

def is_local_environment():
    return platform.system().lower().startswith("win")

def run_staging_load(source_name):
    print(f"--- BẮT ĐẦU LOAD: {source_name} ---")
    conn, cursor = None, None
    try:
        conn = get_staging_connection()
        cursor = conn.cursor()

        operator = f"{getpass.getuser()}_manual"
        today_str = datetime.now().strftime("%d%m%Y")

        csv_local = os.path.join(BASE_DIR, "data", "raw", f"{source_name}_{today_str}_craw.csv")
        csv_server_opt = f"/opt/gold_dw/data/raw/{source_name}_{today_str}_craw.csv"
        csv_server_hoang = f"/Hoang/gold_dw/data/raw/{source_name}_{today_str}_craw.csv"

        # Nếu chạy local (Windows) → dùng LOCAL
        if is_local_environment():
            csv_path = csv_local
            use_local = 1
        else:
            # Ưu tiên /opt, fallback sang /Hoang nếu file không tồn tại
            if os.path.exists(csv_server_opt):
                csv_path = csv_server_opt
            elif os.path.exists(csv_server_hoang):
                csv_path = csv_server_hoang
            else:
                print(f"Không tìm thấy file CSV cho {source_name} trong /opt hoặc /Hoang")
                return
            use_local = 0

        if not os.path.exists(csv_path) and use_local == 1:
            print(f"File không tồn tại: {csv_path}")
            return

        args = [source_name, csv_path, operator, use_local, None]
        result = cursor.callproc("sp_load_staging", args)
        run_id = result[4]
        print(f"Load {source_name} thành công | run_id = {run_id}")
        conn.commit()

    except Error as e:
        print(f"Lỗi khi load {source_name}: {e}")

    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()
        print("Đã đóng kết nối database.\n")


def main():
    print("=== BẮT ĐẦU CHẠY LOAD STAGING ===")
    for src in ["PNJ", "SJC"]:
        run_staging_load(src)
    print("=== HOÀN THÀNH QUÁ TRÌNH LOAD ===")

if __name__ == "__main__":
    main()
