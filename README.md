# Student Attendance Management System

A clean, beginner-friendly attendance management system built with Flask, MySQL, HTML, CSS, and JavaScript.

## Features

- Admin login with session management
- Dashboard with attendance summary and recent history
- Add new students with class/section and gender
- Manage student list with edit/delete actions
- Mark attendance by class and section
- View attendance history with filters
- Generate attendance reports with percentage summary
- Responsive layout with sidebar and top navigation

## Requirements

- Python 3.7+
- MySQL server
- pip

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Copy environment example:
```bash
copy .env.example .env
```

3. Update `.env` with your MySQL credentials.

4. Create the database using MySQL:
```sql
SOURCE database.sql;
```

5. Run the app:
```bash
python app.py
```

6. Open the browser:
```
http://127.0.0.1:5000/login
```

## Default Admin

The app creates a default admin user automatically on first startup:
- Username: `admin`
- Password: `admin123`

## Project Structure

```
attendance-management/
├── app.py
├── config.py
├── database.sql
├── requirements.txt
├── .env.example
├── static/
│   ├── css/style.css
│   └── js/script.js
└── templates/
    ├── layout.html
    ├── login.html
    ├── dashboard.html
    ├── add_student.html
    ├── manage_students.html
    ├── edit_student.html
    ├── mark_attendance.html
    ├── attendance_records.html
    └── reports.html
```

## Notes

- This system supports MySQL out of the box.
- Use the `.env` file to configure database credentials.
- The UI is designed to be light, clean, and mobile-friendly.
