"""Simple IT Ticketing System - Flask app."""
import os
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-in-production")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///tickets.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to access this page."


# --- Models ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    name = db.Column(db.String(80), nullable=False)
    is_staff = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def is_authenticated(self):
        return True

    @property
    def is_active(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def get_id(self):
        return str(self.id)


class Ticket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="Open")  # Open, In Progress, Resolved, Closed
    priority = db.Column(db.String(20), default="Medium")  # Low, Medium, High, Critical
    category = db.Column(db.String(50), default="General")  # Hardware, Software, Network, etc.
    submitter_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    assignee_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    resolved_at = db.Column(db.DateTime, nullable=True)

    submitter = db.relationship("User", foreign_keys=[submitter_id])
    assignee = db.relationship("User", foreign_keys=[assignee_id])


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("ticket.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    body = db.Column(db.Text, nullable=False)
    is_staff_note = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    ticket = db.relationship("Ticket", backref=db.backref("comments", order_by="Comment.created_at"))
    user = db.relationship("User", backref="comments")


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def staff_required(f):
    """Decorator: user must be support staff."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_staff:
            flash("Access denied. Staff only.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated


# --- Routes ---
@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash(f"Welcome back, {user.name}!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        name = request.form.get("name", "").strip()
        password = request.form.get("password", "")
        if not email or not name or not password:
            flash("All fields are required.", "danger")
            return render_template("register.html")
        if User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "danger")
            return render_template("register.html")
        user = User(
            email=email,
            name=name,
            password_hash=generate_password_hash(password, method="pbkdf2:sha256"),
        )
        db.session.add(user)
        db.session.commit()
        flash("Account created! Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.is_staff:
        tickets = Ticket.query.order_by(Ticket.updated_at.desc()).all()
    else:
        tickets = Ticket.query.filter_by(submitter_id=current_user.id).order_by(Ticket.updated_at.desc()).all()
    return render_template("dashboard.html", tickets=tickets)


@app.route("/ticket/new", methods=["GET", "POST"])
@login_required
def new_ticket():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        priority = request.form.get("priority", "Medium")
        category = request.form.get("category", "General")
        if not title or not description:
            flash("Title and description are required.", "danger")
            return render_template("new_ticket.html")
        ticket = Ticket(
            title=title,
            description=description,
            priority=priority,
            category=category,
            submitter_id=current_user.id,
        )
        db.session.add(ticket)
        db.session.commit()
        flash("Ticket created successfully!", "success")
        return redirect(url_for("view_ticket", ticket_id=ticket.id))
    return render_template("new_ticket.html")


@app.route("/ticket/<int:ticket_id>")
@login_required
def view_ticket(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    if not current_user.is_staff and ticket.submitter_id != current_user.id:
        flash("You do not have access to this ticket.", "danger")
        return redirect(url_for("dashboard"))
    staff_users = User.query.filter_by(is_staff=True).all() if current_user.is_staff else []
    return render_template("view_ticket.html", ticket=ticket, staff_users=staff_users)


@app.route("/ticket/<int:ticket_id>/comment", methods=["POST"])
@login_required
def add_comment(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    if not current_user.is_staff and ticket.submitter_id != current_user.id:
        flash("You do not have access to this ticket.", "danger")
        return redirect(url_for("dashboard"))
    body = request.form.get("body", "").strip()
    if not body:
        flash("Comment cannot be empty.", "danger")
        return redirect(url_for("view_ticket", ticket_id=ticket_id))
    comment = Comment(
        ticket_id=ticket_id,
        user_id=current_user.id,
        body=body,
        is_staff_note=current_user.is_staff and request.form.get("is_staff_note") == "on",
    )
    db.session.add(comment)
    ticket.updated_at = datetime.utcnow()
    db.session.commit()
    flash("Comment added.", "success")
    return redirect(url_for("view_ticket", ticket_id=ticket_id))


@app.route("/ticket/<int:ticket_id>/update", methods=["POST"])
@login_required
def update_ticket(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    if not current_user.is_staff:
        flash("Only support staff can update ticket status.", "danger")
        return redirect(url_for("view_ticket", ticket_id=ticket_id))

    status = request.form.get("status")
    assignee_id = request.form.get("assignee_id")
    if status and status in ("Open", "In Progress", "Resolved", "Closed"):
        ticket.status = status
        if status in ("Resolved", "Closed") and not ticket.resolved_at:
            ticket.resolved_at = datetime.utcnow()
    if assignee_id is not None and assignee_id != "":
        ticket.assignee_id = int(assignee_id) if assignee_id else None
    ticket.updated_at = datetime.utcnow()
    db.session.commit()
    flash("Ticket updated.", "success")
    return redirect(url_for("view_ticket", ticket_id=ticket_id))


@app.route("/ticket/<int:ticket_id>/claim", methods=["POST"])
@login_required
@staff_required
def claim_ticket(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    ticket.assignee_id = current_user.id
    ticket.status = "In Progress"
    ticket.updated_at = datetime.utcnow()
    db.session.commit()
    flash("Ticket claimed.", "success")
    return redirect(url_for("view_ticket", ticket_id=ticket_id))


# --- Init DB & Seed ---
def init_db():
    with app.app_context():
        db.create_all()
        if User.query.count() == 0:
            # Create default staff and user
            staff = User(
                email="staff@example.com",
                password_hash=generate_password_hash("staff123", method="pbkdf2:sha256"),
                name="Support Staff",
                is_staff=True,
            )
            user = User(
                email="user@example.com",
                password_hash=generate_password_hash("user123", method="pbkdf2:sha256"),
                name="Demo User",
                is_staff=False,
            )
            db.session.add_all([staff, user])
            db.session.commit()
            print("Created demo accounts: staff@example.com / staff123, user@example.com / user123")


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
