import random
from datetime import date, datetime, timedelta
from flask import Blueprint, jsonify
from flask_login import login_required, current_user

from models import Habit, HabitCompletion, UserSettings

bp = Blueprint("ai", __name__)


def get_user_settings():
    settings = UserSettings.query.filter_by(user_id=current_user.id).first()
    return settings


def get_due_habits_for_today(habits):
    today = date.today()
    due = []
    for habit in habits:
        if habit.is_active and habit.is_due_on(today):
            due.append(habit)
    return due


def get_completed_today(habits):
    today = date.today()
    completed = []
    for habit in habits:
        if habit.is_active and habit.is_completed_on(today):
            completed.append(habit)
    return completed


def get_pending_today(habits):
    today = date.today()
    pending = []
    for habit in habits:
        if habit.is_active and habit.is_due_on(today) and not habit.is_completed_on(today):
            pending.append(habit)
    return pending


def get_user_day_streak():
    today = date.today()
    streak = 0
    cursor = today

    while True:
        count = HabitCompletion.query.join(Habit).filter(
            Habit.user_id == current_user.id,
            Habit.is_active == True,
            HabitCompletion.date == cursor
        ).count()

        if count > 0:
            streak += 1
            cursor -= timedelta(days=1)
        else:
            break

    return streak


def generate_recommendations():
    """
    Генерация рекомендаций.
    Всегда возвращает список советов, даже если данных мало.
    """
    recommendations = []
    now = datetime.now()
    today = date.today()
    weekday = today.weekday()

    habits = Habit.query.filter_by(user_id=current_user.id, is_active=True).all()
    due_today = get_due_habits_for_today(habits)
    completed_today = get_completed_today(habits)
    pending_today = get_pending_today(habits)
    streak = get_user_day_streak()

    # 1. Если нет привычек вообще
    if not habits:
        return [{
            "recommendation_type": "tip",
            "content": "🌱 Начните с первой привычки. Например: вода утром, прогулка 10 минут или чтение 5 страниц.",
            "priority": "medium"
        }]

    # 2. Если на сегодня ничего не запланировано
    if not due_today:
        recommendations.append({
            "recommendation_type": "tip",
            "content": "📅 На сегодня обязательных привычек нет. Отличный момент, чтобы подготовить почву для завтрашнего прогресса.",
            "priority": "low"
        })

    # 3. Напоминания про невыполненные
    high_priority_pending = [h for h in pending_today if h.priority == "high"]
    medium_priority_pending = [h for h in pending_today if h.priority == "medium"]

    if high_priority_pending:
        names = ", ".join(h.name for h in high_priority_pending[:2])
        recommendations.append({
            "recommendation_type": "reminder",
            "content": f"🎯 Сначала закройте важное: {names}. Высокий приоритет лучше не откладывать.",
            "priority": "high",
            "habit_ids": [h.id for h in high_priority_pending[:2]]
        })

    if not high_priority_pending and medium_priority_pending:
        habit = medium_priority_pending[0]
        recommendations.append({
            "recommendation_type": "reminder",
            "content": f"📝 Хороший следующий шаг на сегодня: {habit.name}. Начните с неё — потом пойдёт легче.",
            "priority": "medium",
            "habit_id": habit.id
        })

    # 4. Если всё выполнено
    if due_today and len(completed_today) == len(due_today):
        recommendations.append({
            "recommendation_type": "motivation",
            "content": f"🎉 Отличная работа: все привычки на сегодня выполнены ({len(completed_today)} из {len(due_today)}).",
            "priority": "high"
        })

    # 5. Анализ серии
    if streak >= 30:
        recommendations.append({
            "recommendation_type": "motivation",
            "content": f"🔥 У вас уже {streak} дней активности подряд. Это не случайность — это система!",
            "priority": "high"
        })
    elif streak >= 7:
        recommendations.append({
            "recommendation_type": "motivation",
            "content": f"✨ Уже {streak} дней подряд. Очень сильный темп, продолжайте в том же духе.",
            "priority": "medium"
        })
    elif streak >= 3:
        recommendations.append({
            "recommendation_type": "motivation",
            "content": f"💪 Серия {streak} дня подряд уже формирует устойчивость. Главное — не пропустить сегодня.",
            "priority": "medium"
        })
    elif streak == 0 and pending_today:
        recommendations.append({
            "recommendation_type": "tip",
            "content": "🚀 Сегодня отличный день, чтобы начать новую серию выполнений. Даже одно завершённое действие уже меняет картину.",
            "priority": "medium"
        })

    # 6. Вечерняя логика
    if now.hour >= 18 and pending_today:
        recommendations.append({
            "recommendation_type": "reminder",
            "content": f"⏰ Уже вечер, а ещё осталось {len(pending_today)} невыполненных привычек. Попробуйте закрыть хотя бы одну прямо сейчас.",
            "priority": "high"
        })

    # 7. Поведенческие советы
    if pending_today:
        shortest_name = min(pending_today, key=lambda h: len(h.name or ""))
        recommendations.append({
            "recommendation_type": "tip",
            "content": f"🪄 Если сложно начать — выберите самую простую задачу: «{shortest_name.name}». Маленький старт часто запускает остальное.",
            "priority": "low",
            "habit_id": shortest_name.id
        })

    bad_habits = [h for h in habits if h.type == "bad"]
    if bad_habits:
        recommendations.append({
            "recommendation_type": "tip",
            "content": "🧠 Для вредных привычек работает замещение: не просто убрать действие, а заменить его более лёгкой полезной альтернативой.",
            "priority": "low"
        })

    weekly_habits = [h for h in habits if h.frequency == "weekly"]
    if weekly_habits:
        recommendations.append({
            "recommendation_type": "tip",
            "content": "📈 Для еженедельных привычек полезно распределять выполнения по неделе заранее, а не оставлять всё на последний день.",
            "priority": "low"
        })

    custom_day_habits = [h for h in habits if h.frequency == "custom_weekdays" and weekday in h.parse_target_days()]
    if custom_day_habits and pending_today:
        recommendations.append({
            "recommendation_type": "tip",
            "content": "📍 Сегодня один из ваших выбранных дней. Лучше выполнить привычку в её обычное время — так она закрепляется быстрее.",
            "priority": "low"
        })

    # 8. Если рекомендаций всё ещё мало
    if len(recommendations) < 3:
        fallback_quotes = [
            "🌟 Постоянство побеждает идеальность.",
            "💡 Делайте привычку настолько простой, чтобы было трудно её пропустить.",
            "🚶 Маленькие шаги тоже ведут вперёд.",
            "🎯 Лучше выполнить на 70%, чем бесконечно ждать идеального момента.",
            "📌 Сначала ритуал, потом результат."
        ]
        recommendations.append({
            "recommendation_type": "motivation",
            "content": random.choice(fallback_quotes),
            "priority": "low"
        })

    # Убираем возможные дубли по content
    unique = []
    seen = set()
    for item in recommendations:
        key = item["content"]
        if key not in seen:
            unique.append(item)
            seen.add(key)

    return unique[:6]


@bp.route("/analyze", methods=["GET", "POST"])
@login_required
def analyze():
    try:
        settings = get_user_settings()
        if settings and not settings.ai_recommendations_enabled:
            return jsonify({
                "success": True,
                "recommendations": [{
                    "recommendation_type": "tip",
                    "content": "AI-рекомендации отключены в настройках.",
                    "priority": "low"
                }],
                "count": 1
            })

        recommendations = generate_recommendations()

        return jsonify({
            "success": True,
            "recommendations": recommendations,
            "count": len(recommendations)
        })
    except Exception as e:
        print(f"❌ Ошибка AI: {e}")
        import traceback
        traceback.print_exc()

        return jsonify({
            "success": True,
            "recommendations": [{
                "recommendation_type": "tip",
                "content": "💡 Продолжайте укреплять привычки шаг за шагом. Даже маленький прогресс важен.",
                "priority": "low"
            }],
            "count": 1
        })


@bp.route("/history", methods=["GET"])
@login_required
def get_recommendation_history():
    return jsonify({
        "success": True,
        "recommendations": []
    })