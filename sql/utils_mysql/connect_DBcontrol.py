import os
import mysql.connector
from mysql.connector import Error

def get_db_connection():
    try:
        # Tìm file chứng chỉ trong thư mục gốc dự án
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        ssl_ca_path = os.path.join(base_dir, "ca-certificate.crt")

        if not os.path.exists(ssl_ca_path):
            raise FileNotFoundError(f"Không tìm thấy file SSL: {ssl_ca_path}")

        connection = mysql.connector.connect(
            host="manager-mysql-dw-do-user-28356507-0.i.db.ondigitalocean.com",
            user="doadmin",
            password="AVNS_EPH_GFeYZscIlgAQ66u",
            database="gold_control",
            port=25060,
            ssl_ca=ssl_ca_path,
            ssl_verify_cert=True
        )

        return connection

    except Error as e:
        print(f"Lỗi khi kết nối tới MySQL: {e}")
        raise
