"""Create sample raw CSV files for PNJ and SJC so you can test transform & load without Selenium.

Usage:
    python tools\create_sample_raw.py

It will create files:
  data/raw/PNJ_{DDMMYYYY}_craw.csv
  data/raw/SJC_{DDMMYYYY}_craw.csv

Each file uses the header expected by the transformer.
"""
import os
import csv
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, 'data', 'raw')
os.makedirs(RAW_DIR, exist_ok=True)

today_str = datetime.now().strftime('%d%m%Y')

pnj_rows = [
    {
        'id': 1,
        'source_name': 'PNJ',
        'source_url': 'https://www.giavang.pnj.com.vn/',
        'location_raw': 'TPHCM',
        'product_name_raw': 'Vàng 9999',
        'buy_price_raw': '68.500.000',
        'sell_price_raw': '68.900.000',
        'unit_raw': 'VND/lượng',
        'updated_at_raw': datetime.now().strftime('%d/%m/%Y'),
        'scraped_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'run_id': 'sample-pnj-1'
    },
    {
        'id': 2,
        'source_name': 'PNJ',
        'source_url': 'https://www.giavang.pnj.com.vn/',
        'location_raw': 'HÀ NỘI',
        'product_name_raw': 'Vàng 24K',
        'buy_price_raw': '67,300,000',
        'sell_price_raw': '67,700,000',
        'unit_raw': 'VNĐ / lượng',
        'updated_at_raw': datetime.now().strftime('%d/%m/%Y'),
        'scraped_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'run_id': 'sample-pnj-2'
    }
]

sjc_rows = [
    {
        'id': 1,
        'source_name': 'SJC',
        'source_url': 'https://sjc.com.vn/gia-vang-online',
        'location_raw': 'TPHCM',
        'product_name_raw': 'Vàng SJC 9999',
        'buy_price_raw': '68.600.000',
        'sell_price_raw': '69.000.000',
        'unit_raw': 'VNĐ / lượng',
        'updated_at_raw': datetime.now().strftime('%d/%m/%Y'),
        'scraped_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'run_id': 'sample-sjc-1'
    }
]

fields = [
    'id', 'source_name', 'source_url', 'location_raw', 'product_name_raw',
    'buy_price_raw', 'sell_price_raw', 'unit_raw', 'updated_at_raw', 'scraped_at', 'run_id'
]

pnj_file = os.path.join(RAW_DIR, f'PNJ_{today_str}_craw.csv')
sjc_file = os.path.join(RAW_DIR, f'SJC_{today_str}_craw.csv')

with open(pnj_file, 'w', newline='', encoding='utf-8-sig') as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(pnj_rows)

with open(sjc_file, 'w', newline='', encoding='utf-8-sig') as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(sjc_rows)

print('Created sample files:')
print(' -', pnj_file)
print(' -', sjc_file)
