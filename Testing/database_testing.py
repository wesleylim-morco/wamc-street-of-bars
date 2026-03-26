import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import Error
import hashlib


# =========================
# DATABASE CONFIG
# =========================
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Thunderbolt10",
    "database": "test_accounts_db"
}


# =========================
# DATABASE FUNCTIONS
# =========================
def get_connection(with_database=True):
    try:
        config = DB_CONFIG.copy()

        if not with_database:
            config.pop("database", None)

        connection = mysql.connector.connect(**config)
        return connection
    except Error as e:
        messagebox.showerror("Database Error", f"Connection failed:\n{e}")
        return None


def create_database():
    connection = get_connection(with_database=False)
    if not connection:
        return

    try:
        cursor = connection.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
        connection.commit()
    except Error as e:
        messagebox.showerror("Database Error", f"Could not create database:\n{e}")
    finally:
        cursor.close()
        connection.close()


def create_table():
    connection = get_connection()
    if not connection:
        return

    create_table_query = """
    CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(50) NOT NULL UNIQUE,
        email VARCHAR(100) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """

    try:
        cursor = connection.cursor()
        cursor.execute(create_table_query)
        connection.commit()
    except Error as e:
        messagebox.showerror("Database Error", f"Could not create table:\n{e}")
    finally:
        cursor.close()
        connection.close()


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def register_user(username, email, password):
    if not username or not email or not password:
        messagebox.showwarning("Input Error", "All fields are required.")
        return

    connection = get_connection()
    if not connection:
        return

    query = """
    INSERT INTO users (username, email, password_hash)
    VALUES (%s, %s, %s)
    """

    try:
        cursor = connection.cursor()
        cursor.execute(query, (username, email, hash_password(password)))
        connection.commit()
        messagebox.showinfo("Success", "Account created successfully.")
    except mysql.connector.IntegrityError:
        messagebox.showerror("Registration Error", "Username or email already exists.")
    except Error as e:
        messagebox.showerror("Database Error", f"Could not register user:\n{e}")
    finally:
        cursor.close()
        connection.close()


def login_user(username, password):
    if not username or not password:
        messagebox.showwarning("Input Error", "Username and password are required.")
        return

    connection = get_connection()
    if not connection:
        return

    query = """
    SELECT password_hash FROM users
    WHERE username = %s
    """

    try:
        cursor = connection.cursor()
        cursor.execute(query, (username,))
        result = cursor.fetchone()

        if result and result[0] == hash_password(password):
            messagebox.showinfo("Login Success", f"Welcome, {username}.")
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")
    except Error as e:
        messagebox.showerror("Database Error", f"Could not log in:\n{e}")
    finally:
        cursor.close()
        connection.close()


# =========================
# TKINTER GUI
# =========================
def build_gui():
    root = tk.Tk()
    root.title("MySQL Account System")
    root.geometry("400x500")
    root.resizable(False, False)

    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True, padx=10, pady=10)

    # -------------------------
    # Register Tab
    # -------------------------
    register_frame = ttk.Frame(notebook)
    notebook.add(register_frame, text="Register")

    ttk.Label(register_frame, text="Username:").pack(pady=(15, 5))
    reg_username = ttk.Entry(register_frame, width=30)
    reg_username.pack()

    ttk.Label(register_frame, text="Email:").pack(pady=(10, 5))
    reg_email = ttk.Entry(register_frame, width=30)
    reg_email.pack()

    ttk.Label(register_frame, text="Password:").pack(pady=(10, 5))
    reg_password = ttk.Entry(register_frame, width=30, show="*")
    reg_password.pack()

    def handle_register():
        register_user(
            reg_username.get().strip(),
            reg_email.get().strip(),
            reg_password.get().strip()
        )

    ttk.Button(register_frame, text="Create Account", command=handle_register).pack(pady=20)

    # -------------------------
    # Login Tab
    # -------------------------
    login_frame = ttk.Frame(notebook)
    notebook.add(login_frame, text="Login")

    ttk.Label(login_frame, text="Username:").pack(pady=(20, 5))
    login_username = ttk.Entry(login_frame, width=30)
    login_username.pack()

    ttk.Label(login_frame, text="Password:").pack(pady=(10, 5))
    login_password = ttk.Entry(login_frame, width=30, show="*")
    login_password.pack()

    def handle_login():
        login_user(
            login_username.get().strip(),
            login_password.get().strip()
        )

    ttk.Button(login_frame, text="Login", command=handle_login).pack(pady=20)

    root.mainloop()


# =========================
# MAIN
# =========================
if __name__ == "__main__":
    create_database()
    create_table()
    build_gui()