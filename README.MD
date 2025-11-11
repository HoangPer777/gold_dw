## Cấu trúc thu mục trong Ubuntu
└─ root/opt/gold_dw/
   ├─ .env                      (biến môi trường)
   ├─ ca-certificate.crt                    (CA cert MySQL từ DO)
   ├─ data/raw/                 (file raw crawl)
   └─ jobs/
      ├─ 00_utils_mysql.py
      ├─ 01_scrape_pnj.py
      ├─ 01_scrape_sjc.py
      ├─ 02_load_staging.py
      ├─ 03_transform_ staging.py
      ├─ 04_load_warehouse.py
      └─ 05_build_datamart.py
