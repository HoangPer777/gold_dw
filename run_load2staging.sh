#!/bin/bash

# Chuyển vào project
cd /opt/gold_dw

# Kích hoạt virtualenv
source venv/bin/activate

# Chạy Python
python3 config/cron/load2staging.py >> /opt/gold_dw/logs/load2staging.log 2>&1
