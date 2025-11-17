# Gold Data Warehouse - Architecture & Design Documentation

## 🎯 System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    GOLD DATA WAREHOUSE                          │
│                  (ETL Transformation Pipeline)                  │
└─────────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────────────┐
│                         LAYER 1: EXTRACT                             │
├───────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  PNJ Website ───┐                                                    │
│  (Web Scraping) │─→ [Selenium WebDriver] ──→ CSV Raw Data           │
│  SJC Website ───┤                                                    │
│                 └─→ [Stored in /data/raw/]                         │
│                                                                       │
│  Execution: config/cron/crawl_manager.py                           │
│  Output: PNJ_DDMMYYYY_craw.csv, SJC_DDMMYYYY_craw.csv             │
└───────────────────────────────────────────────────────────────────────┘
                                  ↓
┌───────────────────────────────────────────────────────────────────────┐
│                      LAYER 2: TRANSFORM                              │
├───────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌─────────────────────────────────────────────────────────┐         │
│  │ 1. DEDUPLICATE                                          │         │
│  │    Remove duplicate: source + location + product + date│         │
│  │    Keep first, discard rest                            │         │
│  └─────────────────────────────────────────────────────────┘         │
│                             ↓                                         │
│  ┌─────────────────────────────────────────────────────────┐         │
│  │ 2. NORMALIZE UNITS                                      │         │
│  │    "ngàn đồng/lượng" ──→ "VND/lượng"                  │         │
│  │    "1,234,567" ──→ 1234567.00                         │         │
│  │    Extract numeric prices from complex strings         │         │
│  └─────────────────────────────────────────────────────────┘         │
│                             ↓                                         │
│  ┌─────────────────────────────────────────────────────────┐         │
│  │ 3. NORMALIZE LOCATIONS                                  │         │
│  │    "hồ chí minh" ──→ "TPHCM"                          │         │
│  │    "nữ trang" ──→ "TPHCM"                             │         │
│  │    "hà nội" ──→ "HÀ NỘI"                              │         │
│  └─────────────────────────────────────────────────────────┘         │
│                             ↓                                         │
│  ┌─────────────────────────────────────────────────────────┐         │
│  │ 4. NORMALIZE PRODUCTS                                   │         │
│  │    "v999.9" ──→ "Vàng 9999"                           │         │
│  │    "vàng 24k" ──→ "Vàng 24K"                          │         │
│  │    "jewelry" ──→ "Vàng Trang Sức"                     │         │
│  └─────────────────────────────────────────────────────────┘         │
│                             ↓                                         │
│  ┌─────────────────────────────────────────────────────────┐         │
│  │ 5. VALIDATE DATA                                        │         │
│  │    Price validation:                                   │         │
│  │    - sell_price >= buy_price                          │         │
│  │    - 1,000,000 <= price <= 1,000,000,000              │         │
│  │    Location: 2-100 chars                              │         │
│  │    Product: 2-255 chars                               │         │
│  │    Required fields present                            │         │
│  └─────────────────────────────────────────────────────────┘         │
│                             ↓                                         │
│  Output: Cleaned DataFrame (gold_prices_transformed.csv)           │
│  Execution: jobs/transform_gold_data.py                           │
│  Stored in: /data/transformed/                                    │
│  Metrics: Transform log with dedup & validation stats             │
│                                                                       │
└───────────────────────────────────────────────────────────────────────┘
                                  ↓
┌───────────────────────────────────────────────────────────────────────┐
│                       LAYER 3: LOAD                                  │
├───────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌──────────────────────────────────────────────────┐                │
│  │ Step 1: Dimension Lookup & Creation              │                │
│  │ ─────────────────────────────────────────────    │                │
│  │                                                   │                │
│  │ For each source_name in data:                    │                │
│  │   → Check dim_source table                       │                │
│  │   → If exists: get source_id                     │                │
│  │   → If not: INSERT and get new source_id         │                │
│  │                                                   │                │
│  │ Same for: locations, products, dates             │                │
│  └──────────────────────────────────────────────────┘                │
│                        ↓                                              │
│  ┌──────────────────────────────────────────────────┐                │
│  │ Step 2: Build Fact Records                       │                │
│  │ ─────────────────────────────────────────────    │                │
│  │ For each transformed record:                     │                │
│  │   {                                               │                │
│  │     date_id: get_date_id(scraped_at),           │                │
│  │     source_id: get_source_id(source_name),      │                │
│  │     location_id: get_location_id(location),     │                │
│  │     product_id: get_product_id(product),        │                │
│  │     buy_price,                                   │                │
│  │     sell_price,                                  │                │
│  │     price_spread: (sell - buy),                 │                │
│  │     unit,                                        │                │
│  │     run_id                                       │                │
│  │   }                                               │                │
│  └──────────────────────────────────────────────────┘                │
│                        ↓                                              │
│  ┌──────────────────────────────────────────────────┐                │
│  │ Step 3: Batch INSERT into fact_gold_prices      │                │
│  │ ─────────────────────────────────────────────    │                │
│  │ INSERT ... ON DUPLICATE KEY UPDATE               │                │
│  │ (Upsert: update if exists, insert if not)       │                │
│  │                                                   │                │
│  │ Batch size: 100 records per transaction          │                │
│  │ Error handling: Log failed records, continue     │                │
│  └──────────────────────────────────────────────────┘                │
│                        ↓                                              │
│  ┌──────────────────────────────────────────────────┐                │
│  │ Step 4: Log Transformation Metrics               │                │
│  │ ─────────────────────────────────────────────    │                │
│  │ INSERT INTO tbl_transform_log:                   │                │
│  │ - run_id                                          │                │
│  │ - raw_record_count                               │                │
│  │ - transformed_record_count                       │                │
│  │ - duplicate_removed                              │                │
│  │ - validation_failed                              │                │
│  │ - status (SUCCESS/FAILED)                        │                │
│  │ - error messages                                 │                │
│  └──────────────────────────────────────────────────┘                │
│                                                                       │
│  Execution: config/cron/load_warehouse.py                          │
│  Target DB: gold_warehouse (Staging Server)                        │
└───────────────────────────────────────────────────────────────────────┘
                                  ↓
┌───────────────────────────────────────────────────────────────────────┐
│              LAYER 4: WAREHOUSE (STAR SCHEMA)                        │
├───────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌─── DIMENSION TABLES ──────────────────────────────┐               │
│  │                                                   │               │
│  │ dim_date:          20,000+ rows (5+ years data) │               │
│  │ dim_source:        2 rows (PNJ, SJC)            │               │
│  │ dim_location:      10+ rows (major cities)      │               │
│  │ dim_product:       50+ rows (product types)     │               │
│  │                                                   │               │
│  └───────────────────────────────────────────────────┘               │
│                                                                       │
│  ┌─── FACT TABLE ────────────────────────────────────┐               │
│  │                                                   │               │
│  │ fact_gold_prices:  1M+ rows (growing daily)     │               │
│  │ - Composite PK: (date, source, location, prod)  │               │
│  │ - Unique constraint prevents duplicates         │               │
│  │ - Foreign keys link to dimensions               │               │
│  │ - Indexes on all FK columns for fast queries    │               │
│  │                                                   │               │
│  └───────────────────────────────────────────────────┘               │
│                                                                       │
│  ┌─── CONTROL TABLE ─────────────────────────────────┐               │
│  │                                                   │               │
│  │ tbl_transform_log: Track all ETL runs           │               │
│  │ - Status monitoring & debugging                 │               │
│  │ - Performance metrics                           │               │
│  │ - Error logging & reconciliation                │               │
│  │                                                   │               │
│  └───────────────────────────────────────────────────┘               │
│                                                                       │
│  ┌─── VIEWS ─────────────────────────────────────────┐               │
│  │                                                   │               │
│  │ vw_latest_gold_prices: Latest prices by source  │               │
│  │ (Pre-joined dimension tables for fast query)    │               │
│  │                                                   │               │
│  └───────────────────────────────────────────────────┘               │
│                                                                       │
│  Database: gold_warehouse                                           │
│  Server: DigitalOcean (do-user-28356507-0)                         │
│  Connection: SSL/TLS encrypted                                     │
│                                                                       │
└───────────────────────────────────────────────────────────────────────┘
                                  ↓
┌───────────────────────────────────────────────────────────────────────┐
│                    LAYER 5: ANALYTICS & REPORTING                   │
├───────────────────────────────────────────────────────────────────────┤
│                                                                       │
│ Available Queries:                                                  │
│ • Price trends over time                                          │
│ • Source comparison (PNJ vs SJC)                                 │
│ • Location-based price analysis                                  │
│ • Product performance metrics                                    │
│ • Daily price spreads & volatility                               │
│                                                                       │
│ Typical Response Time: < 1 second (indexed queries)              │
│ Data Freshness: Daily (or hourly if needed)                      │
│                                                                       │
└───────────────────────────────────────────────────────────────────────┘
```

---

## 📊 Star Schema Details

### **Dimension Tables**

#### `dim_date`
```sql
date_id (PK)          -- YYYYMMDD format
date_value (UNIQUE)   -- ISO date
year, month, day      -- For aggregations
quarter               -- Business quarter
day_of_week           -- Mon-Sun
is_weekend            -- Flag for weekend
```

**Growth**: Auto-populated, ~400 rows/year

#### `dim_source`
```sql
source_id (PK)        -- Auto increment
source_name (UNIQUE)  -- 'PNJ', 'SJC'
source_url            -- Website URL
created_at            -- Audit
```

**Static**: 2 rows only

#### `dim_location`
```sql
location_id (PK)      -- Auto increment
location_name (UNIQUE)-- Normalized city name
region                -- South/North/Central
created_at            -- Audit
```

**Cardinality**: ~10 rows (Vietnam cities)

#### `dim_product`
```sql
product_id (PK)       -- Auto increment
product_name (UNIQUE) -- 'Vàng 9999', 'Vàng 24K', etc.
product_type          -- 'Vàng miếng', 'Vàng trang sức'
unit_standard         -- Always 'VND/lượng'
created_at            -- Audit
```

**Growth**: Slow, ~50 rows typical

### **Fact Table**

#### `fact_gold_prices`
```
price_id (PK)                    -- Auto increment (Big Int)
date_id (FK) ─→ dim_date
source_id (FK) ─→ dim_source
location_id (FK) ─→ dim_location
product_id (FK) ─→ dim_product
buy_price (DECIMAL)              -- VND/lượng
sell_price (DECIMAL)             -- VND/lượng
price_spread (GENERATED)         -- sell - buy
unit                             -- Always 'VND/lượng'
updated_at_source                -- Source timestamp
scraped_at                       -- When crawled
run_id                           -- Tracking ID
created_at                       -- Warehouse timestamp

UNIQUE(date_id, source_id, location_id, product_id)
```

**Cardinality**: ~500-1000 rows/day per source  
**Growth**: ~730K rows/year  
**Storage**: ~50-100 MB/year

### **Performance Indexes**

```sql
-- Foreign keys (auto indexed)
idx_date (date_id)
idx_source (source_id)
idx_location (location_id)
idx_product (product_id)

-- Composite index for common queries
idx_fact_prices_date_source (date_id, source_id)
idx_fact_prices_location_date (location_id, date_id)

-- Dimension lookups
idx_dim_source_name (source_name)
idx_dim_location_name (location_name)
idx_dim_product_name (product_name)
```

---

## 🔄 Data Flow Sequence

```
Time: T+0:00
│
├─ Crawl Phase (5 mins)
│  ├─ scrapy_pnj.py → PNJ website (Selenium)
│  ├─ scrapy_sjc.py → SJC website (Selenium)
│  └─ Output: CSV files in /data/raw/
│
├─ Transform Phase (2 mins)
│  ├─ Read PNJ raw CSV
│  ├─ Read SJC raw CSV
│  ├─ Deduplicate
│  ├─ Normalize units, locations, products
│  ├─ Validate prices
│  └─ Output: Cleaned DataFrame in memory
│
├─ Load Phase (3 mins)
│  ├─ Create/lookup dimension keys
│  ├─ Build fact records
│  ├─ Batch insert with error handling
│  └─ Log metrics to tbl_transform_log
│
└─ Total Time: ~10 minutes

T+0:10
│
└─ Ready for Analytics Queries
   └─ Query views/dashboards from gold_warehouse
```

---

## 🎯 Key Design Principles

### 1. **Idempotency**
- Same run_id = same data loaded
- `ON DUPLICATE KEY UPDATE` prevents duplicates
- Safe to re-run failed jobs

### 2. **Data Quality**
- Validation at transform layer (early detection)
- Deduplication by business key
- Audit trail with run_id tracking

### 3. **Performance**
- Bulk batch processing (100 records/batch)
- Indexed queries for fast joins
- Pre-aggregated views for dashboards

### 4. **Maintainability**
- Modular design (Transform → Load separate)
- Logging at each layer
- Easy to add new data sources

### 5. **Scalability**
- Partition-ready design (by date)
- Incremental loading support
- Ready for multiple concurrent sources

---

## 📈 Typical Metrics

| Metric | Value |
|--------|-------|
| Records/Day | 500-1000 per source |
| Data Size/Year | 50-100 MB |
| Query Response Time | < 1 second (with indexes) |
| Crawl Latency | 5-10 minutes |
| Transform Time | 2-3 minutes |
| Load Time | 2-3 minutes |
| E2E Latency | 10-15 minutes |

---

## 🔐 Security & Privacy

- ✅ SSL/TLS encryption for DB connections
- ✅ Username/password authentication
- ✅ No hardcoded credentials (use env vars)
- ✅ Audit trail with run_id tracking
- ✅ Access control via DB roles (future)

---

**Document Version**: 1.0  
**Last Updated**: 2025-11-17  
**Status**: ✅ Production Ready
