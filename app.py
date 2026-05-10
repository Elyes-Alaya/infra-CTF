"""
TEK-UP University CTF Web Application
Educational Capture The Flag platform - intentionally vulnerable for training.
Two portals: Student (tek-up.de) and Admin (admin.tek-up.de)
"""
import sqlite3
import os
from flask import (
    Flask, request, session, redirect, url_for,
    render_template, flash, send_from_directory, g
)

app = Flask(__name__)
app.secret_key = 'tekup-secret-key-2024'

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'ctf.db')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


# ──────────────────────────────────────────────
# DATABASE HELPER
# ──────────────────────────────────────────────
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()


# ──────────────────────────────────────────────
# SUBDOMAIN ROUTING DETECTION
# ──────────────────────────────────────────────
def is_admin_subdomain():
    host = request.host.split(':')[0]
    return host.startswith('admin.')

def is_student_subdomain():
    return not is_admin_subdomain()


# ──────────────────────────────────────────────
# ROOT ROUTE
# ──────────────────────────────────────────────
@app.route('/')
def index():
    if is_admin_subdomain():
        if session.get('role') == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('admin_login'))
    else:
        if session.get('role') == 'student':
            return redirect(url_for('student_dashboard'))
        return redirect(url_for('student_login'))


# ══════════════════════════════════════════════
#  STUDENT PORTAL
# ══════════════════════════════════════════════

@app.route('/student/login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        db = get_db()
        # CTF: SQL Injection vulnerability - string formatting instead of parameterized query
        query = "SELECT * FROM users WHERE username='%s' AND password='%s' AND role='student'" % (username, password)
        try:
            user = db.execute(query).fetchone()
        except Exception:
            user = None
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            # Map user to student record by position (users and students inserted in same order)
            all_students = db.execute("SELECT id FROM students ORDER BY id").fetchall()
            all_student_users = db.execute("SELECT id, username FROM users WHERE role='student' ORDER BY id").fetchall()
            for i, su in enumerate(all_student_users):
                if su['username'] == user['username'] and i < len(all_students):
                    session['student_id'] = all_students[i]['id']
                    break
            return redirect(url_for('student_dashboard'))
        else:
            flash('Invalid credentials!', 'error')
    return render_template('student/login.html')


@app.route('/student/dashboard')
def student_dashboard():
    if session.get('role') != 'student':
        return redirect(url_for('student_login'))
    db = get_db()
    student_id = session.get('student_id')
    # CTF: IDOR vulnerability - student_id can be changed via query param
    requested_id = request.args.get('id', student_id)
    student = db.execute("SELECT * FROM students WHERE id=?", (requested_id,)).fetchone()
    results = db.execute("SELECT * FROM results WHERE student_id=?", (requested_id,)).fetchall()
    return render_template('student/dashboard.html', student=student, results=results)


@app.route('/student/logout')
def student_logout():
    session.clear()
    return redirect(url_for('student_login'))


# ══════════════════════════════════════════════
#  ADMIN PORTAL
# ══════════════════════════════════════════════

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        db = get_db()
        # CTF: SQL Injection vulnerability
        query = "SELECT * FROM users WHERE username='%s' AND password='%s' AND role='admin'" % (username, password)
        try:
            user = db.execute(query).fetchone()
        except Exception:
            user = None
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid admin credentials!', 'error')
    return render_template('admin/login.html')


@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    db = get_db()
    students = db.execute("SELECT * FROM students ORDER BY id").fetchall()
    return render_template('admin/dashboard.html', students=students)


@app.route('/admin/student/<int:student_id>')
def admin_student_detail(student_id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    db = get_db()
    student = db.execute("SELECT * FROM students WHERE id=?", (student_id,)).fetchone()
    results = db.execute("SELECT * FROM results WHERE student_id=?", (student_id,)).fetchall()
    if not student:
        flash('Student not found!', 'error')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/student_detail.html', student=student, results=results)


@app.route('/admin/student/<int:student_id>/edit', methods=['POST'])
def admin_edit_grade(student_id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    db = get_db()
    result_id = request.form.get('result_id')
    new_grade = request.form.get('grade')
    if result_id and new_grade:
        db.execute("UPDATE results SET grade=? WHERE id=?", (new_grade, result_id))
        # Recalculate average
        results = db.execute("SELECT grade FROM results WHERE student_id=?", (student_id,)).fetchall()
        if results:
            avg = sum(r['grade'] for r in results) / len(results)
            db.execute("UPDATE students SET moy=? WHERE id=?", (round(avg, 2), student_id))
        db.commit()
        flash('Grade updated successfully!', 'success')
    return redirect(url_for('admin_student_detail', student_id=student_id))


@app.route('/admin/add_student', methods=['GET', 'POST'])
def admin_add_student():
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    if request.method == 'POST':
        name = request.form.get('name', '')
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        db = get_db()
        try:
            db.execute("INSERT INTO users (username,password,role) VALUES (?,?,?)",
                        (username, password, 'student'))
            db.execute("INSERT INTO students (name,moy) VALUES (?,?)", (name, 0.0))
            db.commit()
            flash(f'Student {name} added!', 'success')
            return redirect(url_for('admin_dashboard'))
        except Exception as e:
            flash(f'Error: {e}', 'error')
    return render_template('admin/add_student.html')


@app.route('/admin/add_course/<int:student_id>', methods=['POST'])
def admin_add_course(student_id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    db = get_db()
    course = request.form.get('course', '')
    grade = request.form.get('grade', 0)
    if course:
        db.execute("INSERT INTO results (student_id,course,grade) VALUES (?,?,?)",
                    (student_id, course, grade))
        # Recalculate average
        results = db.execute("SELECT grade FROM results WHERE student_id=?", (student_id,)).fetchall()
        if results:
            avg = sum(r['grade'] for r in results) / len(results)
            db.execute("UPDATE students SET moy=? WHERE id=?", (round(avg, 2), student_id))
        db.commit()
        flash('Course added!', 'success')
    return redirect(url_for('admin_student_detail', student_id=student_id))


@app.route('/admin/upload/<int:student_id>', methods=['GET', 'POST'])
def admin_upload(student_id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    db = get_db()
    student = db.execute("SELECT * FROM students WHERE id=?", (student_id,)).fetchone()
    if not student:
        flash('Student not found!', 'error')
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        file = request.files.get('file')
        if file and file.filename:
            # CTF: No file extension validation, no content-type check
            # Files are saved with original filename (path traversal possible)
            filename = file.filename
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            # Store relative path
            rel_path = 'uploads/' + filename
            db.execute(
                "INSERT INTO results (student_id, course, grade, file_path) VALUES (?, ?, ?, ?)",
                (student_id, 'Certificate', 0, rel_path)
            )
            db.commit()
            flash(f'File "{filename}" uploaded for {student["name"]}!', 'success')
            return redirect(url_for('admin_student_detail', student_id=student_id))
        else:
            flash('No file selected!', 'error')
    return render_template('admin/upload.html', student=student)


# CTF: Directory listing for uploads
@app.route('/uploads/')
@app.route('/uploads/<path:filename>')
def uploaded_files(filename=None):
    if filename:
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    # List all uploaded files
    files = os.listdir(app.config['UPLOAD_FOLDER'])
    file_list = '<h2>Uploaded Files</h2><ul>'
    for f in files:
        file_list += f'<li><a href="/uploads/{f}">{f}</a></li>'
    file_list += '</ul>'
    return file_list


@app.route('/admin/delete_student/<int:student_id>', methods=['POST'])
def admin_delete_student(student_id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    db = get_db()
    db.execute("DELETE FROM results WHERE student_id=?", (student_id,))
    db.execute("DELETE FROM students WHERE id=?", (student_id,))
    db.commit()
    flash('Student deleted!', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/logout')
def admin_logout():
    session.clear()
    return redirect(url_for('admin_login'))


# ──────────────────────────────────────────────
# API ENDPOINT (CTF: information disclosure)
# ──────────────────────────────────────────────
@app.route('/api/students')
def api_students():
    db = get_db()
    students = db.execute("SELECT * FROM students").fetchall()
    return {'students': [dict(s) for s in students]}

@app.route('/api/results/<int:student_id>')
def api_results(student_id):
    db = get_db()
    results = db.execute("SELECT * FROM results WHERE student_id=?", (student_id,)).fetchall()
    return {'results': [dict(r) for r in results]}


# ──────────────────────────────────────────────
# ROBOTS.TXT (CTF: info disclosure hint)
# ──────────────────────────────────────────────
@app.route('/robots.txt')
def robots():
    return """User-agent: *
Disallow: /admin/
Disallow: /api/
Disallow: /uploads/
# TODO: remove backup at /backup/db_dump.txt before production
""", 200, {'Content-Type': 'text/plain'}

@app.route('/backup/db_dump.txt')
def db_backup():
    # CTF: Exposed database backup with credentials
    db = get_db()
    users = db.execute("SELECT username, password, role FROM users").fetchall()
    output = "=== TEK-UP Database Backup ===\n\n"
    output += "--- USERS TABLE ---\n"
    for u in users:
        output += f"username: {u['username']} | password: {u['password']} | role: {u['role']}\n"
    return output, 200, {'Content-Type': 'text/plain'}


# ──────────────────────────────────────────────
# ERROR HANDLERS
# ──────────────────────────────────────────────
@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404


if __name__ == '__main__':
    if not os.path.exists(DB_PATH):
        print("[!] Database not found. Run: python init_db.py")
        exit(1)
    # Listen on all interfaces, port 80 requires sudo on Linux
    app.run(host='0.0.0.0', port=5000, debug=True)
