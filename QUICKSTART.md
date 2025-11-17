# 🚀 Quick Start Guide - Transform & Load Feature

## 5-Minute Setup

### **Step 1: Initialize Warehouse Database** (1 min)

```bash
# From project root
python sql/utils_mysql/init_warehouse.py

# Output:
# ✅ Database 'gold_warehouse' created
# ✅ Schema tables created (dim_date, dim_source, etc.)
# ✅ Initial dimension data populated
# ✅ INITIALIZATION COMPLETED SUCCESSFULLY
```

### **Step 2: Run Full ETL Pipeline** (10-15 mins)

```bash
# Option A: Complete pipeline (Crawl → Transform → Load)
python etl_pipeline.py

# Option B: Debug mode (skip crawl if data already exists)
python etl_pipeline.py --skip-crawl

# Option C: Run specific phase
python etl_pipeline.py --phase transform
python etl_pipeline.py --phase load
```

### **Step 3: Verify Data Loaded** (30 secs)

```bash
# Check logs
tail -f logs/etl_pipeline.log

# Or query warehouse directly
mysql -h manager-mysql-dw-do-user-28356507-0.i.db.ondigitalocean.com \
      -P 25060 \
      -u doadmin \
      -p gold_warehouse \
      -e "SELECT * FROM vw_latest_gold_prices LIMIT 5;"
```

---

## 📊 Data Processing Flow

```
Raw Data (2 sources)
        ↓
   DEDUPLICATE        ← Remove duplicate records
        ↓
   NORMALIZE          ← Standardize units, names, locations
        ↓
   VALIDATE           ← Check price ranges, required fields
        ↓
   TRANSFORM          ← Create dimension keys, fact records
        ↓
   LOAD to Warehouse  ← Insert into star schema
        ↓
   Analytics Ready!   ← Query for insights
```

---

## 📈 What Gets Loaded

### **Dimension Tables** (Reference Data)

```sql
-- Dimension: Date
SELECT COUNT(*) FROM dim_date;
-- Result: ~400 rows (1 year of dates)

-- Dimension: Sources
SELECT * FROM dim_source;
-- Result: 2 rows (PNJ, SJC)

-- Dimension: Locations
SELECT * FROM dim_location;
-- Result: 6 rows (TPHCM, HÀ NỘI, etc.)

-- Dimension: Products
SELECT COUNT(*) FROM dim_product;
-- Result: ~5-10 rows (Vàng 9999, Vàng 24K, etc.)
```

### **Fact Table** (Measurements)

```sql
-- Fact: Gold Prices
SELECT COUNT(*) FROM fact_gold_prices;
-- Result: Grows daily (500-1000 new records per day)

-- Sample fact record structure
SELECT 
    date_id,                    -- 20251117
    source_id, location_id, product_id,  -- FK to dimensions
    buy_price,                  -- 1234567.00 (VND/lượng)
    sell_price,                 -- 1239000.00 (VND/lượng)
    price_spread,               -- 4433.00 (auto-calculated)
    run_id                      -- UUID for tracking
FROM fact_gold_prices
LIMIT 1;
```

---

## 🔍 Sample Queries After Load

### **Latest Gold Prices**

```sql
SELECT 
    date_value,
    source_name,
    location_name,
    product_name,
    buy_price,
    sell_price,
    price_spread
FROM vw_latest_gold_prices
WHERE source_name = 'PNJ'
ORDER BY created_at DESC
LIMIT 10;
```

### **Price Comparison PNJ vs SJC**

```sql
SELECT 
    ds.source_name,
    COUNT(*) as total_records,
    MIN(fgp.buy_price) as min_buy_price,
    MAX(fgp.buy_price) as max_buy_price,
    AVG(fgp.price_spread) as avg_spread
FROM fact_gold_prices fgp
INNER JOIN dim_source ds ON fgp.source_id = ds.source_id
GROUP BY ds.source_name
ORDER BY ds.source_name;
```

### **Daily Price Trends**

```sql
SELECT 
    dd.date_value,
    dl.location_name,
    dp.product_name,
    ds.source_name,
    AVG(fgp.buy_price) as avg_buy,
    AVG(fgp.sell_price) as avg_sell,
    COUNT(*) as update_count
FROM fact_gold_prices fgp
INNER JOIN dim_date dd ON fgp.date_id = dd.date_id
INNER JOIN dim_location dl ON fgp.location_id = dl.location_id
INNER JOIN dim_product dp ON fgp.product_id = dp.product_id
INNER JOIN dim_source ds ON fgp.source_id = ds.source_id
WHERE dd.date_value >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
GROUP BY dd.date_value, dl.location_name, dp.product_name, ds.source_name
ORDER BY dd.date_value DESC, ds.source_name;
```

---

## 📝 Monitoring & Troubleshooting

### **Check Pipeline Status**

```bash
# View full logs
cat logs/etl_pipeline.log

# View just errors
grep ERROR logs/etl_pipeline.log

# View transform metrics
grep "Transform" logs/transform.log | head -20

# View load metrics
grep "Load" logs/load_warehouse.log | head -20
```

### **Common Issues & Solutions**

#### Issue: "File not found" error
```
Solution: Ensure crawl phase ran first
$ python etl_pipeline.py --skip-crawl=false
```

#### Issue: Foreign key constraint error
```
Solution: Dimension tables are auto-created
Just re-run: python etl_pipeline.py
```

#### Issue: Duplicate data in warehouse
```
Solution: This is prevented by UNIQUE constraint
Each (date, source, location, product) is unique
Re-running will UPDATE old data, not insert duplicates
```

#### Issue: Connection timeout
```
Solution: Check network connectivity to DigitalOcean
$ python sql/utils_mysql/test_connection.py
```

---

## 🔄 Scheduling (Optional)

### **Linux Cron**

```bash
# Edit crontab
crontab -e

# Add line: Daily at 11:00 AM
0 11 * * * cd /opt/gold_dw && python etl_pipeline.py >> logs/cron.log 2>&1

# Save & exit (Ctrl+X, Y)
```

### **Windows Task Scheduler**

```batch
# In Command Prompt (as Admin)
schtasks /create /tn "Gold_DW_ETL" ^
    /tr "python D:\gold_dw\etl_pipeline.py" ^
    /sc daily ^
    /st 11:00:00 ^
    /ru SYSTEM
```

---

## 📊 Performance Benchmarks

| Task | Time | Records |
|------|------|---------|
| Crawl PNJ | 3-5 min | 100-150 |
| Crawl SJC | 3-5 min | 100-150 |
| Transform | 1-2 min | 200-300 |
| Load | 2-3 min | 200-300 |
| **Total** | **10-15 min** | **~300 facts** |

---

## 📚 Full Documentation

For detailed information, see:
- `TRANSFORM_LOAD_GUIDE.md` - Complete feature documentation
- `ARCHITECTURE.md` - System design & data flow
- `README.md` - Project overview

---

## ✅ Checklist

After running pipeline, verify:

- [ ] `logs/etl_pipeline.log` shows "✅ PIPELINE COMPLETED SUCCESSFULLY"
- [ ] `fact_gold_prices` has new records (check `COUNT(*)`)
- [ ] `vw_latest_gold_prices` view returns data
- [ ] No errors in `logs/transform.log`
- [ ] No errors in `logs/load_warehouse.log`
- [ ] `tbl_transform_log` shows status='SUCCESS'

---

## 🎯 Next Steps

1. **Schedule daily runs** (see Scheduling section)
2. **Create dashboards** using fact table data
3. **Add alerts** for price anomalies
4. **Expand to new sources** (extend crawlers)
5. **Add more dimensions** (seller info, product types)

---

## 💡 Tips & Tricks

### **Debug Mode**
```bash
# Skip crawl (faster testing)
python etl_pipeline.py --skip-crawl

# Use existing CSV files
python jobs/transform_gold_data.py
python config/cron/load_warehouse.py
```

### **Custom Run ID**
```bash
# Track specific batch
python etl_pipeline.py --run-id "my_batch_001"

# Query by run_id
SELECT * FROM fact_gold_prices WHERE run_id = 'my_batch_001';
```

### **Specific Phase Only**
```bash
# Just transform (no crawl, no load)
python etl_pipeline.py --phase transform

# Just load (skip crawl & transform)
python etl_pipeline.py --phase load
```

---

**Ready to go!** 🚀

Questions? Check logs/ folder for detailed error messages.

---

*Last Updated: 2025-11-17*  
*Status: ✅ Production Ready*
