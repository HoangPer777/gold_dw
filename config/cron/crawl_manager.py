# Chạy thủ công: 
# cd /opt/gold_dwh/config/cron
# python crawl_manager.py

# config/cron/crawl_manager.py
import os
import sys
import socket
import getpass
from datetime import datetime

# ensure project root in path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(BASE_DIR)

from sql.utils_mysql.connect_DBcontrol import get_db_connection
from jobs.scrape_pnj import scrape_gold_table as crawl_pnj
from jobs.scrape_sjc import scrape_gold_table as crawl_sjc

def detect_operator():
    """
    Trả về operator string:
    - nếu chạy tự động (CRAWL_AUTOMATED=1 hoặc RUN_MODE=auto) -> 'auto@hostname'
    - nếu chạy tương tác -> 'username@hostname'
    - fallback -> 'auto@hostname'
    """
    hostname = socket.gethostname()
    env_auto = os.environ.get("CRAWL_AUTOMATED") or os.environ.get("RUN_MODE")
    if env_auto and env_auto.lower() in ("1", "true", "auto", "yes"):
        return f"auto@{hostname}"

    # Nếu đang có terminal tương tác, dùng user
    try:
        if sys.stdin and sys.stdin.isatty():
            user = getpass.getuser()
            return f"{user}@{hostname}"
    except Exception:
        pass

    # Fallback: try getpass, if fails set auto
    try:
        user = getpass.getuser()
        if user and user.lower() not in ("", "system", "nt authority\\system"):
            return f"{user}@{hostname}"
    except Exception:
        pass

    return f"auto@{hostname}"


def get_active_sources(conn):
    cursor = conn.cursor(dictionary=True)
    cursor.callproc("sp_get_active_sources")
    sources = []
    for result in cursor.stored_results():
        sources.extend(result.fetchall())
    cursor.close()
    return sources


def start_crawl(conn, source_id, source_name, source_url):
    cursor = conn.cursor()
    operator = detect_operator()

    # call sp_start_crawl with OUT param
    args = [source_id, operator, None]
    # 5. Call sp_start_crawl store status RUNNING in db control.log
    result_args = cursor.callproc("sp_start_crawl", args)
    run_id = result_args[2]

    print(f"[START] {source_name} | run_id={run_id} | operator={operator}")
    

    try:
        data_path = os.path.join(BASE_DIR, "data", "raw")
        os.makedirs(data_path, exist_ok=True)

        # Pass run_id into crawler and receive record_count
        if source_name.upper() == "PNJ":
            # 6. call crawl_pnj.py, crawl_sjc.py to crawl data
            record_count = crawl_pnj(source_url, data_path, "PNJ", run_id=run_id)
        elif source_name.upper() == "SJC":
            # 6. call crawl_pnj.py, crawl_sjc.py to crawl data
            record_count = crawl_sjc(source_url, data_path, "SJC", run_id=run_id)
        else:
            raise Exception(f"Không có crawler cho {source_name}")

        # 9. record_count > 0 ?
        # 10.1 Call sp_end_crawl store status SUCCESS in db control.log
        if isinstance(record_count, int) and record_count > 0:
            cursor.callproc("sp_end_crawl_success", [run_id, record_count])
            print(f"[SUCCESS] {source_name} | run_id={run_id} | record_count={record_count}")
        else:
        # 10.2 Call sp_end_crawl store status FAILED in db control.log
            errmsg = "Crawler trả về 0 bản ghi hoặc lỗi"
            cursor.callproc("sp_end_crawl_fail", [run_id, errmsg, operator])
            print(f"[FAILED] {source_name} | run_id={run_id} | errmsg={errmsg}")

    except Exception as e:
        cursor.callproc("sp_end_crawl_fail", [run_id, str(e), operator])
        print(f"[ERROR] {source_name}: {e}")

    conn.commit()
    cursor.close()


def main():
    print("=== BẮT ĐẦU CHẠY CRAWL MANAGER ===")
    # 2. Connect to DB Control
    conn = get_db_connection()

    try:
        # 3. Any active source in control.source?
        sources = get_active_sources(conn)
        if not sources:
            print("Không có nguồn dữ liệu active để crawl.")
            return

        for src in sources:
            # 4. Start crawl for each source
            start_crawl(conn, src["source_id"], src["source_name"], src["source_url"])

    finally:
        # 11. Commit and close DB connection
        try:
            if conn.is_connected():
                conn.close()
                print("Đã đóng kết nối database.")
        except Exception:
            pass


if __name__ == "__main__":
    main()
