from flask import Flask, render_template, request, redirect, session, url_for, flash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'harsh_project_key'  # Secret key for session management

# --- Database Connection Helper ---
def get_db_connection():
    conn = sqlite3.connect('quiz_system.db')
    conn.row_factory = sqlite3.Row
    return conn

# --- Initialize Database (Runs automatically) ---
def init_db():
    conn = get_db_connection()
    
    # 1. Create Users Table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'student'
        )
    ''')
    
    # 2. Create Questions Table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_text TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_option TEXT NOT NULL
        )
    ''')
    
    # 3. Create Results Table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            score INTEGER,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 4. Add Demo Data if Admin is missing
    cur = conn.cursor()
    cur.execute("SELECT count(*) FROM users")
    if cur.fetchone()[0] == 0:
        print("Initializing Demo Data...")
        # Add Admin & Student
        conn.execute("INSERT INTO users (username, password, role) VALUES ('admin', 'admin123', 'admin')")
        conn.execute("INSERT INTO users (username, password, role) VALUES ('student', '1234', 'student')")
        
        # Add Sample Questions
        sample_qs = [
            ('What is the capital of India?', 'Mumbai', 'Delhi', 'Chennai', 'Kolkata', 'B'),
            ('Which data type is immutable in Python?', 'List', 'Dictionary', 'Tuple', 'Set', 'C'),
            ('Flask is a micro web framework written in?', 'Java', 'C++', 'Python', 'Ruby', 'C')
        ]
        conn.executemany('INSERT INTO questions (question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (?,?,?,?,?,?)', sample_qs)
        print("Database initialized successfully!")
        
    conn.commit()
    conn.close()

# --- Application Routes ---

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password)).fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password!')
            
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    conn = get_db_connection()
    
    if session['role'] == 'admin':
        # Admin sees all questions
        questions = conn.execute('SELECT * FROM questions').fetchall()
        conn.close()
        return render_template('dashboard.html', user=session, questions=questions)
    else:
        # Student sees their past results
        results = conn.execute('SELECT * FROM results WHERE user_id = ? ORDER BY date DESC', (session['user_id'],)).fetchall()
        conn.close()
        return render_template('dashboard.html', user=session, results=results)

@app.route('/add_question', methods=['POST'])
def add_question():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    
    conn = get_db_connection()
    conn.execute('INSERT INTO questions (question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (?,?,?,?,?,?)',
                 (request.form['q_text'], request.form['opt_a'], request.form['opt_b'], 
                  request.form['opt_c'], request.form['opt_d'], request.form['correct']))
    conn.commit()
    conn.close()
    flash('Question added successfully!')
    return redirect(url_for('dashboard'))

@app.route('/quiz', methods=['GET', 'POST'])
def quiz():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    conn = get_db_connection()
    
    if request.method == 'POST':
        score = 0
        questions = conn.execute('SELECT * FROM questions').fetchall()
        total_questions = len(questions)
        
        for q in questions:
            # Check user answer against correct option
            user_answer = request.form.get(f"q_{q['id']}")
            if user_answer == q['correct_option']:
                score += 1
        
        conn.execute('INSERT INTO results (user_id, score) VALUES (?, ?)', (session['user_id'], score))
        conn.commit()
        conn.close()
        return render_template('result.html', score=score, total=total_questions)
    
    # GET: Show quiz
    questions = conn.execute('SELECT * FROM questions').fetchall()
    conn.close()
    return render_template('quiz.html', questions=questions)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    init_db()  # Setup database on start
    app.run(debug=True)