from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "inventory_project_key"

DATABASE = "inventory.db"


# Connect to the database
def get_database_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


# Create the database tables
def create_database():
    connection = get_database_connection()
    cursor = connection.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    """)

    # Products table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            minimum_stock INTEGER NOT NULL
        )
    """)

    # Transactions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            transaction_type TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            transaction_date TEXT NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    """)

    # Add a sample user
    cursor.execute("""
        INSERT OR IGNORE INTO users (username, password)
        VALUES (?, ?)
    """, ("admin", "1234"))

    # Add sample products only when the table is empty
    product_count = cursor.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    if product_count == 0:
        sample_products = [
            ("Cable Assembly", "Electrical", 12, 5),
            ("Battery Pack", "Electronics", 3, 5),
            ("Connector Set", "Hardware", 15, 8),
            ("Radio Module", "Electronics", 4, 6)
        ]

        cursor.executemany("""
            INSERT INTO products
            (name, category, quantity, minimum_stock)
            VALUES (?, ?, ?, ?)
        """, sample_products)

    connection.commit()
    connection.close()


# Login page
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not password:
            flash("Please complete all required fields.", "error")
            return render_template("login.html")

        connection = get_database_connection()

        user = connection.execute("""
            SELECT * FROM users
            WHERE username = ? AND password = ?
        """, (username, password)).fetchone()

        connection.close()

        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))

        flash("Invalid username or password.", "error")

    return render_template("login.html")


# Dashboard page
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = get_database_connection()

    products = connection.execute("""
        SELECT * FROM products
        ORDER BY name
    """).fetchall()

    connection.close()

    return render_template(
        "dashboard.html",
        products=products,
        username=session["username"]
    )


# Add a new product
@app.route("/add-product", methods=["POST"])
def add_product():
    if "user_id" not in session:
        return redirect(url_for("login"))

    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip()
    quantity = request.form.get("quantity", "").strip()
    minimum_stock = request.form.get("minimum_stock", "").strip()

    # Required field validation
    if not name or not category or not quantity or not minimum_stock:
        flash("Please complete all required fields.", "error")
        return redirect(url_for("dashboard"))

    # Numeric validation
    try:
        quantity = int(quantity)
        minimum_stock = int(minimum_stock)
    except ValueError:
        flash("Quantity and minimum stock must be numbers.", "error")
        return redirect(url_for("dashboard"))

    # Negative number validation
    if quantity < 0 or minimum_stock < 0:
        flash("Quantity and minimum stock cannot be negative.", "error")
        return redirect(url_for("dashboard"))

    connection = get_database_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO products
        (name, category, quantity, minimum_stock)
        VALUES (?, ?, ?, ?)
    """, (name, category, quantity, minimum_stock))

    product_id = cursor.lastrowid

    cursor.execute("""
        INSERT INTO transactions
        (product_id, transaction_type, quantity, transaction_date)
        VALUES (?, ?, ?, ?)
    """, (
        product_id,
        "Product Added",
        quantity,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    connection.commit()
    connection.close()

    flash("Product added successfully.", "success")

    return redirect(url_for("dashboard"))


# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    create_database()
    app.run(debug=True)