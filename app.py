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
from flask import Flask, jsonify, render_template, redirect, url_for, request, session, flash, make_response
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash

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


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if 'admin_id' not in session:
            return redirect(url_for('login'))
        return view(**kwargs)
    return wrapped_view


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class Student(db.Model):
    __tablename__ = 'students'

    id = db.Column(db.Integer, primary_key=True)
    student_name = db.Column(db.String(120), nullable=False)
    roll_number = db.Column(db.String(50), unique=True, nullable=False)
    class_name = db.Column(db.String(50), nullable=False)
    section = db.Column(db.String(50), nullable=False)
    gender = db.Column(db.String(20))
    phone = db.Column(db.String(30))
    attendance_records = db.relationship('Attendance', backref='student', lazy=True, cascade='all, delete-orphan')


class Attendance(db.Model):
    __tablename__ = 'attendance'
    __table_args__ = (db.UniqueConstraint('student_id', 'date', name='unique_attendance'),)

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    attendance_date = db.Column('date', db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False)
    class_name = db.Column(db.String(50), nullable=False)
    section = db.Column(db.String(50), nullable=False)


def create_default_admin():
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(username='admin', password=generate_password_hash('admin123'))
        db.session.add(admin)
        db.session.commit()


def parse_date_value(value):
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return date.today()


def get_class_names():
    return [row[0] for row in db.session.query(Student.class_name).distinct().order_by(Student.class_name)]


def get_section_names(class_name=None):
    query = db.session.query(Student.section).distinct().order_by(Student.section)
    if class_name:
        query = query.filter_by(class_name=class_name)
    return [row[0] for row in query]


def initialize_database():
    db.create_all()
    create_default_admin()


# Initialize the database and default admin user when the app starts.
with app.app_context():
    initialize_database()


@app.route('/')
def index():
    if 'admin_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            session.clear()
            session['admin_id'] = user.id
            session['admin_name'] = user.username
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
    total_students = Student.query.count()
    total_classes = db.session.query(Student.class_name).distinct().count()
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
        total_classes=total_classes,
        present_today=present_today,
        absent_today=absent_today,
        recent_attendance=recent_attendance,
        classes=get_class_names(),
        sections=get_section_names(),
        dashboard_json=dashboard_json,
        class_breakdown=class_breakdown,
    )


@app.route('/add-student', methods=['GET', 'POST'])
@login_required
def add_student():
    if request.method == 'POST':
        student_name = request.form.get('student_name', '').strip()
        roll_number = request.form.get('roll_number', '').strip()
        class_name = request.form.get('class_name', '').strip()
        section = request.form.get('section', '').strip()
        gender = request.form.get('gender', '').strip()
        phone = request.form.get('phone', '').strip()

        if not student_name or not roll_number or not class_name or not section:
            flash('Please complete all required fields.', 'error')
            return render_template('add_student.html')

        existing = Student.query.filter_by(roll_number=roll_number).first()
        if existing:
            flash('A student with this roll number already exists.', 'error')
            return render_template('add_student.html')

        student = Student(
            student_name=student_name,
            roll_number=roll_number,
            class_name=class_name,
            section=section,
            gender=gender,
            phone=phone,
        )
        db.session.add(student)
        db.session.commit()

        flash('Student added successfully.', 'success')
        return redirect(url_for('manage_students'))

    return render_template('add_student.html')


@app.route('/manage-students')
@login_required
def manage_students():
    search = request.args.get('search', '').strip()
    selected_class = request.args.get('class', '').strip()
    selected_section = request.args.get('section', '').strip()

    query = Student.query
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
@login_required
def edit_student(student_id):
    student = Student.query.get_or_404(student_id)

    if request.method == 'POST':
        student.student_name = request.form.get('student_name', '').strip()
        student.roll_number = request.form.get('roll_number', '').strip()
        student.class_name = request.form.get('class_name', '').strip()
        student.section = request.form.get('section', '').strip()
        student.gender = request.form.get('gender', '').strip()
        student.phone = request.form.get('phone', '').strip()

        existing = Student.query.filter(Student.roll_number == student.roll_number, Student.id != student.id).first()
        if existing:
            flash('Another student already uses this roll number.', 'error')
            return render_template('edit_student.html', student=student)

        if not student.student_name or not student.roll_number or not student.class_name or not student.section:
            flash('Please complete all required fields.', 'error')
            return render_template('edit_student.html', student=student)

        db.session.commit()
        flash('Student details updated successfully.', 'success')
        return redirect(url_for('manage_students'))

    return render_template('edit_student.html', student=student)


@app.route('/delete-student/<int:student_id>', methods=['POST'])
@login_required
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    db.session.delete(student)
    db.session.commit()
    flash('Student removed successfully.', 'success')
    return redirect(url_for('manage_students'))


@app.route('/mark-attendance', methods=['GET', 'POST'])
@login_required
def mark_attendance():
    selected_class = request.values.get('class_name', '').strip()
    selected_section = request.values.get('section', '').strip()
    edit_mode = request.args.get('edit') == '1'
    attendance_date = parse_date_value(request.values.get('attendance_date', date.today().isoformat()))
    students = []
    error = None
    attendance_exists = False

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
            students = Student.query.filter_by(class_name=selected_class, section=selected_section).order_by(Student.roll_number).all()
            for student in students:
                status = request.form.get(f'status_{student.id}')
                if not status:
                    continue
                record = Attendance.query.filter_by(student_id=student.id, attendance_date=attendance_date).first()
                if record:
                    record.status = status
                else:
                    record = Attendance(
                        student_id=student.id,
                        attendance_date=attendance_date,
                        status=status,
                        class_name=student.class_name,
                        section=student.section,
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

    return render_template(
        'mark_attendance.html',
        classes=get_class_names(),
        sections=get_section_names(selected_class),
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

    student_names = [row[0] for row in db.session.query(Student.student_name).distinct().order_by(Student.student_name)]

    return render_template(
        'attendance_records.html',
        records=records,
        classes=get_class_names(),
        sections=get_section_names(selected_class),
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
@login_required
def edit_attendance(attendance_id):
    record = Attendance.query.get_or_404(attendance_id)
    error = None

    if request.method == 'POST':
        status = request.form.get('status', '').strip().lower()
        attendance_date = request.form.get('attendance_date', '').strip()

        if status not in ['present', 'absent', 'leave']:
            error = 'Please choose a valid attendance status.'
        else:
            try:
                record.attendance_date = date.fromisoformat(attendance_date)
                record.status = status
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
@login_required
def delete_attendance(attendance_id):
    record = Attendance.query.get_or_404(attendance_id)
    db.session.delete(record)
    db.session.commit()
    flash('Attendance record deleted successfully.', 'success')
    return redirect(request.referrer or url_for('attendance_records'))


@app.route('/class/<class_name>/<section>')
@login_required
def class_section_detail(class_name, section):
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
    admin_id = session.get('admin_id')
    user = User.query.get(admin_id)

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        if username:
            user.username = username
        if password:
            user.password = generate_password_hash(password)
        db.session.commit()
        session['admin_name'] = user.username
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
    donut_counts = {'present': 0, 'absent': 0, 'leave': 0}
    report_summary = {
        'students_covered': 0,
        'average_attendance': '—',
        'total_present_days': 0,
        'at_risk_students': 0,
        'students_delta': None,
        'attendance_delta': None,
    }
    student_names = [row[0] for row in db.session.query(Student.student_name).distinct().order_by(Student.student_name)]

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
            student_query = Student.query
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
                leave = data['leave']
                total = present + absent + leave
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

                day_totals = [{'present': 0, 'absent': 0, 'leave': 0, 'total': 0} for _ in range(day_count)]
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
                previous_totals = {'present': 0, 'absent': 0, 'leave': 0}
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
        classes=get_class_names(),
        sections=get_section_names(selected_class),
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
    report_query = Student.query
    if selected_class:
        report_query = report_query.filter_by(class_name=selected_class)
    if selected_section:
        report_query = report_query.filter_by(section=selected_section)
    if student_search:
        report_query = report_query.filter(Student.student_name.ilike(f'%{student_search}%'))

    students = report_query.order_by(Student.class_name, Student.section, Student.roll_number).all()
    attendance_query = Attendance.query
    if start_date and end_date:
        attendance_query = attendance_query.filter(Attendance.attendance_date >= start_date, Attendance.attendance_date < end_date)

    report_rows = []
    attendance_by_student = {}
    for student in students:
        attendance_by_student[student.id] = {'present': 0, 'absent': 0, 'leave': 0}

    for attendance in attendance_query:
        if attendance.student_id not in attendance_by_student:
            continue
        if attendance.status in attendance_by_student[attendance.student_id]:
            attendance_by_student[attendance.student_id][attendance.status] += 1

    for student in students:
        counts = attendance_by_student[student.id]
        present = counts['present']
        absent = counts['absent']
        leave = counts['leave']
        total = present + absent + leave
        percentage_value = round((present / total) * 100, 1) if total else 0.0
        if at_risk_only and total > 0 and percentage_value >= 75:
            continue
        if at_risk_only and total == 0:
            continue
        report_rows.append({
            'student': student,
            'present': present,
            'absent': absent,
            'leave': leave,
            'percentage': f'{percentage_value:.1f}%'
        })

    csv_buffer = io.StringIO()
    writer = csv.writer(csv_buffer)
    writer.writerow(['Student', 'Roll #', 'Class', 'Section', 'Present', 'Absent', 'Leave', 'Attendance %'])
    for row in report_rows:
        writer.writerow([
            row['student'].student_name,
            row['student'].roll_number,
            row['student'].class_name,
            row['student'].section,
            row['present'],
            row['absent'],
            row['leave'],
            row['percentage'],
        ])

    response = make_response(csv_buffer.getvalue())
    response.headers['Content-Disposition'] = 'attachment; filename=attendance_report.csv'
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    return response


if __name__ == '__main__':
    app.run(debug=True)
