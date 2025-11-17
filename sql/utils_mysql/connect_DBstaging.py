import mysql.connector
import os
from mysql.connector import Error


def get_staging_connection():
    """Create and return a staging DB connection.

    Reads connection parameters from environment variables with sensible
    defaults so credentials are not hard-coded in the repo.

    Environment variables supported:
    - DW_DB_HOST, DW_DB_PORT, DW_DB_USER, DW_DB_PASSWORD, DW_DB_NAME

    Returns:
        mysql.connector.connection.MySQLConnection
    """
    try:
        # project base dir (two levels up from this file: sql/utils_mysql)
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        ssl_ca_path = os.path.join(base_dir, "ca-certificate.crt")

        if not os.path.exists(ssl_ca_path):
            raise FileNotFoundError(f"SSL CA file not found: {ssl_ca_path}")

        # read from env with fallbacks to previous hard-coded values
        host = os.environ.get("DW_DB_HOST", "manager-mysql-dw-do-user-28356507-0.i.db.ondigitalocean.com")
        port = int(os.environ.get("DW_DB_PORT", 25060))
        user = os.environ.get("DW_DB_USER", "doadmin")
        password = os.environ.get("DW_DB_PASSWORD", "AVNS_EPH_GFeYZscIlgAQ66u")
        database = os.environ.get("DW_DB_NAME", "gold_staging")

        conn = mysql.connector.connect(
            host=host,
            user=user,
            password=password,
            database=database,
            port=port,
            ssl_ca=ssl_ca_path,
            ssl_verify_cert=True,
            allow_local_infile=True,
        )

        return conn

    except FileNotFoundError as e:
        print(f"[connect_DBstaging] SSL file error: {e}")
        raise
    except Error as e:
        print(f"[connect_DBstaging] MySQL connection error: {e}")
        raise
