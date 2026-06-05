"""
Attendance Management System - Flask Application Factory
"""
import os
import logging
import csv
import io
import json
from datetime import date, datetime, timedelta
from functools import wraps
from flask import Flask, jsonify, render_template, redirect, url_for, request, session, flash, make_response, abort
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import inspect, text, or_

from config import Config, get_config
from db import db, init_db

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_app(config_class=None):
    """Application factory function"""
    if config_class is None:
        config_class = get_config()
    
    app = Flask(__name__, 
                template_folder='templates',
                static_folder='static')
    
    # Load configuration
    app.config.from_object(config_class)
    
    # Initialize extensions
    init_db(app)
    CORS(app, 
         origins=app.config.get('CORS_ORIGINS', '*'),
         supports_credentials=True,
         allow_headers=app.config.get('CORS_ALLOW_HEADERS'))
    
    jwt = JWTManager(app)
    
    # Ensure upload folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Register error handlers
    register_error_handlers(app)
    
    # Register blueprints
    register_blueprints(app)
    
    # Register shell commands
    register_shell_commands(app)
    
    return app


def register_error_handlers(app):
    """Register error handlers"""
    
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({'success': False, 'error': 'Bad request'}), 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({'success': False, 'error': 'Forbidden'}), 403
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'success': False, 'error': 'Not found'}), 404
    
    @app.errorhandler(500)
    def server_error(error):
        logger.error(f"Server error: {error}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500


def register_blueprints(app):
    """Register blueprint routes"""
    return None


def register_shell_commands(app):
    """Register Flask shell commands"""
    
    @app.cli.command('init-db')
    def init_db_command():
        """Initialize the database."""
        from models import User, Department, Class, Subject
        db.create_all()
        
        # Create default admin if not exists
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@attendify.com',
                password_hash=generate_password_hash('admin123'),
                role='admin',
                first_name='System',
                last_name='Administrator',
                is_active=True
            )
            db.session.add(admin)
            db.session.commit()
            logger.info("Default admin user created")
        
        logger.info("Database initialized successfully")
    
    @app.cli.command('seed-db')
    def seed_db_command():
        """Seed database with sample data."""
        from models import User, Department, Class, Subject
        from datetime import date
        
        # Clear existing data
        db.session.query(User).delete()
        db.session.query(Department).delete()
        db.session.query(Class).delete()
        db.session.query(Subject).delete()
        
        # Create departments
        departments = [
            Department(name='Computer Science', code='CS', description='Computer Science Department'),
            Department(name='Electronics', code='EC', description='Electronics Department'),
        ]
        db.session.add_all(departments)
        db.session.flush()
        
        # Create admin
        admin = User(
            username='admin',
            email='admin@attendify.com',
            password_hash=generate_password_hash('admin123'),
            role='admin',
            first_name='System',
            last_name='Administrator',
            is_active=True
        )
        db.session.add(admin)
        db.session.flush()
        
        # Create teachers
        teacher1 = User(
            username='teacher1',
            email='teacher1@attendify.com',
            password_hash=generate_password_hash('teacher123'),
            role='teacher',
            first_name='John',
            last_name='Doe',
            is_active=True
        )
        db.session.add(teacher1)
        db.session.commit()
        
        logger.info("Database seeded with sample data")


app = create_app()

# Models (kept here for backward compatibility)


def current_user():
    user_id = session.get('user_id') or session.get('admin_id')
    if not user_id:
        return None
    return User.query.get(user_id)


def current_role():
    return session.get('role', 'admin' if session.get('admin_id') else None)


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if not (session.get('user_id') or session.get('admin_id')):
            return redirect(url_for('login'))
        return view(**kwargs)
    return wrapped_view


def roles_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped_view(**kwargs):
            if not (session.get('user_id') or session.get('admin_id')):
                return redirect(url_for('login'))
            if current_role() not in roles:
                flash('You are not allowed to access that page.', 'error')
                return redirect(url_for('dashboard'))
            return view(**kwargs)
        return wrapped_view
    return decorator


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='admin')
    display_name = db.Column(db.String(120))
    email = db.Column(db.String(120))
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    credential_password = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Student(db.Model):
    __tablename__ = 'students'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    student_name = db.Column(db.String(120), nullable=False)
    roll_number = db.Column(db.String(50), unique=True, nullable=False)
    registration_number = db.Column(db.String(80))
    email = db.Column(db.String(120))
    class_name = db.Column(db.String(50), nullable=False)
    section = db.Column(db.String(50), nullable=False)
    gender = db.Column(db.String(20))
    phone = db.Column(db.String(30))
    date_of_birth = db.Column(db.Date)
    address = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref=db.backref('student_profile', uselist=False))
    attendance_records = db.relationship('Attendance', backref='student', lazy=True, cascade='all, delete-orphan')


class Teacher(db.Model):
    __tablename__ = 'teachers'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    teacher_name = db.Column(db.String(120), nullable=False)
    employee_id = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    department = db.Column(db.String(120))
    qualification = db.Column(db.String(160))
    status = db.Column(db.String(20), nullable=False, default='active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref=db.backref('teacher_profile', uselist=False))
    assignments = db.relationship('TeacherAssignment', backref='teacher', lazy=True, cascade='all, delete-orphan')


class ClassRoom(db.Model):
    __tablename__ = 'classes'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class SectionRoom(db.Model):
    __tablename__ = 'sections'

    id = db.Column(db.Integer, primary_key=True)
    class_name = db.Column(db.String(50), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('class_name', 'name', name='unique_class_section'),)


class TeacherAssignment(db.Model):
    __tablename__ = 'teacher_assignments'

    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('teachers.id'), nullable=False)
    class_name = db.Column(db.String(50), nullable=False)
    section = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('teacher_id', 'class_name', 'section', name='unique_teacher_assignment'),)


class Attendance(db.Model):
    __tablename__ = 'attendance'
    __table_args__ = (db.UniqueConstraint('student_id', 'date', name='unique_attendance'),)

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    attendance_date = db.Column('date', db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False)
    class_name = db.Column(db.String(50), nullable=False)
    section = db.Column(db.String(50), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('teachers.id'))
    marked_by = db.Column(db.String(120))
    remarks = db.Column(db.String(255))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    teacher = db.relationship('Teacher', backref='attendance_records')


class AttendanceLog(db.Model):
    __tablename__ = 'attendance_logs'

    id = db.Column(db.Integer, primary_key=True)
    attendance_id = db.Column(db.Integer, db.ForeignKey('attendance.id'), nullable=False)
    original_value = db.Column(db.String(20), nullable=False)
    new_value = db.Column(db.String(20), nullable=False)
    modified_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    modified_by_role = db.Column(db.String(20))
    modified_at = db.Column(db.DateTime, default=datetime.utcnow)
    attendance = db.relationship('Attendance', backref='logs')


def create_default_admin():
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            password=generate_password_hash('admin123'),
            role='admin',
            display_name='Administrator',
            credential_password='admin123',
            is_active=True,
        )
        db.session.add(admin)
        db.session.commit()
    else:
        admin.role = admin.role or 'admin'
        admin.display_name = admin.display_name or admin.username
        admin.is_active = True if admin.is_active is None else admin.is_active
        db.session.commit()


def run_lightweight_migrations():
    """Add RBAC columns to existing SQLite/MySQL databases without data loss."""
    db.create_all()
    inspector = inspect(db.engine)
    existing_tables = set(inspector.get_table_names())

    column_defs = {
        'users': {
            'role': "VARCHAR(20) DEFAULT 'admin' NOT NULL",
            'display_name': 'VARCHAR(120)',
            'email': 'VARCHAR(120)',
            'is_active': 'BOOLEAN DEFAULT 1 NOT NULL',
            'credential_password': 'VARCHAR(120)',
            'created_at': 'DATETIME',
        },
        'students': {
            'user_id': 'INTEGER',
            'registration_number': 'VARCHAR(80)',
            'email': 'VARCHAR(120)',
            'date_of_birth': 'DATE',
            'address': 'TEXT',
            'created_at': 'DATETIME',
        },
        'attendance': {
            'teacher_id': 'INTEGER',
            'marked_by': 'VARCHAR(120)',
            'remarks': 'VARCHAR(255)',
            'timestamp': 'DATETIME',
        },
    }

    for table_name, columns in column_defs.items():
        if table_name not in existing_tables:
            continue
        existing_columns = {column['name'] for column in inspector.get_columns(table_name)}
        for column_name, definition in columns.items():
            if column_name in existing_columns:
                continue
            try:
                db.session.execute(text(f'ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}'))
                db.session.commit()
            except Exception as exc:
                db.session.rollback()
                logger.warning("Skipping migration for %s.%s: %s", table_name, column_name, exc)

    db.session.execute(text("UPDATE users SET role = 'admin' WHERE role IS NULL OR role = ''"))
    db.session.execute(text("UPDATE users SET display_name = username WHERE display_name IS NULL OR display_name = ''"))
    db.session.commit()


def normalize_name(value):
    return (value or '').strip()


def generate_username(prefix):
    counter = 101
    while User.query.filter_by(username=f'{prefix}{counter}').first():
        counter += 1
    return f'{prefix}{counter}'


def generate_password(role):
    prefixes = {'student': 'STU', 'teacher': 'TCH', 'admin': 'ADM'}
    return f"{prefixes.get(role, 'USR')}@{datetime.utcnow().strftime('%H%M%S')}"


def create_login_account(role, display_name, email=None):
    prefix = {'student': 'std', 'teacher': 'tch', 'admin': 'adm'}.get(role, 'usr')
    username = generate_username(prefix)
    raw_password = generate_password(role)
    user = User(
        username=username,
        password=generate_password_hash(raw_password),
        role=role,
        display_name=display_name,
        email=email,
        is_active=True,
        credential_password=raw_password,
    )
    db.session.add(user)
    db.session.flush()
    return user, raw_password


def reset_user_password(user, role=None):
    raw_password = generate_password(role or user.role)
    user.password = generate_password_hash(raw_password)
    user.credential_password = raw_password
    return raw_password


def ensure_class_section(class_name, section):
    class_name = normalize_name(class_name)
    section = normalize_name(section)
    if not class_name or not section:
        return
    if not ClassRoom.query.filter_by(name=class_name).first():
        db.session.add(ClassRoom(name=class_name))
    if not SectionRoom.query.filter_by(class_name=class_name, name=section).first():
        db.session.add(SectionRoom(class_name=class_name, name=section))


def get_teacher_profile():
    user = current_user()
    if not user:
        return None
    return Teacher.query.filter_by(user_id=user.id).first()


def get_student_profile():
    user = current_user()
    if not user:
        return None
    return Student.query.filter_by(user_id=user.id).first()


def teacher_assignment_pairs(teacher=None):
    teacher = teacher or get_teacher_profile()
    if not teacher:
        return []
    return [(assignment.class_name, assignment.section) for assignment in teacher.assignments]


def teacher_can_access(class_name, section, teacher=None):
    if current_role() == 'admin':
        return True
    return (class_name, section) in teacher_assignment_pairs(teacher)


def scoped_student_query():
    role = current_role()
    if role == 'student':
        student = get_student_profile()
        return Student.query.filter_by(id=student.id if student else 0)
    if role == 'teacher':
        pairs = teacher_assignment_pairs()
        if not pairs:
            return Student.query.filter(False)
        return Student.query.filter(or_(*[
            (Student.class_name == class_name) & (Student.section == section)
            for class_name, section in pairs
        ]))
    return Student.query


def parse_date_value(value):
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return date.today()


def get_class_names():
    names = {row[0] for row in db.session.query(Student.class_name).distinct() if row[0]}
    names.update(row[0] for row in db.session.query(ClassRoom.name).distinct() if row[0])
    return sorted(names)


def get_section_names(class_name=None):
    query = db.session.query(Student.section).distinct()
    if class_name:
        query = query.filter_by(class_name=class_name)
    names = {row[0] for row in query if row[0]}
    section_query = db.session.query(SectionRoom.name).distinct()
    if class_name:
        section_query = section_query.filter_by(class_name=class_name)
    names.update(row[0] for row in section_query if row[0])
    return sorted(names)


def initialize_database():
    run_lightweight_migrations()
    create_default_admin()
    for student in Student.query.all():
        ensure_class_section(student.class_name, student.section)
    db.session.commit()


# Initialize the database and default admin user when the app starts.
with app.app_context():
    initialize_database()


@app.context_processor
def inject_user_context():
    return {
        'current_role': current_role(),
        'current_user': current_user(),
    }


@app.route('/')
def index():
    if session.get('user_id') or session.get('admin_id'):
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        user = User.query.filter_by(username=username).first()

        if user and user.is_active and check_password_hash(user.password, password):
            session.clear()
            session['user_id'] = user.id
            session['username'] = user.username
            session['display_name'] = user.display_name or user.username
            session['role'] = user.role or 'admin'
            if session['role'] == 'admin':
                session['admin_id'] = user.id
                session['admin_name'] = user.display_name or user.username
            return redirect(url_for('dashboard'))

        flash('Invalid username or password.', 'error')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    today = date.today()
    role = current_role()

    if role == 'teacher':
        teacher = get_teacher_profile()
        pairs = teacher_assignment_pairs(teacher)
        students = scoped_student_query().all()
        student_ids = [student.id for student in students]
        todays_records = Attendance.query.filter(
            Attendance.attendance_date == today,
            Attendance.student_id.in_(student_ids or [0]),
        ).all()
        present_count = sum(1 for record in todays_records if record.status == 'present')
        total_marked = len(todays_records)
        percentage = round((present_count / total_marked) * 100, 1) if total_marked else 0
        return render_template(
            'teacher_dashboard.html',
            teacher=teacher,
            assignments=pairs,
            total_students=len(students),
            todays_attendance=total_marked,
            attendance_percentage=percentage,
            assigned_classes=len({class_name for class_name, _ in pairs}),
        )

    if role == 'student':
        student = get_student_profile()
        records = []
        summary = {'present': 0, 'absent': 0, 'late': 0, 'leave': 0}
        chart_labels = []
        chart_values = []
        if student:
            records = Attendance.query.filter_by(student_id=student.id).order_by(Attendance.attendance_date.desc()).limit(30).all()
            all_records = Attendance.query.filter_by(student_id=student.id).all()
            for record in all_records:
                summary[record.status] = summary.get(record.status, 0) + 1
            for i in range(5, -1, -1):
                month_start = (today.replace(day=1) - timedelta(days=i * 30)).replace(day=1)
                chart_labels.append(month_start.strftime('%b'))
                month_records = [
                    record for record in all_records
                    if record.attendance_date.year == month_start.year and record.attendance_date.month == month_start.month
                ]
                present = sum(1 for record in month_records if record.status == 'present')
                chart_values.append(round((present / len(month_records)) * 100, 1) if month_records else 0)
        total = sum(summary.values())
        attendance_percentage = round((summary.get('present', 0) / total) * 100, 1) if total else 0
        return render_template(
            'student_dashboard.html',
            student=student,
            records=records,
            summary=summary,
            attendance_percentage=attendance_percentage,
            chart_json=json.dumps({'labels': chart_labels, 'values': chart_values}),
        )

    total_students = Student.query.count()
    total_teachers = Teacher.query.count()
    total_classes = len(get_class_names())
    total_sections = len({(row.class_name, row.name) for row in SectionRoom.query.all()}) or len({
        (student.class_name, student.section) for student in Student.query.all()
    })
    present_today = Attendance.query.filter_by(attendance_date=today, status='present').count()
    absent_today = Attendance.query.filter_by(attendance_date=today, status='absent').count()
    recent_attendance = (
        Attendance.query.join(Student)
        .order_by(Attendance.attendance_date.desc(), Attendance.id.desc())
        .limit(6)
        .all()
    )

    # Build dashboard JS data: attendance trend for last 6 days and class breakdown for today
    trend_days = []
    trend_values = []
    for i in range(5, -1, -1):
        d = today - timedelta(days=i)
        trend_days.append(d.strftime('%a'))
        present_count = Attendance.query.filter_by(attendance_date=d, status='present').count()
        percent = round((present_count * 100 / total_students), 0) if total_students else 0
        trend_values.append(percent)

    # Class breakdown for today
    colors = ['#4F7CFF', '#22C55E', '#F59E0B', '#EF4444', '#7C3AED', '#FF7AB6']
    class_breakdown = []
    class_names = get_class_names()
    for idx, cname in enumerate(class_names):
        class_total = Student.query.filter_by(class_name=cname).count()
        class_present = Attendance.query.filter_by(attendance_date=today, status='present', class_name=cname).count()
        value = round((class_present * 100 / class_total), 0) if class_total else 0
        class_breakdown.append({'label': cname, 'value': value, 'color': colors[idx % len(colors)]})

    dashboard_json = json.dumps({
        'overviewLabels': trend_days,
        'overviewValues': trend_values,
        'attendancePercentage': round((present_today * 100 / total_students), 2) if total_students else 0,
        'classBreakdown': class_breakdown
    })

    return render_template(
        'dashboard.html',
        total_students=total_students,
        total_teachers=total_teachers,
        total_classes=total_classes,
        total_sections=total_sections,
        present_today=present_today,
        absent_today=absent_today,
        attendance_percentage=round((present_today * 100 / total_students), 2) if total_students else 0,
        recent_attendance=recent_attendance,
        classes=get_class_names(),
        sections=get_section_names(),
        dashboard_json=dashboard_json,
        class_breakdown=class_breakdown,
    )


@app.route('/add-student', methods=['GET', 'POST'])
@roles_required('admin')
def add_student():
    credentials = None
    if request.method == 'POST':
        student_name = request.form.get('student_name', '').strip()
        roll_number = request.form.get('roll_number', '').strip()
        registration_number = request.form.get('registration_number', '').strip()
        email = request.form.get('email', '').strip()
        class_name = request.form.get('class_name', '').strip()
        section = request.form.get('section', '').strip()
        gender = request.form.get('gender', '').strip()
        phone = request.form.get('phone', '').strip()
        date_of_birth = parse_date_value(request.form.get('date_of_birth')) if request.form.get('date_of_birth') else None
        address = request.form.get('address', '').strip()

        if not student_name or not roll_number or not class_name or not section:
            flash('Please complete all required fields.', 'error')
            return render_template('add_student.html')

        existing = Student.query.filter_by(roll_number=roll_number).first()
        if existing:
            flash('A student with this roll number already exists.', 'error')
            return render_template('add_student.html')

        user, raw_password = create_login_account('student', student_name, email)
        student = Student(
            user_id=user.id,
            student_name=student_name,
            roll_number=roll_number,
            registration_number=registration_number,
            email=email,
            class_name=class_name,
            section=section,
            gender=gender,
            phone=phone,
            date_of_birth=date_of_birth,
            address=address,
        )
        ensure_class_section(class_name, section)
        db.session.add(student)
        db.session.commit()

        credentials = {'username': user.username, 'password': raw_password, 'name': student.student_name}
        flash('Student added successfully. Login credentials were generated.', 'success')
        return render_template('add_student.html', credentials=credentials)

    return render_template('add_student.html', credentials=credentials)


@app.route('/manage-students')
@login_required
def manage_students():
    search = request.args.get('search', '').strip()
    selected_class = request.args.get('class', '').strip()
    selected_section = request.args.get('section', '').strip()

    query = scoped_student_query()
    if search:
        query = query.filter(
            Student.student_name.ilike(f'%{search}%')
            | Student.roll_number.ilike(f'%{search}%')
        )
    if selected_class:
        query = query.filter_by(class_name=selected_class)
    if selected_section:
        query = query.filter_by(section=selected_section)

    students = query.order_by(Student.class_name, Student.section, Student.roll_number).all()

    return render_template(
        'manage_students.html',
        students=students,
        search=search,
        selected_class=selected_class,
        selected_section=selected_section,
        classes=get_class_names(),
        sections=get_section_names(selected_class),
    )


@app.route('/edit-student/<int:student_id>', methods=['GET', 'POST'])
@roles_required('admin')
def edit_student(student_id):
    student = Student.query.get_or_404(student_id)

    if request.method == 'POST':
        student.student_name = request.form.get('student_name', '').strip()
        student.roll_number = request.form.get('roll_number', '').strip()
        student.registration_number = request.form.get('registration_number', '').strip()
        student.email = request.form.get('email', '').strip()
        student.class_name = request.form.get('class_name', '').strip()
        student.section = request.form.get('section', '').strip()
        student.gender = request.form.get('gender', '').strip()
        student.phone = request.form.get('phone', '').strip()
        student.date_of_birth = parse_date_value(request.form.get('date_of_birth')) if request.form.get('date_of_birth') else None
        student.address = request.form.get('address', '').strip()

        existing = Student.query.filter(Student.roll_number == student.roll_number, Student.id != student.id).first()
        if existing:
            flash('Another student already uses this roll number.', 'error')
            return render_template('edit_student.html', student=student)

        if not student.student_name or not student.roll_number or not student.class_name or not student.section:
            flash('Please complete all required fields.', 'error')
            return render_template('edit_student.html', student=student)

        db.session.commit()
        ensure_class_section(student.class_name, student.section)
        if student.user:
            student.user.display_name = student.student_name
            student.user.email = student.email
        db.session.commit()
        flash('Student details updated successfully.', 'success')
        return redirect(url_for('manage_students'))

    return render_template('edit_student.html', student=student)


@app.route('/delete-student/<int:student_id>', methods=['POST'])
@roles_required('admin')
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    user = student.user
    db.session.delete(student)
    if user:
        db.session.delete(user)
    db.session.commit()
    flash('Student removed successfully.', 'success')
    return redirect(url_for('manage_students'))


@app.route('/teachers')
@roles_required('admin')
def manage_teachers():
    teachers = Teacher.query.order_by(Teacher.teacher_name).all()
    return render_template('manage_teachers.html', teachers=teachers)


@app.route('/add-teacher', methods=['GET', 'POST'])
@roles_required('admin')
def add_teacher():
    credentials = None
    if request.method == 'POST':
        teacher_name = request.form.get('teacher_name', '').strip()
        employee_id = request.form.get('employee_id', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        department = request.form.get('department', '').strip()
        qualification = request.form.get('qualification', '').strip()
        assignment_values = request.form.getlist('assignments')

        if not teacher_name or not employee_id:
            flash('Teacher name and employee ID are required.', 'error')
            return render_template('add_teacher.html', class_sections=SectionRoom.query.order_by(SectionRoom.class_name, SectionRoom.name).all(), credentials=credentials)
        if Teacher.query.filter_by(employee_id=employee_id).first():
            flash('A teacher with this employee ID already exists.', 'error')
            return render_template('add_teacher.html', class_sections=SectionRoom.query.order_by(SectionRoom.class_name, SectionRoom.name).all(), credentials=credentials)

        user, raw_password = create_login_account('teacher', teacher_name, email)
        teacher = Teacher(
            user_id=user.id,
            teacher_name=teacher_name,
            employee_id=employee_id,
            email=email,
            phone=phone,
            department=department,
            qualification=qualification,
            status='active',
        )
        db.session.add(teacher)
        db.session.flush()
        for value in assignment_values:
            if '|' not in value:
                continue
            class_name, section = value.split('|', 1)
            ensure_class_section(class_name, section)
            db.session.add(TeacherAssignment(teacher_id=teacher.id, class_name=class_name, section=section))
        db.session.commit()
        credentials = {'username': user.username, 'password': raw_password, 'name': teacher.teacher_name}
        flash('Teacher added successfully. Login credentials were generated.', 'success')
        return render_template('add_teacher.html', class_sections=SectionRoom.query.order_by(SectionRoom.class_name, SectionRoom.name).all(), credentials=credentials)

    return render_template('add_teacher.html', class_sections=SectionRoom.query.order_by(SectionRoom.class_name, SectionRoom.name).all(), credentials=credentials)


@app.route('/edit-teacher/<int:teacher_id>', methods=['GET', 'POST'])
@roles_required('admin')
def edit_teacher(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    if request.method == 'POST':
        teacher.teacher_name = request.form.get('teacher_name', '').strip()
        teacher.employee_id = request.form.get('employee_id', '').strip()
        teacher.email = request.form.get('email', '').strip()
        teacher.phone = request.form.get('phone', '').strip()
        teacher.department = request.form.get('department', '').strip()
        teacher.qualification = request.form.get('qualification', '').strip()
        teacher.status = request.form.get('status', 'active').strip() or 'active'
        TeacherAssignment.query.filter_by(teacher_id=teacher.id).delete()
        for value in request.form.getlist('assignments'):
            if '|' not in value:
                continue
            class_name, section = value.split('|', 1)
            ensure_class_section(class_name, section)
            db.session.add(TeacherAssignment(teacher_id=teacher.id, class_name=class_name, section=section))
        if teacher.user:
            teacher.user.display_name = teacher.teacher_name
            teacher.user.email = teacher.email
            teacher.user.is_active = teacher.status == 'active'
        db.session.commit()
        flash('Teacher details updated successfully.', 'success')
        return redirect(url_for('manage_teachers'))
    selected_assignments = {f'{assignment.class_name}|{assignment.section}' for assignment in teacher.assignments}
    return render_template(
        'edit_teacher.html',
        teacher=teacher,
        class_sections=SectionRoom.query.order_by(SectionRoom.class_name, SectionRoom.name).all(),
        selected_assignments=selected_assignments,
    )


@app.route('/delete-teacher/<int:teacher_id>', methods=['POST'])
@roles_required('admin')
def delete_teacher(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    user = teacher.user
    db.session.delete(teacher)
    if user:
        db.session.delete(user)
    db.session.commit()
    flash('Teacher removed successfully.', 'success')
    return redirect(url_for('manage_teachers'))


@app.route('/reset-password/<role>/<int:profile_id>', methods=['POST'])
@roles_required('admin')
def reset_password(role, profile_id):
    if role == 'teacher':
        profile = Teacher.query.get_or_404(profile_id)
    elif role == 'student':
        profile = Student.query.get_or_404(profile_id)
    else:
        abort(404)
    if not profile.user:
        flash('No login account is linked to this profile.', 'error')
        return redirect(request.referrer or url_for('dashboard'))
    reset_user_password(profile.user, role)
    db.session.commit()
    flash(f'Password reset for {profile.user.username}. New password: {profile.user.credential_password}', 'success')
    return redirect(request.referrer or url_for('dashboard'))


@app.route('/classes', methods=['GET', 'POST'])
@roles_required('admin')
def class_management():
    if request.method == 'POST':
        class_name = request.form.get('class_name', '').strip()
        section = request.form.get('section', '').strip()
        if class_name and section:
            ensure_class_section(class_name, section)
            db.session.commit()
            flash('Class section saved successfully.', 'success')
        else:
            flash('Class and section are required.', 'error')
        return redirect(url_for('class_management'))
    classes = get_class_names()
    sections = SectionRoom.query.order_by(SectionRoom.class_name, SectionRoom.name).all()
    return render_template('class_management.html', classes=classes, sections=sections)


@app.route('/mark-attendance', methods=['GET', 'POST'])
@roles_required('admin', 'teacher')
def mark_attendance():
    selected_class = request.values.get('class_name', '').strip()
    selected_section = request.values.get('section', '').strip()
    edit_mode = request.args.get('edit') == '1'
    attendance_date = parse_date_value(request.values.get('attendance_date', date.today().isoformat()))
    students = []
    error = None
    attendance_exists = False

    teacher = get_teacher_profile() if current_role() == 'teacher' else None
    if current_role() == 'teacher' and selected_class and selected_section and not teacher_can_access(selected_class, selected_section, teacher):
        flash('You can only mark attendance for assigned classes.', 'error')
        return redirect(url_for('mark_attendance'))

    if selected_class and selected_section:
        attendance_exists = Attendance.query.filter_by(
            class_name=selected_class,
            section=selected_section,
            attendance_date=attendance_date
        ).count() > 0

    if request.method == 'POST':
        attendance_date = parse_date_value(request.form.get('attendance_date', date.today().isoformat()))
        selected_class = request.form.get('class_name', '').strip()
        selected_section = request.form.get('section', '').strip()

        if selected_class and selected_section:
            if current_role() == 'teacher' and not teacher_can_access(selected_class, selected_section, teacher):
                flash('You can only mark attendance for assigned classes.', 'error')
                return redirect(url_for('mark_attendance'))
            if current_role() == 'teacher' and attendance_date != date.today():
                flash('Teachers can edit attendance only on the same day.', 'error')
                return redirect(url_for('mark_attendance', class_name=selected_class, section=selected_section, attendance_date=attendance_date.isoformat()))
            students = Student.query.filter_by(class_name=selected_class, section=selected_section).order_by(Student.roll_number).all()
            for student in students:
                status = request.form.get(f'status_{student.id}')
                remarks = request.form.get(f'remarks_{student.id}', '').strip()
                if status not in ['present', 'absent', 'late', 'leave']:
                    continue
                record = Attendance.query.filter_by(student_id=student.id, attendance_date=attendance_date).first()
                if record:
                    if record.status != status:
                        db.session.add(AttendanceLog(
                            attendance_id=record.id,
                            original_value=record.status,
                            new_value=status,
                            modified_by_user_id=session.get('user_id'),
                            modified_by_role=current_role(),
                        ))
                    record.status = status
                    record.remarks = remarks
                    record.timestamp = datetime.utcnow()
                    if teacher:
                        record.teacher_id = teacher.id
                        record.marked_by = teacher.teacher_name
                    elif current_role() == 'admin':
                        record.marked_by = session.get('display_name') or session.get('admin_name') or 'Admin'
                else:
                    record = Attendance(
                        student_id=student.id,
                        attendance_date=attendance_date,
                        status=status,
                        class_name=student.class_name,
                        section=student.section,
                        teacher_id=teacher.id if teacher else None,
                        marked_by=teacher.teacher_name if teacher else (session.get('display_name') or session.get('admin_name') or 'Admin'),
                        remarks=remarks,
                        timestamp=datetime.utcnow(),
                    )
                    db.session.add(record)
            db.session.commit()
            flash('Attendance saved successfully.', 'success')
            return redirect(url_for('mark_attendance', class_name=selected_class, section=selected_section, attendance_date=attendance_date.isoformat()))
        error = 'Please select class and section before saving attendance.'

    if selected_class and selected_section:
        students = Student.query.filter_by(class_name=selected_class, section=selected_section).order_by(Student.roll_number).all()

    attendance_map = {record.student_id: record for record in Attendance.query.filter_by(attendance_date=attendance_date).all()}

    present_count = 0
    absent_count = 0
    for student in students:
        status = attendance_map.get(student.id).status if attendance_map.get(student.id) else 'present'
        if status == 'absent':
            absent_count += 1
        else:
            present_count += 1

    if current_role() == 'teacher':
        class_names = sorted({class_name for class_name, _ in teacher_assignment_pairs(teacher)})
        section_names = sorted({
            section for class_name, section in teacher_assignment_pairs(teacher)
            if not selected_class or class_name == selected_class
        })
    else:
        class_names = get_class_names()
        section_names = get_section_names(selected_class)

    return render_template(
        'mark_attendance.html',
        classes=class_names,
        sections=section_names,
        selected_class=selected_class,
        selected_section=selected_section,
        students=students,
        attendance_map=attendance_map,
        attendance_date=attendance_date,
        attendance_exists=attendance_exists,
        edit_mode=edit_mode,
        present_count=present_count,
        absent_count=absent_count,
        error=error,
    )


@app.route('/attendance-records')
@login_required
def attendance_records():
    selected_class = request.args.get('class', '').strip()
    selected_section = request.args.get('section', '').strip()
    date_from = request.args.get('date_from', '').strip()
    date_to = request.args.get('date_to', '').strip()
    student_search = request.args.get('student', '').strip()
    selected_range = request.args.get('range', '').strip()
    page = request.args.get('page', '1').strip()
    per_page = request.args.get('per_page', '10').strip()

    try:
        page = max(int(page), 1)
    except ValueError:
        page = 1
    try:
        per_page = int(per_page)
    except ValueError:
        per_page = 10
    if per_page not in [10, 25, 50]:
        per_page = 10

    today = date.today()
    filtering = bool(selected_class or selected_section or student_search or date_from or date_to)
    if not filtering:
        date_from = today.isoformat()
        date_to = today.isoformat()
        selected_range = 'today'

    if date_from == '' and date_to:
        date_from = date_to
    if date_to == '' and date_from:
        date_to = date_from

    date_from_obj = parse_date_value(date_from) if date_from else None
    date_to_obj = parse_date_value(date_to) if date_to else None

    query = Attendance.query.join(Student)
    if current_role() == 'teacher':
        pairs = teacher_assignment_pairs()
        if pairs:
            query = query.filter(or_(*[
                (Attendance.class_name == class_name) & (Attendance.section == section)
                for class_name, section in pairs
            ]))
        else:
            query = query.filter(False)
    elif current_role() == 'student':
        student = get_student_profile()
        query = query.filter(Attendance.student_id == (student.id if student else 0))
    if selected_class:
        query = query.filter(Attendance.class_name == selected_class)
    if selected_section:
        query = query.filter(Attendance.section == selected_section)
    if date_from_obj and date_to_obj:
        query = query.filter(Attendance.attendance_date >= date_from_obj, Attendance.attendance_date <= date_to_obj)
    elif date_from_obj:
        query = query.filter(Attendance.attendance_date >= date_from_obj)
    elif date_to_obj:
        query = query.filter(Attendance.attendance_date <= date_to_obj)
    if student_search:
        query = query.filter(Student.student_name.ilike(f'%{student_search}%'))

    total_records = query.count()
    page_count = max(1, (total_records + per_page - 1) // per_page)
    if page > page_count:
        page = page_count

    records = query.order_by(Attendance.attendance_date.desc())
    records = records.offset((page - 1) * per_page).limit(per_page).all()

    today_present = Attendance.query.filter(Attendance.attendance_date == today, Attendance.status == 'present').count()
    today_absent = Attendance.query.filter(Attendance.attendance_date == today, Attendance.status == 'absent').count()

    active_filters = 0
    if selected_class:
        active_filters += 1
    if selected_section:
        active_filters += 1
    if student_search:
        active_filters += 1
    if (date_from_obj and date_to_obj) and (date_from_obj != today or date_to_obj != today):
        active_filters += 1

    student_names = [row[0] for row in scoped_student_query().with_entities(Student.student_name).distinct().order_by(Student.student_name)]

    return render_template(
        'attendance_records.html',
        records=records,
        classes=sorted({student.class_name for student in scoped_student_query().all()}),
        sections=sorted({student.section for student in scoped_student_query().filter_by(class_name=selected_class).all()}) if selected_class else sorted({student.section for student in scoped_student_query().all()}),
        selected_class=selected_class,
        selected_section=selected_section,
        date_from=date_from,
        date_to=date_to,
        student_search=student_search,
        selected_range=selected_range,
        page=page,
        per_page=per_page,
        total_records=total_records,
        page_count=page_count,
        show_start=(page - 1) * per_page + 1 if total_records else 0,
        show_end=min(total_records, page * per_page),
        today_present=today_present,
        today_absent=today_absent,
        active_filters=active_filters,
        student_names=student_names,
    )


@app.route('/edit-attendance/<int:attendance_id>', methods=['GET', 'POST'])
@roles_required('admin', 'teacher')
def edit_attendance(attendance_id):
    record = Attendance.query.get_or_404(attendance_id)
    if current_role() == 'teacher':
        if not teacher_can_access(record.class_name, record.section):
            flash('You can only edit attendance for assigned students.', 'error')
            return redirect(url_for('attendance_records'))
        if record.attendance_date != date.today():
            flash('Teachers can edit attendance only on the same day.', 'error')
            return redirect(url_for('attendance_records'))
    error = None

    if request.method == 'POST':
        status = request.form.get('status', '').strip().lower()
        attendance_date = request.form.get('attendance_date', '').strip()

        if status not in ['present', 'absent', 'late', 'leave']:
            error = 'Please choose a valid attendance status.'
        else:
            try:
                original_status = record.status
                record.attendance_date = date.fromisoformat(attendance_date)
                record.status = status
                record.timestamp = datetime.utcnow()
                if original_status != status:
                    db.session.add(AttendanceLog(
                        attendance_id=record.id,
                        original_value=original_status,
                        new_value=status,
                        modified_by_user_id=session.get('user_id'),
                        modified_by_role=current_role(),
                    ))
                db.session.commit()
                flash('Attendance record updated successfully.', 'success')
                return redirect(url_for('attendance_records'))
            except (ValueError, TypeError):
                error = 'Invalid date format. Please use YYYY-MM-DD.'
            except Exception:
                db.session.rollback()
                error = 'Unable to update the record. Please try again.'

    return render_template('edit_attendance.html', record=record, error=error)


@app.route('/delete-attendance/<int:attendance_id>', methods=['POST'])
@roles_required('admin')
def delete_attendance(attendance_id):
    record = Attendance.query.get_or_404(attendance_id)
    AttendanceLog.query.filter_by(attendance_id=record.id).delete()
    db.session.delete(record)
    db.session.commit()
    flash('Attendance record deleted successfully.', 'success')
    return redirect(request.referrer or url_for('attendance_records'))


@app.route('/class/<class_name>/<section>')
@login_required
def class_section_detail(class_name, section):
    if current_role() == 'teacher' and not teacher_can_access(class_name, section):
        flash('You can only view assigned classes.', 'error')
        return redirect(url_for('dashboard'))
    if current_role() == 'student':
        student = get_student_profile()
        if not student or student.class_name != class_name or student.section != section:
            flash('You can only view your own class.', 'error')
            return redirect(url_for('dashboard'))
    students = Student.query.filter_by(class_name=class_name, section=section).order_by(Student.roll_number).all()
    today = date.today()
    attendance_map = {r.student_id: r for r in Attendance.query.filter_by(attendance_date=today).all()}
    return render_template(
        'class_section_detail.html',
        class_name=class_name,
        section=section,
        students=students,
        attendance_map=attendance_map,
        today=today,
    )


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = current_user()

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        if username:
            user.username = username
        if password:
            user.password = generate_password_hash(password)
        db.session.commit()
        session['username'] = user.username
        session['display_name'] = user.display_name or user.username
        if current_role() == 'admin':
            session['admin_name'] = user.display_name or user.username
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('profile'))

    return render_template('profile.html', user=user)


@app.route('/reports')
@login_required
def reports():
    selected_range = request.args.get('range', '').strip()
    selected_month = request.args.get('month', '').strip()
    selected_class = request.args.get('class', '').strip()
    selected_section = request.args.get('section', '').strip()
    student_search = request.args.get('student', '').strip()
    at_risk_only = request.args.get('at_risk', '') == '1'

    try:
        page = int(request.args.get('page', '1'))
    except ValueError:
        page = 1

    try:
        per_page = int(request.args.get('per_page', '10'))
    except ValueError:
        per_page = 10

    if per_page not in [10, 25, 50]:
        per_page = 10

    filters_active = bool(selected_range or selected_month or selected_class or selected_section or student_search or at_risk_only)
    report_loaded = bool(selected_range or selected_month)
    report_error = None
    report_rows = []
    report_empty = False
    selected_range_label = ''
    selected_month_label = selected_month
    line_labels = []
    line_present = []
    line_absent = []
    donut_counts = {'present': 0, 'absent': 0, 'late': 0, 'leave': 0}
    report_summary = {
        'students_covered': 0,
        'average_attendance': '—',
        'total_present_days': 0,
        'at_risk_students': 0,
        'students_delta': None,
        'attendance_delta': None,
    }
    student_names = [row[0] for row in scoped_student_query().with_entities(Student.student_name).distinct().order_by(Student.student_name)]

    if selected_month and not selected_range:
        selected_range = 'custom'

    def get_range_bounds(range_key, month_value=None):
        today = date.today()
        if range_key == 'this_month':
            start = date(today.year, today.month, 1)
            label = start.strftime('%B %Y')
        elif range_key == 'last_month':
            year = today.year
            month_num = today.month - 1 or 12
            if today.month == 1:
                year -= 1
            start = date(year, month_num, 1)
            label = start.strftime('%B %Y')
        elif range_key == 'last_3_months':
            year = today.year
            month_num = today.month - 2
            if month_num <= 0:
                year -= 1
                month_num += 12
            start = date(year, month_num, 1)
            label = 'Last 3 Months'
        elif range_key == 'this_year':
            start = date(today.year, 1, 1)
            label = str(today.year)
        elif range_key == 'custom' and month_value:
            try:
                year, month_num = map(int, month_value.split('-'))
                start = date(year, month_num, 1)
                label = start.strftime('%B %Y')
            except ValueError:
                return None, None, None
        else:
            return None, None, None

        if range_key == 'this_year':
            end = date(start.year + 1, 1, 1)
        elif range_key == 'last_3_months':
            next_month = today.month + 1
            next_year = today.year
            if next_month == 13:
                next_month = 1
                next_year += 1
            end = date(next_year, next_month, 1)
        else:
            if start.month == 12:
                end = date(start.year + 1, 1, 1)
            else:
                end = date(start.year, start.month + 1, 1)

        return start, end, label

    if report_loaded:
        start_date, end_date, selected_range_label = get_range_bounds(selected_range, selected_month)
        if not start_date or not end_date:
            report_error = 'Unable to load report data — please try again.'
            report_loaded = False
        else:
            selected_month_label = selected_range_label
            attendance_query = Attendance.query.filter(Attendance.attendance_date >= start_date, Attendance.attendance_date < end_date)
            student_query = scoped_student_query()
            if current_role() == 'teacher':
                pairs = teacher_assignment_pairs()
                if pairs:
                    attendance_query = attendance_query.filter(or_(*[
                        (Attendance.class_name == class_name) & (Attendance.section == section)
                        for class_name, section in pairs
                    ]))
                else:
                    attendance_query = attendance_query.filter(False)
            elif current_role() == 'student':
                student_profile = get_student_profile()
                attendance_query = attendance_query.filter(Attendance.student_id == (student_profile.id if student_profile else 0))
            if selected_class:
                student_query = student_query.filter_by(class_name=selected_class)
            if selected_section:
                student_query = student_query.filter_by(section=selected_section)
            if student_search:
                student_query = student_query.filter(Student.student_name.ilike(f'%{student_search}%'))

            students = student_query.order_by(Student.class_name, Student.section, Student.roll_number).all()
            day_count = (end_date - start_date).days
            attendance_by_student = {
                student.id: {
                    'present': 0,
                    'absent': 0,
                    'late': 0,
                    'leave': 0,
                    'history': ['none'] * day_count,
                }
                for student in students
            }

            for attendance in attendance_query:
                if attendance.student_id not in attendance_by_student:
                    continue
                student_history = attendance_by_student[attendance.student_id]
                if attendance.status in student_history:
                    student_history[attendance.status] += 1
                index = (attendance.attendance_date - start_date).days
                if 0 <= index < day_count:
                    student_history['history'][index] = attendance.status
                donut_counts[attendance.status] = donut_counts.get(attendance.status, 0) + 1

            total_present = total_absent = total_leave = total_events = 0
            for student in students:
                data = attendance_by_student[student.id]
                present = data['present']
                absent = data['absent']
                late = data['late']
                leave = data['leave']
                total = present + absent + late + leave
                percentage_value = round((present / total) * 100, 1) if total else 0.0
                total_present += present
                total_absent += absent
                total_leave += leave
                total_events += total
                history = data['history']
                sparkline = [100 if status == 'present' else 50 if status == 'leave' else 0 for status in history]
                report_rows.append({
                    'student': student,
                    'present': present,
                    'absent': absent,
                    'late': late,
                    'leave': leave,
                    'total': total,
                    'percentage_text': f'{percentage_value:.1f}%',
                    'percentage_value': percentage_value,
                    'at_risk': total > 0 and percentage_value < 75,
                    'history': history,
                    'sparkline': sparkline,
                })

            if at_risk_only:
                report_rows = [row for row in report_rows if row['at_risk']]

            total_students = len(report_rows)
            report_empty = report_loaded and total_students == 0

            if report_loaded and not report_empty:
                page_count = (total_students + per_page - 1) // per_page
                if page < 1:
                    page = 1
                if page > page_count:
                    page = page_count
                show_start = (page - 1) * per_page + 1
                show_end = min(page * per_page, total_students)
                paged_rows = report_rows[(page - 1) * per_page: page * per_page]

                total_present_days = total_present
                average_attendance = round((total_present / total_events) * 100, 1) if total_events else 0.0
                at_risk_count = sum(1 for row in report_rows if row['at_risk'])

                report_summary = {
                    'students_covered': total_students,
                    'average_attendance': average_attendance,
                    'total_present_days': total_present_days,
                    'at_risk_students': at_risk_count,
                    'students_delta': None,
                    'attendance_delta': None,
                }

                day_totals = [{'present': 0, 'absent': 0, 'late': 0, 'leave': 0, 'total': 0} for _ in range(day_count)]
                for attendance in attendance_query:
                    index = (attendance.attendance_date - start_date).days
                    if 0 <= index < day_count:
                        entry = day_totals[index]
                        entry[attendance.status] += 1
                        entry['total'] += 1

                line_labels = [str(start_date.day + idx) for idx in range(day_count)]
                for entry in day_totals:
                    if entry['total']:
                        line_present.append(round((entry['present'] / entry['total']) * 100, 1))
                        line_absent.append(round((entry['absent'] / entry['total']) * 100, 1))
                    else:
                        line_present.append(0)
                        line_absent.append(0)

                previous_start = start_date - (end_date - start_date)
                previous_end = start_date
                previous_query = Attendance.query.filter(Attendance.attendance_date >= previous_start, Attendance.attendance_date < previous_end)
                if current_role() == 'teacher':
                    pairs = teacher_assignment_pairs()
                    if pairs:
                        previous_query = previous_query.filter(or_(*[
                            (Attendance.class_name == class_name) & (Attendance.section == section)
                            for class_name, section in pairs
                        ]))
                    else:
                        previous_query = previous_query.filter(False)
                elif current_role() == 'student':
                    student_profile = get_student_profile()
                    previous_query = previous_query.filter(Attendance.student_id == (student_profile.id if student_profile else 0))
                previous_totals = {'present': 0, 'absent': 0, 'late': 0, 'leave': 0}
                previous_students = set()
                for attendance in previous_query:
                    previous_totals[attendance.status] = previous_totals.get(attendance.status, 0) + 1
                    previous_students.add(attendance.student_id)
                previous_total_events = sum(previous_totals.values())
                previous_average = round((previous_totals['present'] / previous_total_events) * 100, 1) if previous_total_events else None
                previous_students_count = len(previous_students)
                if previous_average is not None:
                    report_summary['attendance_delta'] = average_attendance - previous_average
                    report_summary['students_delta'] = total_students - previous_students_count
            else:
                paged_rows = []
                page_count = 1
                show_start = 0
                show_end = 0
    else:
        report_empty = False
        selected_range_label = ''
        paged_rows = []
        page = 1
        page_count = 1
        show_start = 0
        show_end = 0

    filter_tags = []
    if selected_range:
        range_labels = {
            'this_month': 'This Month',
            'last_month': 'Last Month',
            'last_3_months': 'Last 3 Months',
            'this_year': 'This Year',
            'custom': selected_month_label or 'Custom Range',
        }
        filter_tags.append({'label': range_labels.get(selected_range, selected_range_label), 'param': 'range', 'value': selected_range})
        if selected_range == 'custom' and selected_month:
            filter_tags.append({'label': selected_month_label, 'param': 'month', 'value': selected_month})
    if selected_class:
        filter_tags.append({'label': f'Class {selected_class}', 'param': 'class', 'value': selected_class})
    if selected_section:
        filter_tags.append({'label': f'Section {selected_section}', 'param': 'section', 'value': selected_section})
    if student_search:
        filter_tags.append({'label': student_search, 'param': 'student', 'value': student_search})
    if at_risk_only:
        filter_tags.append({'label': 'At-risk only', 'param': 'at_risk', 'value': '1'})

    return render_template(
        'reports.html',
        report_rows=paged_rows,
        report_loaded=report_loaded,
        report_empty=report_empty,
        report_error=report_error,
        filters_active=filters_active,
        selected_range=selected_range,
        selected_month=selected_month,
        selected_class=selected_class,
        selected_section=selected_section,
        student_search=student_search,
        at_risk_only=at_risk_only,
        classes=sorted({student.class_name for student in scoped_student_query().all()}),
        sections=sorted({student.section for student in scoped_student_query().filter_by(class_name=selected_class).all()}) if selected_class else sorted({student.section for student in scoped_student_query().all()}),
        student_names=student_names,
        report_summary=report_summary,
        donut_counts=donut_counts,
        line_labels=line_labels,
        line_present=line_present,
        line_absent=line_absent,
        page=page,
        page_count=page_count,
        show_start=show_start,
        show_end=show_end,
        total_students=len(report_rows) if report_loaded else 0,
        active_filters=len(filter_tags),
        filter_tags=filter_tags,
        per_page=per_page,
    )


@app.route('/download-report')
@login_required
def download_report():
    selected_range = request.args.get('range', '').strip()
    selected_month = request.args.get('month', '').strip()
    selected_class = request.args.get('class', '').strip()
    selected_section = request.args.get('section', '').strip()
    student_search = request.args.get('student', '').strip()
    at_risk_only = request.args.get('at_risk', '') == '1'

    if selected_month and not selected_range:
        selected_range = 'custom'

    def get_range_bounds(range_key, month_value=None):
        today = date.today()
        if range_key == 'this_month':
            start = date(today.year, today.month, 1)
        elif range_key == 'last_month':
            year = today.year
            month_num = today.month - 1 or 12
            if today.month == 1:
                year -= 1
            start = date(year, month_num, 1)
        elif range_key == 'last_3_months':
            year = today.year
            month_num = today.month - 2
            if month_num <= 0:
                year -= 1
                month_num += 12
            start = date(year, month_num, 1)
        elif range_key == 'this_year':
            start = date(today.year, 1, 1)
        elif range_key == 'custom' and month_value:
            try:
                year, month_num = map(int, month_value.split('-'))
                start = date(year, month_num, 1)
            except ValueError:
                return None, None
        else:
            return None, None

        if range_key == 'this_year':
            end = date(start.year + 1, 1, 1)
        elif range_key == 'last_3_months':
            next_month = today.month + 1
            next_year = today.year
            if next_month == 13:
                next_month = 1
                next_year += 1
            end = date(next_year, next_month, 1)
        else:
            if start.month == 12:
                end = date(start.year + 1, 1, 1)
            else:
                end = date(start.year, start.month + 1, 1)

        return start, end

    start_date, end_date = get_range_bounds(selected_range, selected_month)
    report_query = scoped_student_query()
    if selected_class:
        report_query = report_query.filter_by(class_name=selected_class)
    if selected_section:
        report_query = report_query.filter_by(section=selected_section)
    if student_search:
        report_query = report_query.filter(Student.student_name.ilike(f'%{student_search}%'))

    students = report_query.order_by(Student.class_name, Student.section, Student.roll_number).all()
    attendance_query = Attendance.query
    if current_role() == 'teacher':
        pairs = teacher_assignment_pairs()
        if pairs:
            attendance_query = attendance_query.filter(or_(*[
                (Attendance.class_name == class_name) & (Attendance.section == section)
                for class_name, section in pairs
            ]))
        else:
            attendance_query = attendance_query.filter(False)
    elif current_role() == 'student':
        student_profile = get_student_profile()
        attendance_query = attendance_query.filter(Attendance.student_id == (student_profile.id if student_profile else 0))
    if start_date and end_date:
        attendance_query = attendance_query.filter(Attendance.attendance_date >= start_date, Attendance.attendance_date < end_date)

    report_rows = []
    attendance_by_student = {}
    for student in students:
        attendance_by_student[student.id] = {'present': 0, 'absent': 0, 'late': 0, 'leave': 0}

    for attendance in attendance_query:
        if attendance.student_id not in attendance_by_student:
            continue
        if attendance.status in attendance_by_student[attendance.student_id]:
            attendance_by_student[attendance.student_id][attendance.status] += 1

    for student in students:
        counts = attendance_by_student[student.id]
        present = counts['present']
        absent = counts['absent']
        late = counts['late']
        leave = counts['leave']
        total = present + absent + late + leave
        percentage_value = round((present / total) * 100, 1) if total else 0.0
        if at_risk_only and total > 0 and percentage_value >= 75:
            continue
        if at_risk_only and total == 0:
            continue
        report_rows.append({
            'student': student,
            'present': present,
            'absent': absent,
            'late': late,
            'leave': leave,
            'percentage': f'{percentage_value:.1f}%'
        })

    csv_buffer = io.StringIO()
    writer = csv.writer(csv_buffer)
    writer.writerow(['Student', 'Roll #', 'Class', 'Section', 'Present', 'Absent', 'Late', 'Leave', 'Attendance %'])
    for row in report_rows:
        writer.writerow([
            row['student'].student_name,
            row['student'].roll_number,
            row['student'].class_name,
            row['student'].section,
            row['present'],
            row['absent'],
            row['late'],
            row['leave'],
            row['percentage'],
        ])

    response = make_response(csv_buffer.getvalue())
    response.headers['Content-Disposition'] = 'attachment; filename=attendance_report.csv'
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    return response


if __name__ == '__main__':
    app.run(debug=True)
