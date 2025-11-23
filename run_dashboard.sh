#!/bin/bash

# Script chạy Dashboard trên server Linux (Headless)

# 1. Chuyển vào thư mục project (Thay đổi đường dẫn nếu cần)
cd /opt/gold_dw

# 2. Kích hoạt virtual environment
source venv/bin/activate

# 3. Lấy địa chỉ IP của máy (thường là IP private trong mạng LAN/VPC)
# Lệnh này lấy IP đầu tiên tìm thấy
SERVER_IP=$(hostname -I | awk '{print $1}')

echo "Detected IP: $SERVER_IP"
echo "Starting Streamlit on $SERVER_IP:8501..."

# 4. Chạy Streamlit Dashboard
exec streamlit run web/dashboard.py \
    --server.headless true \
    --server.address $SERVER_IP \
    --server.port 8501
