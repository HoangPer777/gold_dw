# Gold Data Warehouse (gold_dw)

## Mô tả Project
Gold Data Warehouse là một hệ thống ETL (Extract, Transform, Load) dùng để thu thập, xử lý và lưu trữ dữ liệu từ các trang web (web scraping) vào data warehouse. Project tập trung vào việc tập hợp dữ liệu từ PNJ và SJC.

## Cấu trúc thư mục

```
gold_dw/
├── config/                          # Cấu hình ứng dụng
│   ├── config.xml                   # File cấu hình chính
│   ├── cron/                        # Script cron jobs
│   │   ├── crawl_manager.py
│   │   └── load_staging.py
│   └── utils_config/                # Utility để xử lý config
│
├── data/                            # Dữ liệu
│   └── raw/                         # Dữ liệu thô từ web scraping
│       ├── PNJ_11112025_craw.csv
│       └── SJC_11112025_craw.csv
│
├── jobs/                            
│   ├── scrape_pnj.py               # Scrape dữ liệu từ PNJ
│   └── scrape_sjc.py               # Scrape dữ liệu từ SJC
│
├── sql/                             # Script SQL
│   ├── staging.sql                  # Tạo bảng staging
│   ├── warehouse.sql                # Tạo bảng warehouse
│   ├── mart.sql                     # Tạo bảng data mart
│   ├── control.sql                  # Tạo bảng control/metadata
│   ├── procedures/                  # Stored procedures
│   │   ├── staging_procedures.sql
│   │   └── control_procedures.sql
│   └── utils_mysql/                 # Utility kết nối MySQL
│       ├── connect_DBcontrol.py
│       ├── connect_DBstaging.py
│       └── test_connection.py
│
├── ca-certificate.crt              # SSL certificate cho MySQL
├── requirements.txt                 # Python dependencies
├── README.MD                        # File này
└── __init__.py
```

## Yêu cầu hệ thống

- Python 3.10+
- MySQL 8.0+
- Chrome/Chromium browser (cho Selenium)

## Dependencies

- **selenium** (>=4.21): Web scraping
- **webdriver-manager** (>=4.0.0): Quản lý WebDriver
- **mysql-connector-python** (>=8.0): Kết nối MySQL

## Cài đặt

### 1. Clone repository
```bash
git clone https://github.com/HoangPer777/gold_dw.git
cd gold_dw
```

### 2. Tạo virtual environment
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# hoặc
python -m venv venv
venv\Scripts\activate     # Windows
```

### 3. Cài đặt dependencies
```bash
pip install -r requirements.txt
```

### 4. Cấu hình kết nối database
- Chỉnh sửa file cấu hình trong `config/config.xml`
- Đặt thông tin kết nối MySQL (host, port, user, password, database)

### 5. Kiểm tra kết nối database
```bash
python sql/utils_mysql/test_connection.py
```

## Database Schema
### Staging Layer
- Lưu trữ dữ liệu thô từ source
- Được tạo bởi `sql/staging.sql`

### Warehouse Layer
- Lưu trữ dữ liệu đã xử lý và chuẩn hóa
- Được tạo bởi `sql/warehouse.sql`

### Data Mart Layer
- Bảng tối ưu cho phân tích và reporting
- Được tạo bởi `sql/mart.sql`

### Control Layer
- Lưu trữ metadata và thông tin điều khiển quy trình ETL
- Được tạo bởi `sql/control.sql`

## Security

- File `ca-certificate.crt` được sử dụng để kết nối MySQL an toàn qua SSL
- Không commit thông tin mật khẩu vào repository


## Tác giả
HoangPer777

## License
Private
