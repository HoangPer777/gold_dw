# 🚀 Hướng Dẫn Chạy Gold Data Warehouse

**Cập nhật lần cuối:** 18 tháng 11 năm 2025  
**Trạng thái:** ✅ Dự án hoạt động bình thường

---

## 📋 Dự Án Này Làm Gì?

Đây là một **hệ thống ETL sẵn sàng sử dụng** để:
- 🕷️ Thu thập dữ liệu giá vàng từ website PNJ & SJC (web scraping)
- 🔄 Xử lý & làm sạch dữ liệu thô (loại bỏ trùng lặp, chuẩn hóa, kiểm tra)
- 💾 Lưu trữ vào kho dữ liệu (database MySQL)

**Các thành phần chính:**
- `etl_pipeline.py` - Chương trình điều phối chính
- `jobs/transform_gold_data.py` - Xử lý dữ liệu
- `config/cron/load_warehouse.py` - Tải dữ liệu vào kho
- `sql/utils_mysql/init_warehouse.py` - Khởi tạo database

---

## ✅ Kiểm Tra Điều Kiện Tiên Quyết

Chạy lệnh này để kiểm tra hệ thống:

```bash
# 1. Kiểm tra Python
python --version

# 2. Kiểm tra virtual environment
dir venv    # Windows
ls venv     # Linux/Mac

# 3. Kiểm tra cấu trúc thư mục
dir         # Nên thấy: config/, data/, jobs/, sql/, tools/, logs/, venv/
```

---

## 🔧 Các Bước Cài Đặt

### **Bước 1: Kích Hoạt Môi Trường Ảo** (30 giây)

**Windows:**
```bash
venv\Scripts\activate
```

**Linux/macOS:**
```bash
source venv/bin/activate
```

Sau khi chạy, bạn sẽ thấy `(venv)` xuất hiện ở đầu dòng lệnh.

### **Bước 2: Cài Đặt Các Package Cần Thiết** (1-2 phút)

```bash
pip install -r requirements.txt
```

**Kết quả mong muốn:**
```
Successfully installed selenium mysql-connector-python webdriver-manager
```

### **Bước 3: Cấu Hình Kết Nối Database** (2 phút)

Bạn cần thiết lập các biến môi trường để kết nối MySQL:

**Windows (Command Prompt):**
```bash
set DW_DB_HOST=your-host.com
set DW_DB_PORT=3306
set DW_DB_USER=your_username
set DW_DB_PASSWORD=your_password
set DW_DB_NAME=gold_warehouse
```

**Windows (PowerShell):**
```powershell
$env:DW_DB_HOST="your-host.com"
$env:DW_DB_PORT="3306"
$env:DW_DB_USER="your_username"
$env:DW_DB_PASSWORD="your_password"
$env:DW_DB_NAME="gold_warehouse"
```

**Linux/macOS:**
```bash
export DW_DB_HOST=your-host.com
export DW_DB_PORT=3306
export DW_DB_USER=your_username
export DW_DB_PASSWORD=your_password
export DW_DB_NAME=gold_warehouse
```

**Nếu sử dụng SSL Certificate (DigitalOcean hoặc tương tự):**
- File `ca-certificate.crt` đã có sẵn trong thư mục dự án

### **Bước 4: Kiểm Tra Kết Nối Database** (30 giây)

```bash
python sql/utils_mysql/test_connection.py
```

**Kết quả mong muốn:**
```
--- Đang kiểm tra kết nối Database ---
>>> KẾT NỐI THÀNH CÔNG
```

**Nếu kết nối thất bại:**
- Kiểm tra DW_DB_HOST không có khoảng trắng thừa
- Kiểm tra tên người dùng và mật khẩu
- Kiểm tra có thể truy cập server database từ máy tính này không
- Nếu dùng DigitalOcean: kiểm tra IP của bạn có trong danh sách cho phép không

### **Bước 5: Khởi Tạo Cơ Sở Dữ Liệu** (1 phút)

```bash
python sql/utils_mysql/init_warehouse.py
```

**Kết quả mong muốn:**
```
✅ Database 'gold_warehouse' được tạo
✅ Các bảng schema được tạo (8 bảng)
✅ Dữ liệu dimension ban đầu được điền vào
✅ KHỞI TẠO HOÀN THÀNH THÀNH CÔNG
```

---

## ▶️ Chạy Quy Trình ETL

### **Cách 1: Chạy Toàn Bộ Quy Trình** (30-60 phút)
Quét website → Xử lý dữ liệu → Tải vào kho
```bash
python etl_pipeline.py
```

### **Cách 2: Bỏ Qua Bước Quét** ⭐ **KHUYẾN NGHỊ ĐỂ TEST** (30 giây)
Sử dụng file CSV có sẵn → Xử lý → Tải vào kho
```bash
python etl_pipeline.py --skip-crawl
```

### **Cách 3: Chạy Chỉ Một Giai Đoạn**
```bash
# Chỉ xử lý file CSV thô
python etl_pipeline.py --phase transform

# Chỉ tải dữ liệu vào kho
python etl_pipeline.py --phase load

# Chỉ quét website (cần Selenium/ChromeDriver)
python etl_pipeline.py --phase crawl
```

---

## 📊 Ví Dụ Chạy Toàn Bộ (Từng Bước)

**Tình huống: Test ETL với dữ liệu mẫu (không quét website)**

```bash
# 1. Mở cửa sổ Command Prompt / PowerShell

# 2. Vào thư mục dự án
cd d:\datawarehouse\datawarehousenew\gold_dw

# 3. Kích hoạt venv
venv\Scripts\activate

# 4. Cài đặt packages (nếu chưa làm)
pip install -r requirements.txt

# 5. Thiết lập biến môi trường
set DW_DB_HOST=your-host.com
set DW_DB_PORT=3306
set DW_DB_USER=your_user
set DW_DB_PASSWORD=your_pass
set DW_DB_NAME=gold_warehouse

# 6. Kiểm tra kết nối
python sql/utils_mysql/test_connection.py

# 7. Khởi tạo database (chỉ làm lần đầu)
python sql/utils_mysql/init_warehouse.py

# 8. Tạo dữ liệu mẫu mới cho hôm nay
python tools/create_sample_raw.py

# 9. Chạy xử lý + tải dữ liệu (bỏ qua quét)
python etl_pipeline.py --skip-crawl

# 10. Kiểm tra kết quả
type logs\etl_pipeline.log      # Windows
cat logs/etl_pipeline.log       # Linux/Mac
```

---

## 🧪 Kiểm Tra & Xác Minh Kết Quả

### **Sau khi chạy ETL:**

**1. Kiểm tra file dữ liệu đã xử lý:**
```bash
dir data\transformed\         # Windows
ls data/transformed/          # Linux/Mac
```

**2. Kiểm tra dữ liệu trong kho (qua MySQL CLI):**
```bash
mysql -h your-host -u your_user -p gold_warehouse \
  -e "SELECT COUNT(*) FROM fact_gold_prices;"
```

**3. Xem giá vàng mới nhất:**
```bash
mysql -h your-host -u your_user -p gold_warehouse \
  -e "SELECT * FROM vw_latest_gold_prices LIMIT 10;"
```

**4. Xem nhật ký ETL:**
```bash
type logs\etl_pipeline.log      # Windows - 50 dòng cuối
tail -50 logs/etl_pipeline.log  # Linux/Mac
```

### **Kết Quả Mong Muốn (Khi Test):**
```
Giai Đoạn Xử Lý:
  ✅ Bản ghi thô: 3
  ✅ Bản ghi đã xử lý: 3
  ✅ Bản ghi trùng bị loại: 0

Giai Đoạn Tải:
  ✅ Bản ghi fact được thêm: 3
  ✅ Dimension được cập nhật: (nếu cần)
```

---

## 🛠️ Sửa Lỗi & Giải Pháp

### **Lỗi: "No module named 'selenium'"**
**Cách sửa:**
```bash
pip install -r requirements.txt
```

### **Lỗi: "Can't connect to MySQL server"**
**Cách sửa:**
1. Kiểm tra biến môi trường: `set | findstr DW_DB` (Windows)
2. Kiểm tra MySQL server có hoạt động không
3. Kiểm tra IP máy tính có trong danh sách cho phép của database không
4. Test trực tiếp với MySQL client: `mysql -h host -u user -p`

### **Lỗi: "File not found: PNJ_DDMMYYYY_craw.csv"**
**Cách sửa:**
Tạo dữ liệu mẫu:
```bash
python tools/create_sample_raw.py
```
Hoặc chạy bước quét (cần Selenium + ChromeDriver):
```bash
python etl_pipeline.py --phase crawl
```

### **Lỗi: UnicodeEncodeError hoặc ký tự Việt không hiển thị**
**Cách sửa:**
Lỗi này đã được khắc phục. Mã hóa UTF-8 được thiết lập toàn cục. Không cần làm gì.

### **Lỗi: Khởi tạo database thất bại**
**Cách sửa:**
Xóa database cũ và khởi tạo lại:
```bash
python tools/drop_warehouse_tables.py
python sql/utils_mysql/init_warehouse.py
```

---

## 📁 Cấu Trúc Thư Mục Dự Án

```
gold_dw/
├── etl_pipeline.py              # Chương trình chính
├── requirements.txt             # Các package Python cần cài
├── RUN_PROJECT.md               # File này
│
├── config/
│   ├── config.xml               # File cấu hình
│   ├── cron/
│   │   ├── crawl_manager.py     # Quét website
│   │   ├── load_warehouse.py    # Tải vào kho
│   │   └── load_staging.py      # Tải vào staging
│   └── logs/                    # Nhật ký cấu hình
│
├── data/
│   ├── raw/                     # File CSV thô từ quét
│   │   ├── PNJ_18112025_craw.csv
│   │   └── SJC_18112025_craw.csv
│   └── transformed/             # File CSV đã làm sạch
│       └── gold_prices_18112025_transformed.csv
│
├── jobs/
│   ├── scrape_pnj.py            # Quét website PNJ
│   ├── scrape_sjc.py            # Quét website SJC
│   └── transform_gold_data.py   # Xử lý dữ liệu (logic chính)
│
├── sql/
│   ├── warehouse.sql            # Tạo bảng dữ liệu
│   ├── control.sql              # Tạo bảng điều khiển
│   ├── staging.sql              # Tạo bảng tạm
│   ├── mart.sql                 # Tạo bảng phân tích
│   ├── procedures/              # Stored procedures
│   ├── archive/                 # File cũ (không dùng)
│   └── utils_mysql/
│       ├── init_warehouse.py    # Khởi tạo database
│       ├── connect_DB*.py       # Kết nối database
│       └── test_connection.py   # Test kết nối
│
├── tools/
│   ├── create_sample_raw.py     # Tạo dữ liệu mẫu
│   ├── init_data_dirs.py        # Tạo thư mục
│   ├── drop_warehouse_tables.py # Xóa database
│   ├── inspect_dim_date.py      # Debug helper
│   └── audit/
│       ├── audit_trail.py       # Quản lý audit log
│       └── staging_loader.py    # Tải CSV vào database
│
├── logs/
│   └── etl_pipeline.log         # Nhật ký chính
│
├── venv/                        # Môi trường ảo Python
├── ca-certificate.crt           # Chứng chỉ SSL
└── __init__.py
```

---

## 🔄 Giải Thích Các Giai Đoạn ETL

### **Giai Đoạn 1: CRAWL (Trích Xuất Dữ Liệu)**
- Chạy `jobs/scrape_pnj.py` và `jobs/scrape_sjc.py`
- Dùng Selenium để quét website
- Lưu file CSV thô vào `data/raw/{SOURCE}_{DDMMYYYY}_craw.csv`
- **Thời gian:** 10-20 phút mỗi nguồn
- **Yêu cầu:** Chrome/Chromium + ChromeDriver

### **Giai Đoạn 2: TRANSFORM (Làm Sạch & Chuẩn Hóa)**
- Đọc file CSV thô
- **Loại bỏ trùng lặp** theo (nguồn, địa điểm, sản phẩm, ngày)
- **Chuẩn hóa đơn vị** (ví dụ: "1,234,567 đ/lượng" → 1234567.00)
- **Kiểm tra** giá hợp lệ (phải > 0 và trong khoảng hợp lý)
- Lưu dữ liệu sạch vào `data/transformed/gold_prices_{DDMMYYYY}_transformed.csv`
- **Thời gian:** < 5 giây cho ~100 bản ghi
- **Không cần:** Kết nối bên ngoài

### **Giai Đoạn 3: LOAD (Tải vào Kho)**
- Đọc file CSV đã xử lý
- **Tạo/cập nhật chiều** (dim_date, dim_source, dim_location, dim_product)
- **Thêm sự kiện** vào fact_gold_prices
- **Ghi nhận** metadata vào tbl_transform_log
- **Thời gian:** < 5 giây cho ~100 bản ghi
- **Yêu cầu:** Kết nối database MySQL

---

## 📊 Cấu Trúc Database (Star Schema)

**Bảng Chiều (Dimensions):**
- `dim_date` - Thời gian (366 dòng)
- `dim_source` - Nguồn dữ liệu (PNJ, SJC, v.v.)
- `dim_location` - Địa điểm (TP.HCM, Hà Nội, v.v.)
- `dim_product` - Sản phẩm (Loại vàng, carat)

**Bảng Sự Kiện (Facts):**
- `fact_gold_prices` - Bảng giá vàng (bảng chính)

**Bảng Metadata:**
- `tbl_transform_log` - Nhật ký chạy ETL
- `vw_latest_gold_prices` - View giá vàng mới nhất

---

## 🚀 Cách Dùng Nâng Cao

### **Chạy với ngày tùy chỉnh:**
```python
# Sửa etl_pipeline.py, thay đổi:
# run_date = datetime.now().strftime('%d%m%Y')
# thành:
# run_date = '15112025'
```

### **Bật chế độ gỡ lỗi chi tiết:**
```bash
# Sửa trong etl_pipeline.py:
logging.basicConfig(level=logging.DEBUG)
```

### **Sử dụng API Python trực tiếp:**
```python
from jobs.transform_gold_data import GoldDataTransformer
from config.cron.load_warehouse import WarehouseLoader

# Xử lý dữ liệu
transformer = GoldDataTransformer()
df = transformer.transform_source('PNJ', '18112025')

# Tải vào kho
loader = WarehouseLoader()
loader.load_warehouse(df, 'PNJ', run_id='custom-id')
```

---

## 📝 Nhật Ký & Giám Sát

**File nhật ký chính:**
```
logs/etl_pipeline.log
```

**Nhật ký cấu hình riêng:**
```
config/logs/
```

**Quay vòng nhật ký:**
- Kích thước tối đa: 10 MB
- Số file dự phòng: 5 file
- Mã hóa: UTF-8

**Xem nhật ký:**
```bash
# 50 dòng cuối
tail -50 logs/etl_pipeline.log

# Tìm lỗi
grep ERROR logs/etl_pipeline.log

# Giám sát realtime (Linux/Mac)
tail -f logs/etl_pipeline.log
```

---

## ✨ Trạng Thái Dự Án (18/11/2025)

**ETL Cơ Bản:** ✅ 100% Hoàn Thành
- Trích xuất: Code sẵn sàng (Selenium-based)
- Xử lý: ✅ Hoạt động đầy đủ
- Tải: ✅ Hoạt động đầy đủ
- Database: ✅ Schema sẵn sàng

**Trạng Thái Test:**
- Kiểm tra cú pháp: ✅ 0 lỗi
- Giải quyết import: ✅ Tất cả giải quyết
- Giai đoạn xử lý: ✅ PASSED (3/3 bản ghi)
- Logging UTF-8: ✅ FIXED
- Dữ liệu mẫu: ✅ Tự động tạo

**Kết Nối Database:**
- Code: ✅ Đúng
- Môi trường: ⚠️ Tùy thuộc vào cài đặt của bạn
- SSL/TLS: ✅ Được cấu hình (ca-certificate.crt)

---

## 📞 Câu Hỏi Thường Gặp (FAQ)

**Q: Tôi có thể chạy chỉ giai đoạn xử lý mà không chạy toàn bộ không?**  
A: Có! Dùng: `python etl_pipeline.py --phase transform`

**Q: Làm cách nào để tạo lại dữ liệu mẫu test?**  
A: Chạy: `python tools/create_sample_raw.py`

**Q: Nếu tôi muốn reset database?**  
A: Chạy: `python tools/drop_warehouse_tables.py` rồi `python sql/utils_mysql/init_warehouse.py`

**Q: Tôi có thể lên lịch với Windows Task Scheduler không?**  
A: Có! Tạo file .bat:
```batch
@echo off
cd d:\datawarehouse\datawarehousenew\gold_dw
call venv\Scripts\activate
python etl_pipeline.py --skip-crawl
```

**Q: Tôi có thể sử dụng Docker không?**  
A: Có, xem `ARCHITECTURE.md` để biết hướng dẫn.

---

## 📄 Tài Liệu Liên Quan

- `README.MD` - Tổng quan dự án
- `QUICKSTART.md` - Khởi động nhanh 5 phút
- `ARCHITECTURE.md` - Thiết kế & kiến trúc hệ thống
- `TRANSFORM_LOAD_GUIDE.md` - Chi tiết xử lý/tải dữ liệu

---

**Lần kiểm tra cuối cùng:** 18 tháng 11 năm 2025  
**Phiên bản Python:** 3.10+  
**Phiên bản MySQL:** 8.0+  
**Trạng thái:** ✅ Sẵn sàng kiểm tra sản xuất
