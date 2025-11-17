# 🏛️ Gold Data Warehouse - Transform & Load Pipeline

## 📋 Overview

Tính năng **Transform & Load** hoàn chỉnh cho dự án Gold Data Warehouse:

```
Raw Data (PNJ & SJC)
       ↓
  DEDUPLICATE
       ↓
  NORMALIZE (Units, Product Names, Locations)
       ↓
  VALIDATE (Price ranges, required fields)
       ↓
  TRANSFORM (Create dimension keys)
       ↓
  LOAD to Star Schema Warehouse
```

---

## 🏗️ Architecture

### **Star Schema Design**

```
                    ┌─────────────────┐
                    │   dim_date      │
                    ├─────────────────┤
                    │ date_id (PK)    │
                    │ date_value      │
                    │ year, month, day│
                    │ quarter         │
                    └────────┬────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
┌──────────────┐     ┌───────────────────┐  ┌──────────────┐
│  dim_source  │     │ FACT_GOLD_PRICES  │  │ dim_location │
├──────────────┤     ├───────────────────┤  ├──────────────┤
│ source_id(PK)     │ price_id (PK)    │  │location_id(PK)
│ source_name  │     │ date_id (FK)      │  │location_name │
│ source_url   │     │ source_id (FK)    │  │region        │
└──────────────┘     │ location_id (FK)  │  └──────────────┘
                     │ product_id (FK)   │
                     │ buy_price         │
                     │ sell_price        │
                     │ price_spread (Gen)│
                     │ unit              │
                     │ updated_at_source │
                     │ scraped_at        │
                     │ run_id            │
                     └───────────────────┘
                             │
                     ┌──────────────────┐
                     │  dim_product     │
                     ├──────────────────┤
                     │ product_id (PK)  │
                     │ product_name     │
                     │ product_type     │
                     │ unit_standard    │
                     └──────────────────┘
```

### **Control Table**

```
tbl_transform_log
├─ run_id (Tracking ID)
├─ source_name
├─ raw_record_count
├─ transformed_record_count
├─ duplicate_removed
├─ validation_failed
├─ status (RUNNING, SUCCESS, FAILED)
└─ error_message
```

---

## 🔧 Components

### **1. Transform Script** (`jobs/transform_gold_data.py`)

#### Features:
- ✅ **Deduplicate**: Loại bỏ bản ghi trùng lặp
- ✅ **Unit Normalization**: Chuẩn hóa đơn vị → `VND/lượng`
- ✅ **Price Extraction**: Trích xuất giá từ chuỗi phức tạp
- ✅ **Data Validation**: Kiểm tra phạm vi giá, required fields
- ✅ **Product Normalization**: Chuẩn hóa tên sản phẩm
- ✅ **Location Normalization**: Chuẩn hóa tên địa điểm
- ✅ **Logging**: Chi tiết toàn bộ transformation metrics

#### Key Classes:

```python
# Unit Converter - Xử lý đơn vị
UnitConverter.normalize_unit('ngàn đồng/lượng')  # → 'VND/lượng'
UnitConverter.extract_numeric_price('1,234,567') # → 1234567.0

# Data Validator - Kiểm tra dữ liệu
DataValidator.validate_price(100000, 105000)     # → True/False
DataValidator.validate_product_name('Vàng 9999') # → True/False

# Location Normalizer - Chuẩn hóa địa điểm
LocationNormalizer.normalize('hồ chí minh')      # → 'TPHCM'

# Product Normalizer - Chuẩn hóa sản phẩm
ProductNormalizer.normalize('vàng 9999')         # → 'Vàng 9999'

# Main Transformer
transformer = GoldDataTransformer(run_id='uuid')
transformed_df, log = transformer.process('17112025')
```

#### Input Format (CSV):
```csv
id,source_name,source_url,location_raw,product_name_raw,buy_price_raw,sell_price_raw,unit_raw,updated_at_raw,scraped_at,run_id
1,PNJ,https://...,TPHCM,Vàng 9999,1234567,1239000,ngàn đồng/lượng,17/11/2025,2025-11-17 10:30:00,uuid
```

#### Output Format (Transformed CSV):
```csv
source_name,location_normalized,product_normalized,buy_price,sell_price,unit,updated_at_raw,scraped_at,run_id
PNJ,TPHCM,Vàng 9999,1234567.00,1239000.00,VND/lượng,17/11/2025,2025-11-17 10:30:00,uuid
```

---

### **2. Load Script** (`config/cron/load_warehouse.py`)

#### Features:
- ✅ **Dimension Lookup**: Lấy hoặc tạo mới dimension keys
- ✅ **Date ID Management**: Quản lý dimension ngày
- ✅ **Fact Table Loading**: Load vào fact_gold_prices
- ✅ **Transaction Management**: Commit theo batch
- ✅ **Error Handling**: Ghi chi tiết lỗi
- ✅ **Metrics Logging**: Ghi log vào tbl_transform_log

#### Key Methods:

```python
loader = WarehouseLoader(run_id='uuid')

# Connect to warehouse
loader.connect_warehouse()

# Get or create dimension IDs
source_id = loader.get_or_create_dimension_key('dim_source', 'PNJ')
location_id = loader.get_or_create_dimension_key('dim_location', 'TPHCM')
product_id = loader.get_or_create_dimension_key('dim_product', 'Vàng 9999')
date_id = loader.get_date_id('2025-11-17')

# Load data
loader.load(transformed_df, transform_log)
```

---

### **3. ETL Pipeline Orchestrator** (`etl_pipeline.py`)

Master script orchestrate toàn bộ quy trình:

```python
from etl_pipeline import ETLPipeline

# Create pipeline
pipeline = ETLPipeline(run_id='custom_run_id')

# Run full pipeline (Crawl → Transform → Load)
success = pipeline.run(skip_crawl=False)

# Run specific phase
pipeline.run_phase_transform()
pipeline.run_phase_load()
```

---

## 🚀 Usage

### **Option 1: Run Full Pipeline (Recommended)**

```bash
# From project root
python etl_pipeline.py

# Or with custom run ID
python etl_pipeline.py --run-id my_custom_run_id

# Debug mode (skip crawl, use existing data)
python etl_pipeline.py --skip-crawl
```

### **Option 2: Run Individual Phases**

```bash
# Phase 1: Crawl only
python etl_pipeline.py --phase crawl

# Phase 2: Transform only
python etl_pipeline.py --phase transform

# Phase 3: Load only
python etl_pipeline.py --phase load
```

### **Option 3: Direct Script Execution**

```bash
# Transform script
python jobs/transform_gold_data.py

# Load script
python config/cron/load_warehouse.py

# Orchestrator
python config/cron/crawl_manager.py
```

---

## 📊 Output & Logging

### **Log Files** (`logs/`)

```
logs/
├── transform.log          # Transform phase detailed logs
├── load_warehouse.log     # Load phase detailed logs
└── etl_pipeline.log       # Full pipeline execution log
```

### **Sample Log Output**

```
2025-11-17 10:30:45 - [INFO] - etl_pipeline - === BẮT ĐẦU TRANSFORM+LOAD PIPELINE ===
2025-11-17 10:30:46 - [INFO] - transform - Đã tải 150 bản ghi từ PNJ
2025-11-17 10:30:47 - [INFO] - transform - Đã tải 140 bản ghi từ SJC
2025-11-17 10:30:48 - [INFO] - transform - Bỏ 5 bản ghi trùng lặp
2025-11-17 10:30:49 - [INFO] - transform - Validation failed: 3
2025-11-17 10:30:49 - [INFO] - transform - Transform thành công 282 bản ghi
2025-11-17 10:30:52 - [INFO] - load_warehouse - Load fact table hoàn thành
2025-11-17 10:30:52 - [INFO] - load_warehouse - Success: 282, Failed: 0
```

### **Transformed Data** (`data/transformed/`)

```
data/transformed/
└── gold_prices_17112025_transformed.csv
```

---

## 📈 Query Examples

### **Latest Gold Prices**

```sql
SELECT * FROM vw_latest_gold_prices
ORDER BY created_at DESC
LIMIT 10;
```

### **Price Trends**

```sql
SELECT 
    dd.date_value,
    ds.source_name,
    dl.location_name,
    AVG(fgp.buy_price) as avg_buy,
    AVG(fgp.sell_price) as avg_sell,
    COUNT(*) as records
FROM fact_gold_prices fgp
INNER JOIN dim_date dd ON fgp.date_id = dd.date_id
INNER JOIN dim_source ds ON fgp.source_id = ds.source_id
INNER JOIN dim_location dl ON fgp.location_id = dl.location_id
GROUP BY dd.date_value, ds.source_name, dl.location_name
ORDER BY dd.date_value DESC;
```

### **Source Comparison**

```sql
SELECT 
    ds.source_name,
    COUNT(*) as total_records,
    MIN(fgp.buy_price) as min_buy,
    MAX(fgp.sell_price) as max_sell,
    AVG(fgp.price_spread) as avg_spread
FROM fact_gold_prices fgp
INNER JOIN dim_source ds ON fgp.source_id = ds.source_id
GROUP BY ds.source_name;
```

---

## ✅ Data Quality Checks

### **Transform Validation**

- ✅ Price > 0 and < 1 billion VND
- ✅ Sell price >= Buy price
- ✅ Product name not empty (2-255 chars)
- ✅ Location not empty (2-100 chars)
- ✅ No null critical fields

### **Deduplication**

- ✅ Same source + location + product + date = duplicate
- ✅ Keep first occurrence, remove others

### **Normalization**

- ✅ All units → `VND/lượng`
- ✅ All prices → Numeric with 2 decimals
- ✅ All dates → ISO format YYYY-MM-DD
- ✅ All locations → Title case standard

---

## 🐛 Troubleshooting

### **Problem: Transform fails with "File not found"**

```
Solution: Crawl phase must run first
$ python etl_pipeline.py --skip-crawl=false
```

### **Problem: Load fails with "Foreign key constraint"**

```
Solution: Ensure dimension tables are populated
$ python config/cron/load_warehouse.py
(It will auto-create dimension keys)
```

### **Problem: Duplicate data in warehouse**

```
Solution: fact_gold_prices has UNIQUE constraint on 
(date_id, source_id, location_id, product_id)
Old records will be updated via ON DUPLICATE KEY UPDATE
```

### **Problem: Price conversion errors**

```
Solution: Check transform.log for details on which
records failed validation. Update UnitConverter.UNIT_MAPPINGS
if needed.
```

---

## 📋 Requirements

### **Python Packages**

```
pandas>=1.3.0          # Data manipulation
mysql-connector-python>=8.0  # Database
```

### **Database**

```
Database: gold_warehouse
Tables: dim_date, dim_source, dim_location, dim_product, 
        fact_gold_prices, tbl_transform_log
```

---

## 🔄 Scheduling

### **Option 1: Cron (Linux)**

```bash
# Daily at 11:00 AM
0 11 * * * cd /opt/gold_dw && python etl_pipeline.py

# Every 6 hours
0 */6 * * * cd /opt/gold_dw && python etl_pipeline.py --skip-crawl
```

### **Option 2: Windows Task Scheduler**

```batch
# Create scheduled task
schtasks /create /tn "Gold_DW_ETL" /tr "python D:\gold_dw\etl_pipeline.py" /sc daily /st 11:00:00
```

### **Option 3: APScheduler** (Python)

```python
from apscheduler.schedulers.background import BackgroundScheduler
from etl_pipeline import ETLPipeline

scheduler = BackgroundScheduler()
scheduler.add_job(
    lambda: ETLPipeline().run(),
    trigger='cron',
    hour=11,
    minute=0
)
scheduler.start()
```

---

## 📞 Support

For issues or questions:
1. Check `logs/etl_pipeline.log`
2. Review data quality checks above
3. Verify database connections
4. Contact: HoangPer777

---

## 📝 Version History

- **v1.0 (2025-11-17)**: Initial release
  - ✅ Complete Transform pipeline
  - ✅ Star schema warehouse
  - ✅ Full ETL orchestration
  - ✅ Data validation & quality

---

**Last Updated**: 2025-11-17  
**Status**: ✅ Production Ready
