from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, current_user
from database import db
from models import User, UserSettings

bp = Blueprint("auth", __name__)


@bp.route("/register", methods=["POST"])
def register():
    data = request.get_json() or {}

    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = (data.get("password") or "").strip()

    if not username:
        return jsonify({"success": False, "message": "Введите имя пользователя"}), 400

    if len(username) < 3:
        return jsonify({"success": False, "message": "Имя пользователя должно быть минимум 3 символа"}), 400

    if not password:
        return jsonify({"success": False, "message": "Введите пароль"}), 400

    if len(password) < 6:
        return jsonify({"success": False, "message": "Пароль должен быть минимум 6 символов"}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"success": False, "message": "Такое имя пользователя уже занято"}), 400

    if email and User.query.filter_by(email=email).first():
        return jsonify({"success": False, "message": "Такой email уже используется"}), 400

    try:
        user = User(username=username, email=email if email else None)
        user.set_password(password)

        db.session.add(user)
        db.session.flush()

        settings = UserSettings(user_id=user.id)
        db.session.add(settings)

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Регистрация прошла успешно",
            "redirect": "/login"
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Ошибка регистрации: {str(e)}"}), 500


@bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}

    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()

    if not username or not password:
        return jsonify({"success": False, "message": "Заполните все поля"}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"success": False, "message": "Неверный логин или пароль"}), 401

    login_user(user)

    return jsonify({
        "success": True,
        "message": "Вход выполнен",
        "redirect": "/dashboard",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email
        }
    })


@bp.route("/logout", methods=["POST"])
def logout():
    logout_user()
    return jsonify({
        "success": True,
        "message": "Вы вышли из аккаунта",
        "redirect": "/login"
    })


@bp.route("/user", methods=["GET"])
def get_current_user():
    if not current_user.is_authenticated:
        return jsonify({"success": False, "message": "Не авторизован"}), 401

    return jsonify({
        "success": True,
        "user": {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email
        }
    })