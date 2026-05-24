import os
from flask import Flask, render_template, redirect, url_for
from flask_login import LoginManager, current_user
from config import Config
from database import db
from models import User

from backend.routes.auth import bp as auth_bp
from backend.routes.habits import bp as habits_bp
from backend.routes.stats import bp as stats_bp
from backend.routes.settings import bp as settings_bp
from backend.routes.ai import bp as ai_bp

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static")
)

app.config.from_object(Config)
app.url_map.strict_slashes = False

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login_page"
login_manager.login_message = "Войдите, чтобы продолжить"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# Blueprints
app.register_blueprint(auth_bp, url_prefix="/auth")
app.register_blueprint(habits_bp, url_prefix="/api/habits")
app.register_blueprint(stats_bp, url_prefix="/api/stats")
app.register_blueprint(settings_bp, url_prefix="/api/settings")
app.register_blueprint(ai_bp, url_prefix="/api/ai")


# Pages
@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard_page"))
    return redirect(url_for("login_page"))


@app.route("/login")
def login_page():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard_page"))
    return render_template("login.html")


@app.route("/register")
def register_page():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard_page"))
    return render_template("register.html")


@app.route("/dashboard")
def dashboard_page():
    if not current_user.is_authenticated:
        return redirect(url_for("login_page"))
    return render_template("dashboard.html")


@app.route("/analytics")
def analytics_page():
    if not current_user.is_authenticated:
        return redirect(url_for("login_page"))
    return render_template("analytics.html")


@app.route("/settings")
def settings_page():
    if not current_user.is_authenticated:
        return redirect(url_for("login_page"))
    return render_template("settings.html")


def create_demo_user():
    """
    Создаёт demo/test пользователя, если его нет.
    Это удобно для быстрого запуска проекта.
    """
    existing = User.query.filter_by(username="test").first()
    if existing:
        return

    user = User(
        username="test",
        email="test@example.com"
    )
    user.set_password("test123")
    db.session.add(user)
    db.session.commit()

    from models import UserSettings
    settings = UserSettings(user_id=user.id)
    db.session.add(settings)
    db.session.commit()


with app.app_context():
    db.create_all()
    create_demo_user()


if __name__ == "__main__":
    app.run(debug=True)