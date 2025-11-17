import os, sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from sql.utils_mysql.connect_DBstaging import get_staging_connection

conn = get_staging_connection()
conn.database = 'gold_warehouse'
cur = conn.cursor()
cur.execute("SHOW TABLES;")
print('TABLES:', [row[0] for row in cur.fetchall()])

try:
    cur.execute("DESCRIBE dim_date;")
    print('\nDESCRIBE dim_date:')
    for r in cur.fetchall():
        print(r)
except Exception as e:
    print('DESCRIBE dim_date failed:', e)

cur.close()
conn.close()
