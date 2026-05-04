import mysql.connector

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "eduguide_db"
}

def fix_db():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Check if session_id exists
        cursor.execute("SHOW COLUMNS FROM chat_history LIKE 'session_id'")
        result = cursor.fetchone()
        
        if not result:
            print("Adding session_id column...")
            cursor.execute("ALTER TABLE chat_history ADD COLUMN session_id VARCHAR(100) NOT NULL DEFAULT 'legacy' AFTER id")
            conn.commit()
            print("Column added successfully.")
        else:
            print("session_id column already exists.")
            
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    fix_db()
