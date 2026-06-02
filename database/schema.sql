-- ============================================================
-- ATTENDANCE MANAGEMENT SYSTEM - COMPLETE SCHEMA
-- ============================================================

-- Drop existing tables if needed (for development)
-- Uncomment to rebuild database from scratch
-- DROP TABLE IF EXISTS audit_logs;
-- DROP TABLE IF EXISTS notifications;
-- DROP TABLE IF EXISTS leave_requests;
-- DROP TABLE IF EXISTS attendance_records;
-- DROP TABLE IF EXISTS attendance_sessions;
-- DROP TABLE IF EXISTS student_guardian;
-- DROP TABLE IF EXISTS class_subjects;
-- DROP TABLE IF EXISTS students;
-- DROP TABLE IF EXISTS subjects;
-- DROP TABLE IF EXISTS classes;
-- DROP TABLE IF EXISTS departments;
-- DROP TABLE IF EXISTS users;

-- ============================================================
-- 1. USERS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(80) UNIQUE NOT NULL,
    email VARCHAR(120) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'teacher', 'staff', 'student') DEFAULT 'staff',
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    phone VARCHAR(20),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    last_login DATETIME,
    INDEX idx_username (username),
    INDEX idx_role (role),
    INDEX idx_is_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 2. DEPARTMENTS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS departments (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(150) NOT NULL,
    code VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_code (code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 3. CLASSES TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS classes (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    section VARCHAR(50),
    department_id INT,
    academic_year VARCHAR(20),
    created_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE SET NULL,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
    UNIQUE KEY unique_class (name, section, academic_year),
    INDEX idx_department_id (department_id),
    INDEX idx_academic_year (academic_year)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 4. SUBJECTS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS subjects (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(150) NOT NULL,
    code VARCHAR(50) UNIQUE NOT NULL,
    credits INT DEFAULT 3,
    department_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE SET NULL,
    INDEX idx_code (code),
    INDEX idx_department_id (department_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 5. CLASS_SUBJECTS TABLE (Many-to-many with teacher assignment)
-- ============================================================
CREATE TABLE IF NOT EXISTS class_subjects (
    id INT PRIMARY KEY AUTO_INCREMENT,
    class_id INT NOT NULL,
    subject_id INT NOT NULL,
    teacher_id INT,
    schedule_day VARCHAR(20),
    schedule_time TIME,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE,
    FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE SET NULL,
    UNIQUE KEY unique_class_subject (class_id, subject_id),
    INDEX idx_teacher_id (teacher_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 6. STUDENTS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS students (
    id INT PRIMARY KEY AUTO_INCREMENT,
    student_id VARCHAR(50) UNIQUE NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) UNIQUE,
    phone VARCHAR(20),
    class_id INT,
    dob DATE,
    gender ENUM('male', 'female', 'other'),
    address TEXT,
    photo_url VARCHAR(255),
    enrollment_date DATE,
    status ENUM('active', 'inactive', 'graduated') DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE SET NULL,
    INDEX idx_student_id (student_id),
    INDEX idx_class_id (class_id),
    INDEX idx_status (status),
    INDEX idx_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 7. STUDENT_GUARDIAN TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS student_guardian (
    id INT PRIMARY KEY AUTO_INCREMENT,
    student_id INT NOT NULL,
    name VARCHAR(150) NOT NULL,
    relationship VARCHAR(50),
    phone VARCHAR(20),
    email VARCHAR(120),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    INDEX idx_student_id (student_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 8. ATTENDANCE_SESSIONS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS attendance_sessions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    class_id INT NOT NULL,
    subject_id INT,
    teacher_id INT NOT NULL,
    session_date DATE NOT NULL,
    session_type ENUM('lecture', 'lab', 'tutorial', 'practical') DEFAULT 'lecture',
    start_time TIME,
    end_time TIME,
    total_students INT,
    present_count INT DEFAULT 0,
    absent_count INT DEFAULT 0,
    late_count INT DEFAULT 0,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE SET NULL,
    FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE RESTRICT,
    UNIQUE KEY unique_session (class_id, subject_id, session_date, start_time),
    INDEX idx_session_date (session_date),
    INDEX idx_teacher_id (teacher_id),
    INDEX idx_class_id (class_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 9. ATTENDANCE_RECORDS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS attendance_records (
    id INT PRIMARY KEY AUTO_INCREMENT,
    session_id INT NOT NULL,
    student_id INT NOT NULL,
    status ENUM('present', 'absent', 'late', 'excused') DEFAULT 'present',
    marked_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    marked_by INT NOT NULL,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES attendance_sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (marked_by) REFERENCES users(id) ON DELETE RESTRICT,
    UNIQUE KEY unique_attendance (session_id, student_id),
    INDEX idx_student_id (student_id),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 10. LEAVE_REQUESTS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS leave_requests (
    id INT PRIMARY KEY AUTO_INCREMENT,
    student_id INT NOT NULL,
    from_date DATE NOT NULL,
    to_date DATE NOT NULL,
    reason TEXT NOT NULL,
    document_url VARCHAR(255),
    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
    approved_by INT,
    approval_date DATETIME,
    comments TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (approved_by) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_student_id (student_id),
    INDEX idx_status (status),
    INDEX idx_from_date (from_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 11. NOTIFICATIONS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS notifications (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    type VARCHAR(50),
    link VARCHAR(255),
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    read_at DATETIME,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_is_read (is_read),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 12. AUDIT_LOGS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS audit_logs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    action VARCHAR(100) NOT NULL,
    table_name VARCHAR(100),
    record_id INT,
    old_values JSON,
    new_values JSON,
    ip_address VARCHAR(45),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT,
    INDEX idx_user_id (user_id),
    INDEX idx_table_name (table_name),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- VIEWS
-- ============================================================

-- Attendance Dashboard View
CREATE OR REPLACE VIEW v_attendance_dashboard AS
SELECT 
    ar.session_id,
    c.id as class_id,
    c.name as class_name,
    s.id as subject_id,
    s.name as subject_name,
    asess.session_date,
    COUNT(DISTINCT ar.student_id) as total_marked,
    SUM(CASE WHEN ar.status = 'present' THEN 1 ELSE 0 END) as present_count,
    SUM(CASE WHEN ar.status = 'absent' THEN 1 ELSE 0 END) as absent_count,
    SUM(CASE WHEN ar.status = 'late' THEN 1 ELSE 0 END) as late_count,
    SUM(CASE WHEN ar.status = 'excused' THEN 1 ELSE 0 END) as excused_count,
    ROUND(SUM(CASE WHEN ar.status = 'present' THEN 1 ELSE 0 END) / COUNT(DISTINCT ar.student_id) * 100, 2) as attendance_pct
FROM attendance_records ar
JOIN attendance_sessions asess ON ar.session_id = asess.id
JOIN classes c ON asess.class_id = c.id
LEFT JOIN subjects s ON asess.subject_id = s.id
GROUP BY ar.session_id, c.id, s.id, asess.session_date;

-- Student Attendance Summary View
CREATE OR REPLACE VIEW v_student_attendance_summary AS
SELECT 
    st.id as student_id,
    st.student_id as student_roll,
    st.first_name,
    st.last_name,
    c.name as class_name,
    COUNT(ar.id) as total_sessions,
    SUM(CASE WHEN ar.status = 'present' THEN 1 ELSE 0 END) as present_count,
    SUM(CASE WHEN ar.status = 'absent' THEN 1 ELSE 0 END) as absent_count,
    SUM(CASE WHEN ar.status = 'late' THEN 1 ELSE 0 END) as late_count,
    SUM(CASE WHEN ar.status = 'excused' THEN 1 ELSE 0 END) as excused_count,
    ROUND(SUM(CASE WHEN ar.status IN ('present', 'late') THEN 1 ELSE 0 END) / COUNT(ar.id) * 100, 2) as attendance_pct
FROM students st
LEFT JOIN attendance_records ar ON st.id = ar.student_id
LEFT JOIN attendance_sessions asess ON ar.session_id = asess.id
LEFT JOIN classes c ON st.class_id = c.id
GROUP BY st.id, c.id;

-- ============================================================
-- TRIGGERS
-- ============================================================

-- Update attendance session counts when a record is inserted
DELIMITER $$

CREATE TRIGGER tr_update_session_counts_after_insert
AFTER INSERT ON attendance_records
FOR EACH ROW
BEGIN
    UPDATE attendance_sessions
    SET 
        present_count = (SELECT COUNT(*) FROM attendance_records WHERE session_id = NEW.session_id AND status = 'present'),
        absent_count = (SELECT COUNT(*) FROM attendance_records WHERE session_id = NEW.session_id AND status = 'absent'),
        late_count = (SELECT COUNT(*) FROM attendance_records WHERE session_id = NEW.session_id AND status = 'late')
    WHERE id = NEW.session_id;
END$$

-- Update attendance session counts when a record is updated
CREATE TRIGGER tr_update_session_counts_after_update
AFTER UPDATE ON attendance_records
FOR EACH ROW
BEGIN
    UPDATE attendance_sessions
    SET 
        present_count = (SELECT COUNT(*) FROM attendance_records WHERE session_id = NEW.session_id AND status = 'present'),
        absent_count = (SELECT COUNT(*) FROM attendance_records WHERE session_id = NEW.session_id AND status = 'absent'),
        late_count = (SELECT COUNT(*) FROM attendance_records WHERE session_id = NEW.session_id AND status = 'late')
    WHERE id = NEW.session_id;
END$$

DELIMITER ;

-- ============================================================
-- STORED PROCEDURES
-- ============================================================

DELIMITER $$

-- Get student attendance summary
CREATE PROCEDURE sp_get_student_attendance_summary(
    IN p_student_id INT,
    IN p_from_date DATE,
    IN p_to_date DATE
)
BEGIN
    SELECT 
        ar.id,
        asess.session_date,
        c.name as class_name,
        s.name as subject_name,
        ar.status,
        ar.notes,
        asess.session_type
    FROM attendance_records ar
    JOIN attendance_sessions asess ON ar.session_id = asess.id
    JOIN classes c ON asess.class_id = c.id
    LEFT JOIN subjects s ON asess.subject_id = s.id
    WHERE ar.student_id = p_student_id
    AND asess.session_date BETWEEN p_from_date AND p_to_date
    ORDER BY asess.session_date DESC;
END$$

-- Get class attendance report
CREATE PROCEDURE sp_get_class_attendance_report(
    IN p_class_id INT,
    IN p_from_date DATE,
    IN p_to_date DATE
)
BEGIN
    SELECT 
        st.id as student_id,
        st.student_id as student_roll,
        CONCAT(st.first_name, ' ', st.last_name) as student_name,
        COUNT(ar.id) as total_sessions,
        SUM(CASE WHEN ar.status = 'present' THEN 1 ELSE 0 END) as present_count,
        SUM(CASE WHEN ar.status = 'absent' THEN 1 ELSE 0 END) as absent_count,
        ROUND(SUM(CASE WHEN ar.status IN ('present', 'late') THEN 1 ELSE 0 END) / COUNT(ar.id) * 100, 2) as attendance_pct
    FROM students st
    LEFT JOIN attendance_records ar ON st.id = ar.student_id
    LEFT JOIN attendance_sessions asess ON ar.session_id = asess.id
    WHERE st.class_id = p_class_id
    AND (asess.session_date IS NULL OR asess.session_date BETWEEN p_from_date AND p_to_date)
    GROUP BY st.id
    ORDER BY attendance_pct DESC;
END$$

DELIMITER ;

-- ============================================================
-- INDEXES FOR PERFORMANCE
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_attendance_records_session_date 
    ON attendance_records(created_at);

CREATE INDEX IF NOT EXISTS idx_attendance_sessions_class_subject_date 
    ON attendance_sessions(class_id, subject_id, session_date);

CREATE INDEX IF NOT EXISTS idx_students_class 
    ON students(class_id, status);

CREATE INDEX IF NOT EXISTS idx_users_role_active 
    ON users(role, is_active);
