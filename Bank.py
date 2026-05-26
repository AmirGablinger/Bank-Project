from flask import Flask, redirect, url_for, render_template, request, session, flash
import psycopg2
import time
import os

app = Flask(__name__)
app.secret_key = "something_secret"


def get_connection():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST"),
        database=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD")
    )


# Wait for DB startup
for i in range(10):
    try:
        conn = get_connection()
        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
        username TEXT PRIMARY KEY,
        password TEXT NOT NULL,
        balance INTEGER DEFAULT 0,
        role TEXT DEFAULT 'user',
        frozen BOOLEAN DEFAULT FALSE
    )
        """)

        cur.execute("""
        ALTER TABLE accounts
        ADD COLUMN IF NOT EXISTS role TEXT DEFAULT 'user'
        """)

        cur.execute("""
        ALTER TABLE accounts
        ADD COLUMN IF NOT EXISTS frozen BOOLEAN DEFAULT FALSE
        """)

        conn.commit()

        cur.close()
        conn.close()

        print("DB connected!")
        break

    except Exception as e:
        print("DB not ready, retrying...", i)
        time.sleep(3)

else:
    raise Exception("Could not connect to DB")


@app.route("/")
def home():
    if "username" in session:
        return redirect(url_for("account"))

    return redirect(url_for("log_sign"))


@app.route("/login_signup", methods=["GET", "POST"])
def log_sign():

    if "username" in session:
        return redirect(url_for("account"))

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        user = check_user(username, password)

        if user == "frozen":
            flash("Account is frozen!")

        elif user:
            session["username"] = user["username"]
            session["role"] = user["role"]

            return redirect(url_for("account"))

        else:
            flash("Invalid username or password!")

    return render_template("main_bankpage.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():

    if "username" in session:
        return redirect(url_for("account"))

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        if not username.strip() or not password.strip():
            flash("Fields cannot be empty!")
            return redirect(url_for("signup"))

        if user_exists(username):
            flash("User already exists!")

        else:
            create_user(username, password)
            session["username"] = username
            session["role"] = "user"
            return redirect(url_for("account"))

    return render_template("signupBank.html")


@app.route("/account", methods=["GET", "POST"])
def account():

    if "username" not in session:
        return redirect(url_for("log_sign"))

    username = session["username"]

    if request.method == "POST":

        action = request.form["action"]
        amount = int(request.form["amount"])

        if amount <= 0:
            flash("Invalid amount!")
            return redirect(url_for("account"))

        if action == "deposit":
            deposit(username, amount)

        elif action == "withdraw":
            if not withdraw(username, amount):
                flash("Not enough balance!")

        return redirect(url_for("account"))

    user = get_user(username)

    if user is None:
        session.pop("username", None)
        flash("User not found, please login again")
        return redirect(url_for("log_sign"))

    balance = user["balance"]
    role = user["role"]

    return render_template(
        "account.html",
        username=username,
        balance=balance,
        role=role
    )

@app.route("/admin")
def admin():

    if "username" not in session:
        return redirect(url_for("log_sign"))

    if session.get("role") != "admin":
        return "Access denied", 403

    users = get_all_users()

    return render_template(
        "admin.html",
        users=users
    )

@app.route("/freeze/<username>")
def freeze_user(username):

    if "username" not in session:
        return redirect(url_for("log_sign"))

    if session.get("role") != "admin":
        return "Access denied", 403

    if username == session["username"]:
        flash("You cannot freeze yourself!")
        return redirect(url_for("admin"))

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        UPDATE accounts
        SET frozen = NOT frozen
        WHERE username = %s
        """,
        (username,)
    )

    conn.commit()

    cur.close()
    conn.close()

    return redirect(url_for("admin"))

@app.route("/logout")
def logout():

    session.pop("username", None)

    return redirect(url_for("log_sign"))

@app.route("/health")
def health():
    return "OK", 200

def user_exists(username):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM accounts WHERE username = %s",
        (username,)
    )

    result = cur.fetchone()

    cur.close()
    conn.close()

    return result is not None


def create_user(username, password, role="user"):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        INSERT INTO accounts (username, password, role)
        VALUES (%s, %s, %s)
        """,
        (username, password, role)
    )

    conn.commit()

    cur.close()
    conn.close()


def deposit(username, amount):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "UPDATE accounts SET balance = balance + %s WHERE username = %s",
        (amount, username)
    )

    conn.commit()

    cur.close()
    conn.close()


def withdraw(username, amount):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT balance FROM accounts WHERE username = %s",
        (username,)
    )

    balance = cur.fetchone()[0]

    if balance >= amount:

        cur.execute(
            "UPDATE accounts SET balance = balance - %s WHERE username = %s",
            (amount, username)
        )

        conn.commit()

        cur.close()
        conn.close()

        return True

    cur.close()
    conn.close()

    return False


def check_user(username, password):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT username, role, frozen
        FROM accounts
        WHERE username = %s
        AND password = %s
        """,
        (username, password)
    )

    result = cur.fetchone()

    cur.close()
    conn.close()

    if result is None:
        return None

    if result[2]:
        return "frozen"

    return {
        "username": result[0],
        "role": result[1]
    }

def get_user(username):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT username, balance, role, frozen
        FROM accounts
        WHERE username = %s
        """,
        (username,)
    )

    result = cur.fetchone()

    cur.close()
    conn.close()

    if result is None:
        return None

    return {
        "username": result[0],
        "balance": result[1],
        "role": result[2],
        "frozen": result[3]
    }

def get_all_users():

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT username, balance, role, frozen
        FROM accounts
        ORDER BY username
    """)

    results = cur.fetchall()

    cur.close()
    conn.close()

    users = []

    for user in results:
        users.append({
            "username": user[0],
            "balance": user[1],
            "role": user[2],
            "frozen": user[3]
        })

    return users

if not user_exists("amiradmin"):
    create_user("amiradmin", "1234", "admin")

if __name__ == '__main__':
    app.run(host="0.0.0.0")