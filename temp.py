import sqlite3, bcrypt

def get_db_connection():
    conn = sqlite3.connect('app/db/eden.db')
    conn.row_factory = sqlite3.Row
    return conn

def create_dummy_college_admin():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Insert a dummy admin record
    cursor.execute('''
        INSERT INTO admin (employee_id, first_name, middle_name, last_name, gender, email, mobile, address, designation, photo)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', ('T8542', 'Tony', 'Howard', 'Stark', 'Male', 'tony.stark@college.com', '9699142590', '57748, Malibu Point, California', 'Principal', 'path/to/photo.jpg'))

    # Commit the changes and close the connection
    conn.commit()
    conn.close()

def create_college_admin_credentials(admin_id, username, password):
    conn = get_db_connection()
    cursor = conn.cursor()

    # Hash the password
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    # Insert login credentials for the admin
    cursor.execute('''
        INSERT INTO admin_login_credentials (admin_id, username, password_hash)
        VALUES (?, ?, ?)
    ''', (admin_id, username, password_hash))

    # Commit the changes and close the connection
    conn.commit()
    conn.close()

def assign_college_admin_role(admin_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    # Assign the 'college_admin' role to the admin
    cursor.execute('''
        INSERT INTO admin_roles (admin_id, role_type, department_id)
        VALUES (?, ?, ?)
    ''', (admin_id, 'college_admin', None))

    # Commit the changes and close the connection
    conn.commit()
    conn.close()

def create_dummy_college_admin_data():
    # Step 1: Create the admin
    create_dummy_college_admin()

    # Step 2: Get the newly inserted admin's id (we assume it’s the last inserted row)
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id FROM admin ORDER BY id DESC LIMIT 1')
    admin_id = cursor.fetchone()[0]
    conn.close()

    # Step 3: Create login credentials for the admin
    create_college_admin_credentials(admin_id, 'tsm8542', 'password@123')

    # Step 4: Assign college admin role
    assign_college_admin_role(admin_id)

    print("Dummy College Admin created successfully!")

create_dummy_college_admin_data()