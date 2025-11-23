import mysql.connector
import os
from mysql.connector import Error

def get_mart_connection():
    """
    Establishes a connection to the 'mart' database.
    Returns a mysql.connector connection object.
    """
    try:
        # Assuming the ca-certificate.crt is in the root directory, similar to connect_DBstaging.py
        # Adjust path logic if necessary.
        # web/connect_Dbmart.py -> web/ -> root/
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        ssl_ca_path = os.path.join(base_dir, "ca-certificate.crt")

        # Check if certificate exists, if not, try to look one level up or absolute path
        if not os.path.exists(ssl_ca_path):
             # Fallback or logging if needed, but for now assume structure is consistent
             pass

        return mysql.connector.connect(
            host="manager-mysql-dw-do-user-28356507-0.i.db.ondigitalocean.com",
            user="doadmin",
            password="AVNS_EPH_GFeYZscIlgAQ66u",
            database="gold_datamart", # Connecting to the datamart
            port=25060,
            ssl_ca=ssl_ca_path,
            ssl_verify_cert=True,
            allow_local_infile=True,
        )
    except Error as e:
        print(f"Lỗi kết nối DB mart: {e}")
        raise
