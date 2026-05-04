import mysql.connector

def check_columns(table_name):
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="fb_db"
        )
        cursor = conn.cursor()
        cursor.execute(f"DESCRIBE {table_name}")
        columns = cursor.fetchall()
        print(f"\nColumns in {table_name}:")
        for col in columns:
            print(f"- {col[0]} ({col[1]})")
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error checking {table_name}: {e}")

tables = ["courses", "faq", "learned_knowledge", "student_inquiries", "unknown_questions"]
for t in tables:
    check_columns(t)
