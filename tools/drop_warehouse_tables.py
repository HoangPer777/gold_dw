import os, sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
from sql.utils_mysql.connect_DBstaging import get_staging_connection

conn = get_staging_connection()
conn.database = 'gold_warehouse'
cur = conn.cursor()

tables = [
    'fact_gold_prices',
    'tbl_transform_log',
    'dim_product',
    'dim_location',
    'dim_date',
    'dim_unit',
    'dim_source'
]

for t in tables:
    try:
        cur.execute(f"DROP TABLE IF EXISTS {t};")
        print('Dropped', t)
    except Exception as e:
        print('Failed to drop', t, e)

conn.commit()
cur.close()
conn.close()
