-- ===============================
-- DATABASE: gold_control
-- ===============================
-- Chạy thủ công
-- mysql -h host -u doadmin -p --ssl-ca=ca-certificate.crt gold_control < sql/procedures/control_procedures.sql

-- Procedure 0: lấy danh sách source đang active
DELIMITER //
CREATE PROCEDURE sp_get_active_sources()
BEGIN
    SELECT source_id, source_name, source_url
    FROM source
    WHERE active_flag = TRUE;
END //
DELIMITER ;


-- Procedure 1: bắt đầu crawl
DELIMITER //
CREATE PROCEDURE sp_start_crawl(
    IN p_source_id INT,
    IN p_operator VARCHAR(50),
    OUT p_run_id VARCHAR(36)
)
BEGIN
    DECLARE v_uuid VARCHAR(36);
    SET v_uuid = UUID();

    INSERT INTO log(run_id, source_id, start_time, status, operator)
    VALUES (v_uuid, p_source_id, NOW(), 'RUNNING', p_operator);

    UPDATE source
    SET last_run_time = NOW()
    WHERE source_id = p_source_id;

    SET p_run_id = v_uuid;
END //
DELIMITER ;

-- Procedure 2: kết thúc crawl thành công
DELIMITER //
CREATE PROCEDURE sp_end_crawl_success(
    IN p_run_id VARCHAR(36),
    IN p_record_count INT
)
BEGIN
    UPDATE log
    SET end_time = NOW(),
        status = 'SUCCESS',
        record_count = p_record_count
    WHERE run_id = p_run_id;
END //
DELIMITER ;

-- Procedure 3: kết thúc crawl thất bại + rollback
DELIMITER //
CREATE PROCEDURE sp_end_crawl_fail(
    IN p_run_id VARCHAR(36),
    IN p_error_message TEXT
)
BEGIN
    DECLARE v_last_success_id VARCHAR(36);
    SELECT run_id INTO v_last_success_id
    FROM log
    WHERE status = 'SUCCESS'
    ORDER BY end_time DESC
    LIMIT 1;

    UPDATE log
    SET end_time = NOW(),
        status = 'FAILED',
        error_message = p_error_message,
        rollback_to_run_id = v_last_success_id
    WHERE run_id = p_run_id;
END //
DELIMITER ;


