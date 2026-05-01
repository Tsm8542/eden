import sqlite3

def get_db_connection():
    conn = sqlite3.connect('app/db/eden.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_tables():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Create admin table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS admin (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id TEXT NOT NULL UNIQUE,
        first_name TEXT NOT NULL,
        middle_name TEXT,
        last_name TEXT NOT NULL,
        gender TEXT, -- OPTIONAL: 'Male', 'Female', 'Other'
        email TEXT NOT NULL UNIQUE,
        mobile TEXT,
        address TEXT, -- OPTIONAL: Full address (for future reports/ID card)
        emergency_contact_name TEXT,
        emergency_contact_relation TEXT,
        emergency_contact_number TEXT,
        designation TEXT NOT NULL,
        photo TEXT, -- File path to uploaded photo
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Create admin login credentials table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS admin_login_credentials (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        admin_id INTEGER NOT NULL,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        is_active BOOLEAN DEFAULT 1,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (admin_id) REFERENCES admin(id)
    );
    """)

    # Create admin login history table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS admin_login_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        admin_id INTEGER NOT NULL,
        login_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        ip_address TEXT,
        login_attempts INTEGER DEFAULT 1,
        FOREIGN KEY (admin_id) REFERENCES admin(id)
    );
    """)

    # Create admin roles table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS admin_roles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        admin_id INTEGER NOT NULL,
        role_type TEXT NOT NULL, -- 'college_admin' or 'department_admin'
        department_id INTEGER, -- NULL if college_admin
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (admin_id) REFERENCES admin(id),
        FOREIGN KEY (department_id) REFERENCES departments(id)
    );
    """)

    # Create departments table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS departments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL, -- e.g., 'CSE', 'ECE', 'MECH'
        name TEXT NOT NULL, -- e.g., 'Computer Science and Engineering'
        hod_id INTEGER, -- FK to faculty(id)
        contact_email TEXT,
        contact_number TEXT,
        vision TEXT, -- Department Vision
        mission TEXT, -- Department Mission
        peo TEXT, -- Program Educational Objectives (maybe store JSON or plain text)
        pso TEXT, -- Program Specific Outcomes (maybe store JSON or plain text)
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (hod_id) REFERENCES faculty(id)
    );
    """)

    # Create department HOD history table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS department_hod_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        department_id INTEGER NOT NULL,
        faculty_id INTEGER NOT NULL,
        start_date DATE NOT NULL, -- Date format better here
        end_date DATE, -- NULL if still current
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (department_id) REFERENCES departments(id),
        FOREIGN KEY (faculty_id) REFERENCES faculty(id)
    );
    """)

    # Create faculty table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS faculty (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id TEXT NOT NULL UNIQUE,

        first_name TEXT NOT NULL,
        middle_name TEXT,
        last_name TEXT NOT NULL,
        gender TEXT,
        dob TEXT,
        photo TEXT, -- store path to image file

        email TEXT NOT NULL UNIQUE,
        mobile TEXT,
        address TEXT,
                   
        emergency_contact_name TEXT,
        emergency_contact_relation TEXT,
        emergency_contact_number TEXT,

        designation TEXT NOT NULL,
        department_id INTEGER NOT NULL,
        date_of_joining TEXT,
        employment_status TEXT DEFAULT 'Active',

        qualification TEXT,
        specialization TEXT,
        experience_years INTEGER,

        aadhar_no TEXT,
        pan_no TEXT,

        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY (department_id) REFERENCES departments(id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    first_name TEXT NOT NULL,
    middle_name TEXT,
    last_name TEXT NOT NULL,
    date_of_birth TEXT NOT NULL,
    gender TEXT,
    blood_group TEXT,
    photo TEXT,

    address_building TEXT,
    address_street TEXT,
    address_landmark TEXT,
    address_city TEXT,
    address_district TEXT,
    address_state TEXT,
    mobile_number TEXT NOT NULL,
    landline_number TEXT,
    email_id TEXT NOT NULL,

    emergency_contact_name TEXT,
    emergency_contact_relation TEXT,
    emergency_contact_number TEXT,

    previous_board TEXT,
    previous_percentage REAL,
    previous_attempts INTEGER,
    entrance_exam_score TEXT,

    aadhar_number TEXT UNIQUE,
    qualification_documents TEXT,

    admission_year INTEGER NOT NULL,
    current_year INTEGER,
    current_semester INTEGER,
    status TEXT,

    university_prn TEXT UNIQUE,
    abcapaar_id TEXT,

    college_prn TEXT UNIQUE NOT NULL,
    department_id INTEGER NOT NULL,

    scholarship_details TEXT,

    extracurricular_activities TEXT,

    nationality TEXT,

    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER,
    updated_by INTEGER,

    FOREIGN KEY (department_id) REFERENCES departments(id)
);
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS non_teaching_staff (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    employee_id TEXT UNIQUE NOT NULL,
    first_name TEXT NOT NULL,
    middle_name TEXT,
    last_name TEXT NOT NULL,
    gender TEXT,
    dob DATE,
    email TEXT,
    mobile_number TEXT,
    address TEXT,
    designation TEXT,
    qualification TEXT,

    emergency_contact_name TEXT,
    emergency_contact_relation TEXT,
    emergency_contact_number TEXT,

    department_id INTEGER NOT NULL,
    manager_id INTEGER, 
    
    date_of_joining DATE,
    status TEXT,
    employment_type TEXT,

    salary REAL,
    salary_type TEXT, 
    last_payment_date DATE,

    proof TEXT,

    photo TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (department_id) REFERENCES departments(id),
    FOREIGN KEY (manager_id) REFERENCES non_teaching_staff(id)
);
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS parents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    middle_name TEXT,
    last_name TEXT NOT NULL,
    gender TEXT,
    date_of_birth TEXT,
    mobile_number TEXT NOT NULL,
    email TEXT,
    address TEXT,
    occupation TEXT,
    photo TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS student_parents (
    student_id INTEGER NOT NULL,
    parent_id INTEGER NOT NULL,
    relationship TEXT NOT NULL,
    PRIMARY KEY (student_id, parent_id),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (parent_id) REFERENCES parents(id) ON DELETE CASCADE
);
    """)

    cursor.execute("""

    """)

    conn.commit()
    conn.close()
    print("Tables created successfully.")
    
def drop_tables():
    conn = get_db_connection()
    cursor = conn.cursor()

    tables = [
        'students',
        'departments',
        'department_hod_history',
        'courses',
        'schemes',
        'faculty',
        'publication',
        'enrollments',
        'exam_type',
        'student_exam',
        'student_exam_questions',
        'final_theory_marks',
        'lab_exam_type',
        'student_lab_exam',
        'lab_experiment',
        'student_lab_experiment',
        'lab_assignment',
        'student_lab_assignment',
        'student_term_work',
        'lab_batch',
        'lab_batch_student',
        'infrastructure',
        'non_teaching_staff',
        'lab_attendance',
        'student_lab_attendance',
        'class_attendance',
        'student_class_attendance',
        'student_login_credentials',
        'student_login_history',
        'faculty_login_credentials',
        'faculty_login_history',
        'non_teaching_login_credentials',
        'non_teaching_login_history',
        'admin_login_credentials',
        'admin_login_history',
        'admin',
    ]

    for table in tables:
        cursor.execute(f"DROP TABLE IF EXISTS {table};")
    
    conn.commit()
    conn.close()
    print("All tables dropped.")


init_tables()
# drop_tables()