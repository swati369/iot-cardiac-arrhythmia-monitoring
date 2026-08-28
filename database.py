import sqlite3
import hashlib
from datetime import datetime

def init_db():
    conn = sqlite3.connect('health_monitoring.db')
    c = conn.cursor()
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  email TEXT UNIQUE NOT NULL,
                  password_hash TEXT NOT NULL,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    # Patient data table
    c.execute('''CREATE TABLE IF NOT EXISTS patient_data
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  name TEXT NOT NULL,
                  age INTEGER NOT NULL,
                  gender TEXT NOT NULL,
                  height REAL NOT NULL,
                  weight REAL NOT NULL,
                  ecg_data TEXT NOT NULL,
                  heart_rate INTEGER NOT NULL,
                  temperature REAL NOT NULL,
                  history_cardiac INTEGER NOT NULL,
                  prediction_result TEXT NOT NULL,
                  risk_level TEXT NOT NULL,
                  deviation_percentage REAL NOT NULL,
                  encrypted_data TEXT NOT NULL,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (user_id) REFERENCES users (id))''')
    
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password, password_hash):
    return hash_password(password) == password_hash