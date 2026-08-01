from flask import Flask, render_template, jsonify
import mysql.connector
from mysql.connector import Error
import subprocess
import threading
import time

app = Flask(__name__, template_folder='templates')

db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'ROOT',  
    'database': 'telecon_db'
}

def get_db_connection():
    return mysql.connector.connect(**db_config)

def check_network(ip):
    try:
        output = subprocess.run(['ping', '-n', '1', '-w', '1000', ip], capture_output=True, text=True)
        return "Active" if output.returncode == 0 else "Down"
    except Exception as e:
        print(f"Ping Error for {ip}: {e}")
        return "Down"

def auto_monitor_worker():
    """Background mein monitor karne wala function"""
    while True:
        try:
            db = get_db_connection()
            cursor = db.cursor(dictionary=True)
            cursor.execute("SELECT id, ip_address FROM network_nodes")
            nodes = cursor.fetchall()

            for node in nodes:
                new_status = check_network(node['ip_address'])
                cursor.execute("UPDATE network_nodes SET status = %s WHERE id = %s", (new_status, node['id']))
            
            db.commit()
            cursor.close()
            db.close()
        except Error as e:
            print(f"Monitor Error: {e}")
        
        time.sleep(10) 

monitor_thread = threading.Thread(target=auto_monitor_worker, daemon=True)
monitor_thread.start()

@app.route('/')
def home():
    return render_template('dashboard.html')

@app.route('/get_network_status')
def get_network_status():
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM network_nodes")
        nodes = cursor.fetchall()
        cursor.close()
        db.close()
        return jsonify(nodes)
    except Error as e:
        print(f"API Error: {e}")
        return jsonify([])

if __name__ == '__main__':
    app.run(debug=True)