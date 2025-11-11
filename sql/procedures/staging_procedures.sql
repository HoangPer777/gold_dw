USE gold_staging;
DROP PROCEDURE IF EXISTS sp_load_staging;

DELIMITER //

CREATE PROCEDURE sp_load_staging(
    IN p_source_name VARCHAR(50),
    IN p_file_path VARCHAR(500),
    IN p_operator VARCHAR(50),
    IN p_use_local BOOLEAN,     -- ✅ 1: LOCAL, 0: INFILE
    OUT p_run_id VARCHAR(36)
)
BEGIN
    DECLARE v_uuid VARCHAR(36);
    DECLARE v_table_name VARCHAR(100);
    DECLARE v_sql TEXT;
    DECLARE v_count INT DEFAULT 0;
    DECLARE v_error_message TEXT DEFAULT '';

    -- Handler rollback nếu có lỗi
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        UPDATE gold_control.log
        SET status = 'FAILED',
            error_message = CONCAT('LOAD FAILED: ', v_error_message, ' | File: ', p_file_path),
            end_time = NOW()
        WHERE run_id = v_uuid;
    END;

    START TRANSACTION;

    SET v_uuid = UUID();
    SET p_run_id = v_uuid;

    INSERT INTO gold_control.log (run_id, source_id, start_time, status, operator)
    SELECT v_uuid, source_id, NOW(), 'RUNNING', p_operator
    FROM gold_control.source
    WHERE source_name = p_source_name
    LIMIT 1;

    IF p_source_name = 'PNJ' THEN
        SET v_table_name = 'pnj_gold_prices_raw';
    ELSEIF p_source_name = 'SJC' THEN
        SET v_table_name = 'sjc_gold_prices_raw';
    ELSE
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Invalid source_name';
    END IF;

    SET @truncate_sql = CONCAT('TRUNCATE TABLE ', v_table_name);
    PREPARE stmt_trunc FROM @truncate_sql;
    EXECUTE stmt_trunc;
    DEALLOCATE PREPARE stmt_trunc;

    -- ✅ Dynamic LOAD DATA, linh hoạt LOCAL hay không
    IF p_use_local THEN
        SET @v_sql = CONCAT(
            'LOAD DATA LOCAL INFILE "', REPLACE(p_file_path, '\\', '/'), '" ',
            'INTO TABLE ', v_table_name, ' ',
            'FIELDS TERMINATED BY "," ENCLOSED BY "\\""', ' ',
            'LINES TERMINATED BY "\\\\n" IGNORE 1 ROWS ',
            '(id, source_name, source_url, location_raw, product_name_raw, ',
            'buy_price_raw, sell_price_raw, unit_raw, updated_at_raw, scraped_at, run_id)'
        );
    ELSE
        SET @v_sql = CONCAT(
            'LOAD DATA INFILE "', REPLACE(p_file_path, '\\', '/'), '" ',
            'INTO TABLE ', v_table_name, ' ',
            'FIELDS TERMINATED BY "," ENCLOSED BY "\\""', ' ',
            'LINES TERMINATED BY "\\\\n" IGNORE 1 ROWS ',
            '(id, source_name, source_url, location_raw, product_name_raw, ',
            'buy_price_raw, sell_price_raw, unit_raw, updated_at_raw, scraped_at, run_id)'
        );
    END IF;

    -- ✅ Thử chạy và lưu lỗi nếu có
    BEGIN
        DECLARE CONTINUE HANDLER FOR SQLEXCEPTION
        BEGIN
            SET v_error_message = 'Unable to load file or permission denied';
        END;
        PREPARE stmt FROM @v_sql;
        EXECUTE stmt;
        DEALLOCATE PREPARE stmt;
    END;

    -- Đếm bản ghi
    SET @get_count_sql = CONCAT('SELECT COUNT(*) INTO @cnt FROM ', v_table_name);
    PREPARE stmt_count FROM @get_count_sql;
    EXECUTE stmt_count;
    DEALLOCATE PREPARE stmt_count;
    SELECT @cnt INTO v_count;

    UPDATE gold_control.log
    SET status = 'SUCCESS',
        record_count = v_count,
        end_time = NOW()
    WHERE run_id = v_uuid;

    COMMIT;
END;
//
DELIMITER ;
