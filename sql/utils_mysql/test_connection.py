# test_connection.py
from connect_DBcontrol import get_db_connection
from connect_DBstaging import get_staging_connection

def test_connection():
    try:
        connection = get_staging_connection()

        if connection.is_connected():
            cursor = connection.cursor()
            cursor.execute("SELECT DATABASE();")
            db_name = cursor.fetchone()[0]
            print(">>> KẾT NỐI THÀNH CÔNG!")
            print(f"Tên database hiện tại: {db_name}")

            cursor.execute("SHOW TABLES;")
            tables = cursor.fetchall()
            print("Danh sách bảng hiện có:")
            for (table_name,) in tables:
                print(f" - {table_name}")

            cursor.close()
            connection.close()
            print("Đã đóng kết nối an toàn.")

    except Exception as e:
        print(f">>> KẾT NỐI THẤT BẠI: {e}")

if __name__ == "__main__":
    print("--- Đang kiểm tra kết nối Database ---")
    test_connection()
    print("--- Kiểm tra kết thúc ---")
