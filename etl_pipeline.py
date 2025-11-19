"""
Gold Data Warehouse - Complete ETL Pipeline
===========================================

Master script orchestrate:
1. Crawl data từ 2 nguồn (PNJ & SJC)
2. Transform & deduplicate
3. Load vào star schema warehouse

Execution Flow:
    crawl_manager.py → transform_gold_data.py → load_warehouse.py

Author: Gold DW Team
Date: 2025-11-17
"""

import os
import sys
import logging
from datetime import datetime
import subprocess
import uuid

# Setup path
# etl_pipeline.py is at project root; BASE_DIR should be the project folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)
import io

# Ensure console uses UTF-8 on platforms that support reconfigure
try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    # best-effort, continue if not supported
    pass

# ==========================================
# LOGGING SETUP
# ==========================================

file_handler = logging.FileHandler(
    os.path.join(BASE_DIR, 'logs', 'etl_pipeline.log'),
    encoding='utf-8'
)
stream_handler = logging.StreamHandler()
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] - %(name)s - %(message)s',
    handlers=[file_handler, stream_handler]
)
logger = logging.getLogger(__name__)

os.makedirs(os.path.join(BASE_DIR, 'logs'), exist_ok=True)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def find_latest_transformed_file(base_dir: str) -> str:
    """
    Tìm file transformed mới nhất trong data/transformed/
    
    Returns:
        Path to the latest transformed file, or None if not found
    """
    transformed_dir = os.path.join(base_dir, 'data', 'transformed')
    
    if not os.path.exists(transformed_dir):
        return None
    
    # Tìm tất cả file gold_prices_*_transformed.csv
    transformed_files = [
        f for f in os.listdir(transformed_dir)
        if f.startswith('gold_prices_') and f.endswith('_transformed.csv')
    ]
    
    if not transformed_files:
        return None
    
    # Sắp xếp theo thời gian chỉnh sửa (mới nhất đầu tiên)
    transformed_files.sort(
        key=lambda f: os.path.getmtime(os.path.join(transformed_dir, f)),
        reverse=True
    )
    
    latest_file = os.path.join(transformed_dir, transformed_files[0])
    return latest_file


# ==========================================
# PIPELINE ORCHESTRATOR
# ==========================================

class ETLPipeline:
    """
    Master orchestrator cho ETL pipeline
    
    Flow:
    1. Phase 1 (Extract): Crawl dữ liệu từ web
    2. Phase 2 (Transform): Deduplicate, normalize, validate
    3. Phase 3 (Load): Load vào star schema
    """
    
    PHASE_CRAWL = "CRAWL"
    PHASE_TRANSFORM = "TRANSFORM"
    PHASE_LOAD = "LOAD"
    
    def __init__(self, run_id: str = None):
        self.run_id = run_id or str(uuid.uuid4())
        self.pipeline_log = {
            'run_id': self.run_id,
            'start_time': datetime.now(),
            'phases': {}
        }
    
    def log_phase(self, phase_name: str, status: str, details: dict = None):
        """Ghi log cho mỗi phase"""
        self.pipeline_log['phases'][phase_name] = {
            'status': status,
            'timestamp': datetime.now().isoformat(),
            'details': details or {}
        }
    
    def run_phase_crawl(self) -> bool:
        """
        Phase 1: Crawl data từ PNJ & SJC
        """
        logger.info("=" * 60)
        logger.info("PHASE 1: CRAWL - Thu thập dữ liệu từ web")
        logger.info("=" * 60)
        
        try:
            from config.cron.crawl_manager import main as crawl_main
            
            logger.info("Bắt đầu crawl từ PNJ và SJC...")
            crawl_main()
            
            logger.info("✅ Phase CRAWL hoàn thành thành công")
            self.log_phase(self.PHASE_CRAWL, 'SUCCESS')
            return True
        
        except Exception as e:
            logger.error(f"❌ Phase CRAWL thất bại: {e}", exc_info=True)
            self.log_phase(self.PHASE_CRAWL, 'FAILED', {'error': str(e)})
            return False
    
    def run_phase_transform(self) -> bool:
        """
        Phase 2: Transform & clean data
        """
        logger.info("=" * 60)
        logger.info("PHASE 2: TRANSFORM - Làm sạch & chuẩn hóa dữ liệu")
        logger.info("=" * 60)
        
        try:
            from jobs.transform_gold_data import GoldDataTransformer
            
            date_str = datetime.now().strftime("%d%m%Y")
            logger.info(f"Transform data cho ngày: {date_str}")
            
            transformer = GoldDataTransformer(self.run_id)
            transformed_df, transform_log = transformer.process(date_str)
            
            if transformed_df.empty:
                logger.error("Transform không có dữ liệu")
                self.log_phase(self.PHASE_TRANSFORM, 'FAILED')
                return False
            
            # Lưu transform log
            details = {
                'total_records': transform_log['total_records'],
                'total_transformed': transform_log['total_transformed'],
                'duplicates_removed': transform_log['total_duplicates'],
                'validation_failed': transform_log['total_validation_failed']
            }
            
            logger.info(f"✅ Phase TRANSFORM hoàn thành thành công")
            logger.info(f"   - Raw records: {details['total_records']}")
            logger.info(f"   - Transformed: {details['total_transformed']}")
            logger.info(f"   - Duplicates removed: {details['duplicates_removed']}")
            
            self.log_phase(self.PHASE_TRANSFORM, 'SUCCESS', details)
            
            # Lưu transformed_df ra file (để debug / re-use khi chạy riêng)
            try:
                output_path = os.path.join(BASE_DIR, 'data', 'transformed')
                os.makedirs(output_path, exist_ok=True)
                output_file = os.path.join(output_path, f"gold_prices_{date_str}_transformed.csv")
                transformed_df.to_csv(output_file, index=False, encoding='utf-8-sig')
                logger.info(f"Saved transformed data to: {output_file}")
            except Exception as e:
                logger.warning(f"Không thể lưu file transformed: {e}")

            # Lưu transformed_df & transform_log để dùng cho phase load
            self._transformed_df = transformed_df
            self._transform_log = transform_log
            
            return True
        
        except Exception as e:
            logger.error(f"❌ Phase TRANSFORM thất bại: {e}", exc_info=True)
            self.log_phase(self.PHASE_TRANSFORM, 'FAILED', {'error': str(e)})
            return False
    
    def run_phase_load(self) -> bool:
        """
        Phase 3: Load vào warehouse
        """
        logger.info("=" * 60)
        logger.info("PHASE 3: LOAD - Nạp dữ liệu vào warehouse")
        logger.info("=" * 60)
        
        try:
            # Kiểm tra transformed data từ phase 2
            if not hasattr(self, '_transformed_df'):
                # Nếu pipeline được chạy riêng cho phase=load, cố gắng đọc file transformed mới nhất
                latest_file = find_latest_transformed_file(BASE_DIR)
                
                if latest_file:
                    try:
                        import pandas as _pd
                        self._transformed_df = _pd.read_csv(latest_file, encoding='utf-8-sig')
                        # Reconstruct a minimal transform_log
                        self._transform_log = {
                            'run_id': self.run_id,
                            'total_records': len(self._transformed_df),
                            'total_transformed': len(self._transformed_df),
                            'total_duplicates': 0,
                            'total_validation_failed': 0,
                            'status': 'UNKNOWN'
                        }
                        logger.info(f"Loaded transformed data from file: {latest_file}")
                    except Exception as e:
                        logger.error(f"Không thể đọc file transformed: {e}")
                        return False
                else:
                    logger.error("Không có transformed data từ phase 2 và không tìm thấy file transformed nào")
                    return False
            
            from config.cron.load_warehouse import WarehouseLoader
            
            logger.info("Bắt đầu load vào warehouse...")
            
            loader = WarehouseLoader(self.run_id)
            success = loader.load(self._transformed_df, self._transform_log)
            
            if success:
                logger.info(f"✅ Phase LOAD hoàn thành thành công")
                self.log_phase(self.PHASE_LOAD, 'SUCCESS', 
                             {'facts_loaded': loader.load_log['facts_loaded']})
                return True
            else:
                logger.error("Load thất bại")
                self.log_phase(self.PHASE_LOAD, 'FAILED', 
                             {'errors': loader.load_log['errors']})
                return False
        
        except Exception as e:
            logger.error(f"❌ Phase LOAD thất bại: {e}", exc_info=True)
            self.log_phase(self.PHASE_LOAD, 'FAILED', {'error': str(e)})
            return False
    
    def run(self, skip_crawl: bool = False) -> bool:
        """
        Run complete ETL pipeline
        
        Args:
            skip_crawl: Bỏ qua phase crawl (debug mode)
        """
        logger.info("")
        logger.info("╔" + "=" * 58 + "╗")
        logger.info("║  GOLD DATA WAREHOUSE - ETL PIPELINE                    ║")
        logger.info("║  Run ID: " + self.run_id.ljust(50) + "║")
        logger.info("╚" + "=" * 58 + "╝")
        logger.info("")
        
        try:
            # Phase 1: Crawl
            if not skip_crawl:
                if not self.run_phase_crawl():
                    logger.error("Pipeline dừng tại phase CRAWL")
                    return False
            else:
                logger.info("⏭️  Bỏ qua phase CRAWL (skip_crawl=True)")
            
            logger.info("")
            
            # Phase 2: Transform
            if not self.run_phase_transform():
                logger.error("Pipeline dừng tại phase TRANSFORM")
                return False
            
            logger.info("")
            
            # Phase 3: Load
            if not self.run_phase_load():
                logger.error("Pipeline dừng tại phase LOAD")
                return False
            
            logger.info("")
            logger.info("╔" + "=" * 58 + "╗")
            logger.info("║  ✅ PIPELINE COMPLETED SUCCESSFULLY               ║")
            logger.info("╚" + "=" * 58 + "╝")
            logger.info("")
            
            self.print_summary()
            return True
        
        except Exception as e:
            logger.error(f"Pipeline error: {e}", exc_info=True)
            return False
    
    def print_summary(self):
        """In tóm tắt pipeline"""
        logger.info("PIPELINE SUMMARY")
        logger.info("-" * 60)
        
        for phase_name, phase_info in self.pipeline_log['phases'].items():
            status = phase_info['status']
            status_emoji = "✅" if status == 'SUCCESS' else "❌"
            logger.info(f"{status_emoji} {phase_name}: {status}")
            
            if phase_info['details']:
                for key, value in phase_info['details'].items():
                    logger.info(f"   - {key}: {value}")
        
        logger.info("-" * 60)
        duration = datetime.now() - self.pipeline_log['start_time']
        logger.info(f"Total duration: {duration}")


# ==========================================
# COMMAND LINE INTERFACE
# ==========================================

def main():
    """
    Main entry point với CLI support
    
    Usage:
        python etl_pipeline.py              # Run full pipeline
        python etl_pipeline.py --skip-crawl # Skip crawl phase (debug)
        python etl_pipeline.py --help       # Show help
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Gold Data Warehouse ETL Pipeline'
    )
    
    parser.add_argument(
        '--skip-crawl',
        action='store_true',
        help='Skip crawl phase (for debugging)'
    )
    
    parser.add_argument(
        '--run-id',
        type=str,
        default=None,
        help='Specify custom run ID'
    )
    
    parser.add_argument(
        '--phase',
        type=str,
        choices=['crawl', 'transform', 'load', 'all'],
        default='all',
        help='Run specific phase'
    )
    
    args = parser.parse_args()
    
    # Create pipeline
    pipeline = ETLPipeline(run_id=args.run_id)
    
    # Run based on phase argument
    if args.phase == 'crawl':
        success = pipeline.run_phase_crawl()
    elif args.phase == 'transform':
        success = pipeline.run_phase_transform()
    elif args.phase == 'load':
        success = pipeline.run_phase_load()
    else:  # all
        success = pipeline.run(skip_crawl=args.skip_crawl)
    
    return success


if __name__ == "__main__":
    try:
        success = main()
        exit_code = 0 if success else 1
    except KeyboardInterrupt:
        logger.info("Pipeline interrupted by user")
        exit_code = 130
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        exit_code = 1
    
    sys.exit(exit_code)
