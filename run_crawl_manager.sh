#!/bin/bash

# Chuyển vào thư mục project
cd /opt/gold_dw

# Kích hoạt virtual environment
source venv/bin/activate

# Chạy file Python
python3 config/cron/crawl_manager.py >> /opt/gold_dw/logs/crawl_manager.log 2>&1
