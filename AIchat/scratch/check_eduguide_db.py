import mysql.connector

try:
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="eduguide_db"
    )
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES")
    tables = cursor.fetchall()
    print("Tables in eduguide_db:")
    for (table,) in tables:
        print(f"- {table}")
    cursor.close()
    conn.close()
except Exception as e:
    print(f"Error: {e}")
