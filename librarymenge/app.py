# # app.py
# from flask import Flask, request, render_template

# app = Flask(__name__)

# @app.route("/")
# def home():
    
#     return render_template("form.html")

# @app.route("/submit", methods=["POST"])
# def submit():
#     # Access the value entered in the input
#     username = request.form["username"]
#     return render_template("admin_dashboard.html", username=username)
    

# if __name__ == "__main__":
#     app.run(debug=True)




from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
import MySQLdb.cursors
import os
from datetime import date

app = Flask(__name__)
app.secret_key = 'abhishek'

# MySQL Configuration
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = os.getenv("USER")
app.config['MYSQL_PASSWORD'] = os.getenv("PASSWORD")
app.config['MYSQL_DB'] = os.getenv("DATABASE")

mysql = MySQL(app)


@app.route("/")
def home():
    
    return render_template("form.html")



@app.route("/submit", methods=["POST"])
def submit():
    # Access the value entered in the input
   
    username = request.form['username']
    password = request.form['password']
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT * FROM users WHERE username=%s AND password=%s', (username, password))
    user = cursor.fetchone()
    if user:
        session['loggedin'] = True
        session['id'] = user['id']
        session['username'] = user['username']
        session['role'] = user['role']
        return redirect('/admin_dashboard' if user['role']=='admin' else '/student_dashboard')
    else:
            flash('Invalid credentials!')
    return render_template('form.html')
    
    

# Login Route
# @app.route('/sumit', methods=['GET', 'POST'])
# def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM users WHERE username=%s AND password=%s', (username, password))
        user = cursor.fetchone()
        if user:
            session['loggedin'] = True
            session['id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            return redirect('/admin_dashboard' if user['role']=='admin' else '/student_dashboard')
        else:
            flash('Invalid credentials!')
    return render_template('login.html')

# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# Admin Dashboard
@app.route('/admin_dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect('/')
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT * FROM books')
    books = cursor.fetchall()
    return render_template('admin_dashboard.html', username=session['username'], books=books)

# Student Dashboard
@app.route('/student_dashboard')
def student_dashboard():
    if session.get('role') != 'student':
        return redirect('/')
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT * FROM books')
    books = cursor.fetchall()
    user = session["username"]

    query = '''SELECT ib.id, b.title, u.username, ib.issue_date, ib.return_date
           FROM issued_books ib
           JOIN books b ON ib.book_id = b.id
           JOIN users u ON ib.user_id = u.id
           WHERE u.username = %s'''

    cursor.execute(query, (user,))   # Pass user as a tuple
    issued = cursor.fetchall()
    return render_template('student_dashboard.html', username=session['username'], issued_books=issued, books=books)

# Manage Books (Admin)
@app.route('/books', methods=['GET', 'POST'])
def books():
    if session.get('role') != 'admin':
        return redirect('/books')
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        copies = request.form['copies']
        cursor.execute('INSERT INTO books(title,author,copies) VALUES(%s,%s,%s)', (title, author, copies))
        mysql.connection.commit()
        flash('Book added successfully!')
        return redirect('/books')
    cursor.execute('SELECT * FROM books')
    all_books = cursor.fetchall()
    return render_template('books.html', books=all_books)

# Issue Book (Student)
@app.route('/issue/<int:book_id>')
def issue_book(book_id):
    if session.get('role') != 'student':
        return redirect('/')
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('INSERT INTO issued_books(book_id,user_id,issue_date) VALUES(%s,%s,%s)',
                   (book_id, session['id'], date.today()))
    mysql.connection.commit()
    flash('Book issued successfully!')
  # Assume session["username"] has the logged-in user
    user = session["username"]

    query = '''SELECT ib.id, b.title, u.username, ib.issue_date, ib.return_date
           FROM issued_books ib
           JOIN books b ON ib.book_id = b.id
           JOIN users u ON ib.user_id = u.id
           WHERE u.username = %s'''

    cursor.execute(query, (user,))   # Pass user as a tuple


    issued = cursor.fetchall()
    cursor.execute('SELECT * FROM books')
    all_books = cursor.fetchall()
   
    return render_template('student_dashboard.html', issued_books=issued, books=all_books)

    

# Return Book (Student)
@app.route('/return/<int:issue_id>')
def return_book(issue_id):
    if session.get('role') != 'student':
        return redirect('/')
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('UPDATE issued_books SET return_date=%s WHERE id=%s', (date.today(), issue_id))
    mysql.connection.commit()
    flash('Book returned successfully!')
    cursor.execute('''SELECT ib.id, b.title, u.username, ib.issue_date, ib.return_date
                      FROM issued_books ib
                      JOIN books b ON ib.book_id=b.id
                      JOIN users u ON ib.user_id=u.id''')
    issued = cursor.fetchall()
    cursor.execute('SELECT * FROM books')
    all_books = cursor.fetchall()
   
    return render_template('student_dashboard.html', issued_books=issued, books=all_books)

# View Issued Books (Admin)
@app.route('/issued_books')
def issued_books():
    if session.get('role') != 'admin':
        return redirect('/')
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('''SELECT ib.id, b.title, u.username, ib.issue_date, ib.return_date
                      FROM issued_books ib
                      JOIN books b ON ib.book_id=b.id
                      JOIN users u ON ib.user_id=u.id''')
    issued = cursor.fetchall()
    return render_template('issued_books.html', issued=issued)

# View Students (Admin)
@app.route('/students')
def students():
    if session.get('role') != 'admin':
        return redirect('/')
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute("SELECT * FROM users WHERE role='student'")
    students = cursor.fetchall()
    return render_template('students.html', students=students)

if __name__ == "__main__":
    app.run(debug=True)
