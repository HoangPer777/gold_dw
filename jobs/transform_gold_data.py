"""
Transform Gold Data from Raw to Cleaned Format
=============================================

Purpose:
- Đọc CSV thô từ 2 nguồn (PNJ & SJC)
- Bỏ trùng lặp
- Chuẩn hóa dữ liệu (đơn vị, kiểu dữ liệu)
- Tạo dimension keys
- Chuẩn bị để load vào star schema

Author: Gold DW Team
Date: 2025-11-17
"""

import os
import sys
import csv
import pandas as pd
import numpy as np
import logging
from datetime import datetime
from typing import Dict, List, Tuple
import re
import uuid

# Setup path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
import io

# Ensure console uses UTF-8 on platforms that support reconfigure
try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass

from sql.utils_mysql.connect_DBcontrol import get_db_connection
from sql.utils_mysql.connect_DBstaging import get_staging_connection

# ==========================================
# LOGGING SETUP
# ==========================================

file_handler = logging.FileHandler(os.path.join(BASE_DIR, 'logs', 'transform.log'), encoding='utf-8')
stream_handler = logging.StreamHandler()
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[file_handler, stream_handler]
)
logger = logging.getLogger(__name__)

# Tạo thư mục logs nếu không tồn tại
os.makedirs(os.path.join(BASE_DIR, 'logs'), exist_ok=True)


# ==========================================
# UNIT CONVERSION
# ==========================================

class UnitConverter:
    """Chuẩn hóa đơn vị giá"""
    
    # Mapping các loại đơn vị về chuẩn VND/lượng
    UNIT_MAPPINGS = {
        'VND/lượng': 'VND/lượng',
        'vnd/lượng': 'VND/lượng',
        'VNĐ/lượng': 'VND/lượng',
        'vnđ/lượng': 'VND/lượng',
        'VND / lượng': 'VND/lượng',
        'ngàn đồng/lượng': 'VND/lượng',
        'ngàn đồng / lượng': 'VND/lượng',
        'k/lượng': 'VND/lượng',
        'ngàn/lượng': 'VND/lượng',
    }
    
    @staticmethod
    def normalize_unit(unit_str: str) -> str:
        """Chuẩn hóa chuỗi đơn vị về 'VND/lượng'"""
        if not unit_str:
            return 'VND/lượng'
        
        unit_str = str(unit_str).strip()
        
        # Kiểm tra trong mapping
        if unit_str in UnitConverter.UNIT_MAPPINGS:
            return UnitConverter.UNIT_MAPPINGS[unit_str]
        
        # Nếu chứa từ khóa, treat như VND/lượng
        keywords = ['vnd', 'đồng', 'ngàn', 'lượng', 'k']
        if any(kw in unit_str.lower() for kw in keywords):
            return 'VND/lượng'
        
        # Default
        return 'VND/lượng'
    
    @staticmethod
    def extract_numeric_price(price_str: str) -> float:
        """
        Trích xuất giá trị số từ chuỗi giá
        Xử lý: "1,234,567", "1.234.567", "1234567", etc.
        """
        if pd.isna(price_str) or price_str == '':
            return None
        
        price_str = str(price_str).strip()
        
        # Nếu đã là số
        try:
            return float(price_str)
        except ValueError:
            pass
        
        # Xử lý separators
        # Loại bỏ khoảng trắng
        price_str = price_str.replace(' ', '')
        
        # Nếu chứa cả '.' và ','
        if '.' in price_str and ',' in price_str:
            # Quyết định dựa trên vị trí cuối cùng
            last_dot = price_str.rfind('.')
            last_comma = price_str.rfind(',')
            
            if last_dot > last_comma:
                # "1.234,56" -> dot là separator, comma là decimal
                price_str = price_str.replace('.', '').replace(',', '.')
            else:
                # "1,234.56" hoặc "1.234,567" (VN format)
                price_str = price_str.replace(',', '').replace('.', '')
        elif ',' in price_str:
            # Chỉ có dấu phẩy
            # Nếu có ít hơn 3 chữ số sau phẩy, nó là decimal
            parts = price_str.split(',')
            if len(parts[1]) <= 2:
                price_str = price_str.replace(',', '.')
            else:
                # VN format: bỏ dấu phẩy
                price_str = price_str.replace(',', '')
        elif '.' in price_str:
            # Chỉ có dấu chấm
            parts = price_str.split('.')
            if len(parts[1]) <= 2:
                # Có thể là decimal
                pass
            else:
                # Là separator (VN format)
                price_str = price_str.replace('.', '')
        
        # Loại bỏ các ký tự không phải số
        price_str = re.sub(r'[^0-9.]', '', price_str)
        
        try:
            return float(price_str) if price_str else None
        except ValueError:
            logger.warning(f"Không thể chuyển đổi giá: {price_str}")
            return None


# ==========================================
# DATA VALIDATION
# ==========================================

class DataValidator:
    """Kiểm tra tính hợp lệ của dữ liệu"""
    
    @staticmethod
    def validate_price(buy_price: float, sell_price: float) -> bool:
        """Kiểm tra: buy_price <= sell_price"""
        if buy_price is None or sell_price is None:
            return False
        
        if buy_price < 0 or sell_price < 0:
            return False
        
        # Giá vàng thường sell > buy, nhưng có thể bằng nhau
        if sell_price < buy_price:
            logger.warning(f"Giá bất thường: buy={buy_price}, sell={sell_price}")
            return False
        
        # Kiểm tra phạm vi hợp lý (VND/lượng)
        if buy_price < 1000000 or sell_price > 1000000000:
            return False
        
        return True
    
    @staticmethod
    def validate_product_name(product_name: str) -> bool:
        """Kiểm tra tên sản phẩm"""
        if not product_name or not isinstance(product_name, str):
            return False
        
        product_name = product_name.strip()
        if len(product_name) < 2 or len(product_name) > 255:
            return False
        
        return True
    
    @staticmethod
    def validate_location(location_name: str) -> bool:
        """Kiểm tra địa điểm"""
        if not location_name or not isinstance(location_name, str):
            return False
        
        location_name = location_name.strip()
        if len(location_name) < 2 or len(location_name) > 100:
            return False
        
        return True


# ==========================================
# LOCATION NORMALIZATION
# ==========================================

class LocationNormalizer:
    """Chuẩn hóa tên địa điểm"""
    
    LOCATION_MAPPING = {
        # TPHCM variations
        'tphcm': 'TPHCM',
        'hồ chí minh': 'TPHCM',
        'sài gòn': 'TPHCM',
        'nữ trang': 'TPHCM',
        'giá vàng nữ trang': 'TPHCM',
        
        # Hà Nội variations
        'hà nội': 'HÀ NỘI',
        'hanoi': 'HÀ NỘI',
        
        # Khác
        'đà nẵng': 'ĐÀ NẴNG',
        'danang': 'ĐÀ NẴNG',
        'hải phòng': 'HẢI PHÒNG',
        'can tho': 'CẦN THƠ',
        'cần thơ': 'CẦN THƠ',
    }
    
    @staticmethod
    def normalize(location_name: str) -> str:
        """Chuẩn hóa tên địa điểm"""
        if not location_name:
            return 'TPHCM'  # Default
        
        location_name = str(location_name).strip().lower()
        
        # Kiểm tra mapping
        if location_name in LocationNormalizer.LOCATION_MAPPING:
            return LocationNormalizer.LOCATION_MAPPING[location_name]
        
        # Nếu chứa từ khóa
        for key, value in LocationNormalizer.LOCATION_MAPPING.items():
            if key in location_name:
                return value
        
        # Nếu không match, chuẩn hóa chữ hoa
        return location_name.upper() if location_name else 'TPHCM'


# ==========================================
# PRODUCT NORMALIZATION
# ==========================================

class ProductNormalizer:
    """Chuẩn hóa tên sản phẩm"""
    
    PRODUCT_MAPPING = {
        # Vàng 9999
        'vàng 9999': 'Vàng 9999',
        'vàng 999,9': 'Vàng 9999',
        'v999.9': 'Vàng 9999',
        'vàng pure': 'Vàng 9999',
        'pure gold': 'Vàng 9999',
        
        # Vàng 24K
        'vàng 24k': 'Vàng 24K',
        '24k': 'Vàng 24K',
        'v24k': 'Vàng 24K',
        
        # Vàng 18K
        'vàng 18k': 'Vàng 18K',
        '18k': 'Vàng 18K',
        
        # Vàng trang sức
        'vàng trang sức': 'Vàng Trang Sức',
        'jewelry': 'Vàng Trang Sức',
    }
    
    @staticmethod
    def normalize(product_name: str) -> str:
        """Chuẩn hóa tên sản phẩm"""
        if not product_name:
            return 'Vàng 9999'  # Default
        
        product_name = str(product_name).strip().lower()
        
        # Kiểm tra mapping
        if product_name in ProductNormalizer.PRODUCT_MAPPING:
            return ProductNormalizer.PRODUCT_MAPPING[product_name]
        
        # Nếu chứa từ khóa
        for key, value in ProductNormalizer.PRODUCT_MAPPING.items():
            if key in product_name:
                return value
        
        # Nếu không match, return original (chuẩn hóa chữ hoa)
        return product_name.title() if product_name else 'Vàng 9999'


# ==========================================
# MAIN TRANSFORMER CLASS
# ==========================================

class GoldDataTransformer:
    """
    Transformer chính: Đọc raw data từ staging layer
    Transform, validate, deduplicate
    Chuẩn bị để load vào warehouse
    """
    
    def __init__(self, run_id: str = None):
        self.run_id = run_id or str(uuid.uuid4())
        self.transform_log = {
            'run_id': self.run_id,
            'sources': {},
            'total_records': 0,
            'total_duplicates': 0,
            'total_validation_failed': 0,
            'total_transformed': 0,
            'errors': []
        }
    
    def load_raw_data(self, source_name: str, date_str: str) -> pd.DataFrame:
        """
        Đọc CSV thô từ data/raw
        Format tên file: {SOURCE}_{DDMMYYYY}_craw.csv
        """
        try:
            file_path = os.path.join(
                BASE_DIR, 'data', 'raw',
                f"{source_name.upper()}_{date_str}_craw.csv"
            )
            
            if not os.path.exists(file_path):
                logger.error(f"File không tồn tại: {file_path}")
                return pd.DataFrame()
            
            df = pd.read_csv(file_path, encoding='utf-8-sig')
            logger.info(f"Đã tải {len(df)} bản ghi từ {source_name}")
            
            return df
        
        except Exception as e:
            logger.error(f"Lỗi khi đọc file {source_name}: {e}")
            self.transform_log['errors'].append(str(e))
            return pd.DataFrame()
    
    def deduplicate(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
        """
        Bỏ các bản ghi trùng lặp
        Coi là trùng: Cùng source, location, product, ngày
        """
        if df.empty:
            return df, 0
        
        # Chuẩn hóa tên cột trước
        df.columns = df.columns.str.lower().str.strip()
        
        # Lấy ngày từ updated_at_raw hoặc scraped_at
        if 'updated_at_raw' in df.columns:
            df['date'] = pd.to_datetime(
                df['updated_at_raw'],
                format='%d/%m/%Y',
                errors='coerce'
            ).dt.date
        else:
            df['date'] = pd.to_datetime(df['scraped_at']).dt.date
        
        # Tạo subset để check duplicate
        duplicate_cols = [
            'source_name', 'location_raw', 'product_name_raw', 'date'
        ]
        
        # Kiểm tra cột tồn tại
        duplicate_cols = [col for col in duplicate_cols if col in df.columns]
        
        initial_count = len(df)
        df_dedup = df.drop_duplicates(
            subset=duplicate_cols,
            keep='first'
        )
        
        duplicates = initial_count - len(df_dedup)
        logger.info(f"Bỏ {duplicates} bản ghi trùng lặp")
        
        return df_dedup, duplicates
    
    def transform_record(self, row: dict) -> dict:
        """
        Transform một bản ghi
        - Chuẩn hóa đơn vị, tên product, tên location
        - Trích xuất & validate giá
        - Tạo dimension keys
        """
        try:
            # Chuẩn hóa đơn vị
            unit = UnitConverter.normalize_unit(row.get('unit_raw', ''))
            
            # Trích xuất & convert giá
            buy_price = UnitConverter.extract_numeric_price(row.get('buy_price_raw'))
            sell_price = UnitConverter.extract_numeric_price(row.get('sell_price_raw'))
            
            # Chuẩn hóa location
            location = LocationNormalizer.normalize(row.get('location_raw', ''))
            
            # Chuẩn hóa product
            product = ProductNormalizer.normalize(row.get('product_name_raw', ''))
            
            # Validate
            if not DataValidator.validate_price(buy_price, sell_price):
                return None
            
            if not DataValidator.validate_location(location):
                return None
            
            if not DataValidator.validate_product_name(product):
                return None
            
            # Tạo transformed record
            return {
                'source_name': row.get('source_name', ''),
                'location_normalized': location,
                'product_normalized': product,
                'buy_price': round(buy_price, 2),
                'sell_price': round(sell_price, 2),
                'unit': unit,
                'updated_at_raw': row.get('updated_at_raw', ''),
                'scraped_at': row.get('scraped_at', ''),
                'run_id': row.get('run_id', self.run_id),
            }
        
        except Exception as e:
            logger.warning(f"Lỗi transform record: {e}")
            return None
    
    def transform_dataframe(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
        """
        Transform toàn bộ dataframe
        """
        if df.empty:
            return df, 0
        
        transformed_records = []
        validation_failed = 0
        
        for _, row in df.iterrows():
            transformed = self.transform_record(row.to_dict())
            
            if transformed:
                transformed_records.append(transformed)
            else:
                validation_failed += 1
        
        logger.info(f"Transform thành công {len(transformed_records)} bản ghi")
        logger.info(f"Validation failed: {validation_failed}")
        
        result_df = pd.DataFrame(transformed_records)
        return result_df, validation_failed
    
    def combine_sources(self, pnj_df: pd.DataFrame, sjc_df: pd.DataFrame) -> pd.DataFrame:
        """
        Combine dữ liệu từ 2 nguồn
        """
        combined = pd.concat([pnj_df, sjc_df], ignore_index=True)
        logger.info(f"Combined: {len(combined)} bản ghi từ 2 nguồn")
        
        return combined
    
    def process(self, date_str: str) -> Tuple[pd.DataFrame, dict]:
        """
        Main processing flow
        
        Args:
            date_str: Format 'DDMMYYYY'
        
        Returns:
            Tuple[DataFrame, dict]: (transformed_data, log_info)
        """
        logger.info(f"=== Bắt đầu Transform với run_id={self.run_id} ===")
        
        # Bước 1: Đọc raw data từ 2 nguồn
        pnj_raw = self.load_raw_data('PNJ', date_str)
        sjc_raw = self.load_raw_data('SJC', date_str)
        
        if pnj_raw.empty and sjc_raw.empty:
            logger.error("Không có dữ liệu từ cả 2 nguồn!")
            self.transform_log['status'] = 'FAILED'
            return pd.DataFrame(), self.transform_log
        
        # Bước 2: Deduplicate
        pnj_dedup, pnj_dup_count = self.deduplicate(pnj_raw)
        sjc_dedup, sjc_dup_count = self.deduplicate(sjc_raw)
        
        self.transform_log['total_duplicates'] = pnj_dup_count + sjc_dup_count
        
        # Bước 3: Transform
        pnj_transformed, pnj_val_fail = self.transform_dataframe(pnj_dedup)
        sjc_transformed, sjc_val_fail = self.transform_dataframe(sjc_dedup)
        
        self.transform_log['total_validation_failed'] = pnj_val_fail + sjc_val_fail
        
        # Bước 4: Combine
        combined = self.combine_sources(pnj_transformed, sjc_transformed)
        
        # Update log
        self.transform_log['total_records'] = len(pnj_raw) + len(sjc_raw)
        self.transform_log['total_transformed'] = len(combined)
        self.transform_log['status'] = 'SUCCESS'
        
        logger.info(f"=== Transform hoàn thành ===")
        logger.info(f"Tổng raw records: {self.transform_log['total_records']}")
        logger.info(f"Duplicates removed: {self.transform_log['total_duplicates']}")
        logger.info(f"Validation failed: {self.transform_log['total_validation_failed']}")
        logger.info(f"Final records: {self.transform_log['total_transformed']}")
        
        return combined, self.transform_log


# ==========================================
# MAIN EXECUTION
# ==========================================

def main():
    """Main entry point"""
    
    try:
        # Lấy ngày hiện tại (DDMMYYYY format)
        today_str = datetime.now().strftime("%d%m%Y")
        
        # Tạo transformer
        transformer = GoldDataTransformer()
        
        # Process
        transformed_df, log = transformer.process(today_str)
        
        if transformed_df.empty:
            logger.error("Transform thất bại - không có dữ liệu")
            return False
        
        # Lưu transformed data (optional - để debug)
        output_path = os.path.join(BASE_DIR, 'data', 'transformed')
        os.makedirs(output_path, exist_ok=True)
        
        output_file = os.path.join(
            output_path,
            f"gold_prices_{today_str}_transformed.csv"
        )
        
        transformed_df.to_csv(output_file, index=False, encoding='utf-8-sig')
        logger.info(f"Lưu transformed data vào: {output_file}")
        
        # Log transform summary
        logger.info(f"Transform Log: {log}")
        
        return True
    
    except Exception as e:
        logger.error(f"Error trong main: {e}", exc_info=True)
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
