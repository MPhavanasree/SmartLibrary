from flask import Flask, request, redirect, render_template_string
import sqlite3
from datetime import date, timedelta

app = Flask(__name__)
DB = "library.db"


def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def setup():
    con = connect()

    con.execute("""
        CREATE TABLE IF NOT EXISTS books(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            available INTEGER DEFAULT 1
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS students(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS issues(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER,
            student_id INTEGER,
            issue_date TEXT,
            due_date TEXT,
            return_date TEXT
        )
    """)

    con.commit()
    con.close()


setup()


PAGE = """
<!DOCTYPE html>
<html>
<head>
<title>Smart Library Management System</title>

<style>
body {
    font-family: Arial;
    background: #f1f4f9;
    margin: 0;
    color: #263653;
}

header {
    background: #263b65;
    color: white;
    padding: 25px;
    text-align: center;
}

.container {
    max-width: 1100px;
    margin: 25px auto;
    padding: 15px;
}

.stats {
    display: flex;
    gap: 15px;
    flex-wrap: wrap;
}

.card {
    background: white;
    padding: 20px;
    border-radius: 10px;
    flex: 1;
    min-width: 130px;
    text-align: center;
    box-shadow: 0 2px 8px #ddd;
}

section {
    background: white;
    padding: 20px;
    margin-top: 20px;
    border-radius: 10px;
}

input, select {
    padding: 10px;
    margin: 5px;
    border: 1px solid #ccc;
    border-radius: 5px;
}

button {
    background: #263b65;
    color: white;
    padding: 10px 17px;
    border: none;
    border-radius: 5px;
    cursor: pointer;
}

table {
    width: 100%;
    border-collapse: collapse;
    margin-top: 15px;
}

td, th {
    padding: 11px;
    border-bottom: 1px solid #ddd;
    text-align: left;
}

h2 {
    color: #263b65;
}

.message {
    color: #187b45;
    font-weight: bold;
}
</style>
</head>

<body>

<header>
<h1>Smart Library Management System</h1>
<p>Digital Library Administration Portal</p>
</header>

<div class="container">

<div class="stats">
<div class="card"><h2>{{total}}</h2>Total Books</div>
<div class="card"><h2>{{available}}</h2>Available Books</div>
<div class="card"><h2>{{students_count}}</h2>Students</div>
<div class="card"><h2>{{issued}}</h2>Books Issued</div>
</div>

{% if message %}
<p class="message">{{message}}</p>
{% endif %}

<section>
<h2>Add New Book</h2>
<form action="/add_book" method="post">
<input name="title" placeholder="Book Title" required>
<input name="author" placeholder="Author Name" required>
<button>Add Book</button>
</form>
</section>

<section>
<h2>Register Student</h2>
<form action="/add_student" method="post">
<input name="name" placeholder="Student Name" required>
<input name="email" type="email" placeholder="Email">
<button>Register Student</button>
</form>
</section>

<section>
<h2>Search Books</h2>
<form method="get" action="/">
<input name="search" placeholder="Search by title or author">
<button>Search</button>
</form>

<table>
<tr>
<th>ID</th>
<th>Title</th>
<th>Author</th>
<th>Status</th>
</tr>

{% for b in books %}
<tr>
<td>{{b.id}}</td>
<td>{{b.title}}</td>
<td>{{b.author}}</td>
<td>{{"Available" if b.available else "Issued"}}</td>
</tr>
{% endfor %}
</table>
</section>

<section>
<h2>Issue a Book</h2>

<form action="/issue" method="post">

<select name="book_id" required>
<option value="">Select Book</option>
{% for b in books %}
{% if b.available %}
<option value="{{b.id}}">{{b.title}}</option>
{% endif %}
{% endfor %}
</select>

<select name="student_id" required>
<option value="">Select Student</option>
{% for s in students %}
<option value="{{s.id}}">{{s.name}}</option>
{% endfor %}
</select>

<button>Issue Book</button>
</form>
</section>

<section>
<h2>Issued Books</h2>

<table>
<tr>
<th>Book</th>
<th>Student</th>
<th>Issue Date</th>
<th>Due Date</th>
<th>Action</th>
</tr>

{% for i in active %}
<tr>
<td>{{i.title}}</td>
<td>{{i.name}}</td>
<td>{{i.issue_date}}</td>
<td>{{i.due_date}}</td>
<td>
<form action="/return/{{i.id}}" method="post">
<button>Return</button>
</form>
</td>
</tr>
{% endfor %}
</table>
</section>

<section>
<h2>Registered Students</h2>

<table>
<tr>
<th>ID</th>
<th>Name</th>
<th>Email</th>
</tr>

{% for s in students %}
<tr>
<td>{{s.id}}</td>
<td>{{s.name}}</td>
<td>{{s.email}}</td>
</tr>
{% endfor %}
</table>
</section>

<section>
<h2>Returned Books and Fines</h2>

<table>
<tr>
<th>Book</th>
<th>Student</th>
<th>Return Date</th>
<th>Fine</th>
</tr>

{% for i in returned %}
<tr>
<td>{{i.title}}</td>
<td>{{i.name}}</td>
<td>{{i.return_date}}</td>
<td>₹{{i.fine}}</td>
</tr>
{% endfor %}
</table>

<p>Fine rate: ₹5 per overdue day.</p>
</section>

</div>
</body>
</html>
"""


@app.route("/")
def home():

    con = connect()
    search = request.args.get("search", "")

    books = con.execute(
        """SELECT * FROM books
        WHERE title LIKE ? OR author LIKE ?""",
        (f"%{search}%", f"%{search}%")
    ).fetchall()

    students = con.execute(
        "SELECT * FROM students"
    ).fetchall()

    active = con.execute("""
        SELECT issues.id, books.title, students.name,
        issues.issue_date, issues.due_date
        FROM issues
        JOIN books ON books.id=issues.book_id
        JOIN students ON students.id=issues.student_id
        WHERE issues.return_date IS NULL
    """).fetchall()

    returned_rows = con.execute("""
        SELECT books.title, students.name,
        issues.return_date, issues.due_date
        FROM issues
        JOIN books ON books.id=issues.book_id
        JOIN students ON students.id=issues.student_id
        WHERE issues.return_date IS NOT NULL
    """).fetchall()

    returned = []

    for i in returned_rows:
        late = max(
            0,
            (date.fromisoformat(i["return_date"]) -
             date.fromisoformat(i["due_date"])).days
        )

        returned.append({
            "title": i["title"],
            "name": i["name"],
            "return_date": i["return_date"],
            "fine": late * 5
        })

    total = con.execute(
        "SELECT COUNT(*) FROM books"
    ).fetchone()[0]

    available = con.execute(
        "SELECT COUNT(*) FROM books WHERE available=1"
    ).fetchone()[0]

    students_count = len(students)
    issued = len(active)

    message = request.args.get("message", "")

    con.close()

    return render_template_string(
        PAGE,
        books=books,
        students=students,
        active=active,
        returned=returned,
        total=total,
        available=available,
        students_count=students_count,
        issued=issued,
        message=message
    )


@app.route("/add_book", methods=["POST"])
def add_book():

    con = connect()

    con.execute(
        "INSERT INTO books(title,author) VALUES(?,?)",
        (request.form["title"], request.form["author"])
    )

    con.commit()
    con.close()

    return redirect("/?message=Book+added+successfully")


@app.route("/add_student", methods=["POST"])
def add_student():

    con = connect()

    con.execute(
        "INSERT INTO students(name,email) VALUES(?,?)",
        (request.form["name"], request.form["email"])
    )

    con.commit()
    con.close()

    return redirect("/?message=Student+registered+successfully")


@app.route("/issue", methods=["POST"])
def issue():

    con = connect()

    book_id = request.form["book_id"]
    student_id = request.form["student_id"]

    book = con.execute(
        "SELECT * FROM books WHERE id=? AND available=1",
        (book_id,)
    ).fetchone()

    student = con.execute(
        "SELECT * FROM students WHERE id=?",
        (student_id,)
    ).fetchone()

    if not book or not student:
        con.close()
        return redirect("/?message=Invalid+book+or+student")

    today = date.today()
    due = today + timedelta(days=14)

    con.execute("""
        INSERT INTO issues(
            book_id, student_id, issue_date, due_date
        )
        VALUES(?,?,?,?)
    """, (
        book_id,
        student_id,
        today.isoformat(),
        due.isoformat()
    ))

    con.execute(
        "UPDATE books SET available=0 WHERE id=?",
        (book_id,)
    )

    con.commit()
    con.close()

    return redirect("/?message=Book+issued+successfully")


@app.route("/return/<int:issue_id>", methods=["POST"])
def return_book(issue_id):

    con = connect()

    record = con.execute(
        """SELECT book_id FROM issues
        WHERE id=? AND return_date IS NULL""",
        (issue_id,)
    ).fetchone()

    if not record:
        con.close()
        return redirect("/?message=Invalid+return+record")

    con.execute(
        "UPDATE issues SET return_date=? WHERE id=?",
        (date.today().isoformat(), issue_id)
    )

    con.execute(
        "UPDATE books SET available=1 WHERE id=?",
        (record["book_id"],)
    )

    con.commit()
    con.close()

    return redirect("/?message=Book+returned+successfully")


if __name__ == "__main__":
    app.run(debug=True)