import mysql.connector
import os
from werkzeug.security import generate_password_hash, check_password_hash

# Database configuration
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "eduguide_db"
}

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)

def init_db():
    """Initialize the database and create tables if they don't exist"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Courses table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id INT AUTO_INCREMENT PRIMARY KEY,
            course_name VARCHAR(255) NOT NULL,
            duration VARCHAR(100),
            fee VARCHAR(100),
            entry_requirement TEXT,
            career_path TEXT,
            subjects TEXT
        )
    """)
    
    # Check if subjects column exists for existing databases
    try:
        cursor.execute("ALTER TABLE courses ADD COLUMN subjects TEXT")
    except:
        pass
    
    # FAQ table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS faq (
            id INT AUTO_INCREMENT PRIMARY KEY,
            question TEXT NOT NULL,
            answer TEXT NOT NULL
        )
    """)
    
    # Unknown Questions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS unknown_questions (
            id INT AUTO_INCREMENT PRIMARY KEY,
            question TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Student Inquiries table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS student_inquiries (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_name VARCHAR(255) NOT NULL,
            phone VARCHAR(50) NOT NULL,
            course VARCHAR(255),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Learned Knowledge table (ML/Automatic Learning)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS learned_knowledge (
            id INT AUTO_INCREMENT PRIMARY KEY,
            category VARCHAR(255) NOT NULL,
            fact TEXT NOT NULL,
            source_message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Chat History table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INT AUTO_INCREMENT PRIMARY KEY,
            session_id VARCHAR(100) NOT NULL,
            role ENUM('user', 'bot') NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Multimedia Logs table (Voice/Images)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS multimedia_logs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            file_type ENUM('image', 'audio') NOT NULL,
            file_path VARCHAR(255) NOT NULL,
            transcription TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Settings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            id INT AUTO_INCREMENT PRIMARY KEY,
            setting_key VARCHAR(100) UNIQUE NOT NULL,
            setting_value TEXT
        )
    """)

    # Admins table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            email VARCHAR(255) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Seed initial settings if empty
    cursor.execute("SELECT COUNT(*) FROM settings")
    if cursor.fetchone()[0] == 0:
        initial_settings = [
            ("site_name", "EduLearn AI"),
            ("bot_name", "EduLearn Assistant"),
            ("admin_email", "admin@edulearn.com")
        ]
        cursor.executemany("INSERT INTO settings (setting_key, setting_value) VALUES (%s, %s)", initial_settings)
    
    # Seed initial courses if empty
    cursor.execute("SELECT COUNT(*) FROM courses")
    if cursor.fetchone()[0] == 0:
        initial_courses = [
            ("HND Computing", "2 Years", "$5000/yr", "3 A-Levels", "Software Engineer, Web Dev", "Programming Essentials, Database Systems, Computer Networking, Web Development, Data Structures"),
            ("Diploma in Business", "1 Year", "$3500/yr", "O-Levels", "Business Analyst, Manager", "Marketing Principles, Financial Accounting, Management Ethics, HR Management, Business Law"),
            ("English Certificate", "6 Months", "$1500", "None", "Translator, Tutor", "Grammar & Syntax, Phonetics, Creative Writing, Business Communication, Literature Analysis"),
            ("Diploma in IT", "1 Year", "$4000/yr", "High School Diploma", "IT Support, Network Tech", "Hardware Maintenance, OS Concepts, Cybersecurity Basics, Python Programming, Cloud Computing")
        ]
        cursor.executemany("""
            INSERT INTO courses (course_name, duration, fee, entry_requirement, career_path, subjects)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, initial_courses)
        
    # Seed initial FAQs if empty
    cursor.execute("SELECT COUNT(*) FROM faq")
    if cursor.fetchone()[0] == 0:
        initial_faqs = [
            ("What is EduLearn?", "EduLearn is a premium educational consulting firm helping students find the best global courses."),
            ("Where are you located?", "We have offices in London, New York, and Dubai, but we offer virtual consulting globally."),
            ("How do I apply?", "You can apply directly through our website or send an inquiry and our consultant will call you.")
        ]
        cursor.executemany("INSERT INTO faq (question, answer) VALUES (%s, %s)", initial_faqs)
    
    conn.commit()
    conn.close()

def get_admin_count():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM admins")
    count = cursor.fetchone()[0]
    conn.close()
    return count

def register_admin(username, password):
    conn = get_connection()
    cursor = conn.cursor()
    hashed_password = generate_password_hash(password)
    try:
        cursor.execute("INSERT INTO admins (username, password) VALUES (%s, %s)", (username, hashed_password))
        conn.commit()
        success = True
    except mysql.connector.Error:
        success = False
    conn.close()
    return success

def authenticate_admin(username, password):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, password FROM admins WHERE username = %s", (username,))
    result = cursor.fetchone()
    conn.close()
    
    if result:
        admin_id, hashed_password = result
        if check_password_hash(hashed_password, password):
            return admin_id
    return None

def register_user(username, email, password):
    conn = get_connection()
    cursor = conn.cursor()
    hashed_password = generate_password_hash(password)
    try:
        cursor.execute("INSERT INTO users (username, email, password) VALUES (%s, %s, %s)", (username, email, hashed_password))
        conn.commit()
        success = True
    except mysql.connector.Error:
        success = False
    conn.close()
    return success

def authenticate_user(username, password):
    conn = get_connection()
    cursor = conn.cursor()
    # Allow login with either username or email
    cursor.execute("SELECT id, username, password FROM users WHERE username = %s OR email = %s", (username, username))
    result = cursor.fetchone()
    conn.close()
    
    if result:
        user_id, uname, hashed_password = result
        if check_password_hash(hashed_password, password):
            return user_id, uname
    return None, None

def get_all_courses():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM courses")
    data = cursor.fetchall()
    conn.close()
    return data

def search_course(keyword):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM courses WHERE LOWER(course_name) LIKE %s",
        ("%" + keyword.lower() + "%",)
    )
    data = cursor.fetchone()
    conn.close()
    return data
def delete_course(course_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM courses WHERE id = %s", (course_id,))
    conn.commit()
    conn.close()

def add_course(course_name, duration, fee, entry_requirement, career_path, subjects):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO courses 
        (course_name, duration, fee, entry_requirement, career_path, subjects)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (course_name, duration, fee, entry_requirement, career_path, subjects))
    conn.commit()
    conn.close()

def get_faq_answer(user_question):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT question, answer FROM faq")
    faqs = cursor.fetchall()
    conn.close()

    user_question = user_question.lower()
    for question, answer in faqs:
        if question.lower() in user_question or user_question in question.lower():
            return answer
    return None

def add_faq(question, answer):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO faq (question, answer) VALUES (%s, %s)",
        (question, answer)
    )
    conn.commit()
    conn.close()

def save_unknown_question(question):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO unknown_questions (question) VALUES (%s)",
        (question,)
    )
    conn.commit()
    conn.close()

def get_unknown_questions():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM unknown_questions ORDER BY id DESC")
    data = cursor.fetchall()
    conn.close()
    return data

def get_all_unknown_questions():
    """Alias for get_unknown_questions used in dashboard"""
    return get_unknown_questions()

def save_inquiry(name, phone, course):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO student_inquiries (student_name, phone, course)
        VALUES (%s, %s, %s)
    """, (name, phone, course))
    conn.commit()
    conn.close()

def get_all_student_inquiries():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM student_inquiries ORDER BY id DESC")
    data = cursor.fetchall()
    conn.close()
    return data

def save_learned_fact(category, fact, source_message):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO learned_knowledge (category, fact, source_message)
        VALUES (%s, %s, %s)
    """, (category, fact, source_message))
    conn.commit()
    conn.close()

def save_multimedia_log(file_type, file_path, transcription=None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO multimedia_logs (file_type, file_path, transcription)
        VALUES (%s, %s, %s)
    """, (file_type, file_path, transcription))
    conn.commit()
    conn.close()

def get_all_multimedia_logs():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM multimedia_logs ORDER BY id DESC")
    data = cursor.fetchall()
    conn.close()
    return data

def get_learned_knowledge():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT category, fact FROM learned_knowledge")
    data = cursor.fetchall()
    conn.close()
    return data

def get_all_settings():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT setting_key, setting_value FROM settings")
    data = dict(cursor.fetchall())
    conn.close()
    return data

def update_setting(key, value):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE settings SET setting_value = %s WHERE setting_key = %s", (value, key))
    conn.commit()
    conn.close()

def save_chat_message(role, message, session_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO chat_history (session_id, role, message) VALUES (%s, %s, %s)", (session_id, role, message))
    conn.commit()
    conn.close()

def get_chat_history(session_id, limit=50):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT role, message, created_at FROM chat_history WHERE session_id = %s ORDER BY id ASC LIMIT %s", (session_id, limit))
    data = cursor.fetchall()
    conn.close()
    return data

def get_all_conversations():
    conn = get_connection()
    cursor = conn.cursor()
    # Get unique session_ids with the first message and timestamp
    cursor.execute("""
        SELECT session_id, message, created_at 
        FROM chat_history 
        WHERE id IN (
            SELECT MIN(id) 
            FROM chat_history 
            GROUP BY session_id
        )
        ORDER BY created_at DESC
    """)
    data = cursor.fetchall()
    conn.close()
    return data
