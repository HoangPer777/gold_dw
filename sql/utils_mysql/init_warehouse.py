#!/usr/bin/env python3
"""
Database Initialization Script
==============================

Purpose:
- Tạo database gold_warehouse
- Execute warehouse.sql để tạo star schema
- Populate initial dimension data
- Verify connections

Usage:
    python sql/utils_mysql/init_warehouse.py
    
Author: Gold DW Team
"""

import os
import sys
import mysql.connector
from mysql.connector import Error
import logging
import io

# Ensure console uses UTF-8 on platforms that support reconfigure
try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass

# Setup logging (file handler uses UTF-8)
file_handler = logging.FileHandler('init_warehouse.log', encoding='utf-8')
stream_handler = logging.StreamHandler()
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[file_handler, stream_handler]
)
logger = logging.getLogger(__name__)

# Setup path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(BASE_DIR)

from sql.utils_mysql.connect_DBstaging import get_staging_connection

# ==========================================
# DATABASE INITIALIZATION
# ==========================================

class WarehouseInitializer:
    """Khởi tạo warehouse database"""
    
    def __init__(self):
        self.conn = None
        self.cursor = None
    
    def connect(self) -> bool:
        """Kết nối tới staging server"""
        try:
            self.conn = get_staging_connection()
            # Chuyển sang default database
            self.conn.database = 'information_schema'
            self.cursor = self.conn.cursor()
            logger.info("✅ Kết nối database server thành công")
            return True
        except Error as e:
            logger.error(f"❌ Lỗi kết nối: {e}")
            return False
    
    def create_database(self, db_name: str = 'gold_warehouse') -> bool:
        """Tạo database nếu chưa tồn tại"""
        try:
            logger.info(f"Kiểm tra database '{db_name}'...")
            
            self.cursor.execute(f"""
                CREATE DATABASE IF NOT EXISTS `{db_name}` 
                CHARACTER SET utf8mb4 
                COLLATE utf8mb4_unicode_ci;
            """)
            
            self.conn.commit()
            logger.info(f"✅ Database '{db_name}' sẵn sàng")
            
            # Switch to new database
            self.conn.database = db_name
            return True
        
        except Error as e:
            logger.error(f"❌ Lỗi tạo database: {e}")
            return False
    
    def execute_schema_file(self, schema_file: str) -> bool:
        """Execute SQL schema file"""
        try:
            if not os.path.exists(schema_file):
                logger.error(f"❌ File schema không tồn tại: {schema_file}")
                return False
            
            logger.info(f"Đang execute schema từ: {schema_file}")
            # Read file and respect DELIMITER directives so we can execute
            # stored procedures and other blocks correctly. MySQL dumps use
            # custom delimiters (eg. DELIMITER $$) which simple split by
            # ';' will break.
            with open(schema_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            statements = []
            current_delim = ';'
            buffer = []

            for raw in lines:
                line = raw.rstrip('\n')

                # Skip empty lines that are purely whitespace
                if line.strip() == '':
                    buffer.append(line)
                    continue

                # Detect DELIMITER directive
                if line.strip().upper().startswith('DELIMITER '):
                    # Flush any buffered statement using previous delimiter
                    if buffer:
                        stmt = '\n'.join(buffer).strip()
                        if stmt:
                            statements.append(stmt)
                        buffer = []

                    # Set new delimiter (everything after the word)
                    parts = line.split(None, 1)
                    if len(parts) > 1:
                        current_delim = parts[1]
                    else:
                        current_delim = ';'
                    continue

                buffer.append(line)

                # If current delimiter is single-char (like ';'), check line end
                if current_delim == ';':
                    # If a semicolon exists in the line, we may have multiple statements
                    # but we'll only split on the delimiter at the end of a statement
                    joined = '\n'.join(buffer)
                    while ';' in joined:
                        idx = joined.find(';')
                        stmt = joined[:idx].strip()
                        if stmt:
                            statements.append(stmt)
                        joined = joined[idx+1:]
                    # remaining part becomes the buffer
                    buffer = [joined] if joined.strip() else []
                else:
                    # Multi-char delimiter (e.g., $$ or //): check if buffer ends with it
                    joined = '\n'.join(buffer)
                    if joined.endswith(current_delim):
                        stmt = joined[:-len(current_delim)].strip()
                        if stmt:
                            statements.append(stmt)
                        buffer = []

            # Flush remaining buffer
            if buffer:
                stmt = '\n'.join(buffer).strip()
                if stmt:
                    statements.append(stmt)

            # Execute each statement via cursor
            for i, statement in enumerate(statements):
                statement = statement.strip()
                if not statement:
                    continue
                try:
                    # Use execute for single statements. Some statements may
                    # still fail due to incompatibilities in dump; log them and continue.
                    self.cursor.execute(statement)
                    logger.info(f"  ✓ Statement {i+1} executed")
                except Error as e:
                    logger.warning(f"  ⚠ Statement {i+1} warning: {e}")
                    # Continue on error (some statements may be IF NOT EXISTS)
            
            self.conn.commit()
            logger.info(f"✅ Schema created successfully")
            return True
        
        except Error as e:
            logger.error(f"❌ Lỗi execute schema: {e}")
            return False
    
    def verify_tables(self) -> bool:
        """Kiểm tra các bảng đã được tạo"""
        try:
            logger.info("Kiểm tra các bảng...")
            
            expected_tables = [
                'dim_date',
                'dim_source',
                'dim_location',
                'dim_product',
                'fact_gold_prices',
                'tbl_transform_log'
            ]
            
            self.cursor.execute("SHOW TABLES;")
            tables = [row[0] for row in self.cursor.fetchall()]
            
            missing = [t for t in expected_tables if t not in tables]
            
            if missing:
                logger.error(f"❌ Bảng còn thiếu: {missing}")
                return False
            
            logger.info("✅ Tất cả bảng đã tạo:")
            for table in expected_tables:
                self.cursor.execute(f"SELECT COUNT(*) FROM {table};")
                count = self.cursor.fetchone()[0]
                logger.info(f"   - {table}: {count} records")
            
            return True
        
        except Error as e:
            logger.error(f"❌ Lỗi verify tables: {e}")
            return False
    
    def populate_initial_data(self) -> bool:
        """Populate initial dimension data"""
        try:
            logger.info("Populate initial dimension data...")
            
            # Populate dim_date for current year
            logger.info("  - Populating dim_date (1 year from today)...")
            # Build date rows in Python to avoid DB-specific CTE issues
            from datetime import date, timedelta
            start = date.today()
            end = start + timedelta(days=365)

            rows = []
            d = start
            while d <= end:
                date_id = int(d.strftime('%Y%m%d'))
                rows.append((date_id, d.isoformat(), d.year, d.month, d.day, (d.month-1)//3 + 1, d.isoweekday(), 1 if d.isoweekday() in (6,7) else 0))
                d += timedelta(days=1)

            insert_sql = "INSERT IGNORE INTO dim_date (date_id, date_value, year, month, day, quarter, day_of_week, is_weekend) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
            # executemany in reasonable batch sizes
            batch_size = 200
            total_inserted = 0
            for i in range(0, len(rows), batch_size):
                batch = rows[i:i+batch_size]
                self.cursor.executemany(insert_sql, batch)
                total_inserted += self.cursor.rowcount
            self.conn.commit()
            logger.info(f"     ✓ Inserted/ignored {len(rows)} date records (attempted), affected: {total_inserted}")
            
            # Verify dimension tables
            logger.info("  - Verifying dimension tables...")
            self.cursor.execute("""
                INSERT IGNORE INTO dim_source (source_name, source_url) VALUES
                ('PNJ', 'https://www.giavang.pnj.com.vn/'),
                ('SJC', 'https://sjc.com.vn/gia-vang-online');
            """)
            self.conn.commit()
            logger.info("     ✓ Source dimensions ready")
            
            self.cursor.execute("""
                INSERT IGNORE INTO dim_location (location_name, region) VALUES
                ('TPHCM', 'South'),
                ('HÀ NỘI', 'North'),
                ('ĐÀ NẴNG', 'Central'),
                ('HẢI PHÒNG', 'North'),
                ('CẦN THƠ', 'South'),
                ('NỮ TRANG', 'South');
            """)
            self.conn.commit()
            logger.info("     ✓ Location dimensions ready")
            
            logger.info("✅ Initial data populated")
            return True
        
        except Error as e:
            logger.error(f"❌ Lỗi populate data: {e}")
            return False
    
    def run(self) -> bool:
        """Run initialization"""
        try:
            logger.info("=" * 60)
            logger.info("WAREHOUSE DATABASE INITIALIZATION")
            logger.info("=" * 60)
            
            # Step 1: Connect
            if not self.connect():
                return False
            
            # Step 2: Create database
            if not self.create_database():
                return False
            
            # Step 3: Execute schema
            schema_file = os.path.join(BASE_DIR, 'sql', 'warehouse.sql')
            if not self.execute_schema_file(schema_file):
                return False
            
            # Step 4: Populate initial data
            if not self.populate_initial_data():
                return False
            
            # Step 5: Verify
            if not self.verify_tables():
                return False
            
            logger.info("=" * 60)
            logger.info("✅ INITIALIZATION COMPLETED SUCCESSFULLY")
            logger.info("=" * 60)
            
            return True
        
        except Exception as e:
            logger.error(f"Fatal error: {e}", exc_info=True)
            return False
        
        finally:
            if self.cursor:
                self.cursor.close()
            if self.conn and self.conn.is_connected():
                self.conn.close()


# ==========================================
# MAIN
# ==========================================

def main():
    """Main entry point"""
    initializer = WarehouseInitializer()
    success = initializer.run()
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
