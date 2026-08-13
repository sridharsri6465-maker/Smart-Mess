from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secret"

def get_db():
    return sqlite3.connect("database.db")

# INIT DB
def init_db():
    conn = get_db()
    cur = conn.cursor()

    # Students table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS students(
        student_id TEXT PRIMARY KEY,
        name TEXT
    )
    """)

    # Cancellation table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS cancellations(
        student_id TEXT,
        date TEXT,
        meal TEXT,
        cost INTEGER
    )
    """)

    # Entry table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS entries(
        student_id TEXT,
        date TEXT,
        meal TEXT
    )
    """)

    # Sample students
    cur.execute("INSERT OR IGNORE INTO students VALUES ('101','Sridhar')")
    cur.execute("INSERT OR IGNORE INTO students VALUES ('102','Arun')")
    cur.execute("INSERT OR IGNORE INTO students VALUES ('103','Kumar')")
    cur.execute("INSERT OR IGNORE INTO students VALUES ('104','Vishnu')")
    cur.execute("INSERT OR IGNORE INTO students VALUES ('105','Shankar')")
    cur.execute("INSERT OR IGNORE INTO students VALUES ('106','Varun')")
    cur.execute("INSERT OR IGNORE INTO students VALUES ('107','Vignesh')")

    conn.commit()
    conn.close()

init_db()

# LOGIN
@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        student_id = request.form["student_id"]

        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM students WHERE student_id=?", (student_id,))
        user = cur.fetchone()
        conn.close()

        if user:
            session["user"] = student_id
            return redirect("/dashboard")
        else:
            return "❌ Not a Hostel Student"

    return render_template("login.html")

# DASHBOARD (Cancel Food)
@app.route("/dashboard", methods=["GET","POST"])
def dashboard():
    if "user" not in session:
        return redirect("/")

    msg = ""

    if request.method == "POST":
        meal = request.form["meal"]
        today = datetime.now().strftime("%Y-%m-%d")

        # Meal-wise cost
        meal_cost = {
            "Breakfast": 100,
            "Lunch": 150,
            "Dinner": 120
        }

        conn = get_db()
        cur = conn.cursor()

        # Prevent duplicate cancel
        cur.execute("""
        SELECT * FROM cancellations 
        WHERE student_id=? AND date=? AND meal=?
        """, (session["user"], today, meal))

        if cur.fetchone():
            msg = "❌ Already Cancelled"
        else:
            cur.execute("""
            INSERT INTO cancellations VALUES (?,?,?,?)
            """, (session["user"], today, meal, meal_cost[meal]))
            conn.commit()
            msg = f"✅ {meal} Cancelled (₹{meal_cost[meal]})"

        conn.close()

    return render_template("dashboard.html", msg=msg)

# ENTRY SYSTEM
@app.route("/entry", methods=["GET","POST"])
def entry():
    result = ""

    if request.method == "POST":
        student_id = request.form["student_id"]
        meal = request.form["meal"]
        today = datetime.now().strftime("%Y-%m-%d")

        conn = get_db()
        cur = conn.cursor()

        # Check valid student
        cur.execute("SELECT * FROM students WHERE student_id=?", (student_id,))
        valid = cur.fetchone()

        if not valid:
            result = "❌ Invalid Student ID"
        else:
            # Check cancellation
            cur.execute("""
            SELECT * FROM cancellations 
            WHERE student_id=? AND date=? AND meal=?
            """, (student_id, today, meal))
            cancel = cur.fetchone()

            # Check duplicate entry
            cur.execute("""
            SELECT * FROM entries 
            WHERE student_id=? AND date=? AND meal=?
            """, (student_id, today, meal))
            entered = cur.fetchone()

            if cancel:
                result = "❌ Meal Cancelled - Entry Denied"
            elif entered:
                result = "❌ Already Entered"
            else:
                cur.execute("""
                INSERT INTO entries VALUES (?,?,?)
                """, (student_id, today, meal))
                conn.commit()
                result = "✅ Access Granted"

        conn.close()

    return render_template("entry.html", result=result)

# BILLING
@app.route("/billing")
def billing():
    if "user" not in session:
        return redirect("/")

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    SELECT SUM(cost) FROM cancellations WHERE student_id=?
    """, (session["user"],))

    total = cur.fetchone()[0]
    if total is None:
        total = 0

    final_fee = 60000 - total

    conn.close()

    return render_template("billing.html", total=total, final_fee=final_fee)

# RUN
if __name__ == "__main__":
    app.run(debug=True)