from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from database import db
from models import UserSettings

bp = Blueprint("settings", __name__)

ALLOWED_HABIT_PRIORITIES = {"low", "medium", "high"}
ALLOWED_HABIT_TYPES = {"good", "bad"}


def is_valid_hex_color(value: str) -> bool:
    if not isinstance(value, str):
        return False
    if len(value) != 7 or not value.startswith("#"):
        return False
    allowed_chars = "0123456789abcdefABCDEF"
    return all(char in allowed_chars for char in value[1:])


def normalize_bool(value, default=False):
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return bool(value)
    if isinstance(value, str):
        value = value.strip().lower()
        if value in {"true", "1", "yes", "y", "on"}:
            return True
        if value in {"false", "0", "no", "n", "off"}:
            return False
    return default


def validate_timezone_name(value: str) -> bool:
    if not isinstance(value, str):
        return False
    value = value.strip()
    if not value or len(value) > 64:
        return False
    allowed_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/_+-")
    return all(ch in allowed_chars for ch in value)


def get_or_create_settings():
    settings = UserSettings.query.filter_by(user_id=current_user.id).first()
    if not settings:
        settings = UserSettings(
            user_id=current_user.id,
            default_habit_color="#6366f1",
            favorite_palette_color="#6366f1",
            ai_recommendations_enabled=True,
            daily_email_reminders=False,
            default_habit_priority="medium",
            default_habit_type="good",
            dashboard_show_ai_block=True,
            dashboard_show_today_block=True,
            compact_mode=False,
            week_starts_on_monday=True,
            timezone_name="Europe/Moscow",
            daily_reminder_hour=9,
            daily_goal_target=3,
            max_habits_on_dashboard=12
        )
        db.session.add(settings)
        db.session.commit()
    return settings


@bp.route("/", methods=["GET"])
@login_required
def get_settings():
    try:
        settings = get_or_create_settings()
        return jsonify({
            "success": True,
            "settings": settings.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": f"Ошибка загрузки настроек: {str(e)}"
        }), 500


@bp.route("/", methods=["POST", "PUT", "PATCH"])
@login_required
def update_settings():
    try:
        settings = get_or_create_settings()
        data = request.get_json(silent=True) or {}

        if not isinstance(data, dict):
            return jsonify({
                "success": False,
                "message": "Ожидался JSON-объект с настройками"
            }), 400

        errors = {}

        if "default_habit_color" in data:
            color = data.get("default_habit_color")
            if not is_valid_hex_color(color):
                errors["default_habit_color"] = "Некорректный цвет. Используйте формат #RRGGBB"
            else:
                settings.default_habit_color = color.lower()

        if "favorite_palette_color" in data:
            color = data.get("favorite_palette_color")
            if not is_valid_hex_color(color):
                errors["favorite_palette_color"] = "Некорректный цвет палитры. Используйте формат #RRGGBB"
            else:
                settings.favorite_palette_color = color.lower()

        if "default_habit_priority" in data:
            priority = data.get("default_habit_priority")
            if priority not in ALLOWED_HABIT_PRIORITIES:
                errors["default_habit_priority"] = "Допустимые значения: low, medium, high"
            else:
                settings.default_habit_priority = priority

        if "default_habit_type" in data:
            habit_type = data.get("default_habit_type")
            if habit_type not in ALLOWED_HABIT_TYPES:
                errors["default_habit_type"] = "Допустимые значения: good, bad"
            else:
                settings.default_habit_type = habit_type

        if "ai_recommendations_enabled" in data:
            settings.ai_recommendations_enabled = normalize_bool(
                data.get("ai_recommendations_enabled"),
                settings.ai_recommendations_enabled
            )

        if "daily_email_reminders" in data:
            settings.daily_email_reminders = normalize_bool(
                data.get("daily_email_reminders"),
                settings.daily_email_reminders
            )

        if "dashboard_show_ai_block" in data:
            settings.dashboard_show_ai_block = normalize_bool(
                data.get("dashboard_show_ai_block"),
                settings.dashboard_show_ai_block
            )

        if "dashboard_show_today_block" in data:
            settings.dashboard_show_today_block = normalize_bool(
                data.get("dashboard_show_today_block"),
                settings.dashboard_show_today_block
            )

        if "compact_mode" in data:
            settings.compact_mode = normalize_bool(
                data.get("compact_mode"),
                settings.compact_mode
            )

        if "week_starts_on_monday" in data:
            settings.week_starts_on_monday = normalize_bool(
                data.get("week_starts_on_monday"),
                settings.week_starts_on_monday
            )

        if "timezone_name" in data:
            timezone_name = data.get("timezone_name")
            if not validate_timezone_name(timezone_name):
                errors["timezone_name"] = "Некорректная timezone строка, например: Europe/Moscow"
            else:
                settings.timezone_name = timezone_name.strip()

        if "daily_reminder_hour" in data:
            try:
                value = int(data.get("daily_reminder_hour"))
                if value < 0 or value > 23:
                    raise ValueError
                settings.daily_reminder_hour = value
            except (TypeError, ValueError):
                errors["daily_reminder_hour"] = "Час напоминания должен быть числом от 0 до 23"

        if "daily_goal_target" in data:
            try:
                value = int(data.get("daily_goal_target"))
                if value < 1 or value > 50:
                    raise ValueError
                settings.daily_goal_target = value
            except (TypeError, ValueError):
                errors["daily_goal_target"] = "Цель на день должна быть числом от 1 до 50"

        if "max_habits_on_dashboard" in data:
            try:
                value = int(data.get("max_habits_on_dashboard"))
                if value < 1 or value > 100:
                    raise ValueError
                settings.max_habits_on_dashboard = value
            except (TypeError, ValueError):
                errors["max_habits_on_dashboard"] = "Максимум привычек на dashboard должен быть числом от 1 до 100"

        if errors:
            return jsonify({
                "success": False,
                "message": "Проверьте корректность полей",
                "errors": errors
            }), 400

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Настройки успешно сохранены",
            "settings": settings.to_dict()
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": f"Ошибка сохранения настроек: {str(e)}"
        }), 500


@bp.route("/reset", methods=["POST"])
@login_required
def reset_settings():
    try:
        settings = get_or_create_settings()

        settings.default_habit_color = "#6366f1"
        settings.favorite_palette_color = "#6366f1"
        settings.ai_recommendations_enabled = True
        settings.daily_email_reminders = False
        settings.default_habit_priority = "medium"
        settings.default_habit_type = "good"
        settings.dashboard_show_ai_block = True
        settings.dashboard_show_today_block = True
        settings.compact_mode = False
        settings.week_starts_on_monday = True
        settings.timezone_name = "Europe/Moscow"
        settings.daily_reminder_hour = 9
        settings.daily_goal_target = 3
        settings.max_habits_on_dashboard = 12

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Настройки сброшены к значениям по умолчанию",
            "settings": settings.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": f"Ошибка сброса настроек: {str(e)}"
        }), 500