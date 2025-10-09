from flask import Flask, render_template, request, redirect
import sqlite3
import joblib
import numpy as np
import os

app = Flask(__name__)

DB_PATH = 'employee_performance.db'

model = joblib.load('model/performance_model.pkl')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            department TEXT NOT NULL,
            attendance REAL NOT NULL,
            task_efficiency REAL NOT NULL,
            teamwork REAL NOT NULL,
            initiative REAL NOT NULL,
            project_quality REAL NOT NULL,
            predicted_score REAL NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/add_employee', methods=['GET', 'POST'])
def add_employee():
    if request.method == 'POST':
        name = request.form['name']
        department = request.form['department']
        attendance = float(request.form['attendance'])
        task_efficiency = float(request.form['task_efficiency'])
        teamwork = float(request.form['teamwork'])
        initiative = float(request.form['initiative'])
        project_quality = float(request.form['project_quality'])

        features = np.array([[attendance, task_efficiency, teamwork, initiative, project_quality]])
        predicted_score = float(model.predict(features)[0])

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO employees
            (name, department, attendance, task_efficiency, teamwork, initiative, project_quality, predicted_score)
            VALUES (?,?,?,?,?,?,?,?)
        """, (name, department, attendance, task_efficiency, teamwork, initiative, project_quality, predicted_score))
        conn.commit()
        conn.close()

        return redirect('/report')

    return render_template('add_employee.html')

@app.route('/evaluate', methods=['GET', 'POST'])
def evaluate():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, department FROM employees")
    employees = cursor.fetchall()
    conn.close()

    if request.method == 'POST':
        emp_id = request.form['employee_id']
        task_efficiency = float(request.form['task_efficiency'])
        teamwork = float(request.form['teamwork'])
        project_quality = float(request.form['project_quality'])

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE employees
            SET task_efficiency=?, teamwork=?, project_quality=?
            WHERE id=?
        """, (task_efficiency, teamwork, project_quality, emp_id))
        conn.commit()

        cursor.execute("SELECT attendance, task_efficiency, teamwork, initiative, project_quality FROM employees WHERE id=?", (emp_id,))
        emp_data = cursor.fetchone()
        features = np.array([[emp_data['attendance'], emp_data['task_efficiency'], emp_data['teamwork'], emp_data['initiative'], emp_data['project_quality']]])
        new_score = float(model.predict(features)[0])

        cursor.execute("UPDATE employees SET predicted_score=? WHERE id=?", (new_score, emp_id))
        conn.commit()
        conn.close()

        return redirect('/report')

    return render_template('evaluate.html', employees=employees)

@app.route('/report')
def report():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM employees")
    employees = cursor.fetchall()
    conn.close()
    return render_template('report.html', employees=employees)

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
