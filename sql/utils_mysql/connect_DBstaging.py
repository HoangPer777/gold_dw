import mysql.connector
import os

from mysql.connector import Error

def get_staging_connection():
    try:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        ssl_ca_path = os.path.join(base_dir, "ca-certificate.crt")

        return mysql.connector.connect(
            host="manager-mysql-dw-do-user-28356507-0.i.db.ondigitalocean.com",
            user="doadmin",
            password="AVNS_EPH_GFeYZscIlgAQ66u",
            database="gold_staging",
            port=25060,
            ssl_ca=ssl_ca_path,
            ssl_verify_cert=True,
            allow_local_infile=True,  
        )
    except Error as e:
        print(f"Lỗi kết nối DB staging: {e}")
        raise
