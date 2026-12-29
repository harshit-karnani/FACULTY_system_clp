CREATE DATABASE IF NOT EXISTS faculty_leave_q11;
USE faculty_leave_q11;


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;
DROP TABLE IF EXISTS `app_user`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `app_user` (
  `user_id` int unsigned NOT NULL AUTO_INCREMENT,
  `faculty_id` smallint unsigned NOT NULL,
  `email` varchar(120) COLLATE utf8mb4_unicode_ci NOT NULL,
  `password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `role` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'FACULTY',
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `faculty_id` (`faculty_id`),
  UNIQUE KEY `email` (`email`),
  CONSTRAINT `fk_app_user_faculty` FOREIGN KEY (`faculty_id`) REFERENCES `faculty` (`faculty_id`) ON DELETE CASCADE,
  CONSTRAINT `ck_app_user_role` CHECK ((`role` in (_utf8mb4'ADMIN',_utf8mb4'FACULTY')))
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `department`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `department` (
  `department_id` smallint unsigned NOT NULL,
  `department_name` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`department_id`),
  UNIQUE KEY `uq_department_name` (`department_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `faculty`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `faculty` (
  `faculty_id` smallint unsigned NOT NULL,
  `department_id` smallint unsigned NOT NULL,
  `first_name` varchar(45) COLLATE utf8mb4_unicode_ci NOT NULL,
  `last_name` varchar(45) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`faculty_id`),
  KEY `fk_faculty_department` (`department_id`),
  CONSTRAINT `fk_faculty_department` FOREIGN KEY (`department_id`) REFERENCES `department` (`department_id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `faculty_phone`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `faculty_phone` (
  `faculty_id` smallint unsigned NOT NULL,
  `phone_number` varchar(18) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`faculty_id`,`phone_number`),
  CONSTRAINT `fk_phone_faculty` FOREIGN KEY (`faculty_id`) REFERENCES `faculty` (`faculty_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `faculty_qualification`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `faculty_qualification` (
  `faculty_id` smallint unsigned NOT NULL,
  `degree` varchar(60) COLLATE utf8mb4_unicode_ci NOT NULL,
  `institution` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`faculty_id`,`degree`,`institution`),
  CONSTRAINT `fk_qualification_faculty` FOREIGN KEY (`faculty_id`) REFERENCES `faculty` (`faculty_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `leave_request`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `leave_request` (
  `leave_id` int unsigned NOT NULL,
  `faculty_id` smallint unsigned NOT NULL,
  `leave_type_id` smallint unsigned NOT NULL,
  `reviewer_id` smallint unsigned DEFAULT NULL,
  `start_date` date NOT NULL,
  `end_date` date NOT NULL,
  `status` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'PENDING',
  PRIMARY KEY (`leave_id`),
  KEY `fk_leave_applicant` (`faculty_id`),
  KEY `fk_leave_type` (`leave_type_id`),
  KEY `fk_leave_reviewer` (`reviewer_id`),
  KEY `idx_leave_status_start` (`status`,`start_date`),
  CONSTRAINT `fk_leave_applicant` FOREIGN KEY (`faculty_id`) REFERENCES `faculty` (`faculty_id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_leave_reviewer` FOREIGN KEY (`reviewer_id`) REFERENCES `faculty` (`faculty_id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_leave_type` FOREIGN KEY (`leave_type_id`) REFERENCES `leave_type` (`leave_type_id`) ON DELETE RESTRICT,
  CONSTRAINT `ck_leave_dates` CHECK ((`end_date` >= `start_date`)),
  CONSTRAINT `ck_leave_status` CHECK ((`status` in (_utf8mb4'PENDING',_utf8mb4'APPROVED',_utf8mb4'REJECTED')))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `leave_type`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `leave_type` (
  `leave_type_id` smallint unsigned NOT NULL,
  `type_name` varchar(60) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`leave_type_id`),
  UNIQUE KEY `uq_leave_type_name` (`type_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `substitution`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `substitution` (
  `leave_id` int unsigned NOT NULL,
  `assignment_no` smallint unsigned NOT NULL,
  `slot_id` int unsigned NOT NULL,
  `substitute_id` smallint unsigned NOT NULL,
  `assigned_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`leave_id`,`assignment_no`),
  UNIQUE KEY `uq_substitution_slot` (`slot_id`),
  KEY `idx_substitute_faculty` (`substitute_id`,`slot_id`),
  CONSTRAINT `fk_substitution_faculty` FOREIGN KEY (`substitute_id`) REFERENCES `faculty` (`faculty_id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_substitution_leave` FOREIGN KEY (`leave_id`) REFERENCES `leave_request` (`leave_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_substitution_slot` FOREIGN KEY (`slot_id`) REFERENCES `timetable` (`slot_id`) ON DELETE RESTRICT,
  CONSTRAINT `ck_assignment_number` CHECK ((`assignment_no` > 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!50003 SET @saved_cs_client      = @@character_set_client */ ;
/*!50003 SET @saved_cs_results     = @@character_set_results */ ;
/*!50003 SET @saved_col_connection = @@collation_connection */ ;
/*!50003 SET character_set_client  = utf8mb4 */ ;
/*!50003 SET character_set_results = utf8mb4 */ ;
/*!50003 SET collation_connection  = utf8mb4_0900_ai_ci */ ;
/*!50003 SET @saved_sql_mode       = @@sql_mode */ ;
/*!50003 SET sql_mode              = 'ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION' */ ;
DELIMITER ;;
/*!50003 CREATE*/ /*!50017 DEFINER=`root`@`localhost`*/ /*!50003 TRIGGER `trg_validate_substitution` BEFORE INSERT ON `substitution` FOR EACH ROW BEGIN
    DECLARE v_status VARCHAR(20);
    DECLARE v_leave_faculty SMALLINT UNSIGNED;
    DECLARE v_start_date DATE;
    DECLARE v_end_date DATE;
    DECLARE v_slot_faculty SMALLINT UNSIGNED;
    DECLARE v_class_date DATE;

    SELECT status, faculty_id, start_date, end_date
      INTO v_status, v_leave_faculty, v_start_date, v_end_date
      FROM leave_request
     WHERE leave_id = NEW.leave_id;

    SELECT faculty_id, class_date
      INTO v_slot_faculty, v_class_date
      FROM timetable
     WHERE slot_id = NEW.slot_id;

    IF v_status <> 'APPROVED' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Substitutions can only be assigned to APPROVED leaves.';
    END IF;

    IF v_slot_faculty <> v_leave_faculty THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Selected timetable slot does not belong to the leave applicant.';
    END IF;

    IF v_class_date < v_start_date OR v_class_date > v_end_date THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Timetable slot date falls outside the approved leave date range.';
    END IF;

    IF NEW.substitute_id = v_slot_faculty THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'A faculty member cannot be assigned as their own substitute.';
    END IF;
END */;;
DELIMITER ;
/*!50003 SET sql_mode              = @saved_sql_mode */ ;
/*!50003 SET character_set_client  = @saved_cs_client */ ;
/*!50003 SET character_set_results = @saved_cs_results */ ;
/*!50003 SET collation_connection  = @saved_col_connection */ ;
DROP TABLE IF EXISTS `timetable`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `timetable` (
  `slot_id` int unsigned NOT NULL,
  `faculty_id` smallint unsigned NOT NULL,
  `class_date` date NOT NULL,
  `start_time` time NOT NULL,
  `end_time` time NOT NULL,
  `subject` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`slot_id`),
  UNIQUE KEY `uq_timetable_start` (`faculty_id`,`class_date`,`start_time`),
  CONSTRAINT `fk_timetable_faculty` FOREIGN KEY (`faculty_id`) REFERENCES `faculty` (`faculty_id`) ON DELETE RESTRICT,
  CONSTRAINT `ck_timetable_times` CHECK (((`start_time` >= _utf8mb4'00:00:00') and (`start_time` < `end_time`) and (`end_time` <= _utf8mb4'23:59:59')))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!50003 DROP PROCEDURE IF EXISTS `sp_get_uncovered_slots_by_dept` */;
/*!50003 SET @saved_cs_client      = @@character_set_client */ ;
/*!50003 SET @saved_cs_results     = @@character_set_results */ ;
/*!50003 SET @saved_col_connection = @@collation_connection */ ;
/*!50003 SET character_set_client  = utf8mb4 */ ;
/*!50003 SET character_set_results = utf8mb4 */ ;
/*!50003 SET collation_connection  = utf8mb4_0900_ai_ci */ ;
/*!50003 SET @saved_sql_mode       = @@sql_mode */ ;
/*!50003 SET sql_mode              = 'ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION' */ ;
DELIMITER ;;
CREATE DEFINER=`root`@`localhost` PROCEDURE `sp_get_uncovered_slots_by_dept`(IN p_dept_id SMALLINT UNSIGNED)
BEGIN
    SELECT
        t.slot_id,
        t.subject,
        t.class_date,
        t.start_time,
        t.end_time,
        CONCAT(f.first_name, ' ', f.last_name) AS original_faculty
    FROM timetable AS t
    JOIN faculty AS f ON f.faculty_id = t.faculty_id
    WHERE f.department_id = p_dept_id
      AND EXISTS (
          SELECT 1
          FROM leave_request AS lr
          WHERE lr.faculty_id = t.faculty_id
            AND lr.status = 'APPROVED'
            AND t.class_date BETWEEN lr.start_date AND lr.end_date
      )
      AND NOT EXISTS (
          SELECT 1
          FROM substitution AS s
          WHERE s.slot_id = t.slot_id
      )
    ORDER BY t.class_date, t.start_time, t.slot_id;
END ;;
DELIMITER ;
/*!50003 SET sql_mode              = @saved_sql_mode */ ;
/*!50003 SET character_set_client  = @saved_cs_client */ ;
/*!50003 SET character_set_results = @saved_cs_results */ ;
/*!50003 SET collation_connection  = @saved_col_connection */ ;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;



/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

LOCK TABLES `department` WRITE;
/*!40000 ALTER TABLE `department` DISABLE KEYS */;
INSERT INTO `department` VALUES (1,'Computer Science and Engineering'),(3,'Electronics and Communication Engineering'),(2,'Information Science and Engineering'),(4,'Mathematics');
/*!40000 ALTER TABLE `department` ENABLE KEYS */;
UNLOCK TABLES;

LOCK TABLES `faculty` WRITE;
/*!40000 ALTER TABLE `faculty` DISABLE KEYS */;
INSERT INTO `faculty` VALUES (101,1,'Ananya','Rao'),(102,1,'Kiran','Hegde'),(103,1,'Meera','Shah'),(104,2,'Nikhil','Reddy'),(105,2,'Divya','Pai'),(106,2,'Arjun','Nair'),(107,3,'Sneha','Bhat'),(108,4,'Ravi','Kumar'),(109,1,'Lakshmi','Iyer'),(110,2,'Aditya','Shetty'),(111,3,'Neha','Patil'),(112,4,'Vikram','Joshi');
/*!40000 ALTER TABLE `faculty` ENABLE KEYS */;
UNLOCK TABLES;

LOCK TABLES `faculty_phone` WRITE;
/*!40000 ALTER TABLE `faculty_phone` DISABLE KEYS */;
INSERT INTO `faculty_phone` VALUES (101,'4101'),(101,'4201'),(102,'4102'),(103,'4103'),(104,'4104'),(105,'4105'),(106,'4106'),(107,'4107'),(108,'4108'),(109,'4109'),(109,'4209'),(110,'4110'),(111,'4111'),(112,'4112');
/*!40000 ALTER TABLE `faculty_phone` ENABLE KEYS */;
UNLOCK TABLES;

LOCK TABLES `faculty_qualification` WRITE;
/*!40000 ALTER TABLE `faculty_qualification` DISABLE KEYS */;
INSERT INTO `faculty_qualification` VALUES (101,'MTech Computer Science','VTU'),(101,'PhD Computer Science','IISc Bengaluru'),(102,'MTech Software Engineering','VTU'),(103,'PhD Computer Science','NIT Karnataka'),(104,'MTech Information Technology','NIT Karnataka'),(105,'MTech Computer Engineering','PES University'),(106,'MTech Information Technology','VTU'),(107,'MTech VLSI Design','VTU'),(108,'MSc Mathematics','Bangalore University'),(109,'MTech Computer Science','VTU'),(109,'PhD Computer Science','IIIT Bangalore'),(110,'MTech Software Engineering','VTU'),(111,'MTech Signal Processing','IISc Bengaluru'),(112,'PhD Mathematics','Bangalore University');
/*!40000 ALTER TABLE `faculty_qualification` ENABLE KEYS */;
UNLOCK TABLES;

LOCK TABLES `leave_type` WRITE;
/*!40000 ALTER TABLE `leave_type` DISABLE KEYS */;
INSERT INTO `leave_type` VALUES (1,'Casual Leave'),(4,'Earned Leave'),(2,'Medical Leave'),(3,'On Duty');
/*!40000 ALTER TABLE `leave_type` ENABLE KEYS */;
UNLOCK TABLES;

LOCK TABLES `leave_request` WRITE;
/*!40000 ALTER TABLE `leave_request` DISABLE KEYS */;
INSERT INTO `leave_request` VALUES (201,101,2,109,'2026-12-07','2026-12-09','APPROVED'),(202,102,1,109,'2026-12-08','2026-12-08','APPROVED'),(203,103,3,109,'2026-12-08','2026-12-11','APPROVED'),(204,104,1,110,'2026-12-09','2026-12-09','APPROVED'),(205,105,2,110,'2026-12-09','2026-12-10','APPROVED'),(206,106,4,110,'2026-12-10','2026-12-12','APPROVED'),(207,107,3,111,'2026-12-11','2026-12-12','APPROVED'),(208,108,4,112,'2026-12-14','2026-12-17','APPROVED'),(209,109,1,NULL,'2026-12-18','2026-12-18','PENDING'),(210,110,3,111,'2026-12-14','2026-12-14','REJECTED'),(211,111,2,NULL,'2026-12-21','2026-12-22','PENDING'),(212,112,1,109,'2026-12-21','2026-12-21','PENDING'),(213,101,4,109,'2026-12-24','2026-12-26','REJECTED'),(214,104,1,NULL,'2026-12-22','2026-12-22','PENDING'),(215,108,3,112,'2026-12-22','2026-12-23','PENDING');
/*!40000 ALTER TABLE `leave_request` ENABLE KEYS */;
UNLOCK TABLES;

LOCK TABLES `timetable` WRITE;
/*!40000 ALTER TABLE `timetable` DISABLE KEYS */;
INSERT INTO `timetable` VALUES (301,101,'2026-12-08','09:00:00','09:50:00','Database Management Systems'),(302,102,'2026-12-08','10:00:00','10:50:00','Data Structures'),(303,103,'2026-12-08','11:00:00','11:50:00','Operating Systems'),(304,101,'2026-12-08','13:00:00','13:50:00','Database Lab'),(305,104,'2026-12-09','09:00:00','09:50:00','Software Engineering'),(306,105,'2026-12-09','10:00:00','10:50:00','Computer Networks'),(307,103,'2026-12-10','11:00:00','11:50:00','Operating Systems Lab'),(308,106,'2026-12-10','13:00:00','13:50:00','Information Retrieval'),(309,107,'2026-12-11','10:00:00','10:50:00','Digital Electronics'),(310,108,'2026-12-14','09:00:00','09:50:00','Discrete Mathematics'),(311,105,'2026-12-10','09:00:00','09:50:00','Computer Networks Lab'),(312,108,'2026-12-15','11:00:00','11:50:00','Linear Algebra'),(313,101,'2026-12-09','14:00:00','14:50:00','Database Systems Tutorial'),(314,107,'2026-12-11','14:00:00','14:50:00','Digital Electronics Lab'),(315,109,'2026-12-08','14:00:00','14:50:00','Computer Organization');
/*!40000 ALTER TABLE `timetable` ENABLE KEYS */;
UNLOCK TABLES;

LOCK TABLES `substitution` WRITE;
/*!40000 ALTER TABLE `substitution` DISABLE KEYS */;
INSERT INTO `substitution` VALUES (201,1,301,109,'2026-12-07 08:30:00'),(201,2,304,109,'2026-12-07 10:30:00'),(201,3,313,109,'2026-12-08 10:15:00'),(202,1,302,109,'2026-12-07 09:00:00'),(203,1,303,109,'2026-12-07 10:00:00'),(203,2,307,109,'2026-12-08 10:00:00'),(204,1,305,110,'2026-12-08 09:00:00'),(205,1,306,110,'2026-12-08 09:30:00'),(206,1,308,110,'2026-12-09 10:00:00'),(207,1,309,111,'2026-12-10 08:30:00'),(207,2,314,111,'2026-12-10 10:00:00'),(208,1,310,112,'2026-12-12 11:00:00');
/*!40000 ALTER TABLE `substitution` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

