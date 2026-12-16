import os, sqlite3, secrets, uuid
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from modules.encryption import encrypt_message, decrypt_message
from modules.steganography import encode_text, decode_text, SteganographyError

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
DB_PATH = os.path.join(BASE_DIR, "database", "cryptpix.db")
ALLOWED_EXTENSIONS = {"png"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("CRYPTPIX_SECRET", "change-this-development-secret")
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            activity TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            description TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        """)

def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def log_activity(user_id, description):
    with db() as conn:
        conn.execute("INSERT INTO activity_logs(user_id, description, created_at) VALUES(?,?,?)",
                     (user_id, description, now()))

def record_history(user_id, filename, activity, status="Berhasil"):
    with db() as conn:
        conn.execute("INSERT INTO history(user_id, filename, activity, status, created_at) VALUES(?,?,?,?,?)",
                     (user_id, filename, activity, status, now()))

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Silakan login terlebih dahulu.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/")
def index():
    return redirect(url_for("dashboard" if "user_id" in session else "login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(username) < 3 or len(password) < 8 or "@" not in email:
            flash("Gunakan username minimal 3 karakter, email valid, dan password minimal 8 karakter.", "danger")
            return render_template("register.html")
        try:
            with db() as conn:
                conn.execute("INSERT INTO users(username,email,password_hash,created_at) VALUES(?,?,?,?)",
                             (username, email, generate_password_hash(password), now()))
            flash("Akun berhasil dibuat. Silakan login.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Username atau email sudah digunakan.", "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identity = request.form.get("identity", "").strip()
        password = request.form.get("password", "")
        with db() as conn:
            user = conn.execute("SELECT * FROM users WHERE username=? OR email=?", (identity, identity.lower())).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            log_activity(user["id"], "Login ke aplikasi")
            return redirect(url_for("dashboard"))
        flash("Username/email atau password tidak sesuai.", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    uid = session["user_id"]
    log_activity(uid, "Logout dari aplikasi")
    session.clear()
    flash("Anda berhasil logout.", "success")
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    uid = session["user_id"]
    with db() as conn:
        total_encode = conn.execute("SELECT COUNT(*) FROM history WHERE user_id=? AND activity='Encode'", (uid,)).fetchone()[0]
        total_decode = conn.execute("SELECT COUNT(*) FROM history WHERE user_id=? AND activity='Decode'", (uid,)).fetchone()[0]
        history = conn.execute("SELECT * FROM history WHERE user_id=? ORDER BY id DESC LIMIT 5", (uid,)).fetchall()
    return render_template("dashboard.html", total_encode=total_encode, total_decode=total_decode, history=history)

@app.route("/encode", methods=["GET", "POST"])
@login_required
def encode():
    if request.method == "POST":
        image = request.files.get("image")
        message = request.form.get("message", "")
        password = request.form.get("password", "")
        if not image or not image.filename or not allowed_file(image.filename):
            flash("Pilih gambar PNG. Format JPG/JPEG tidak didukung untuk menjaga data LSB.", "danger")
            return render_template("encode.html")
        if not message.strip() or not password:
            flash("Pesan dan password enkripsi wajib diisi.", "danger")
            return render_template("encode.html")
        input_name = f"{uuid.uuid4().hex}_{secure_filename(image.filename)}"
        output_name = f"cryptpix_{uuid.uuid4().hex}.png"
        input_path = os.path.join(UPLOAD_DIR, input_name)
        output_path = os.path.join(UPLOAD_DIR, output_name)
        image.save(input_path)
        try:
            encrypted = encrypt_message(message, password)
            encode_text(input_path, encrypted, output_path)
            record_history(session["user_id"], output_name, "Encode")
            log_activity(session["user_id"], "Berhasil menyisipkan pesan ke gambar")
            return render_template("encode.html", result_file=output_name)
        except (ValueError, SteganographyError) as exc:
            flash(str(exc), "danger")
        finally:
            if os.path.exists(input_path):
                os.remove(input_path)
    return render_template("encode.html")

@app.route("/decode", methods=["GET", "POST"])
@login_required
def decode():
    if request.method == "POST":
        image = request.files.get("image")
        password = request.form.get("password", "")
        if not image or not image.filename or not allowed_file(image.filename):
            flash("Pilih gambar PNG hasil CRYPTPIX.", "danger")
            return render_template("decode.html")
        if not password:
            flash("Password dekripsi wajib diisi.", "danger")
            return render_template("decode.html")
        temp_name = f"{uuid.uuid4().hex}_{secure_filename(image.filename)}"
        temp_path = os.path.join(UPLOAD_DIR, temp_name)
        image.save(temp_path)
        try:
            encrypted = decode_text(temp_path)
            message = decrypt_message(encrypted, password)
            record_history(session["user_id"], secure_filename(image.filename), "Decode")
            log_activity(session["user_id"], "Berhasil mengekstrak dan mendekripsi pesan")
            return render_template("decode.html", decoded_message=message)
        except (ValueError, SteganographyError) as exc:
            flash(str(exc), "danger")
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
    return render_template("decode.html")

@app.route("/download/<filename>")
@login_required
def download(filename):
    safe = secure_filename(filename)
    return send_from_directory(UPLOAD_DIR, safe, as_attachment=True)

@app.route("/history")
@login_required
def history():
    with db() as conn:
        rows = conn.execute("SELECT * FROM history WHERE user_id=? ORDER BY id DESC", (session["user_id"],)).fetchall()
    return render_template("history.html", history=rows)

@app.errorhandler(413)
def too_large(_):
    flash("Ukuran file terlalu besar. Maksimal 12 MB.", "danger")
    return redirect(request.referrer or url_for("dashboard"))

init_db()

if __name__ == "__main__":
    app.run(debug=True)
