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
            balance INTEGER DEFAULT 0
        )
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

        if check_user(username, password):
            session["username"] = username
            return redirect(url_for("account"))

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

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT balance FROM accounts WHERE username = %s",
        (username,)
    )

    result = cur.fetchone()

    cur.close()
    conn.close()

    if result is None:
        session.pop("username", None)
        flash("User not found, please login again")
        return redirect(url_for("log_sign"))

    balance = result[0]

    return render_template(
        "account.html",
        username=username,
        balance=balance
    )


@app.route("/logout")
def logout():

    session.pop("username", None)

    return redirect(url_for("log_sign"))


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


def create_user(username, password):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO accounts (username, password) VALUES (%s, %s)",
        (username, password)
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
        "SELECT * FROM accounts WHERE username = %s AND password = %s",
        (username, password)
    )

    result = cur.fetchone()

    cur.close()
    conn.close()

    return result is not None


if __name__ == '__main__':
    app.run(host="0.0.0.0")