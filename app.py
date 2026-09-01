from flask import Flask, render_template, request, redirect, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash
import sqlite3
import random

app = Flask(__name__)

app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)


def get_db():
    db = sqlite3.connect("gamepicker.db")
    db.row_factory = sqlite3.Row
    return db


@app.route("/")
def index():
    if "user_id" not in session:
        return render_template("index.html", count=0)

    db = get_db()

    count = db.execute(
        "SELECT COUNT(*) AS count FROM games WHERE user_id = ?",
        (session["user_id"],)
    ).fetchone()["count"]

    db.close()

    return render_template("index.html", count=count)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        if not username or not password:
            return "Username and password required", 400

        db = get_db()

        user = db.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        db.close()

        if user is None or not check_password_hash(user["hash"], password):
            return "Invalid username or password", 400

        session["user_id"] = user["id"]

        return redirect("/")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")

        if not username:
            return "Username required", 400

        if not password:
            return "Password required", 400

        if password != confirmation:
            return "Passwords do not match", 400

        db = get_db()

        existing = db.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        if existing:
            db.close()
            return "Username already exists", 400

        password_hash = generate_password_hash(password)

        db.execute(
            "INSERT INTO users (username, hash) VALUES (?, ?)",
            (username, password_hash)
        )

        db.commit()
        db.close()

        return redirect("/login")

    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/add", methods=["GET", "POST"])
def add():
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        title = request.form.get("title")
        genre = request.form.get("genre")
        rating = request.form.get("rating")

        if not title or not genre or not rating:
            return "All fields are required", 400

        try:
            rating = float(rating)
        except ValueError:
            return "Rating must be a number", 400

        if rating < 0 or rating > 10:
            return "Rating must be between 0 and 10", 400

        db = get_db()

        db.execute(
            """
            INSERT INTO games (user_id, title, genre, rating)
            VALUES (?, ?, ?, ?)
            """,
            (session["user_id"], title, genre, rating)
        )

        db.commit()
        db.close()

        return redirect("/library")

    return render_template("add.html")


@app.route("/library")
def library():
    if "user_id" not in session:
        return redirect("/login")

    search = request.args.get("search", "")

    db = get_db()

    if search:
        games = db.execute(
            """
            SELECT *
            FROM games
            WHERE user_id = ?
            AND title LIKE ?
            ORDER BY title
            """,
            (session["user_id"], "%" + search + "%")
        ).fetchall()
    else:
        games = db.execute(
            """
            SELECT *
            FROM games
            WHERE user_id = ?
            ORDER BY title
            """,
            (session["user_id"],)
        ).fetchall()

    db.close()

    return render_template("library.html", games=games, search=search)


@app.route("/pick")
def pick():
    if "user_id" not in session:
        return redirect("/login")

    db = get_db()

    games = db.execute(
        "SELECT * FROM games WHERE user_id = ?",
        (session["user_id"],)
    ).fetchall()

    db.close()

    if not games:
        return "Add at least one game first."

    game = random.choice(games)

    return render_template("pick.html", game=game)
    return render_template("pick.html", game=game)


@app.route("/delete/<int:game_id>", methods=["POST"])
def delete(game_id):
    if "user_id" not in session:
        return redirect("/login")

    db = get_db()

    db.execute(
        "DELETE FROM games WHERE id = ? AND user_id = ?",
        (game_id, session["user_id"])
    )

    db.commit()
    db.close()

    return redirect("/library")


@app.route("/edit/<int:game_id>", methods=["GET", "POST"])
def edit(game_id):
    if "user_id" not in session:
        return redirect("/login")

    db = get_db()

    game = db.execute(
        "SELECT * FROM games WHERE id = ? AND user_id = ?",
        (game_id, session["user_id"])
    ).fetchone()

    if game is None:
        db.close()
        return "Game not found", 404

    if request.method == "POST":
        title = request.form.get("title")
        genre = request.form.get("genre")
        rating = request.form.get("rating")

        if not title or not genre or not rating:
            db.close()
            return "All fields are required", 400

        try:
            rating = float(rating)
        except ValueError:
            db.close()
            return "Rating must be a number", 400

        if rating < 0 or rating > 10:
            db.close()
            return "Rating must be between 0 and 10", 400

        db.execute(
            """
            UPDATE games
            SET title = ?, genre = ?, rating = ?
            WHERE id = ? AND user_id = ?
            """,
            (title, genre, rating, game_id, session["user_id"])
        )

        db.commit()
        db.close()

        return redirect("/library")

    db.close()

    return render_template("edit.html", game=game)
