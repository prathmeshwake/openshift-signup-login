import os
import time
import mysql.connector
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "mysql"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ["DB_USER"],
    "password": os.environ["DB_PASSWORD"],
    "database": os.environ["DB_NAME"],
    "connection_timeout": 5,
}

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

def initialize_database():
    last_error = None
    for attempt in range(30):
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    email VARCHAR(190) NOT NULL UNIQUE,
                    password_hash VARCHAR(255) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
            cur.close()
            conn.close()
            print("Database table is ready.", flush=True)
            return
        except mysql.connector.Error as exc:
            last_error = exc
            print(f"Waiting for MySQL ({attempt + 1}/30): {exc}", flush=True)
            time.sleep(5)
    raise RuntimeError(f"Could not initialize database: {last_error}")

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/health")
def health():
    try:
        conn = get_db()
        conn.close()
        return {"status": "ok", "database": "connected"}, 200
    except mysql.connector.Error as exc:
        return {"status": "error", "database": "disconnected", "detail": str(exc)}, 503

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name, a valid email, and a password of at least 8 characters.", "error")
            return redirect(url_for("signup"))
        conn = get_db()
        cur = conn.cursor()
        try:
            cur.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                (name, email, generate_password_hash(password))
            )
            conn.commit()
            flash("Account created. Please log in.", "success")
            return redirect(url_for("login"))
        except mysql.connector.IntegrityError:
            flash("That email is already registered.", "error")
            return redirect(url_for("signup"))
        finally:
            cur.close()
            conn.close()
    return render_template("form.html", mode="signup")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id, name, email, password_hash FROM users WHERE email=%s", (email,))
        user = cur.fetchone()
        cur.close()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "error")
        return redirect(url_for("login"))
    return render_template("form.html", mode="login")

@app.get("/dashboard")
def dashboard():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    return render_template("dashboard.html", name=session.get("user_name"))

@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

# Gunicorn imports this module, so initialize the schema during application startup.
initialize_database()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
