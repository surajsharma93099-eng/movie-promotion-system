from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3

app = Flask(__name__)
app.secret_key = "secret_movie_promo_key"
DB_NAME = "database.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS companies (
        company_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL
    )''')
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS admins (
        admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id INTEGER,
        name TEXT NOT NULL,
        username TEXT UNIQUE NOT NULL,
        FOREIGN KEY (company_id) REFERENCES companies(company_id)
    )''')
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS clients (
        client_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT
    )''')
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS movies (
        movie_id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER,
        title TEXT NOT NULL,
        genre TEXT NOT NULL,
        release_date TEXT,
        status TEXT DEFAULT 'Pending',
        FOREIGN KEY (client_id) REFERENCES clients(client_id)
    )''')
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS promotions (
        promotion_id INTEGER PRIMARY KEY AUTOINCREMENT,
        movie_id INTEGER,
        admin_id INTEGER,
        platform TEXT NOT NULL,
        budget REAL NOT NULL,
        status TEXT DEFAULT 'Active',
        FOREIGN KEY (movie_id) REFERENCES movies(movie_id),
        FOREIGN KEY (admin_id) REFERENCES admins(admin_id)
    )''')
    
    cursor.execute("SELECT COUNT(*) FROM companies")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO companies (name, email) VALUES ('Prime Media Promotions', 'contact@primemedia.com')")
        cursor.execute("INSERT INTO admins (company_id, name, username) VALUES (1, 'Main Admin', 'admin')")
    
    conn.commit()
    conn.close()

@app.route('/')
def index():
    conn = get_db()
    
    # Live promotions list
    promotions = conn.execute('''
        SELECT p.promotion_id, m.title, m.genre, p.platform, p.budget, p.status 
        FROM promotions p 
        JOIN movies m ON p.movie_id = m.movie_id
    ''').fetchall()
    
    # Real database counts
    total_campaigns = len(promotions)
    total_budget = conn.execute("SELECT COALESCE(SUM(budget), 0) FROM promotions").fetchone()[0]
    total_movies = conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0]
    
    conn.close()
    
    return render_template(
        'index.html', 
        promotions=promotions,
        total_campaigns=total_campaigns,
        total_budget=total_budget,
        total_movies=total_movies
    )

@app.route('/company', methods=['GET', 'POST'])
def company_profile():
    conn = get_db()
    if request.method == 'POST':
        c_name = request.form['company_name']
        c_email = request.form['email']
        conn.execute("UPDATE companies SET name = ?, email = ? WHERE company_id = 1", (c_name, c_email))
        conn.commit()
        flash("Company Profile Updated Successfully!", "info")
    
    company = conn.execute("SELECT * FROM companies WHERE company_id = 1").fetchone()
    conn.close()
    return render_template('company.html', company=company)

@app.route('/submit-movie', methods=['GET', 'POST'])
def submit_movie():
    if request.method == 'POST':
        client_name = request.form['client_name']
        email = request.form['email']
        title = request.form['title']
        genre = request.form['genre']
        release_date = request.form['release_date']
        
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute("SELECT client_id FROM clients WHERE email = ?", (email,))
        client = cursor.fetchone()
        if client:
            client_id = client['client_id']
        else:
            cursor.execute("INSERT INTO clients (name, email) VALUES (?, ?)", (client_name, email))
            client_id = cursor.lastrowid
            
        cursor.execute("INSERT INTO movies (client_id, title, genre, release_date) VALUES (?, ?, ?, ?)",
                       (client_id, title, genre, release_date))
        conn.commit()
        conn.close()
        
        flash("Movie submitted successfully! Pending admin approval.", "success")
        return redirect(url_for('submit_movie'))
        
    return render_template('submit_movie.html')

@app.route('/admin')
def admin_panel():
    conn = get_db()
    movies = conn.execute('''
        SELECT m.movie_id, m.title, m.genre, m.release_date, m.status, c.name as client_name 
        FROM movies m 
        JOIN clients c ON m.client_id = c.client_id
    ''').fetchall()
    conn.close()
    return render_template('admin.html', movies=movies)

@app.route('/admin/action/<int:movie_id>/<string:action>')
def movie_action(movie_id, action):
    status = 'Approved' if action == 'approve' else 'Rejected'
    conn = get_db()
    conn.execute("UPDATE movies SET status = ? WHERE movie_id = ?", (status, movie_id))
    conn.commit()
    conn.close()
    flash(f"Movie status updated to {status}.", "info")
    return redirect(url_for('admin_panel'))

@app.route('/admin/publish-promotion', methods=['POST'])
def publish_promotion():
    movie_id = request.form['movie_id']
    platform = request.form['platform']
    budget = request.form['budget']
    
    conn = get_db()
    conn.execute("INSERT INTO promotions (movie_id, admin_id, platform, budget, status) VALUES (?, 1, ?, ?, 'Active')",
                 (movie_id, platform, budget))
    conn.commit()
    conn.close()
    
    flash("Promotion campaign started successfully!", "success")
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)