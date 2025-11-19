"""Load Transformed Gold Data to Warehouse (Star Schema)

Purpose:
- Đọc transformed data từ `jobs.transform_gold_data` (DataFrame)
- Load vào star schema tables
- Handling dimension keys & foreign keys

This module previously attempted to use `logging` and `BASE_DIR` before
they were defined. This file has been cleaned up to define imports and
paths at the top, create the `logs` folder first, then configure logging.

Author: Gold DW Team
Date: 2025-11-17
"""

import os
import sys
import logging
import uuid
from datetime import datetime
from typing import Dict

import pandas as pd
from mysql.connector import Error

# Setup project base dir (three levels up because this file is in config/cron)
# gold_dw/config/cron -> go up to gold_dw
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(BASE_DIR)

# Ensure console uses UTF-8 on platforms that support reconfigure
try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass

# Ensure logs folder exists before creating handlers
os.makedirs(os.path.join(BASE_DIR, 'logs'), exist_ok=True)

# Logging setup
file_handler = logging.FileHandler(os.path.join(BASE_DIR, 'logs', 'load_warehouse.log'), encoding='utf-8')
stream_handler = logging.StreamHandler()
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[file_handler, stream_handler]
)
logger = logging.getLogger(__name__)

from sql.utils_mysql.connect_DBstaging import get_staging_connection


# ==========================================
# WAREHOUSE LOADER CLASS
# ==========================================

class WarehouseLoader:
    """
    Load transformed data vào warehouse star schema
    """
    
    def __init__(self, run_id: str = None):
        self.run_id = run_id or str(uuid.uuid4())
        self.conn = None
        self.cursor = None
        self.load_log = {
            'run_id': self.run_id,
            'status': 'RUNNING',
            'start_time': datetime.now(),
            'facts_loaded': 0,
            'errors': []
        }
    
    def connect_warehouse(self) -> bool:
        """Kết nối tới warehouse database"""
        try:
            # Sử dụng staging connection (cùng server, chuyển sang warehouse db)
            self.conn = get_staging_connection()
            self.conn.database = 'gold_warehouse'
            self.cursor = self.conn.cursor(dictionary=True)
            logger.info("Kết nối warehouse thành công")
            return True
        except Error as e:
            logger.error(f"Lỗi kết nối warehouse: {e}")
            self.load_log['errors'].append(str(e))
            return False
    
    def disconnect(self):
        """Ngắt kết nối"""
        try:
            if self.cursor:
                self.cursor.close()
            if self.conn and self.conn.is_connected():
                self.conn.close()
                logger.info("Đã ngắt kết nối warehouse")
        except Error as e:
            logger.error(f"Lỗi khi ngắt kết nối: {e}")
    
    def get_or_create_dimension_key(
        self,
        table_name: str,
        value: str,
        extra_columns: Dict = None
    ) -> int:
        """
        Lấy hoặc tạo mới dimension key
        Sử dụng stored procedure
        
        Args:
            table_name: 'dim_source', 'dim_location', 'dim_product'
            value: Giá trị dimension (tên)
            extra_columns: Dict các cột phụ
        
        Returns:
            Dimension ID
        """
        try:
            if table_name == 'dim_source':
                column_name = 'source_name'
                where_clause = f"WHERE source_name = '{value}'"
                
                # Kiểm tra tồn tại
                self.cursor.execute(
                    f"SELECT source_id FROM dim_source {where_clause} LIMIT 1"
                )
                result = self.cursor.fetchone()
                
                if result:
                    return result['source_id']
                
                # Tạo mới
                self.cursor.execute(
                    f"INSERT INTO dim_source (source_name, source_url) "
                    f"VALUES ('{value}', 'Unknown') "
                    f"ON DUPLICATE KEY UPDATE source_id=LAST_INSERT_ID(source_id)"
                )
                return self.cursor.lastrowid
            
            elif table_name == 'dim_location':
                self.cursor.execute(
                    f"SELECT location_id FROM dim_location "
                    f"WHERE location_name = '{value}' LIMIT 1"
                )
                result = self.cursor.fetchone()
                
                if result:
                    return result['location_id']
                
                # Tạo mới
                self.cursor.execute(
                    f"INSERT INTO dim_location (location_name, region) "
                    f"VALUES ('{value}', 'Unknown')"
                )
                self.conn.commit()
                return self.cursor.lastrowid
            
            elif table_name == 'dim_product':
                self.cursor.execute(
                    f"SELECT product_id FROM dim_product "
                    f"WHERE product_name = '{value}' LIMIT 1"
                )
                result = self.cursor.fetchone()
                
                if result:
                    return result['product_id']
                
                # Tạo mới
                self.cursor.execute(
                    f"INSERT INTO dim_product (product_name, product_type, unit_standard) "
                    f"VALUES ('{value}', 'Unknown', 'VND/lượng')"
                )
                self.conn.commit()
                return self.cursor.lastrowid
            
            return None
        
        except Error as e:
            logger.error(f"Lỗi get_or_create_dimension_key: {e}")
            self.load_log['errors'].append(str(e))
            return None
    
    def get_date_id(self, date_value: str) -> int:
        """
        Lấy hoặc tạo date_id
        date_id format: YYYYMMDD
        """
        try:
            # Parse date_value
            if pd.isna(date_value) or not date_value:
                return None
            
            # Convert to datetime
            dt = pd.to_datetime(date_value)
            date_id = int(dt.strftime('%Y%m%d'))
            
            # Kiểm tra tồn tại
            self.cursor.execute(
                f"SELECT date_id FROM dim_date WHERE date_id = {date_id} LIMIT 1"
            )
            result = self.cursor.fetchone()
            
            if result:
                return date_id
            
            # Tạo mới
            self.cursor.execute(
                f"""
                INSERT INTO dim_date 
                (date_id, date_value, year, month, day, quarter, day_of_week, is_weekend)
                VALUES (
                    {date_id},
                    '{dt.date()}',
                    {dt.year},
                    {dt.month},
                    {dt.day},
                    {(dt.month - 1) // 3 + 1},
                    {dt.weekday() + 2 if dt.weekday() < 5 else (1 if dt.weekday() == 5 else 7)},
                    {1 if dt.weekday() >= 5 else 0}
                )
                """
            )
            self.conn.commit()
            return date_id
        
        except Exception as e:
            logger.error(f"Lỗi get_date_id: {e}")
            self.load_log['errors'].append(str(e))
            return None
    
    def load_fact_table(
        self,
        transformed_df: pd.DataFrame,
        transform_log: dict
    ) -> bool:
        """
        Load data vào fact_gold_prices table
        """
        try:
            if transformed_df.empty:
                logger.warning("Không có dữ liệu để load")
                return False
            
            logger.info(f"Bắt đầu load {len(transformed_df)} bản ghi vào fact table")
            
            success_count = 0
            failed_count = 0
            
            for idx, row in transformed_df.iterrows():
                try:
                    # Get dimension keys
                    source_id = self.get_or_create_dimension_key(
                        'dim_source',
                        row['source_name']
                    )
                    
                    location_id = self.get_or_create_dimension_key(
                        'dim_location',
                        row['location_normalized']
                    )
                    
                    product_id = self.get_or_create_dimension_key(
                        'dim_product',
                        row['product_normalized']
                    )
                    
                    date_id = self.get_date_id(row['scraped_at'])
                    
                    if not all([source_id, location_id, product_id, date_id]):
                        logger.warning(f"Bỏ qua bản ghi {idx}: thiếu dimension keys")
                        failed_count += 1
                        continue
                    
                    # Escape strings
                    buy_price = float(row['buy_price'])
                    sell_price = float(row['sell_price'])
                    unit = row.get('unit', 'VND/lượng')
                    updated_at = row.get('updated_at_raw', 'Unknown')
                    scraped_at = row.get('scraped_at', datetime.now().isoformat())
                    run_id = row.get('run_id', self.run_id)
                    
                    # Insert vào fact table
                    sql = f"""
                    INSERT INTO fact_gold_prices 
                    (date_id, source_id, location_id, product_id, 
                     buy_price, sell_price, unit, updated_at_source, 
                     scraped_at, run_id)
                    VALUES 
                    ({date_id}, {source_id}, {location_id}, {product_id},
                     {buy_price}, {sell_price}, '{unit}', '{updated_at}',
                     '{scraped_at}', '{run_id}')
                    ON DUPLICATE KEY UPDATE
                        buy_price = VALUES(buy_price),
                        sell_price = VALUES(sell_price),
                        updated_at_source = VALUES(updated_at_source),
                        scraped_at = VALUES(scraped_at)
                    """
                    
                    self.cursor.execute(sql)
                    success_count += 1
                    
                    # Commit mỗi 100 bản ghi
                    if success_count % 100 == 0:
                        self.conn.commit()
                        logger.info(f"Loaded {success_count} bản ghi...")
                
                except Exception as e:
                    logger.warning(f"Lỗi load record {idx}: {e}")
                    failed_count += 1
                    continue
            
            # Final commit
            self.conn.commit()
            
            self.load_log['facts_loaded'] = success_count
            
            logger.info(f"Load fact table hoàn thành")
            logger.info(f"Success: {success_count}, Failed: {failed_count}")
            
            return success_count > 0
        
        except Error as e:
            logger.error(f"Lỗi load_fact_table: {e}")
            self.load_log['errors'].append(str(e))
            self.load_log['status'] = 'FAILED'
            return False
    
    def log_transform_metrics(self, transform_log: dict):
        """
        Ghi log metrics vào tbl_transform_log
        """
        try:
            sql = f"""
            INSERT INTO tbl_transform_log
            (run_id, source_name, raw_record_count, transformed_record_count,
             duplicate_removed, validation_failed, status, start_time, 
             end_time, created_by)
            VALUES
            ('{transform_log['run_id']}', 'PNJ+SJC',
             {transform_log['total_records']}, {transform_log['total_transformed']},
             {transform_log['total_duplicates']}, {transform_log['total_validation_failed']},
             '{transform_log['status']}', NOW(), NOW(), 'system')
            """
            
            self.cursor.execute(sql)
            self.conn.commit()
            
            logger.info("Đã ghi transform metrics vào database")
        
        except Error as e:
            logger.error(f"Lỗi log_transform_metrics: {e}")
    
    def load(
        self,
        transformed_df: pd.DataFrame,
        transform_log: dict
    ) -> bool:
        """
        Main load pipeline
        """
        try:
            logger.info(f"=== Bắt đầu Load với run_id={self.run_id} ===")
            
            # Kết nối
            if not self.connect_warehouse():
                return False
            
            # Load fact table
            if not self.load_fact_table(transformed_df, transform_log):
                logger.error("Load fact table thất bại")
                return False
            
            # Log metrics
            self.log_transform_metrics(transform_log)
            
            self.load_log['status'] = 'SUCCESS'
            self.load_log['end_time'] = datetime.now()
            
            logger.info(f"=== Load hoàn thành thành công ===")
            logger.info(f"Load Log: {self.load_log}")
            
            return True
        
        except Exception as e:
            logger.error(f"Error trong load: {e}", exc_info=True)
            self.load_log['status'] = 'FAILED'
            self.load_log['errors'].append(str(e))
            return False
        
        finally:
            self.disconnect()


# ==========================================
# INTEGRATION: TRANSFORM + LOAD
# ==========================================

def transform_and_load(date_str: str = None) -> bool:
    """
    Full pipeline: Transform + Load
    
    Args:
        date_str: Format 'DDMMYYYY' (default: today)
    """
    try:
        if not date_str:
            date_str = datetime.now().strftime("%d%m%Y")
        
        logger.info(f"=== Bắt đầu Transform+Load Pipeline ===")
        logger.info(f"Date: {date_str}")
        
        # Import transformer
        from jobs.transform_gold_data import GoldDataTransformer
        
        # Transform
        transformer = GoldDataTransformer()
        transformed_df, transform_log = transformer.process(date_str)
        
        if transformed_df.empty:
            logger.error("Transform thất bại")
            return False
        
        # Lưu transformed dataframe ra file để tiện kiểm tra (optional)
        try:
            output_path = os.path.join(BASE_DIR, 'data', 'transformed')
            os.makedirs(output_path, exist_ok=True)
            output_file = os.path.join(output_path, f"gold_prices_{date_str}_transformed.csv")
            transformed_df.to_csv(output_file, index=False, encoding='utf-8-sig')
            logger.info(f"Saved transformed data to: {output_file}")
        except Exception as e:
            logger.warning(f"Không thể lưu transformed CSV: {e}")

        # Load
        loader = WarehouseLoader(transformer.run_id)
        success = loader.load(transformed_df, transform_log)
        
        return success
    
    except Exception as e:
        logger.error(f"Error trong pipeline: {e}", exc_info=True)
        return False


# ==========================================
# MAIN EXECUTION
# ==========================================

def main():
    """Main entry point"""
    try:
        success = transform_and_load()
        return success
    except Exception as e:
        logger.error(f"Error trong main: {e}", exc_info=True)
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
