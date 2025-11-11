-- MySQL dump 10.13  Distrib 8.0.42, for Win64 (x86_64)
--
-- Host: 127.0.0.1    Database: staging
-- ------------------------------------------------------
-- Server version	8.0.42

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `dim_date`
--

DROP TABLE IF EXISTS `dim_date`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `dim_date` (
  `date_key` int NOT NULL,
  `full_date` date NOT NULL,
  `date_of_week` tinyint DEFAULT NULL,
  `day_name` varchar(20) DEFAULT NULL,
  `month` tinyint DEFAULT NULL,
  `month_name` varchar(20) DEFAULT NULL,
  `quarter` tinyint DEFAULT NULL,
  `year` int DEFAULT NULL,
  PRIMARY KEY (`date_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dim_date`
--

LOCK TABLES `dim_date` WRITE;
/*!40000 ALTER TABLE `dim_date` DISABLE KEYS */;
/*!40000 ALTER TABLE `dim_date` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `dim_location`
--

DROP TABLE IF EXISTS `dim_location`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `dim_location` (
  `location_key` int NOT NULL AUTO_INCREMENT,
  `location_natural_key` varchar(255) DEFAULT NULL,
  `location_name` varchar(255) DEFAULT NULL,
  `region` varchar(100) DEFAULT NULL,
  `is_current` tinyint(1) DEFAULT NULL,
  PRIMARY KEY (`location_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dim_location`
--

LOCK TABLES `dim_location` WRITE;
/*!40000 ALTER TABLE `dim_location` DISABLE KEYS */;
/*!40000 ALTER TABLE `dim_location` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `dim_product`
--

DROP TABLE IF EXISTS `dim_product`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `dim_product` (
  `product_key` int NOT NULL AUTO_INCREMENT,
  `product_natural_key` varchar(255) DEFAULT NULL,
  `product_name` varchar(255) DEFAULT NULL,
  `valid_from` timestamp NULL DEFAULT NULL,
  `valid_to` timestamp NULL DEFAULT NULL,
  `is_current` tinyint(1) DEFAULT NULL,
  PRIMARY KEY (`product_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dim_product`
--

LOCK TABLES `dim_product` WRITE;
/*!40000 ALTER TABLE `dim_product` DISABLE KEYS */;
/*!40000 ALTER TABLE `dim_product` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `dim_unit`
--

DROP TABLE IF EXISTS `dim_unit`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `dim_unit` (
  `unit_key` int NOT NULL AUTO_INCREMENT,
  `unit_natural_key` varchar(50) DEFAULT NULL,
  `unit_name` varchar(20) DEFAULT NULL,
  PRIMARY KEY (`unit_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dim_unit`
--

LOCK TABLES `dim_unit` WRITE;
/*!40000 ALTER TABLE `dim_unit` DISABLE KEYS */;
/*!40000 ALTER TABLE `dim_unit` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `fact_gold_prices`
--

DROP TABLE IF EXISTS `fact_gold_prices`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `fact_gold_prices` (
  `product_sk` int NOT NULL,
  `location_sk` int NOT NULL,
  `unit_sk` int NOT NULL,
  `date_sk` int NOT NULL,
  `time_of_update` time NOT NULL,
  `source_name` varchar(50) DEFAULT NULL,
  `buy_price` bigint DEFAULT NULL,
  `sell_price` bigint DEFAULT NULL,
  `run_id` varchar(36) DEFAULT NULL,
  PRIMARY KEY (`product_sk`,`location_sk`,`unit_sk`,`date_sk`,`time_of_update`),
  KEY `location_sk` (`location_sk`),
  KEY `unit_sk` (`unit_sk`),
  KEY `date_sk` (`date_sk`),
  CONSTRAINT `fact_gold_prices_ibfk_1` FOREIGN KEY (`product_sk`) REFERENCES `dim_product` (`product_key`),
  CONSTRAINT `fact_gold_prices_ibfk_2` FOREIGN KEY (`location_sk`) REFERENCES `dim_location` (`location_key`),
  CONSTRAINT `fact_gold_prices_ibfk_3` FOREIGN KEY (`unit_sk`) REFERENCES `dim_unit` (`unit_key`),
  CONSTRAINT `fact_gold_prices_ibfk_4` FOREIGN KEY (`date_sk`) REFERENCES `dim_date` (`date_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `fact_gold_prices`
--

LOCK TABLES `fact_gold_prices` WRITE;
/*!40000 ALTER TABLE `fact_gold_prices` DISABLE KEYS */;
/*!40000 ALTER TABLE `fact_gold_prices` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `gold_prices_raw`
--

DROP TABLE IF EXISTS `gold_prices_raw`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `gold_prices_raw` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `source_name` varchar(50) DEFAULT NULL,
  `source_url` varchar(1000) DEFAULT NULL,
  `location_raw` varchar(255) DEFAULT NULL,
  `product_name_raw` varchar(255) DEFAULT NULL,
  `buy_price_raw` varchar(50) DEFAULT NULL,
  `sell_price_raw` varchar(50) DEFAULT NULL,
  `unit_raw` varchar(50) DEFAULT NULL,
  `updated_at_raw` varchar(100) DEFAULT NULL,
  `scraped_at` timestamp NULL DEFAULT NULL,
  `run_id` varchar(36) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `gold_prices_raw`
--

LOCK TABLES `gold_prices_raw` WRITE;
/*!40000 ALTER TABLE `gold_prices_raw` DISABLE KEYS */;
/*!40000 ALTER TABLE `gold_prices_raw` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `pnj_gold_prices_raw`
--

DROP TABLE IF EXISTS `pnj_gold_prices_raw`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `pnj_gold_prices_raw` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `source_name` varchar(50) DEFAULT NULL,
  `source_url` varchar(1000) DEFAULT NULL,
  `location_raw` varchar(255) DEFAULT NULL,
  `product_name_raw` varchar(255) DEFAULT NULL,
  `buy_price_raw` varchar(50) DEFAULT NULL,
  `sell_price_raw` varchar(50) DEFAULT NULL,
  `unit_raw` varchar(50) DEFAULT NULL,
  `updated_at_raw` varchar(100) DEFAULT NULL,
  `scraped_at` timestamp NULL DEFAULT NULL,
  `run_id` varchar(36) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `pnj_gold_prices_raw`
--

LOCK TABLES `pnj_gold_prices_raw` WRITE;
/*!40000 ALTER TABLE `pnj_gold_prices_raw` DISABLE KEYS */;
/*!40000 ALTER TABLE `pnj_gold_prices_raw` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `sjc_gold_prices_raw`
--

DROP TABLE IF EXISTS `sjc_gold_prices_raw`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `sjc_gold_prices_raw` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `source_name` varchar(50) DEFAULT NULL,
  `source_url` varchar(1000) DEFAULT NULL,
  `location_raw` varchar(255) DEFAULT NULL,
  `product_name_raw` varchar(255) DEFAULT NULL,
  `buy_price_raw` varchar(50) DEFAULT NULL,
  `sell_price_raw` varchar(50) DEFAULT NULL,
  `unit_raw` varchar(50) DEFAULT NULL,
  `updated_at_raw` varchar(100) DEFAULT NULL,
  `scraped_at` timestamp NULL DEFAULT NULL,
  `run_id` varchar(36) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `sjc_gold_prices_raw`
--

LOCK TABLES `sjc_gold_prices_raw` WRITE;
/*!40000 ALTER TABLE `sjc_gold_prices_raw` DISABLE KEYS */;
/*!40000 ALTER TABLE `sjc_gold_prices_raw` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

