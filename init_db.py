"""
TEK-UP CTF - Database Initialization
"""
import sqlite3, os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ctf.db')

def init_database():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin','student'))
    )''')
    c.execute('''CREATE TABLE students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        moy REAL DEFAULT 0.0
    )''')
    c.execute('''CREATE TABLE results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        course TEXT NOT NULL,
        grade REAL NOT NULL,
        file_path TEXT,
        FOREIGN KEY (student_id) REFERENCES students(id)
    )''')
    admins = [('admin','admin123','admin'),('prof_tekup','tekup2024','admin')]
    students = [
        ('elyes','elyes123','student','Elyes Ben Ali',14.75),
        ('amine','amine456','student','Amine Khelifi',12.50),
        ('sara','sara789','student','Sara Mansouri',16.20),
        ('youssef','youssef321','student','Youssef Trabelsi',11.00),
        ('nour','nour654','student','Nour El Houda',15.80),
        ('mehdi','mehdi111','student','Mehdi Bouazizi',13.25),
        ('ines','ines222','student','Ines Chaabane',17.00),
        ('omar','omar333','student','Omar Jaziri',9.50),
    ]
    for u,p,r in admins:
        c.execute("INSERT INTO users (username,password,role) VALUES (?,?,?)",(u,p,r))
    for u,p,r,name,moy in students:
        c.execute("INSERT INTO users (username,password,role) VALUES (?,?,?)",(u,p,r))
        c.execute("INSERT INTO students (name,moy) VALUES (?,?)",(name,moy))
    grades = {
        1:[('Mathematics',15.0),('Physics',14.5),('Programming',16.0),('Networks',13.5)],
        2:[('Mathematics',12.0),('Physics',11.0),('Programming',14.0),('Networks',13.0)],
        3:[('Mathematics',17.0),('Physics',15.5),('Programming',18.0),('Networks',14.5)],
        4:[('Mathematics',10.0),('Physics',9.5),('Programming',13.0),('Networks',11.5)],
        5:[('Mathematics',16.0),('Physics',15.0),('Programming',17.0),('Networks',15.0)],
        6:[('Mathematics',13.0),('Physics',12.5),('Programming',15.0),('Networks',12.5)],
        7:[('Mathematics',18.0),('Physics',16.0),('Programming',17.5),('Networks',16.5)],
        8:[('Mathematics',8.0),('Physics',9.0),('Programming',12.0),('Networks',9.0)],
    }
    for sid, courses in grades.items():
        for course, grade in courses:
            c.execute("INSERT INTO results (student_id,course,grade) VALUES (?,?,?)",(sid,course,grade))
    conn.commit()
    conn.close()
    print("[+] Database initialized!")
    print("[+] Admins: admin/admin123, prof_tekup/tekup2024")
    for u,p,_,n,_ in students:
        print(f"    Student: {u}/{p} ({n})")

if __name__ == '__main__':
    init_database()
