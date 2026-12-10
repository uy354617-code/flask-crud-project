from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash
import re
import os

# Initialize Flask application
app = Flask(__name__)

# Application configuration
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "dev-secret-key-change-this"
)
database_url = os.environ.get("DATABASE_URL")

if database_url:
    database_url = database_url.replace(
        "postgres://", "postgresql+psycopg2://", 1
    )

    database_url = database_url.replace(
        "postgresql://", "postgresql+psycopg2://", 1
    )
else:
    database_url = "sqlite:///crud.db"

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


# Initialize extensions
db = SQLAlchemy(app)
csrf = CSRFProtect(app)


# =================================
# DATABASE MODEL
# =================================

class User(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(
        db.String(50),
        unique=True,
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False
    )

    age = db.Column(
        db.Integer,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    def __repr__(self):
        return f"User('{self.username}', '{self.email}')"


# =================================
# VALIDATION FUNCTION
# =================================

def validate_user(username, email, age):

    if not username or not email or not age:
        return "All fields are required."

    if len(username) > 50:
        return "Username must not exceed 50 characters."

    if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email):
        return "Enter a valid email address."

    try:
        age = int(age)

        if age < 1 or age > 120:
            return "Age must be between 1 and 120."

    except ValueError:
        return "Age must be a valid number."

    return None


# =================================
# READ - DISPLAY USERS
# =================================

@app.route('/')
def index():

    search = request.args.get('search', '').strip()

    query = User.query

    if search:
        query = query.filter(
            or_(
                User.username.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%')
            )
        )

    users = query.order_by(User.id.desc()).all()

    return render_template(
        'index.html',
        users=users,
        search=search
    )


# =================================
# CREATE - ADD USER
# =================================

@app.route('/create', methods=['GET', 'POST'])
def create():

    if request.method == 'POST':

        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        age = request.form.get('age', '').strip()
        password = request.form.get('password', '')

        error = validate_user(username, email, age)

        if error:
            flash(error, 'danger')
            return render_template('create.html')

        if len(password) < 6:
            flash('Password must contain at least 6 characters.', 'danger')
            return render_template('create.html')

        existing_user = User.query.filter(
            or_(
                User.username.ilike(username),
                User.email.ilike(email)
            )
        ).first()

        if existing_user:
            flash('Username or email already exists.', 'danger')
            return render_template('create.html')

        new_user = User(
            username=username,
            email=email,
            age=int(age),
            password=generate_password_hash(password)
        )

        try:
            db.session.add(new_user)
            db.session.commit()

            flash('User created successfully!', 'success')
            return redirect(url_for('index'))

        except IntegrityError:
            db.session.rollback()
            flash('Username or email already exists.', 'danger')

    return render_template('create.html')


# =================================
# UPDATE - EDIT USER
# =================================

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit(id):

    user = db.get_or_404(User, id)

    if request.method == 'POST':

        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        age = request.form.get('age', '').strip()

        error = validate_user(username, email, age)

        if error:
            flash(error, 'danger')
            return render_template('edit.html', user=user)

        existing_user = User.query.filter(
            or_(
                User.username.ilike(username),
                User.email.ilike(email)
            ),
            User.id != id
        ).first()

        if existing_user:
            flash('Username or email already exists.', 'danger')
            return render_template('edit.html', user=user)

        user.username = username
        user.email = email
        user.age = int(age)

        try:
            db.session.commit()

            flash('User updated successfully!', 'success')
            return redirect(url_for('index'))

        except IntegrityError:
            db.session.rollback()
            flash('Could not update user.', 'danger')

    return render_template('edit.html', user=user)


# =================================
# DELETE - REMOVE USER
# =================================

@app.route('/delete/<int:id>', methods=['POST'])
def delete(id):

    user = db.get_or_404(User, id)

    try:
        db.session.delete(user)
        db.session.commit()

        flash('User deleted successfully!', 'success')

    except Exception:
        db.session.rollback()
        flash('Unable to delete user.', 'danger')

    return redirect(url_for('index'))


# =================================
# APPLICATION ENTRY POINT
# =================================

if __name__ == '__main__':

    with app.app_context():
        db.create_all()

    print("Database initialized successfully!")

    app.run(debug=True, port=5000)