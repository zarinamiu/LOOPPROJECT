from datetime import date, datetime
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from database import db
from models import Habit, HabitCompletion

bp = Blueprint("habits", __name__)


def get_user_habit_or_404(habit_id):
    habit = Habit.query.filter_by(
        id=habit_id,
        user_id=current_user.id,
        is_active=True
    ).first()
    return habit


def validate_frequency_payload(data):
    frequency = data.get("frequency", "daily")

    valid = {"daily", "weekly", "monthly", "custom_weekdays", "once"}
    if frequency not in valid:
        return False, "Некорректная частота"

    if frequency == "weekly":
        target_count = data.get("target_count", 1)
        try:
            target_count = int(target_count)
            if target_count < 1 or target_count > 7:
                return False, "Для weekly target_count должен быть от 1 до 7"
        except Exception:
            return False, "Некорректный target_count"

    if frequency == "custom_weekdays":
        target_days = data.get("target_days", [])
        if not isinstance(target_days, list) or not target_days:
            return False, "Для custom_weekdays нужно передать target_days"
        try:
            normalized = sorted(list(set(int(x) for x in target_days)))
        except Exception:
            return False, "target_days должен содержать числа от 0 до 6"
        if any(x < 0 or x > 6 for x in normalized):
            return False, "target_days должен содержать числа от 0 до 6"

    if frequency == "once":
        target_date = data.get("target_date")
        if not target_date:
            return False, "Для once нужно передать target_date"

    return True, None


@bp.route("/", methods=["GET"])
@login_required
def get_habits():
    habits = Habit.query.filter_by(
        user_id=current_user.id,
        is_active=True
    ).order_by(Habit.created_at.desc()).all()

    return jsonify({
        "success": True,
        "habits": [habit.to_dict() for habit in habits]
    })


@bp.route("/today", methods=["GET"])
@login_required
def get_today_habits():
    today = date.today()

    habits = Habit.query.filter_by(
        user_id=current_user.id,
        is_active=True
    ).order_by(Habit.created_at.desc()).all()

    due_habits = [h.to_dict() for h in habits if h.is_due_on(today)]

    return jsonify({
        "success": True,
        "date": today.isoformat(),
        "habits": due_habits
    })


@bp.route("/", methods=["POST"])
@login_required
def create_habit():
    data = request.get_json() or {}

    name = (data.get("name") or "").strip()
    description = (data.get("description") or "").strip() or None
    habit_type = data.get("type", "good")
    frequency = data.get("frequency", "daily")
    priority = data.get("priority", "medium")
    color = data.get("color", "#6366f1")
    icon = data.get("icon", "fa-check")

    if not name:
        return jsonify({"success": False, "message": "Название привычки обязательно"}), 400

    if habit_type not in {"good", "bad"}:
        return jsonify({"success": False, "message": "Некорректный тип привычки"}), 400

    if priority not in {"low", "medium", "high"}:
        return jsonify({"success": False, "message": "Некорректный приоритет"}), 400

    is_valid, error_message = validate_frequency_payload(data)
    if not is_valid:
        return jsonify({"success": False, "message": error_message}), 400

    target_count = 1
    target_days = None
    target_date = None

    if frequency == "weekly":
        target_count = int(data.get("target_count", 1))

    if frequency == "custom_weekdays":
        days = sorted(list(set(int(x) for x in data.get("target_days", []))))
        target_days = ",".join(str(x) for x in days)

    if frequency == "once":
        try:
            target_date = datetime.strptime(data.get("target_date"), "%Y-%m-%d").date()
        except Exception:
            return jsonify({"success": False, "message": "Некорректный формат target_date"}), 400

    try:
        habit = Habit(
            user_id=current_user.id,
            name=name,
            description=description,
            type=habit_type,
            frequency=frequency,
            target_count=target_count,
            target_days=target_days,
            target_date=target_date,
            priority=priority,
            color=color,
            icon=icon
        )

        db.session.add(habit)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Привычка создана",
            "habit": habit.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Ошибка создания: {str(e)}"}), 500


@bp.route("/<int:habit_id>", methods=["GET"])
@login_required
def get_habit(habit_id):
    habit = get_user_habit_or_404(habit_id)
    if not habit:
        return jsonify({"success": False, "message": "Привычка не найдена"}), 404

    return jsonify({
        "success": True,
        "habit": habit.to_dict()
    })


@bp.route("/<int:habit_id>", methods=["PUT"])
@login_required
def update_habit(habit_id):
    habit = get_user_habit_or_404(habit_id)
    if not habit:
        return jsonify({"success": False, "message": "Привычка не найдена"}), 404

    data = request.get_json() or {}

    if "name" in data:
        name = (data.get("name") or "").strip()
        if not name:
            return jsonify({"success": False, "message": "Название не может быть пустым"}), 400
        habit.name = name

    if "description" in data:
        habit.description = (data.get("description") or "").strip() or None

    if "type" in data:
        if data["type"] not in {"good", "bad"}:
            return jsonify({"success": False, "message": "Некорректный тип привычки"}), 400
        habit.type = data["type"]

    if "priority" in data:
        if data["priority"] not in {"low", "medium", "high"}:
            return jsonify({"success": False, "message": "Некорректный приоритет"}), 400
        habit.priority = data["priority"]

    if "color" in data:
        habit.color = data["color"]

    if "icon" in data:
        habit.icon = data["icon"]

    if "frequency" in data or "target_count" in data or "target_days" in data or "target_date" in data:
        merged = {
            "frequency": data.get("frequency", habit.frequency),
            "target_count": data.get("target_count", habit.target_count),
            "target_days": data.get("target_days", habit.parse_target_days()),
            "target_date": data.get("target_date", habit.target_date.isoformat() if habit.target_date else None)
        }

        is_valid, error_message = validate_frequency_payload(merged)
        if not is_valid:
            return jsonify({"success": False, "message": error_message}), 400

        habit.frequency = merged["frequency"]

        if habit.frequency == "weekly":
            habit.target_count = int(merged["target_count"])
            habit.target_days = None
            habit.target_date = None

        elif habit.frequency == "custom_weekdays":
            days = sorted(list(set(int(x) for x in merged["target_days"])))
            habit.target_days = ",".join(str(x) for x in days)
            habit.target_count = 1
            habit.target_date = None

        elif habit.frequency == "once":
            try:
                parsed = datetime.strptime(merged["target_date"], "%Y-%m-%d").date()
            except Exception:
                return jsonify({"success": False, "message": "Некорректный формат target_date"}), 400
            habit.target_date = parsed
            habit.target_count = 1
            habit.target_days = None

        else:
            habit.target_count = 1
            habit.target_days = None
            habit.target_date = None

    try:
        db.session.commit()
        return jsonify({
            "success": True,
            "message": "Привычка обновлена",
            "habit": habit.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Ошибка обновления: {str(e)}"}), 500


@bp.route("/<int:habit_id>", methods=["DELETE"])
@login_required
def delete_habit(habit_id):
    habit = get_user_habit_or_404(habit_id)
    if not habit:
        return jsonify({"success": False, "message": "Привычка не найдена"}), 404

    try:
        habit.is_active = False
        db.session.commit()
        return jsonify({
            "success": True,
            "message": "Привычка удалена"
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Ошибка удаления: {str(e)}"}), 500


@bp.route("/<int:habit_id>/complete", methods=["POST"])
@login_required
def complete_habit(habit_id):
    habit = get_user_habit_or_404(habit_id)
    if not habit:
        return jsonify({"success": False, "message": "Привычка не найдена"}), 404

    today = date.today()

    if not habit.is_due_on(today) and habit.frequency != "weekly" and habit.frequency != "monthly":
        return jsonify({
            "success": False,
            "message": "Эту привычку нельзя отмечать сегодня"
        }), 400

    exists = HabitCompletion.query.filter_by(habit_id=habit.id, date=today).first()
    if exists:
        return jsonify({"success": False, "message": "Сегодня уже отмечено"}), 400

    try:
        completion = HabitCompletion(
            habit_id=habit.id,
            date=today,
            completed_at=datetime.utcnow()
        )
        db.session.add(completion)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Привычка отмечена выполненной",
            "habit": habit.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Ошибка отметки: {str(e)}"}), 500


@bp.route("/<int:habit_id>/uncomplete", methods=["POST"])
@login_required
def uncomplete_habit(habit_id):
    habit = get_user_habit_or_404(habit_id)
    if not habit:
        return jsonify({"success": False, "message": "Привычка не найдена"}), 404

    today = date.today()

    completion = HabitCompletion.query.filter_by(habit_id=habit.id, date=today).first()
    if not completion:
        return jsonify({"success": False, "message": "Сегодня привычка не была отмечена"}), 400

    try:
        db.session.delete(completion)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Отметка выполнения снята",
            "habit": habit.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Ошибка снятия отметки: {str(e)}"}), 500