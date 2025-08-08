# app.py
from flask import Flask, request, jsonify, render_template, redirect, session, flash, get_flashed_messages, g
from datetime import datetime
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
import sqlite3
from collections import Counter, defaultdict

app = Flask(__name__)
app.secret_key = "9f1c3dce34b48b84a2e9e14290b70a90"

entries = []
next_id = 1

users = {
    "user1": generate_password_hash("hunter2")
}

DATABASE = "health_tracker.db"

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row  # So rows behave like dictionaries
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()

@app.route("/")
def home():
    return "Welcome to the Health Tracker App!"
 
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "username" not in session:
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated_function

@app.route("/add_entry", methods=["POST"])
@login_required
def add_entry():
    symptom = request.form.get("symptom")
    date = request.form.get("date")
    errors = []

    if not symptom or symptom.strip() == "":
        errors.append("Symptom cannot be empty.")
    
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except (ValueError, TypeError):
        errors.append("Invalid date. Please use YYYY-MM-DD format.")

    if errors:
        return render_template("add_entry.html", errors=errors, symptom=symptom, date=date)

    db = get_db()
    db.execute("INSERT INTO entries (symptom, date) VALUES (?, ?)", (symptom, date))
    db.commit()

    return redirect("/view_entries")

    
@app.route("/add_entry", methods=["GET"])
def add_entry_form():
    return render_template("add_entry.html")
    
@app.route("/entries")
def get_entries():
    return jsonify(entries)
    
@app.route("/view_entries")
def view_entries():
    db = get_db()
    cursor = db.execute("SELECT id, symptom, date FROM entries ORDER BY date DESC")
    entries = cursor.fetchall()
    return render_template("view_entries.html", entries=entries)
    
@app.route("/delete_entry/<int:entry_id>")
@login_required
def delete_entry(entry_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("DELETE FROM entries WHERE id = ?", (entry_id,))
    db.commit()
    return redirect("/view_entries")
    
@app.route("/edit_entry/<int:entry_id>", methods=["GET"])
@login_required
def edit_entry_form(entry_id):
    db = get_db()
    entry = db.execute("SELECT id, symptom, date FROM entries WHERE id = ?", (entry_id,)).fetchone()
    if entry is None:
        return f"No entry found with ID {entry_id}", 404
    return render_template("edit_entry.html", entry=entry)
    
@app.route("/edit_entry/<int:entry_id>", methods=["POST"])
@login_required
def edit_entry(entry_id):
    symptom = request.form.get("symptom")
    date = request.form.get("date")

    errors = []

    if not symptom or symptom.strip() == "":
        errors.append("Symptom cannot be empty.")

    try:
        datetime.strptime(date, "%Y-%m-%d")
    except (ValueError, TypeError):
        errors.append("Invalid date. Please use YYYY-MM-DD format.")

    if errors:
        # Re-fetch the entry for the form
        entry = {"id": entry_id, "symptom": symptom, "date": date}
        return render_template("edit_entry.html", errors=errors, entry=entry)

    db = get_db()
    db.execute("UPDATE entries SET symptom = ?, date = ? WHERE id = ?", (symptom, date, entry_id))
    db.commit()

    return redirect("/view_entries")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if username not in users:
            flash("Invalid username")
            return redirect("/login")

        hashed = users[username]
        if not check_password_hash(hashed, password):
            flash("Incorrect password")
            return redirect("/login")

        session["username"] = username
        return redirect("/view_entries")

    return render_template("login.html")
    
@app.route("/logout")
def logout():
    session.pop("username", None)  # Remove user from session if present
    return redirect("/login")  # Or wherever you want to send them

@app.route("/stats")
@login_required
def stats():
    db = get_db()
    cursor = db.cursor()

    # --- Symptom Frequency Chart ---
    cursor.execute("SELECT symptom, COUNT(*) FROM entries GROUP BY symptom")
    rows = cursor.fetchall()
    labels = [row[0] for row in rows]
    values = [row[1] for row in rows]

    # --- Entries Over Time Chart ---
    from collections import defaultdict

    cursor.execute("SELECT date FROM entries")
    date_rows = cursor.fetchall()

    date_counts = defaultdict(int)
    for row in date_rows:
        date_counts[row[0]] += 1

    sorted_dates = sorted(date_counts.keys())
    date_values = [date_counts[date] for date in sorted_dates]

    # Render both charts
    return render_template(
        "stats.html",
        labels=labels,
        values=values,
        timeline_labels=sorted_dates,
        timeline_values=date_values
    )

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404


if __name__ == "__main__":
    app.run(debug = True, port = 5001)
