from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from .db import get_db_connection
import bcrypt
from datetime import datetime

routes = Blueprint('routes', __name__)



# Admin login route
@routes.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor()

        # Get the admin's login credentials based on the username
        cursor.execute('SELECT * FROM admin_login_credentials WHERE username = ?', (username,))
        admin_credentials = cursor.fetchone()

        if admin_credentials:
            # Verify password
            if bcrypt.checkpw(password.encode('utf-8'), admin_credentials['password_hash'].encode('utf-8')):
                admin_id = admin_credentials['admin_id']
                cursor.execute('SELECT * FROM admin WHERE id = ?', (admin_id,))
                admin = cursor.fetchone()

                # Log the successful login attempt
                cursor.execute('''
                    INSERT INTO admin_login_history (admin_id, login_timestamp, ip_address, login_attempts)
                    VALUES (?, ?, ?, ?)
                ''', (admin_id, datetime.now(), request.remote_addr, 1))
                conn.commit()

                # Set session data for the logged-in admin
                session['admin_id'] = admin['id']
                session['admin_username'] = admin_credentials['username']
                session["admin_last_login_ts"] = datetime.now().strftime("%d-%m-%Y,%H:%M:%S")
                session["admin_ip"] = request.remote_addr
                flash('Login successful', 'success')
                return redirect(url_for('routes.admin_dashboard'))

            else:
                # Incorrect password, log the failed attempt
                cursor.execute('''
                    INSERT INTO admin_login_history (admin_id, login_timestamp, ip_address, login_attempts)
                    VALUES (?, ?, ?, ?)
                ''', (admin_credentials['admin_id'], datetime.now(), request.remote_addr, 0))
                conn.commit()
                flash('Invalid username or password', 'danger')

        else:
            flash('Invalid username or password', 'danger')

        conn.close()

    return render_template('login/admin_login.html')


# Admin dashboard route
@routes.route('/admin/dashboard', methods=['GET'])
def admin_dashboard():
    # Check if admin is logged in
    if 'admin_id' not in session:
        flash('Please log in first', 'warning')
        return redirect(url_for('routes.admin_login'))

    # Fetch the admin's role from the database
    admin_id = session['admin_id']
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT r.role_type, r.department_id
        FROM admin_roles r
        WHERE r.admin_id = ?
        LIMIT 1
    ''', (admin_id,))
    role = cursor.fetchone()
    conn.close()

    if role is None:
        flash('Admin role not assigned!', 'danger')
        return redirect(url_for('routes.admin_login'))

    role_type = role[0]
    department_id = role[1]  # None if college_admin

    if role_type == 'college_admin':
        return redirect(url_for('routes.college_admin_dashboard'))
    elif role_type == 'department_admin':
        return redirect(url_for('routes.department_admin_dashboard', department_id=department_id))
    else:
        flash('Invalid role type!', 'danger')
        return redirect(url_for('routes.admin_login'))
    

@routes.route('/admin/college_dashboard', methods=['GET'])
def college_admin_dashboard():
    if 'admin_id' not in session:
        flash('Please log in first', 'warning')
        return redirect(url_for('routes.admin_login'))

    admin_id = session['admin_id']
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM admin WHERE id = ?', (admin_id,))
    admin = cursor.fetchone()
    conn.close()

    return render_template('admin/college_admin_dashboard.html', admin=admin)

@routes.route('/admin/department_dashboard/<int:department_id>', methods=['GET'])
def department_admin_dashboard(department_id):
    if 'admin_id' not in session:
        flash('Please log in first', 'warning')
        return redirect(url_for('routes.admin_login'))

    admin_id = session['admin_id']
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM admin WHERE id = ?', (admin_id,))
    admin = cursor.fetchone()
    cursor.execute('SELECT * FROM departments WHERE id = ?', (department_id,))
    department = cursor.fetchone()
    conn.close()

    return render_template('department_admin_dashboard.html', admin=admin, department=department)

# Admin logout route
@routes.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('You have logged out successfully', 'success')
    return redirect(url_for('routes.admin_login'))


@routes.route('/admin/manage_students', methods=['GET'])
def manage_students():
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))

    conn = get_db_connection()

    # Get filter parameters from request
    search_query = request.args.get('search', '')
    department_filter = request.args.get('department', '')
    year_filter = request.args.get('year', '')
    status_filter = request.args.get('status', '')

    query = '''
        SELECT s.*, d.name as department_name 
        FROM students s 
        JOIN departments d ON s.department_id = d.id
        WHERE 1=1
    '''
    params = []

    if search_query:
        query += " AND (s.first_name LIKE ? OR s.last_name LIKE ? OR s.college_prn LIKE ? OR s.email_id LIKE ?)"
        params.extend([f'%{search_query}%', f'%{search_query}%', f'%{search_query}%', f'%{search_query}%'])

    if department_filter:
        query += " AND s.department_id = ?"
        params.append(department_filter)

    if year_filter:
        query += " AND s.current_year = ?"
        params.append(year_filter)

    if status_filter:
        query += " AND s.status = ?"
        params.append(status_filter)

    students = conn.execute(query, params).fetchall()

    # Get all departments for the filter dropdown
    departments = conn.execute("SELECT id, name FROM departments").fetchall()
    conn.close()

    return render_template('admin/manage_students.html', students=students, departments=departments)


@routes.route('/admin/manage_faculty')
def manage_faculty():
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))
    
    conn = get_db_connection()

    search = request.args.get('search', '').strip()
    department_id = request.args.get('department', '').strip()
    status = request.args.get('status', '').strip()

    query = '''
        SELECT f.*, d.name AS department_name
        FROM faculty f
        JOIN departments d ON f.department_id = d.id
        WHERE 1 = 1
    '''
    params = []

    if search:
        query += " AND (f.first_name LIKE ? OR f.middle_name LIKE ? OR f.last_name LIKE ? OR f.employee_id LIKE ? OR f.email LIKE ?)"
        search_term = f"%{search}%"
        params.extend([search_term, search_term, search_term, search_term, search_term])

    if department_id:
        query += " AND f.department_id = ?"
        params.append(department_id)

    if status:
        query += " AND f.employment_status = ?"
        params.append(status)

    faculties = conn.execute(query, params).fetchall()
    departments = conn.execute('SELECT id, name FROM departments').fetchall()
    conn.close()

    return render_template('admin/manage_faculty.html', faculties=faculties, departments=departments)

@routes.route('/admin/manage_parents')
def manage_parents():
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))

    conn = get_db_connection()

    search = request.args.get('search', '').strip()

    query = 'SELECT * FROM parents WHERE 1=1'
    params = []

    if search:
        query += ' AND (first_name LIKE ? OR middle_name LIKE ? OR last_name LIKE ? OR mobile_number LIKE ?)'
        search_term = f"%{search}%"
        params.extend([search_term, search_term, search_term, search_term])

    parent_list = conn.execute(query, params).fetchall()

    conn.close()

    return render_template('admin/manage_parents.html', parent_list=parent_list)

@routes.route('/admin/add_student', methods=['GET', 'POST'])
def add_student():
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))
    
    db = get_db_connection()

    if request.method == 'POST':
        # Collect form data
        first_name = request.form['first_name']
        middle_name = request.form.get('middle_name', '')
        last_name = request.form['last_name']
        date_of_birth = request.form['date_of_birth']
        gender = request.form.get('gender', '')
        blood_group = request.form.get('blood_group', '')
        photo = request.form.get('photo', '')

        mobile_number = request.form['mobile_number']
        landline_number = request.form.get('landline_number', '')
        email_id = request.form['email_id']
        address_building = request.form.get('address_building', '')
        address_street = request.form.get('address_street', '')
        address_landmark = request.form.get('address_landmark', '')
        address_city = request.form.get('address_city', '')
        pin_code = request.form.get('pin_code', '')
        address_district = request.form.get('address_district', '')
        address_state = request.form.get('address_state', '')

        emergency_contact_name = request.form.get('emergency_contact_name', '')
        emergency_contact_relation = request.form.get('emergency_contact_relation', '')
        emergency_contact_number = request.form.get('emergency_contact_number', '')

        previous_board = request.form.get('previous_board', '')
        previous_percentage = request.form.get('previous_percentage', '')
        previous_attempts = request.form.get('previous_attempts', '')
        entrance_exam_score = request.form.get('entrance_exam_score', '')

        aadhar_number = request.form.get('aadhar_number', '')
        qualification_documents = request.form.get('qualification_documents', '')

        admission_year = request.form['admission_year']
        current_year = request.form.get('current_year', '')
        current_semester = request.form.get('current_semester', '')
        status = request.form['status']

        university_prn = request.form.get('university_prn', '')
        abcapaar_id = request.form.get('abcapaar_id', '')
        college_prn = request.form['college_prn']
        department_id = request.form['department_id']

        scholarship_details = request.form.get('scholarship_details', '')
        extracurricular_activities = request.form.get('extracurricular_activities', '')
        nationality = request.form.get('nationality', '')

        try:
            # Insert the student into the database
            db.execute('''
                INSERT INTO students (
                    first_name, middle_name, last_name, date_of_birth, gender, blood_group, photo,
                    mobile_number, landline_number, email_id, address_building, address_street, address_landmark,
                    address_city, pin_code, address_district, address_state, emergency_contact_name, emergency_contact_relation,
                    emergency_contact_number, previous_board, previous_percentage, previous_attempts, entrance_exam_score,
                    aadhar_number, qualification_documents, admission_year, current_year, current_semester, status,
                    university_prn, abcapaar_id, college_prn, department_id, scholarship_details, extracurricular_activities,
                    nationality, created_by, updated_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                first_name, middle_name, last_name, date_of_birth, gender, blood_group, photo,
                mobile_number, landline_number, email_id, address_building, address_street, address_landmark,
                address_city, pin_code, address_district, address_state, emergency_contact_name, emergency_contact_relation,
                emergency_contact_number, previous_board, previous_percentage, previous_attempts, entrance_exam_score,
                aadhar_number, qualification_documents, admission_year, current_year, current_semester, status,
                university_prn, abcapaar_id, college_prn, department_id, scholarship_details, extracurricular_activities,
                nationality, session['admin_id'], session['admin_id']
            ))
            db.commit()

            flash('Student added successfully!', 'success')
            return redirect(url_for('routes.manage_students'))  # Redirect to student management page after successful submission

        except Exception as e:
            print(e)
            flash(f'Error adding student: {e}', 'danger')

    # Fetch all departments to populate the department dropdown
    departments = db.execute('SELECT id, name FROM departments ORDER BY name').fetchall()
    return render_template('admin/add_student.html', departments=departments)



@routes.route('/admin/manage_departments')
def manage_departments():
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))

    db = get_db_connection()
    departments = db.execute('''
        SELECT 
            d.id, 
            d.code, 
            d.name, 
            d.contact_email, 
            d.contact_number,
            d.vision,
            d.mission,
            d.peo,
            d.pso,
            f.first_name || ' ' || f.last_name AS hod_name
        FROM departments d
        LEFT JOIN faculty f ON d.hod_id = f.id
        ORDER BY d.name ASC
    ''').fetchall()

    return render_template('admin/manage_departments.html', departments=departments)

@routes.route('/admin/add_department', methods=['GET', 'POST'])
def add_department():
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))
    
    db = get_db_connection()

    if request.method == 'POST':
        code = request.form['code']
        name = request.form['name']
        hod_id = request.form.get('hod_id') or None
        contact_email = request.form['contact_email']
        contact_number = request.form['contact_number']
        vision = request.form.get('vision') or None
        mission = request.form.get('mission') or None
        peo = request.form.get('peo') or None
        pso = request.form.get('pso') or None

        try:
            # Insert into departments table
            db.execute('''
                INSERT INTO departments 
                (code, name, hod_id, contact_email, contact_number, vision, mission, peo, pso)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (code, name, hod_id, contact_email, contact_number, vision, mission, peo, pso))
            db.commit()

            # Get the newly inserted department ID
            department_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]

            # If HOD selected, insert into department_hod_history
            if hod_id:
                db.execute('''
                    INSERT INTO department_hod_history (department_id, faculty_id, start_date)
                    VALUES (?, ?, DATE('now'))
                ''', (department_id, hod_id))
                db.commit()

            flash('Department added successfully!', 'success')
            return redirect(url_for('routes.manage_departments'))

        except Exception as e:
            flash(f'Error adding department: {e}', 'danger')

    # Fetch faculty list for HOD selection
    faculty_list = db.execute('''
        SELECT id, first_name || " " || last_name AS full_name
        FROM faculty
        ORDER BY first_name
    ''').fetchall()

    return render_template('admin/add_department.html', faculty_list=faculty_list)

@routes.route('/admin/view_student/<int:student_id>', methods=['GET'])
def view_student(student_id):
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))
    
    conn = get_db_connection()
    student = conn.execute("""
        SELECT s.id, s.first_name, s.middle_name, s.last_name, s.date_of_birth, s.gender, s.blood_group, s.photo,
               s.address_building, s.address_street, s.address_landmark, s.address_city, s.address_district, s.address_state,
               s.mobile_number, s.landline_number, s.email_id, s.emergency_contact_name, s.emergency_contact_relation, 
               s.emergency_contact_number, s.previous_board, s.previous_percentage, s.previous_attempts, s.entrance_exam_score,
               s.aadhar_number, s.qualification_documents, s.admission_year, s.current_year, s.current_semester, s.status, 
               s.university_prn, s.abcapaar_id, s.college_prn, d.name AS department_name, s.scholarship_details, 
               s.extracurricular_activities, s.nationality
        FROM students s
        JOIN departments d ON s.department_id = d.id
        WHERE s.id = ?
    """, (student_id,)).fetchone()

    if student is None:
        flash("Student not found", "danger")
        return redirect(url_for('routes.manage_students'))

    conn.close()
    return render_template('admin/view_student.html', student=student)

@routes.route('/admin/edit_student/<int:student_id>', methods=['GET', 'POST'])
def edit_student(student_id):
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))
    
    conn = get_db_connection()
    student = conn.execute('SELECT * FROM students WHERE id = ?', (student_id,)).fetchone()
    
    if student is None:
        flash('Student not found', 'danger')
        return redirect(url_for('routes.manage_students'))

    if request.method == 'POST':
        # Get the form data
        data = {
            'first_name': request.form['first_name'],
            'middle_name': request.form.get('middle_name', ''),
            'last_name': request.form['last_name'],
            'date_of_birth': request.form['date_of_birth'],
            'gender': request.form['gender'],
            'blood_group': request.form.get('blood_group', ''),
            'photo': request.form.get('photo', student['photo']),
            'address_building': request.form.get('address_building', ''),
            'address_street': request.form.get('address_street', ''),
            'address_landmark': request.form.get('address_landmark', ''),
            'address_city': request.form.get('address_city', ''),
            'address_district': request.form.get('address_district', ''),
            'address_state': request.form.get('address_state', ''),
            'pin_code': request.form.get('pin_code', ''),
            'mobile_number': request.form['mobile_number'],
            'landline_number': request.form.get('landline_number', ''),
            'email_id': request.form['email_id'],
            'emergency_contact_name': request.form.get('emergency_contact_name', ''),
            'emergency_contact_relation': request.form.get('emergency_contact_relation', ''),
            'emergency_contact_number': request.form.get('emergency_contact_number', ''),
            'previous_board': request.form.get('previous_board', ''),
            'previous_percentage': request.form.get('previous_percentage', ''),
            'previous_attempts': request.form.get('previous_attempts', ''),
            'entrance_exam_score': request.form.get('entrance_exam_score', ''),
            'aadhar_number': request.form['aadhar_number'],
            'qualification_documents': request.form.get('qualification_documents', ''),
            'admission_year': request.form['admission_year'],
            'current_year': request.form['current_year'],
            'current_semester': request.form['current_semester'],
            'status': request.form['status'],
            'university_prn': request.form['university_prn'],
            'abcapaar_id': request.form.get('abcapaar_id', ''),
            'college_prn': request.form['college_prn'],
            'department_id': request.form['department_id'],
            'scholarship_details': request.form.get('scholarship_details', ''),
            'extracurricular_activities': request.form.get('extracurricular_activities', ''),
            'nationality': request.form.get('nationality', ''),
        }

        try:
            # Update student record
            conn.execute("""
                UPDATE students SET
                    first_name = ?, middle_name = ?, last_name = ?, 
                    date_of_birth = ?, gender = ?, blood_group = ?, photo = ?,
                    address_building = ?, address_street = ?, address_landmark = ?, 
                    address_city = ?, address_district = ?, address_state = ?, 
                    mobile_number = ?, landline_number = ?, email_id = ?, 
                    emergency_contact_name = ?, emergency_contact_relation = ?, 
                    emergency_contact_number = ?, previous_board = ?, 
                    previous_percentage = ?, previous_attempts = ?, entrance_exam_score = ?, 
                    aadhar_number = ?, qualification_documents = ?, admission_year = ?, 
                    current_year = ?, current_semester = ?, status = ?, 
                    university_prn = ?, abcapaar_id = ?, college_prn = ?, 
                    department_id = ?, scholarship_details = ?, extracurricular_activities = ?, 
                    nationality = ?, pin_code = ?
                WHERE id = ?
            """, (
                data['first_name'], data['middle_name'], data['last_name'], data['date_of_birth'],
                data['gender'], data['blood_group'], data['photo'], data['address_building'],
                data['address_street'], data['address_landmark'], data['address_city'], 
                data['address_district'], data['address_state'], data['mobile_number'], 
                data['landline_number'], data['email_id'], data['emergency_contact_name'],
                data['emergency_contact_relation'], data['emergency_contact_number'], 
                data['previous_board'], data['previous_percentage'], data['previous_attempts'], 
                data['entrance_exam_score'], data['aadhar_number'], data['qualification_documents'], 
                data['admission_year'], data['current_year'], data['current_semester'], data['status'], 
                data['university_prn'], data['abcapaar_id'], data['college_prn'], data['department_id'],
                data['scholarship_details'], data['extracurricular_activities'], data['nationality'], data['pin_code'], 
                student_id
            ))
            conn.commit()
            flash('Student details updated successfully!', 'success')
            return redirect(url_for('routes.view_student', student_id=student_id))
        except Exception as e:
            flash(f'Error updating student: {str(e)}', 'danger')
        finally:
            conn.close()

    # Get departments and pre-fill form with current student data
    departments = conn.execute("SELECT id, name FROM departments").fetchall()
    conn.close()

    return render_template('admin/edit_student.html', student=student, departments=departments)

@routes.route('/admin/edit_department/<int:dept_id>/', methods=['GET', 'POST'])
def edit_department(dept_id):
    conn = get_db_connection()
    
    # Get department info
    department = conn.execute('SELECT * FROM departments WHERE id = ?', (dept_id,)).fetchone()
    if department is None:
        flash('Department not found.', 'danger')
        return redirect(url_for('routes.manage_departments'))

    # Get faculty list for HOD dropdown
    faculty_list = conn.execute('SELECT id, first_name || " " || last_name AS full_name FROM faculty').fetchall()

    if request.method == 'POST':
        code = request.form['code']
        name = request.form['name']
        submitted_hod_id = request.form.get('hod_id')  # May be empty string
        new_hod_id = int(submitted_hod_id) if submitted_hod_id else None

        contact_email = request.form['contact_email']
        contact_number = request.form['contact_number']
        vision = request.form['vision']
        mission = request.form['mission']
        peo = request.form['peo']
        pso = request.form['pso']

        old_hod_id = department['hod_id']

        # Update department info
        conn.execute('''
            UPDATE departments
            SET code = ?, name = ?, hod_id = ?, contact_email = ?, contact_number = ?,
                vision = ?, mission = ?, peo = ?, pso = ?
            WHERE id = ?
        ''', (code, name, new_hod_id, contact_email, contact_number, vision, mission, peo, pso, dept_id))

        # Handle HOD change
        if old_hod_id != new_hod_id:
            # End previous HOD's term if one exists
            conn.execute('''
                UPDATE department_hod_history
                SET end_date = DATE('now'), updated_at = CURRENT_TIMESTAMP
                WHERE department_id = ? AND end_date IS NULL
            ''', (dept_id,))

            # Start new HOD's term if a new one is assigned
            if new_hod_id is not None:
                conn.execute('''
                    INSERT INTO department_hod_history (department_id, faculty_id, start_date)
                    VALUES (?, ?, DATE('now'))
                ''', (dept_id, new_hod_id))

        conn.commit()
        conn.close()
        flash('Department updated successfully!', 'success')
        return redirect(url_for('routes.manage_departments'))

    conn.close()
    return render_template('admin/edit_department.html', department=department, faculty_list=faculty_list)

@routes.route('/admin/view_department/<int:dept_id>/')
def view_department(dept_id):
    conn = get_db_connection()

    department = conn.execute('SELECT * FROM departments WHERE id = ?', (dept_id,)).fetchone()
    if department is None:
        flash('Department not found.', 'danger')
        return redirect(url_for('routes.manage_departments'))

    hod_name = None
    if department['hod_id']:
        hod = conn.execute('SELECT first_name, last_name FROM faculty WHERE id = ?', (department['hod_id'],)).fetchone()
        if hod:
            hod_name = f"{hod['first_name']} {hod['last_name']}"

    conn.close()
    return render_template('admin/view_department.html', department=department, hod_name=hod_name)

@routes.route('/admin/add_faculty', methods=['GET', 'POST'])
def add_faculty():
    conn = get_db_connection()

    if request.method == 'POST':
        # Get form data
        data = {
            'employee_id': request.form['employee_id'],
            'first_name': request.form['first_name'],
            'middle_name': request.form.get('middle_name'),
            'last_name': request.form['last_name'],
            'gender': request.form.get('gender'),
            'dob': request.form.get('dob'),
            'photo': request.form.get('photo'),

            'email': request.form['email'],
            'mobile': request.form.get('mobile'),
            'address': request.form.get('address'),

            'emergency_contact_name': request.form.get('emergency_contact_name'),
            'emergency_contact_relation': request.form.get('emergency_contact_relation'),
            'emergency_contact_number': request.form.get('emergency_contact_number'),

            'designation': request.form['designation'],
            'department_id': request.form['department_id'],
            'date_of_joining': request.form.get('date_of_joining'),
            'employment_status': request.form.get('employment_status', 'Active'),

            'qualification': request.form.get('qualification'),
            'specialization': request.form.get('specialization'),
            'experience_years': request.form.get('experience_years'),

            'aadhar_no': request.form.get('aadhar_no'),
            'pan_no': request.form.get('pan_no'),
        }

        try:
            conn.execute("""
                INSERT INTO faculty (
                    employee_id, first_name, middle_name, last_name, gender, dob, photo,
                    email, mobile, address,
                    emergency_contact_name, emergency_contact_relation, emergency_contact_number,
                    designation, department_id, date_of_joining, employment_status,
                    qualification, specialization, experience_years,
                    aadhar_no, pan_no, created_at, updated_at
                ) VALUES (
                    :employee_id, :first_name, :middle_name, :last_name, :gender, :dob, :photo,
                    :email, :mobile, :address,
                    :emergency_contact_name, :emergency_contact_relation, :emergency_contact_number,
                    :designation, :department_id, :date_of_joining, :employment_status,
                    :qualification, :specialization, :experience_years,
                    :aadhar_no, :pan_no, :created_at, :updated_at
                )
            """, {
                **data,
                'created_at': datetime.now().isoformat(),
                'updated_at': datetime.now().isoformat()
            })
            conn.commit()
            flash('Faculty member added successfully.', 'success')
            return redirect(url_for('routes.manage_faculty'))  # adjust as needed

        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')
            return redirect(url_for('routes.add_faculty'))

    # If GET, render the form
    departments = conn.execute("SELECT id, name FROM departments").fetchall()
    conn.close()
    return render_template('admin/add_faculty.html', departments=departments)

@routes.route('/admin/view_faculty/<int:faculty_id>')
def view_faculty(faculty_id):
    conn = get_db_connection()
    faculty = conn.execute("""
        SELECT f.*, d.name AS department_name
        FROM faculty f
        JOIN departments d ON f.department_id = d.id
        WHERE f.id = ?
    """, (faculty_id,)).fetchone()
    conn.close()

    if faculty is None:
        flash('Faculty not found.', 'danger')
        return redirect(url_for('routes.manage_faculty'))

    return render_template('admin/view_faculty.html', faculty=faculty)

@routes.route('/admin/update_faculty/<int:faculty_id>', methods=['POST'])
def update_faculty(faculty_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    # Get form data
    first_name = request.form['first_name']
    middle_name = request.form.get('middle_name', '')
    last_name = request.form['last_name']
    dob = request.form.get('dob')
    gender = request.form.get('gender')
    email = request.form['email']
    mobile = request.form.get('mobile')
    address = request.form.get('address')
    emergency_contact_name = request.form.get('emergency_contact_name')
    emergency_contact_relation = request.form.get('emergency_contact_relation')
    emergency_contact_number = request.form.get('emergency_contact_number')
    employee_id = request.form['employee_id']  # assumed read-only
    designation = request.form['designation']
    department_id = request.form.get('department_id')
    date_of_joining = request.form.get('date_of_joining')
    employment_status = request.form.get('employment_status')
    qualification = request.form.get('qualification')
    specialization = request.form.get('specialization')
    experience_years = request.form.get('experience_years')
    aadhar_no = request.form.get('aadhar_no')
    pan_no = request.form.get('pan_no')
    photo = request.form.get('photo')  # Just the path, no file upload

    # SQL UPDATE query
    update_query = """
        UPDATE faculty SET
            first_name = ?, middle_name = ?, last_name = ?, dob = ?, gender = ?,
            email = ?, mobile = ?, address = ?,
            emergency_contact_name = ?, emergency_contact_relation = ?, emergency_contact_number = ?,
            designation = ?, department_id = ?, date_of_joining = ?, employment_status = ?,
            qualification = ?, specialization = ?, experience_years = ?, aadhar_no = ?, pan_no = ?, photo = ?
        WHERE id = ?
    """

    values = (
        first_name, middle_name, last_name, dob, gender,
        email, mobile, address,
        emergency_contact_name, emergency_contact_relation, emergency_contact_number,
        designation, department_id, date_of_joining, employment_status,
        qualification, specialization, experience_years, aadhar_no, pan_no, photo,
        faculty_id
    )

    cursor.execute(update_query, values)
    conn.commit()
    conn.close()

    flash('Faculty details updated successfully!', 'success')
    return redirect(url_for('routes.manage_faculty'))

@routes.route('/admin/add_non_teaching_staff/', methods=['GET', 'POST'])
def add_non_teaching_staff():
    conn = get_db_connection()
    if request.method == 'POST':
        data = {
            'employee_id': request.form['employee_id'],
            'first_name': request.form['first_name'],
            'middle_name': request.form['middle_name'],
            'last_name': request.form['last_name'],
            'gender': request.form['gender'],
            'dob': request.form['dob'],
            'email': request.form['email'],
            'mobile_number': request.form['mobile_number'],
            'address': request.form['address'],
            'designation': request.form['designation'],
            'qualification': request.form['qualification'],
            'emergency_contact_name': request.form['emergency_contact_name'],
            'emergency_contact_relation': request.form['emergency_contact_relation'],
            'emergency_contact_number': request.form['emergency_contact_number'],
            'department_id': request.form['department_id'],
            'manager_id': request.form.get('manager_id') or None,
            'date_of_joining': request.form['date_of_joining'],
            'status': request.form['employment_status'],
            'employment_type': request.form['employment_type'],
            'proof': request.form['proof'],
            'photo': request.form['photo']
        }

        conn.execute('''
            INSERT INTO non_teaching_staff (
                employee_id, first_name, middle_name, last_name, gender, dob,
                email, mobile_number, address, designation, qualification,
                emergency_contact_name, emergency_contact_relation, emergency_contact_number,
                department_id, manager_id, date_of_joining, status, employment_type,
                proof, photo
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', tuple(data.values()))

        conn.commit()
        flash('Non-teaching staff added successfully.', 'success')
        return redirect(url_for('routes.manage_non_teaching_staff'))

    departments = conn.execute('SELECT id, name FROM departments').fetchall()
    managers = conn.execute('SELECT id, first_name, last_name FROM non_teaching_staff').fetchall()
    conn.close()
    return render_template('admin/add_non_teaching_staff.html', departments=departments, managers=managers)

@routes.route('/admin/edit_non-teaching-staff/<int:staff_id>', methods=['GET', 'POST'])
def edit_non_teaching_staff(staff_id):
    conn = get_db_connection()
    
    # Get staff details
    staff = conn.execute('SELECT * FROM non_teaching_staff WHERE id = ?', (staff_id,)).fetchone()
    if staff is None:
        flash('Non-Teaching Staff not found.', 'danger')
        return redirect(url_for('routes.manage_non_teaching_staff'))

    # Get departments and managers for the dropdowns
    departments = conn.execute('SELECT id, name FROM departments').fetchall()
    managers = conn.execute('SELECT id, first_name, last_name FROM non_teaching_staff WHERE id != ?', (staff_id,)).fetchall()

    if request.method == 'POST':
        # Collect form data
        employee_id = request.form['employee_id']
        first_name = request.form['first_name']
        middle_name = request.form['middle_name']
        last_name = request.form['last_name']
        gender = request.form['gender']
        dob = request.form['dob']
        email = request.form['email']
        mobile_number = request.form['mobile_number']
        address = request.form['address']
        designation = request.form['designation']
        qualification = request.form['qualification']
        emergency_contact_name = request.form['emergency_contact_name']
        emergency_contact_relation = request.form['emergency_contact_relation']
        emergency_contact_number = request.form['emergency_contact_number']
        department_id = request.form['department_id']
        manager_id = request.form.get('manager_id') or None
        date_of_joining = request.form['date_of_joining']
        status = request.form['employment_status']
        employment_type = request.form['employment_type']
        proof = request.form['proof']
        photo = request.form['photo']

        # Update staff in database
        conn.execute('''
            UPDATE non_teaching_staff
            SET employee_id = ?, first_name = ?, middle_name = ?, last_name = ?, gender = ?, dob = ?, email = ?, mobile_number = ?, 
                address = ?, designation = ?, qualification = ?, emergency_contact_name = ?, emergency_contact_relation = ?, 
                emergency_contact_number = ?, department_id = ?, manager_id = ?, date_of_joining = ?, status = ?, 
                employment_type = ?, proof = ?, photo = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (employee_id, first_name, middle_name, last_name, gender, dob, email, mobile_number, address, designation, 
              qualification, emergency_contact_name, emergency_contact_relation, emergency_contact_number, department_id, 
              manager_id, date_of_joining, status, employment_type, proof, photo, staff_id))
        
        conn.commit()
        conn.close()

        flash('Non-Teaching Staff updated successfully!', 'success')
        return redirect(url_for('routes.manage_non_teaching_staff'))

    conn.close()
    return render_template('admin/edit_non_teaching_staff.html', staff=staff, departments=departments, managers=managers)

@routes.route('/admin/view_non_teaching_staff/<int:staff_id>')
def view_non_teaching_staff(staff_id):
    conn = get_db_connection()
    staff = conn.execute('SELECT * FROM non_teaching_staff WHERE id = ?', (staff_id,)).fetchone()

    if not staff:
        flash('Staff member not found.', 'danger')
        return redirect(url_for('routes.manage_non_teaching_staff'))

    department = conn.execute('SELECT name FROM departments WHERE id = ?', (staff['department_id'],)).fetchone()
    manager = conn.execute('SELECT first_name, last_name FROM non_teaching_staff WHERE id = ?', (staff['manager_id'],)).fetchone() if staff['manager_id'] else None
    conn.close()

    return render_template(
        'admin/view_non_teaching_staff.html',
        staff=staff,
        department_name=department['name'] if department else 'N/A',
        manager_name=f"{manager['first_name']} {manager['last_name']}" if manager else None
    )































#the below stuff is not needed, the ones that are needed are pushed above this comment

# @routes.route('/admin/login', methods=['GET', 'POST'])
# def admin_login():
#     if request.method == 'POST':
#         username = request.form['username']
#         password = request.form['password'].encode('utf-8')

#         conn = get_db_connection()
#         admin = conn.execute('SELECT * FROM admin_login_credentials WHERE username = ?', (username,)).fetchone()
#         conn.close()

#         if admin and bcrypt.checkpw(password, admin['password_hash']):
#             session['admin_id'] = admin['id']
#             session['admin_username'] = username
#             log_admin_history()
#             flash('Login successful', 'success')
#             return redirect(url_for('routes.admin_dashboard'))
#         else:
#             flash('Invalid username or password', 'danger')

#     return render_template('login/admin_login.html')

def log_admin_history():
    # Get IP address of client
    ip_address = request.remote_addr

    # Fetch the latest login to get last login timestamp
    conn = get_db_connection()
    latest_login = conn.execute(
        'SELECT login_timestamp FROM admin_login_history WHERE admin_id = ? ORDER BY login_timestamp DESC LIMIT 1',
        (session['admin_id'],)
    ).fetchone()

    last_login_ts = latest_login['login_timestamp'] if latest_login else None
    session["admin_last_login_ts"] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    session["admin_ip"] = ip_address

    # Insert new login record
    conn.execute('''
        INSERT INTO admin_login_history (admin_id, ip_address, last_login_timestamp)
        VALUES (?, ?, ?)
    ''', (session['admin_id'], ip_address, last_login_ts))

    conn.commit()
    conn.close()

# @routes.route('/admin/dashboard')
# def admin_dashboard():
#     if 'admin_id' not in session:
#         flash('Please log in first.', 'warning')
#         return redirect(url_for('routes.admin_login'))
#     # Example: You can later fetch stats from the database
#     return render_template('admin/dashboard.html')

# @routes.route('/admin/logout')
# def admin_logout():
#     session.clear()
#     flash('You have been successfully logged out.','info')
#     return redirect(url_for('routes.admin_login'))

# @routes.route('/admin/manage_students')
# def manage_students():
#     if 'admin_id' not in session:
#         flash('Please log in first.','warning')
#         return redirect(url_for('routes.admin_login'))
#     conn = get_db_connection()
#     students = conn.execute('''
#         SELECT s.*, d.name as department_name 
#         FROM students s 
#         JOIN departments d ON s.department_id = d.id
#     ''').fetchall()
#     conn.close()
#     return render_template('admin/manage_students.html', students=students)

#have to check the working of add_student in forms using test inputs because not verified
# @routes.route('/admin/add_student', methods=['GET','POST'])
# def add_student():
#     if 'admin_id' not in session:
#         flash('Please log in first.', 'warning')
#         return redirect(url_for('routes.admin_login'))
#     if request.method == 'POST':
#         data = {
#             # Personal Info
#             "first_name": request.form.get('first_name'),
#             "middle_name": request.form.get('middle_name'),
#             "last_name": request.form.get('last_name'),
#             "date_of_birth": request.form.get('date_of_birth'),
#             "gender": request.form.get('gender'),
#             "blood_group": request.form.get('blood_group'),
#             "photo": request.form.get('photo'),

#             # Mailing Info
#             "address_building": request.form.get('address_building'),
#             "address_street": request.form.get('address_street'),
#             "address_landmark": request.form.get('address_landmark'),
#             "address_city": request.form.get('address_city'),
#             "address_district": request.form.get('address_district'),
#             "address_state": request.form.get('address_state'),
#             "mobile_number": request.form.get('mobile_number'),
#             "landline_number": request.form.get('landline_number'),
#             "email_id": request.form.get('email_id'),

#             # Parent Info
#             "father_name": request.form.get('father_name'),
#             "father_occupation": request.form.get('father_occupation'),
#             "father_contact": request.form.get('father_contact'),
#             "father_email": request.form.get('father_email'),
#             "mother_name": request.form.get('mother_name'),
#             "mother_occupation": request.form.get('mother_occupation'),
#             "mother_contact": request.form.get('mother_contact'),
#             "mother_email": request.form.get('mother_email'),

#             # Academic Background
#             "previous_board": request.form.get('previous_board'),
#             "previous_percentage": request.form.get('previous_percentage'),
#             "previous_attempts": request.form.get('previous_attempts'),
#             "entrance_exam_score": request.form.get('entrance_exam_score'),

#             # Proofs
#             "aadhar_number": request.form.get('aadhar_number'),
#             "qualification_documents": request.form.get('qualification_documents'),

#             # Admission Info
#             "admission_year": request.form.get('admission_year'),
#             "current_year": request.form.get('current_year'),
#             "current_semester": request.form.get('current_semester'),
#             "status": request.form.get('status'),

#             # University/College
#             "university_prn": request.form.get('university_prn'),
#             "abcapaar_id": request.form.get('abc_id'),
#             "college_prn": request.form.get('college_prn'),
#             "department": request.form.get('department'),  # We resolve this to department_id below
#         }

#         # Resolve department name to department_id
#         conn = get_db_connection()
#         cursor = conn.cursor()
#         cursor.execute("SELECT id FROM departments WHERE name = ?", (data["department"],))
#         dept_row = cursor.fetchone()
#         if not dept_row:
#             conn.close()
#             return "Department not found", 400
#         data["department_id"] = dept_row[0]
#         del data["department"]

#         # Insert student
#         cursor.execute("""
#             INSERT INTO students (
#                 first_name, middle_name, last_name, date_of_birth, gender, blood_group, photo,
#                 address_building, address_street, address_landmark, address_city, address_district, address_state,
#                 mobile_number, landline_number, email_id,
#                 father_name, father_occupation, father_contact, father_email,
#                 mother_name, mother_occupation, mother_contact, mother_email,
#                 previous_board, previous_percentage, previous_attempts, entrance_exam_score,
#                 aadhar_number, qualification_documents,
#                 admission_year, current_year, current_semester, status,
#                 university_prn, abcapaar_id, college_prn, department_id
#             ) VALUES (
#                 :first_name, :middle_name, :last_name, :date_of_birth, :gender, :blood_group, :photo,
#                 :address_building, :address_street, :address_landmark, :address_city, :address_district, :address_state,
#                 :mobile_number, :landline_number, :email_id,
#                 :father_name, :father_occupation, :father_contact, :father_email,
#                 :mother_name, :mother_occupation, :mother_contact, :mother_email,
#                 :previous_board, :previous_percentage, :previous_attempts, :entrance_exam_score,
#                 :aadhar_number, :qualification_documents,
#                 :admission_year, :current_year, :current_semester, :status,
#                 :university_prn, :abcapaar_id, :college_prn, :department_id
#             )
#         """, data)

#         conn.commit()
#         conn.close()
#         return redirect(url_for('students.add_student'))  # Redirect to same page or change to student list

#     return render_template('admin/add_student.html')

# @routes.route('/admin/edit_student/<int:student_id>', methods=['GET', 'POST'])
# def edit_student(student_id):
#     if 'admin_id' not in session:
#         flash('Please log in first.', 'warning')
#         return redirect(url_for('routes.admin_login'))
#     conn = get_db_connection()
#     student = conn.execute('SELECT * FROM students WHERE id = ?', (student_id,)).fetchone()
#     if student is None:
#         flash('Student not found', 'danger')
#         return redirect(url_for('routes.manage_students'))

#     if request.method == 'POST':
#         # Get the form data
#         data = {
#             'first_name': request.form['first_name'],
#             'middle_name': request.form.get('middle_name', ''),
#             'last_name': request.form['last_name'],
#             'date_of_birth': request.form['date_of_birth'],
#             'gender': request.form['gender'],
#             'blood_group': request.form.get('blood_group', ''),
#             'photo': request.form.get('photo', student['photo']),  # Optional, if photo is not updated

#             'address_building': request.form.get('address_building', ''),
#             'address_street': request.form.get('address_street', ''),
#             'address_landmark': request.form.get('address_landmark', ''),
#             'address_city': request.form.get('address_city', ''),
#             'address_district': request.form.get('address_district', ''),
#             'address_state': request.form.get('address_state', ''),
#             'mobile_number': request.form['mobile_number'],
#             'landline_number': request.form.get('landline_number', ''),
#             'email_id': request.form['email_id'],

#             'father_name': request.form.get('father_name', ''),
#             'father_occupation': request.form.get('father_occupation', ''),
#             'father_contact': request.form.get('father_contact', ''),
#             'father_email': request.form.get('father_email', ''),
#             'mother_name': request.form.get('mother_name', ''),
#             'mother_occupation': request.form.get('mother_occupation', ''),
#             'mother_contact': request.form.get('mother_contact', ''),
#             'mother_email': request.form.get('mother_email', ''),

#             'previous_board': request.form.get('previous_board', ''),
#             'previous_percentage': request.form.get('previous_percentage', ''),
#             'previous_attempts': request.form.get('previous_attempts', ''),
#             'entrance_exam_score': request.form.get('entrance_exam_score', ''),

#             'aadhar_number': request.form['aadhar_number'],
#             'qualification_documents': request.form.get('qualification_documents', ''),

#             'admission_year': request.form['admission_year'],
#             'current_year': request.form['current_year'],
#             'current_semester': request.form['current_semester'],
#             'status': request.form['status'],

#             'university_prn': request.form['university_prn'],
#             'abcapaar_id': request.form.get('abcapaar_id', ''),

#             'college_prn': request.form['college_prn'],
#             'department_id': request.form['department_id'],
#         }

#         try:
#             # Update student record
#             conn.execute("""
#                 UPDATE students SET
#                     first_name = ?, middle_name = ?, last_name = ?,
#                     date_of_birth = ?, gender = ?, blood_group = ?, photo = ?,
#                     address_building = ?, address_street = ?, address_landmark = ?, address_city = ?,
#                     address_district = ?, address_state = ?, mobile_number = ?, landline_number = ?, email_id = ?,
#                     father_name = ?, father_occupation = ?, father_contact = ?, father_email = ?,
#                     mother_name = ?, mother_occupation = ?, mother_contact = ?, mother_email = ?,
#                     previous_board = ?, previous_percentage = ?, previous_attempts = ?, entrance_exam_score = ?,
#                     aadhar_number = ?, qualification_documents = ?, admission_year = ?, current_year = ?, current_semester = ?,
#                     status = ?, university_prn = ?, abcapaar_id = ?, college_prn = ?, department_id = ?
#                 WHERE id = ?
#             """, (
#                 data['first_name'], data['middle_name'], data['last_name'], data['date_of_birth'], data['gender'],
#                 data['blood_group'], data['photo'], data['address_building'], data['address_street'],
#                 data['address_landmark'], data['address_city'], data['address_district'], data['address_state'],
#                 data['mobile_number'], data['landline_number'], data['email_id'], data['father_name'],
#                 data['father_occupation'], data['father_contact'], data['father_email'], data['mother_name'],
#                 data['mother_occupation'], data['mother_contact'], data['mother_email'], data['previous_board'],
#                 data['previous_percentage'], data['previous_attempts'], data['entrance_exam_score'], data['aadhar_number'],
#                 data['qualification_documents'], data['admission_year'], data['current_year'], data['current_semester'],
#                 data['status'], data['university_prn'], data['abcapaar_id'], data['college_prn'], data['department_id'],
#                 student_id
#             ))
#             conn.commit()
#             flash('Student details updated successfully!', 'success')
#             return redirect(url_for('routes.view_student', student_id=student_id))
#         except Exception as e:
#             flash(f'Error updating student: {str(e)}', 'danger')
#         finally:
#             conn.close()

#     # Get departments and pre-fill form with current student data
#     departments = conn.execute("SELECT id, name FROM departments").fetchall()
#     conn.close()

#     return render_template('admin/edit_student.html', student=student, departments=departments)


# @routes.route('/admin/view_student/<int:student_id>', methods=['GET'])
# def view_student(student_id):
#     if 'admin_id' not in session:
#         flash('Please log in first.', 'warning')
#         return redirect(url_for('routes.admin_login'))
#     conn = get_db_connection()
#     student = conn.execute("""
#         SELECT s.id, s.first_name, s.middle_name, s.last_name, s.date_of_birth, s.gender, s.blood_group, s.photo,
#                s.address_building, s.address_street, s.address_landmark, s.address_city, s.address_district, s.address_state,
#                s.mobile_number, s.landline_number, s.email_id, s.father_name, s.father_occupation, s.father_contact, s.father_email,
#                s.mother_name, s.mother_occupation, s.mother_contact, s.mother_email, s.previous_board, s.previous_percentage,
#                s.previous_attempts, s.entrance_exam_score, s.aadhar_number, s.qualification_documents, s.admission_year,
#                s.current_year, s.current_semester, s.status, s.university_prn, s.abcapaar_id, s.college_prn, d.name AS department_name
#         FROM students s
#         JOIN departments d ON s.department_id = d.id
#         WHERE s.id = ?
#     """, (student_id,)).fetchone()

#     if student is None:
#         flash("Student not found", "danger")
#         return redirect(url_for('routes.manage_students'))

#     conn.close()
#     return render_template('admin/view_student.html', student=student)

# @routes.route('/admin/departments')
# def manage_departments():
#     if 'admin_id' not in session:
#         flash('Please log in first.', 'warning')
#         return redirect(url_for('routes.admin_login'))
#     db = get_db_connection()
#     departments = db.execute('''
#         SELECT d.*, f.first_name || ' ' || f.last_name AS hod_name
#         FROM departments d
#         LEFT JOIN faculty f ON d.hod_id = f.id
#         ORDER BY d.name ASC
#     ''').fetchall()
#     return render_template('admin/manage_departments.html', departments=departments)

# @routes.route('/admin/add_department', methods=['GET', 'POST'])
# def add_department():
#     if 'admin_id' not in session:
#         flash('Please log in first.', 'warning')
#         return redirect(url_for('routes.admin_login'))
#     db = get_db_connection()

#     if request.method == 'POST':
#         code = request.form['code']
#         name = request.form['name']
#         hod_id = request.form.get('hod_id') or None
#         contact_email = request.form['contact_email']
#         contact_number = request.form['contact_number']

#         try:
#             # Insert into departments table
#             db.execute('''
#                 INSERT INTO departments (code, name, hod_id, contact_email, contact_number)
#                 VALUES (?, ?, ?, ?, ?)
#             ''', (code, name, hod_id, contact_email, contact_number))
#             db.commit()

#             # Get the department ID of the newly inserted department
#             department_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]

#             # Insert into department_hod_history if HOD is provided
#             if hod_id:
#                 db.execute('''
#                     INSERT INTO department_hod_history (department_id, faculty_id, start_date)
#                     VALUES (?, ?, DATE('now'))
#                 ''', (department_id, hod_id))
#                 db.commit()

#             flash('Department added successfully!', 'success')
#             return redirect(url_for('routes.manage_departments'))

#         except Exception as e:
#             flash(f'Error adding department: {e}', 'danger')

#     # Fetch all faculty to show as HOD options
#     faculty_list = db.execute('SELECT id, first_name || " " || last_name AS full_name FROM faculty ORDER BY first_name').fetchall()
#     return render_template('admin/add_department.html', faculty_list=faculty_list)

# @routes.route('/admin/edit_department/<int:dept_id>', methods=['GET', 'POST'])
# def edit_department(dept_id):
#     if 'admin_id' not in session:
#         flash('Please log in first.', 'warning')
#         return redirect(url_for('routes.admin_login'))
#     db = get_db_connection()

#     # Fetch department
#     department = db.execute(
#         'SELECT * FROM departments WHERE id = ?', (dept_id,)
#     ).fetchone()

#     if not department:
#         flash("Department not found.", "danger")
#         return redirect(url_for('routes.manage_departments'))

#     # Fetch faculties for HOD dropdown
#     faculties = db.execute(
#         'SELECT id, first_name, last_name FROM faculty ORDER BY first_name ASC'
#     ).fetchall()

#     if request.method == 'POST':
#         code = request.form['code'].strip()
#         name = request.form['name'].strip()
#         contact_email = request.form['contact_email'].strip()
#         contact_number = request.form['contact_number'].strip()
#         hod_id = request.form['hod_id'].strip()
#         hod_id = int(hod_id) if hod_id else None

#         # Detect HOD change
#         previous_hod_id = department['hod_id']
#         hod_changed = hod_id != previous_hod_id

#         # Update the department
#         db.execute('''
#             UPDATE departments SET
#                 code = ?, name = ?, contact_email = ?, contact_number = ?,
#                 hod_id = ?, updated_at = CURRENT_TIMESTAMP
#             WHERE id = ?
#         ''', (code, name, contact_email, contact_number, hod_id, dept_id))

#         # If HOD changed, update department_hod_history
#         if hod_changed:
#             # End previous HOD's term
#             if previous_hod_id:
#                 db.execute('''
#                     UPDATE department_hod_history
#                     SET end_date = ?
#                     WHERE department_id = ? AND faculty_id = ? AND end_date IS NULL
#                 ''', (datetime.now().strftime('%Y-%m-%d'), dept_id, previous_hod_id))

#             # Add new HOD entry
#             if hod_id:
#                 db.execute('''
#                     INSERT INTO department_hod_history (department_id, faculty_id, start_date)
#                     VALUES (?, ?, ?)
#                 ''', (dept_id, hod_id, datetime.now().strftime('%Y-%m-%d')))

#         db.commit()
#         flash('Department updated successfully.', 'success')
#         return redirect(url_for('routes.manage_departments'))

#     return render_template('admin/edit_department.html', department=department, faculties=faculties)

@routes.route('/admin/manage_schemes')
def manage_schemes():
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))
    db = get_db_connection()
    schemes = db.execute('''
        SELECT id, name, start_year, end_year, status
        FROM schemes
        ORDER BY name ASC
    ''').fetchall()

    return render_template('admin/manage_schemes.html', schemes=schemes)

@routes.route('/admin/add_scheme', methods=['GET', 'POST'])
def add_scheme():
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))
    db = get_db_connection()

    if request.method == 'POST':
        name = request.form['name']
        start_year = request.form['start_year']
        end_year = request.form.get('end_year', None)
        status = request.form['status']
        notes = request.form.get('notes', '')

        # Insert the new scheme into the database
        db.execute('''
            INSERT INTO schemes (name, start_year, end_year, status, notes)
            VALUES (?, ?, ?, ?, ?)
        ''', (name, start_year, end_year, status, notes))

        db.commit()
        return redirect(url_for('routes.manage_schemes'))  # Redirect back to the scheme management page

    return render_template('admin/add_scheme.html')


@routes.route('/admin/edit_faculty/<int:faculty_id>', methods=['GET', 'POST'])
def edit_faculty(faculty_id):
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))
    db = get_db_connection()

    # Fetch the faculty record
    faculty = db.execute('''
        SELECT * FROM faculty WHERE id = ?
    ''', (faculty_id,)).fetchone()

    if not faculty:
        return redirect(url_for('routes.manage_faculty'))

    # Handle the POST request to update faculty details
    if request.method == 'POST':
        employee_id = request.form['employee_id']
        first_name = request.form['first_name']
        middle_name = request.form['middle_name']
        last_name = request.form['last_name']
        gender = request.form['gender']
        dob = request.form['dob']
        photo = request.form['photo']
        email = request.form['email']
        mobile = request.form['mobile']
        address = request.form['address']
        designation = request.form['designation']
        department_id = request.form['department_id']
        date_of_joining = request.form['date_of_joining']
        employment_status = request.form['employment_status']
        qualification = request.form['qualification']
        specialization = request.form['specialization']
        experience_years = request.form['experience_years']
        aadhar_no = request.form['aadhar_no']
        pan_no = request.form['pan_no']

        # Update the faculty information in the database
        db.execute('''
            UPDATE faculty SET employee_id = ?, first_name = ?, middle_name = ?, last_name = ?, gender = ?, dob = ?, photo = ?, 
            email = ?, mobile = ?, address = ?, designation = ?, department_id = ?, date_of_joining = ?, employment_status = ?, 
            qualification = ?, specialization = ?, experience_years = ?, aadhar_no = ?, pan_no = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (employee_id, first_name, middle_name, last_name, gender, dob, photo, email, mobile, address, designation, department_id,
              date_of_joining, employment_status, qualification, specialization, experience_years, aadhar_no, pan_no, faculty_id))

        db.commit()

        # Redirect to the updated faculty profile
        return redirect(url_for('routes.view_faculty', faculty_id=faculty_id))

    # If GET request, fetch all departments for the dropdown
    departments = db.execute('SELECT id, name FROM departments').fetchall()

    # Return the edit faculty page with faculty details and departments
    return render_template('admin/edit_faculty.html', faculty=faculty, departments=departments)


@routes.route('/admin/manage_accounts', methods=['GET'])
def manage_accounts():
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))

    db = get_db_connection()

    # Updated: Combine first_name, middle_name, last_name
    admin_accounts = db.execute('''
        SELECT al.id, 
               ad.first_name || ' ' || IFNULL(ad.middle_name || ' ', '') || ad.last_name AS admin_name, 
               al.username, 
               al.is_active, 
               al.created_at, 
               al.updated_at
        FROM admin_login_credentials al
        JOIN admin ad ON al.admin_id = ad.id
    ''').fetchall()

    non_teaching_accounts = db.execute('''
        SELECT nt.first_name || ' ' || IFNULL(nt.middle_name || ' ', '') || nt.last_name AS non_teaching_name, 
               ntlc.username, 
               ntlc.is_active, 
               ntlc.created_at, 
               ntlc.updated_at
        FROM non_teaching_login_credentials ntlc
        JOIN non_teaching_staff nt ON ntlc.non_teaching_id = nt.id
    ''').fetchall()

    faculty_accounts = db.execute('''
        SELECT f.id, f.first_name || ' ' || f.last_name AS faculty_name, (SELECT name from departments where id = f.department_id) AS department_name, 
               flc.username, 
               flc.is_active, 
               flc.created_at, 
               flc.updated_at
        FROM faculty_login_credentials flc
        JOIN faculty f ON flc.faculty_id = f.id
    ''').fetchall()

    student_accounts = db.execute('''
        SELECT s.id, s.first_name || ' ' || s.last_name AS student_name, s.college_prn as cprn, (SELECT name from departments where id = s.department_id) AS department_name,
               slc.username, 
               slc.is_active, 
               slc.created_at, 
               slc.updated_at
        FROM student_login_credentials slc
        JOIN students s ON slc.student_id = s.id
    ''').fetchall()

    return render_template('admin/manage_accounts.html', 
                           admin_accounts=admin_accounts, 
                           non_teaching_accounts=non_teaching_accounts, 
                           faculty_accounts=faculty_accounts, 
                           student_accounts=student_accounts)



# Edit login credentials for a specific account (Activate/Deactivate, Change Username, etc.)
@routes.route('/edit_account/<account_type>/<int:account_id>', methods=['GET', 'POST'])
def edit_account(account_type, account_id):
    table_map = {
        'admin': {
            'table': 'admin_login_credentials',
            'fk': 'admin_id'
        },
        'faculty': {
            'table': 'faculty_login_credentials',
            'fk': 'faculty_id'
        },
        'non_teaching': {
            'table': 'non_teaching_login_credentials',
            'fk': 'non_teaching_id'
        },
        'student': {
            'table': 'student_login_credentials',
            'fk': 'student_id'
        }
    }

    if account_type not in table_map:
        flash("Invalid account type.", "danger")
        return redirect(url_for('routes.manage_accounts'))

    config = table_map[account_type]
    table_name = config['table']
    fk_column = config['fk']

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        fk_id = request.form.get(fk_column)
        username = request.form.get('username')
        is_active = 1 if request.form.get('is_active') == 'on' else 0
        created_at = request.form.get('created_at')
        password = request.form.get('password')

        updated_at = datetime.now()

        if password:
            password_hash = bcrypt.hashpw(password.encode('utf-8'),bcrypt.gensalt())
            cursor.execute(f"""
                UPDATE {table_name}
                SET {fk_column} = ?, username = ?, password_hash = ?, is_active = ?, created_at = ?, updated_at = ?
                WHERE id = ?
            """, (fk_id, username, password_hash, is_active, created_at, updated_at, account_id))
        else:
            cursor.execute(f"""
                UPDATE {table_name}
                SET {fk_column} = ?, username = ?, is_active = ?, created_at = ?, updated_at = ?
                WHERE id = ?
            """, (fk_id, username, is_active, created_at, updated_at, account_id))

        conn.commit()
        conn.close()
        flash("Account updated successfully!", "success")
        return redirect(url_for('routes.manage_accounts'))

    cursor.execute(f"SELECT * FROM {table_name} WHERE id = ?", (account_id,))
    account = cursor.fetchone()
    conn.close()

    if not account:
        flash("Account not found.", "danger")
        return redirect(url_for('routes.manage_accounts'))

    return render_template("admin/edit_account.html", account=account, account_type=account_type, fk_column=fk_column)

@routes.route('/add_account/<account_type>', methods=['GET', 'POST'])
def add_account(account_type):
    conn = get_db_connection()

    table_map = {
        'admin': ('admin', 'admin_login_credentials', 'admin_id'),
        'faculty': ('faculty', 'faculty_login_credentials', 'faculty_id'),
        'non_teaching': ('non_teaching_staff', 'non_teaching_login_credentials', 'non_teaching_id'),
        'student': ('students', 'student_login_credentials', 'student_id'),
    }

    if account_type not in table_map:
        return redirect(url_for('manage_accounts'))

    user_table, credential_table, user_fk = table_map[account_type]

    if request.method == 'POST':
        user_id = request.form['user_id']
        username = request.form['username']
        password = request.form['password']
        is_active = request.form['is_active']

        password_hash = bcrypt(password.encode('utf-8'),bcrypt.gensalt())
        now = datetime.now()

        conn.execute(f"""
            INSERT INTO {credential_table} ({user_fk}, username, password_hash, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, username, password_hash, is_active, now, now))
        conn.commit()
        conn.close()

        return redirect(url_for('routes.manage_accounts'))

    # GET: Fetch users to populate dropdown
    users = conn.execute(f"SELECT id, first_name || ' ' || IFNULL(middle_name || ' ', '') || last_name AS name FROM {user_table}").fetchall()
    conn.close()

    return render_template('admin/add_account.html', account_type=account_type, users=users)


# @routes.route('/admin/view_faculty/<int:faculty_id>', methods=['GET'])
# def view_faculty(faculty_id):
#     if 'admin_id' not in session:
#         flash('Please log in first.', 'warning')
#         return redirect(url_for('routes.admin_login'))
#     db = get_db_connection()

#     # Query to get the faculty details along with their department name
#     faculty = db.execute('''
#         SELECT f.*, d.name AS department_name
#         FROM faculty f
#         LEFT JOIN departments d ON f.department_id = d.id
#         WHERE f.id = ?
#     ''', (faculty_id,)).fetchone()

#     # If the faculty doesn't exist, redirect to the faculty management page
#     if not faculty:
#         return redirect(url_for('routes.manage_faculty'))

#     return render_template('admin/view_faculty.html', faculty=faculty)

# @routes.route('/admin/manage_faculty')
# def manage_faculty():
#     if 'admin_id' not in session:
#         flash('Please log in first.', 'warning')
#         return redirect(url_for('routes.admin_login'))
#     conn = get_db_connection()
#     faculties = conn.execute('''
#         SELECT f.*, d.name AS department_name 
#         FROM faculty f 
#         JOIN departments d ON f.department_id = d.id
#     ''').fetchall()
#     conn.close()
#     return render_template('admin/manage_faculty.html', faculties=faculties)

@routes.route('/admin/manage_non_teaching_staff')
def manage_non_teaching_staff():
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))

    conn = get_db_connection()

    search = request.args.get('search', '').strip()
    department_id = request.args.get('department', '').strip()
    status = request.args.get('status', '').strip()

    query = '''
        SELECT n.*, d.name AS department_name
        FROM non_teaching_staff n
        JOIN departments d ON n.department_id = d.id
        WHERE 1 = 1
    '''
    params = []

    if search:
        query += " AND (n.first_name LIKE ? OR n.middle_name LIKE ? OR n.last_name LIKE ? OR n.employee_id LIKE ? OR n.email LIKE ?)"
        search_term = f"%{search}%"
        params.extend([search_term, search_term, search_term, search_term, search_term])

    if department_id:
        query += " AND n.department_id = ?"
        params.append(department_id)

    if status:
        query += " AND n.status = ?"
        params.append(status)

    staff_list = conn.execute(query, params).fetchall()
    departments = conn.execute('SELECT id, name FROM departments').fetchall()

    conn.close()

    return render_template('admin/manage_non_teaching_staff.html', staff_list=staff_list, departments=departments)


# @routes.route('/admin/add_non_teaching_staff', methods=['GET', 'POST'])
# def add_non_teaching_staff():
#     if 'admin_id' not in session:
#         flash('Please log in first.', 'warning')
#         return redirect(url_for('routes.admin_login'))
#     conn = get_db_connection()
    
#     if request.method == 'POST':
#         # Get form data
#         data = {
#             'employee_id': request.form['employee_id'],
#             'first_name': request.form['first_name'],
#             'middle_name': request.form.get('middle_name', ''),
#             'last_name': request.form['last_name'],
#             'gender': request.form.get('gender'),
#             'dob': request.form.get('dob'),
#             'photo': request.form.get('photo'),
#             'email': request.form['email'],
#             'mobile': request.form.get('mobile'),
#             'address': request.form.get('address'),
#             'designation': request.form['designation'],
#             'qualification': request.form.get('qualification'),
#             'date_of_joining': request.form.get('date_of_joining'),
#             'status': request.form.get('status', 'Active'),
#             'proof': request.form.get('proof'),
#             'aadhar_no': request.form.get('aadhar_no'),
#             'pan_no': request.form.get('pan_no'),
#             'created_at': datetime.now().isoformat(),
#             'updated_at': datetime.now().isoformat()
#         }

#         # Insert into DB
#         try:
#             conn.execute("""
#                 INSERT INTO non_teaching_staff (
#                     employee_id, first_name, middle_name, last_name,
#                     gender, dob, photo, email, mobile_number, address,
#                     designation, qualification, date_of_joining, status, proof,
#                     aadhar_no, pan_no, created_at, updated_at
#                 ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
#             """, (
#                 data['employee_id'], data['first_name'], data['middle_name'], data['last_name'],
#                 data['gender'], data['dob'], data['photo'], data['email'], data['mobile'], data['address'],
#                 data['designation'], data['qualification'], data['date_of_joining'], data['status'], data['proof'],
#                 data['aadhar_no'], data['pan_no'],
#                 data['created_at'], data['updated_at']
#             ))
#             conn.commit()
#             flash('Non-Teaching Staff added successfully!', 'success')
#             return redirect(url_for('routes.manage_non_teaching_staff'))  # Update this with your actual view route
#         except Exception as e:
#             flash(f'Error adding non-teaching staff: {str(e)}', 'danger')
#         finally:
#             conn.close()

#     # GET method - render form
#     return render_template('admin/add_non_teaching_staff.html')



@routes.route('/admin/manage_courses')
def manage_courses():
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))
    conn = get_db_connection()
    
    # Fetch departments for the department filter dropdown
    departments = conn.execute('SELECT id, name FROM departments').fetchall()

    # Filter parameters from the request
    search_query = request.args.get('search', '')
    department_filter = request.args.get('department', '')
    year_filter = request.args.get('year', '')
    semester_filter = request.args.get('semester', '')

    # Constructing the SQL query dynamically based on the filter parameters
    query = '''
        SELECT c.*, d.name AS department_name, (SELECT name from schemes where id = c.scheme_id) AS scheme_name
        FROM courses c 
        LEFT JOIN departments d ON c.department_id = d.id
        WHERE 1=1
    '''

    # Apply filters based on provided search input
    if search_query:
        query += f" AND (c.name LIKE ? OR c.code LIKE ?)"
    if department_filter:
        query += f" AND c.department_id = ?"
    if year_filter:
        query += f" AND c.year = ?"
    if semester_filter:
        query += f" AND c.semester = ?"

    # Preparing the query parameters
    params = []
    if search_query:
        params.extend([f'%{search_query}%', f'%{search_query}%'])
    if department_filter:
        params.append(department_filter)
    if year_filter:
        params.append(year_filter)
    if semester_filter:
        params.append(semester_filter)

    # Execute the query
    courses = conn.execute(query, tuple(params)).fetchall()
    conn.close()

    return render_template('admin/manage_courses.html', courses=courses, departments=departments)

@routes.route('/admin/add_course', methods=['GET', 'POST'])
def add_course():
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))
    conn = get_db_connection()
    
    if request.method == 'POST':
        # Get form data
        data = {
            'code': request.form['code'],
            'name': request.form['name'],
            'scheme_id': request.form['scheme_id'],
            'type': request.form['type'],
            'credit': request.form['credit'],
            'lecture_hours': request.form['lecture_hours'],
            'practical_hours': request.form['practical_hours'],
            'internal_marks': request.form['internal_marks'],
            'external_marks': request.form['external_marks'],
            'practical_marks': request.form['practical_marks'],
            'oral_marks': request.form['oral_marks'],
            'term_work_marks': request.form['term_work_marks'],
            'total_marks': request.form['total_marks'],
            'department_id': request.form['department_id'],
            'year': request.form['year'],
            'semester': request.form['semester'],
            'status': request.form.get('status', 'Active'),
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }

        # Insert into DB
        try:
            conn.execute("""
                INSERT INTO courses (
                    code, name, scheme_id, type, credit, lecture_hours,
                    practical_hours, internal_marks, external_marks, practical_marks,
                    oral_marks, term_work_marks, total_marks, department_id, year, semester, status,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data['code'], data['name'], data['scheme_id'], data['type'], data['credit'],
                data['lecture_hours'], data['practical_hours'], data['internal_marks'], data['external_marks'],
                data['practical_marks'], data['oral_marks'], data['term_work_marks'], data['total_marks'],
                data['department_id'], data['year'], data['semester'], data['status'],
                data['created_at'], data['updated_at']
            ))
            conn.commit()
            flash('Course added successfully!', 'success')
            return redirect(url_for('routes.manage_courses'))  # Update this with your actual view route
        except Exception as e:
            flash(f'Error adding course: {str(e)}', 'danger')
        finally:
            conn.close()

    # GET method - render form with schemes and departments
    schemes = conn.execute("SELECT id, name FROM schemes").fetchall()
    departments = conn.execute("SELECT id, name FROM departments").fetchall()
    conn.close()
    return render_template('admin/add_course.html', schemes=schemes, departments=departments)

@routes.route('/admin/courses/<int:course_id>')
def view_course(course_id):
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))
    db = get_db_connection()
    course = db.execute('''
        SELECT c.*, s.name AS scheme_name, d.name AS department_name
        FROM courses c
        JOIN schemes s ON c.scheme_id = s.id
        JOIN departments d ON c.department_id = d.id
        WHERE c.id = ?
    ''', (course_id,)).fetchone()

    if course is None:
        flash("Course not found.", "danger")
        return redirect(url_for('routes.view_courses'))

    return render_template('admin/view_course.html', course=course)


@routes.route('/admin/edit_course/<int:course_id>', methods=['GET', 'POST'])
def edit_course(course_id):
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))
    db = get_db_connection()
    
    course = db.execute('SELECT * FROM courses WHERE id = ?', (course_id,)).fetchone()
    if course is None:
        flash("Course not found.", "danger")
        return redirect(url_for('routes.manage_courses'))

    # Fetch schemes and departments for the form dropdowns
    schemes = db.execute('SELECT id, name FROM schemes').fetchall()
    departments = db.execute('SELECT id, name FROM departments').fetchall()

    if request.method == 'POST':
        data = {
            'code': request.form['code'],
            'name': request.form['name'],
            'scheme_id': request.form['scheme_id'],
            'type': request.form['type'],
            'credit': request.form['credit'],
            'lecture_hours': request.form['lecture_hours'],
            'practical_hours': request.form['practical_hours'],
            'internal_marks': request.form['internal_marks'],
            'external_marks': request.form['external_marks'],
            'practical_marks': request.form['practical_marks'],
            'oral_marks': request.form['oral_marks'],
            'term_work_marks': request.form['term_work_marks'],
            'total_marks': request.form['total_marks'],
            'department_id': request.form['department_id'],
            'year': request.form['year'],
            'semester': request.form['semester'],
            'status': request.form['status']
        }

        db.execute('''
            UPDATE courses
            SET code = ?, name = ?, scheme_id = ?, type = ?, credit = ?, lecture_hours = ?,
                practical_hours = ?, internal_marks = ?, external_marks = ?, practical_marks = ?,
                oral_marks = ?, term_work_marks = ?, total_marks = ?, department_id = ?, year = ?,
                semester = ?, status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (*data.values(), course_id))
        db.commit()

        flash("Course updated successfully!", "success")
        return redirect(url_for('routes.manage_courses'))

    return render_template('admin/edit_course.html', course=course, schemes=schemes, departments=departments)



@routes.route('/faculty/login', methods=['GET', 'POST'])
def faculty_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password'].encode('utf-8')

        conn = get_db_connection()
        faculty = conn.execute('''
            SELECT flc.*, f.first_name, f.last_name 
            FROM faculty_login_credentials flc
            JOIN faculty f ON flc.faculty_id = f.id
            WHERE flc.username = ? AND flc.is_active = 1
        ''', (username,)).fetchone()
        conn.close()

        if faculty and bcrypt.checkpw(password, faculty['password_hash']):
            session['faculty_id'] = faculty['faculty_id']
            session['faculty_username'] = faculty['username']
            session['faculty_name'] = f"{faculty['first_name']} {faculty['last_name']}"
            log_faculty_login_history(faculty['faculty_id'])
            flash('Login successful', 'success')
            return redirect(url_for('routes.faculty_dashboard'))  # replace with your actual dashboard route
        else:
            flash('Invalid username or password', 'danger')

    return render_template('login/faculty_login.html')

def log_faculty_login_history(faculty_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Get IP address
        ip_address = request.remote_addr

        # Get last login timestamp if any
        latest_login = cursor.execute('''
            SELECT login_timestamp FROM faculty_login_history 
            WHERE faculty_id = ? 
            ORDER BY login_timestamp DESC 
            LIMIT 1
        ''', (faculty_id,)).fetchone()

        last_login_ts = latest_login['login_timestamp'] if latest_login else None
        session["faculty_last_login_ts"] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        session["faculty_ip"] = ip_address

        # Insert login history
        cursor.execute('''
            INSERT INTO faculty_login_history (faculty_id, ip_address, last_login_timestamp)
            VALUES (?, ?, ?)
        ''', (faculty_id, ip_address, last_login_ts))

        conn.commit()
    except Exception as e:
        flash("An error occurred while logging login history.", "danger")
    finally:
        conn.close()

@routes.route('/faculty/dashboard')
def faculty_dashboard():
    # Fetch faculty details from session or database
    faculty_id = session.get('faculty_id')
    if not faculty_id:
        flash('Please login first', 'warning')
        return redirect(url_for('routes.faculty_login'))

    conn = get_db_connection()
    faculty = conn.execute('SELECT first_name, last_name FROM faculty WHERE id = ?', (faculty_id,)).fetchone()
    conn.close()

    if not faculty:
        flash('Faculty not found', 'danger')
        return redirect(url_for('routes.faculty_login'))

    faculty_name = f"{faculty['first_name']} {faculty['last_name']}"

    return render_template('faculty/dashboard.html', faculty_name=faculty_name)

# @routes.route('/admin/add_faculty', methods=['GET', 'POST'])
# def add_faculty():
    if 'admin_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.admin_login'))
    conn = get_db_connection()
    if request.method == 'POST':
        # Get form data
        data = {
            'employee_id': request.form['employee_id'],
            'first_name': request.form['first_name'],
            'middle_name': request.form.get('middle_name', ''),
            'last_name': request.form['last_name'],
            'gender': request.form.get('gender'),
            'dob': request.form.get('dob'),
            'photo': request.form.get('photo'),

            'email': request.form['email'],
            'mobile': request.form.get('mobile'),
            'address': request.form.get('address'),

            'designation': request.form['designation'],
            'department_id': request.form['department_id'],
            'date_of_joining': request.form.get('date_of_joining'),
            'employment_status': request.form.get('employment_status', 'Active'),

            'qualification': request.form.get('qualification'),
            'specialization': request.form.get('specialization'),
            'experience_years': request.form.get('experience_years'),

            'aadhar_no': request.form.get('aadhar_no'),
            'pan_no': request.form.get('pan_no'),

            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }

        # Insert into DB
        try:
            conn.execute("""
                INSERT INTO faculty (
                    employee_id, first_name, middle_name, last_name,
                    gender, date_of_birth, photo, email, mobile, address,
                    designation, department_id, date_of_joining, employment_status,
                    qualification, specialization, experience_years,
                    aadhar_no, pan_no,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data['employee_id'], data['first_name'], data['middle_name'], data['last_name'],
                data['gender'], data['dob'], data['photo'], data['email'], data['mobile'], data['address'],
                data['designation'], data['department_id'], data['date_of_joining'], data['employment_status'],
                data['qualification'], data['specialization'], data['experience_years'],
                data['aadhar_no'], data['pan_no'],
                data['created_at'], data['updated_at']
            ))
            conn.commit()
            flash('Faculty added successfully!', 'success')
            print('success')
            return redirect(url_for('routes.manage_faculty'))  # Update this to your actual view route
        except Exception as e:
            print(e)
            flash(f'Error adding faculty: {str(e)}', 'danger')
        # finally:
        #     conn.close()

    # GET method - render form with department list
    departments = conn.execute("SELECT id, name FROM departments").fetchall()  
    conn.close()
    return render_template('admin/add_faculty.html', departments=departments)

@routes.route('/faculty/logout')
def faculty_logout():
    session.clear()
    flash('You have been successfully logged out.','info')
    return redirect(url_for('routes.faculty_login'))



@routes.route('/student/login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        # Get the entered username and password from the form
        username = request.form['username']
        password = request.form['password'].encode('utf-8')

        # Connect to the database
        conn = get_db_connection()
        # Query for the student's login credentials based on the entered username
        student = conn.execute('''
            SELECT * FROM student_login_credentials WHERE username = ?
        ''', (username,)).fetchone()

        conn.close()

        # Check if the student exists and if the password matches
        if student and bcrypt.checkpw(password, student['password_hash']):
            session['student_id'] = student['student_id']
            session['student_username'] = username

            log_student_history()
            
            flash('Login successful', 'success')
            return redirect(url_for('routes.student_dashboard'))  # Redirect to the student's dashboard
        else:
            flash('Invalid username or password', 'danger')

    # If GET request or login fails, render the login page
    return render_template('login/student_login.html')

@routes.route('/student/dashboard')
def student_dashboard():
    if 'student_id' not in session:
        flash('Please log in first.', 'warning')
        return redirect(url_for('routes.student_login'))

    # Fetch student_name or use session if stored
    return render_template('student/dashboard.html')


def log_student_history():
    student_id = session.get('student_id')
    ip_address = request.remote_addr

    conn = get_db_connection()

    # Get the last login timestamp
    last_login_data = conn.execute(
        'SELECT login_timestamp FROM student_login_history WHERE student_id = ? ORDER BY login_timestamp DESC LIMIT 1',
        (student_id,)
    ).fetchone()

    last_login_timestamp = last_login_data['login_timestamp'] if last_login_data else None

    # Insert new login history record
    conn.execute(
        '''
        INSERT INTO student_login_history (student_id, ip_address, last_login_timestamp)
        VALUES (?, ?, ?)
        ''',
        (student_id, ip_address, last_login_timestamp)
    )

    conn.commit()
    conn.close()

    # Store in session for sidebar/info display
    session['student_last_login_ts'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    session['student_ip'] = ip_address


@routes.route('/student/logout')
def student_logout():
    session.clear()
    flash('You have been successfully logged out.','info')
    return redirect(url_for('routes.student_login'))