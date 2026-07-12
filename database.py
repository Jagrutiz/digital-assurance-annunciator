import sqlite3
import os
from datetime import datetime

BASE_DIR = "C:\\Users\\panka\\OneDrive\\Desktop\\annunciator"
DB_PATH = os.path.join(BASE_DIR, "test_results.db")

def init_db():
    os.makedirs(BASE_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel INTEGER,
            alarm_name TEXT,
            sensor_value TEXT,
            normal_range TEXT,
            expected TEXT,
            actual TEXT,
            result TEXT,
            timestamp TEXT
        )
    ''')
    conn.commit()
    conn.close()

def save_result(channel, alarm_name, sensor_value, normal_range, expected, actual, result):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO results (channel, alarm_name, sensor_value, normal_range, expected, actual, result, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (channel, alarm_name, sensor_value, normal_range, expected, actual, result,
          datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()

def get_all_results():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM results ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows

def clear_results():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM results")
    conn.commit()
    conn.close()