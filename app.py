import os
import shutil
from functools import wraps
from urllib.parse import quote
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-before-deployment")
_db_url = os.environ.get("DATABASE_URL", "").strip() or "sqlite:///" + os.path.join(BASE_DIR, "store.db")
if _db_url.startswith("postgres://"):
    _db_url = "postgresql://" + _db_url[len("postgres://"):]
app.config["SQLALCHEMY_DATABASE_URI"] = _db_url
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True, "pool_recycle": 280}
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = os.path.join(BASE_DIR, "static", "uploads")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

db = SQLAlchemy(app)
WHATSAPP_NUMBER = os.environ.get("WHATSAPP_NUMBER", "2347085555686")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    products = db.relationship("Product", backref="category", lazy=True)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, default="")
    price = db.Column(db.Float, nullable=False, default=0)
    image = db.Column(db.String(255), default="")
    category_id = db.Column(db.Integer, db.ForeignKey("category.id"), nullable=True)
    available = db.Column(db.Boolean, default=True)

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "admin_id" not in session:
            return redirect(url_for("admin_login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.context_processor
def inject_globals():
    return {"whatsapp_number": WHATSAPP_NUMBER}

@app.route("/")
def index():
    categories = Category.query.order_by(Category.name).all()
    category_id = request.args.get("category", type=int)
    search = request.args.get("q", "").strip()
    query = Product.query.filter_by(available=True)
    if category_id:
        query = query.filter_by(category_id=category_id)
    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))
    products = query.order_by(Product.id.desc()).all()
    return render_template("index.html", products=products, categories=categories,
                           selected_category=category_id, search=search)

@app.route("/admin")
@admin_required
def admin_dashboard():
    return render_template("admin/dashboard.html",
        product_count=Product.query.count(), category_count=Category.query.count(),
        products=Product.query.order_by(Product.id.desc()).all(),
        categories=Category.query.order_by(Category.name).all())

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = Admin.query.filter(db.func.lower(Admin.username) == username.lower()).first()
        if admin and (check_password_hash(admin.password_hash, password) or check_password_hash(admin.password_hash, password.strip())):
            session.clear()
            session["admin_id"] = admin.id
            return redirect(url_for("admin_dashboard"))
        flash("Incorrect username or password.", "error")
    return render_template("admin/login.html")

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/admin/product/new", methods=["GET", "POST"])
@admin_required
def product_new():
    categories = Category.query.order_by(Category.name).all()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Product name is required.", "error")
            return render_template("admin/product_form.html", product=None, categories=categories)
        image_name = save_image(request.files.get("image"))
        product = Product(name=name, description=request.form.get("description", "").strip(),
            price=max(0, float(request.form.get("price") or 0)),
            category_id=request.form.get("category_id", type=int) or None,
            image=image_name, available=bool(request.form.get("available")))
        db.session.add(product)
        db.session.commit()
        flash("Product added.", "success")
        return redirect(url_for("admin_dashboard"))
    return render_template("admin/product_form.html", product=None, categories=categories)

@app.route("/admin/product/<int:product_id>/edit", methods=["GET", "POST"])
@admin_required
def product_edit(product_id):
    product = Product.query.get_or_404(product_id)
    categories = Category.query.order_by(Category.name).all()
    if request.method == "POST":
        product.name = request.form.get("name", "").strip()
        product.description = request.form.get("description", "").strip()
        product.price = max(0, float(request.form.get("price") or 0))
        product.category_id = request.form.get("category_id", type=int) or None
        product.available = bool(request.form.get("available"))
        image_name = save_image(request.files.get("image"))
        if image_name:
            product.image = image_name
        db.session.commit()
        flash("Product updated.", "success")
        return redirect(url_for("admin_dashboard"))
    return render_template("admin/product_form.html", product=product, categories=categories)

@app.route("/admin/product/<int:product_id>/delete", methods=["POST"])
@admin_required
def product_delete(product_id):
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    flash("Product deleted.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/category", methods=["POST"])
@admin_required
def category_create():
    name = request.form.get("name", "").strip()
    if name:
        if not Category.query.filter_by(name=name).first():
            db.session.add(Category(name=name))
            db.session.commit()
            flash("Category created.", "success")
        else:
            flash("That category already exists.", "error")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/category/<int:category_id>/delete", methods=["POST"])
@admin_required
def category_delete(category_id):
    category = Category.query.get_or_404(category_id)
    for product in category.products:
        product.category_id = None
    db.session.delete(category)
    db.session.commit()
    flash("Category deleted. Products were left uncategorized.", "success")
    return redirect(url_for("admin_dashboard"))

def save_image(file):
    if file and file.filename and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        stem, ext = os.path.splitext(filename)
        filename = f"{stem[:40]}_{os.urandom(4).hex()}{ext.lower()}"
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
        return filename
    return ""

@app.errorhandler(413)
def too_large(_):
    return "Image is too large. Maximum upload size is 5 MB.", 413

DEMO_PRODUCTS = [
    ("Pearl Heart Necklace", "Delicate faux-pearl strand with a rose heart pendant.", 12500, "pearl-necklace", "Popular"),
    ("Satin Bow Hair Clip", "Soft pink satin bow clip that holds all day.", 3500, "satin-bow-clip", "Accessories"),
    ("Heart Charm Bracelet", "Dainty bracelet with heart and pearl charms.", 8500, "heart-charm-bracelet", "New arrivals"),
    ("Rose Gloss", "Glossy rose tint with a soft, glowy finish.", 4500, "rose-gloss", "Popular"),
    ("Sparkle Hair Set", "Mini bow clips and a heart pin, made for shine.", 6000, "sparkle-hair-set", "New arrivals"),
    ("Pink Mini Tote", "Little blush tote with a bow, perfect for essentials.", 15000, "pink-tote", "Accessories"),
]

def seed_demo_products(cats):
    """Adds sample products on a brand-new database. Delete them any time from the admin dashboard."""
    demo_dir = os.path.join(BASE_DIR, "static", "demo")
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    for name, desc, price, img, cat in DEMO_PRODUCTS:
        filename = ""
        src = os.path.join(demo_dir, img + ".png")
        if os.path.exists(src):
            filename = f"demo_{img}.png"
            shutil.copyfile(src, os.path.join(app.config["UPLOAD_FOLDER"], filename))
        db.session.add(Product(name=name, description=desc, price=price, image=filename,
                               category_id=cats[cat].id, available=True))
    db.session.commit()

def initialize():
    with app.app_context():
        db.create_all()
        username = os.environ.get("ADMIN_USERNAME", "admin124")
        password = os.environ.get("ADMIN_PASSWORD", "adminishere")
        admin = Admin.query.first()
        if not admin:
            db.session.add(Admin(username=username, password_hash=generate_password_hash(password)))
        else:
            admin.username = username
            admin.password_hash = generate_password_hash(password)
        db.session.commit()
        if not Category.query.first():
            cats = {n: Category(name=n) for n in ["New arrivals", "Popular", "Accessories"]}
            db.session.add_all(cats.values())
            db.session.commit()
            seed_demo_products(cats)

initialize()

if __name__ == "__main__":
    app.run(debug=True)
