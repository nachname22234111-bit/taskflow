import secrets

from flask import Blueprint, jsonify, request
from flask_bcrypt import Bcrypt
from sqlalchemy.exc import IntegrityError

from models import User, db


auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
bcrypt = Bcrypt()
# A dummy hash makes the check for an unknown account do comparable work.
DUMMY_HASH = bcrypt.generate_password_hash(
    secrets.token_urlsafe(32)
).decode("utf-8")


def valid_password(password):
    if not isinstance(password, str) or len(password) < 6:
        return False
    try:
        # bcrypt accepts at most 72 UTF-8 bytes.
        return len(password.encode("utf-8")) <= 72
    except UnicodeEncodeError:
        return False


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not all(
        isinstance(data.get(key), str)
        for key in ("username", "email", "password")
    ):
        return jsonify({"error": "invalid registration data"}), 400

    username = data["username"].strip()
    email = data["email"].strip().lower()
    password = data["password"]
    if (
        not 1 <= len(username) <= 80
        or not 1 <= len(email) <= 120
        or email.count("@") != 1
        or not all(email.split("@"))
        or any(char.isspace() for char in email)
        or not valid_password(password)
    ):
        return jsonify({"error": "invalid registration data"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "email already exists"}), 409
    if User.query.filter_by(username=username).first():
        return jsonify({"error": "username already exists"}), 409

    user = User(
        username=username,
        email=email,
        password_hash=bcrypt.generate_password_hash(password).decode("utf-8"),
    )
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "username or email already exists"}), 409
    return jsonify({"id": user.id, "username": user.username}), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "invalid credentials"}), 401
    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not valid_password(password):
        return jsonify({"error": "invalid credentials"}), 401

    user = User.query.filter_by(email=email.strip().lower()).first()
    stored_hash = user.password_hash if user is not None else DUMMY_HASH
    matches = bcrypt.check_password_hash(stored_hash, password)
    if user is None or not matches:
        return jsonify({"error": "invalid credentials"}), 401
    return jsonify({"message": "login successful", "user_id": user.id}), 200
