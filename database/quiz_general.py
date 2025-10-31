import sqlite3

DB_PATH = "database_files/quiz_data.db"

# Initialize the database
def initialize_database():
    try : 
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                subject TEXT NOT NULL,
                topic TEXT NOT NULL,
                level TEXT NOT NULL,
                understanding TEXT NOT NULL,
                focus TEXT NOT NULL,
                n_ques INTEGER NOT NULL,
                score INTEGER NOT NULL
            )
        ''')
        conn.commit()
        conn.close()
    
    except Exception as e:
        print("Error creating table: ", e)  

# Register a new user
def update_student_data(user_data):
    try:
        print('user_data:',user_data)
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('INSERT INTO users (name,email,subject,topic,level,understanding,focus,n_ques,score) VALUES (?,?, ?, ?, ?, ?, ?, ?, ?)', user_data)
        conn.commit()
        conn.close()
        return True, "Data inserted successfully"
    except Exception as e:
        print(e)
        return False,"Data insertion failed"

# Fetch all user data
def fetch_user_data(email):
    try : 
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ? ",(email,))
        rows = cursor.fetchall()
        conn.close()
        return True, rows
    except Exception as e:
        return False, None

# Fetch all user data
def fetch_all_user_data():
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users')
        rows = cursor.fetchall()
        conn.close()
        return True, rows
    except Exception as e:
        return False, None