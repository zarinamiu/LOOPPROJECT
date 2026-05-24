from datetime import date, timedelta
from collections import defaultdict
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from models import Habit, HabitCompletion

bp = Blueprint("stats", __name__)


def get_user_active_habits():
    return Habit.query.filter_by(
        user_id=current_user.id,
        is_active=True
    ).all()


def get_user_habit_ids():
    habits = get_user_active_habits()
    return habits, [h.id for h in habits]


@bp.route("/", methods=["GET"])
@login_required
def get_stats():
    today = date.today()

    habits = get_user_active_habits()

    total_habits = len(habits)
    due_today = sum(1 for h in habits if h.is_due_on(today))
    completed_today = sum(1 for h in habits if h.is_completed_on(today))
    best_streak = max((h.get_current_streak() for h in habits), default=0)

    habit_ids = [h.id for h in habits]
    total_completions = 0

    if habit_ids:
        total_completions = HabitCompletion.query.filter(
            HabitCompletion.habit_id.in_(habit_ids)
        ).count()

    return jsonify({
        "success": True,
        "stats": {
            "total_habits": total_habits,
            "due_today": due_today,
            "completed_today": completed_today,
            "best_streak": best_streak,
            "total_completions": total_completions,
            "streak_days": best_streak
        }
    })


@bp.route("/weekly", methods=["GET"])
@login_required
def get_weekly_stats():
    today = date.today()

    # Текущая неделя: Пн..Вс
    start_of_week = today - timedelta(days=today.weekday())
    end_of_week = start_of_week + timedelta(days=6)

    _, habit_ids = get_user_habit_ids()
    counts_by_date = defaultdict(int)

    if habit_ids:
        completions = HabitCompletion.query.filter(
            HabitCompletion.habit_id.in_(habit_ids),
            HabitCompletion.date >= start_of_week,
            HabitCompletion.date <= end_of_week
        ).all()

        for completion in completions:
            counts_by_date[completion.date.isoformat()] += 1

    day_names = {
        0: "Пн",
        1: "Вт",
        2: "Ср",
        3: "Чт",
        4: "Пт",
        5: "Сб",
        6: "Вс"
    }

    weekly = []
    for i in range(7):
        current = start_of_week + timedelta(days=i)
        weekly.append({
            "date": current.isoformat(),
            "day_name": day_names[current.weekday()],
            "weekday": current.weekday(),  # 0=Пн ... 6=Вс
            "count": counts_by_date.get(current.isoformat(), 0)
        })

    return jsonify({
        "success": True,
        "weekly": weekly
    })


@bp.route("/heatmap", methods=["GET"])
@login_required
def get_heatmap():
    try:
        days = int(request.args.get("days", 140))
    except (TypeError, ValueError):
        days = 140

    days = max(30, min(days, 365))

    today = date.today()
    requested_start = today - timedelta(days=days - 1)

    # Выравнивание под календарную сетку:
    # начало к понедельнику, конец к воскресенью
    aligned_start = requested_start - timedelta(days=requested_start.weekday())
    aligned_end = today + timedelta(days=(6 - today.weekday()))

    _, habit_ids = get_user_habit_ids()
    counts_by_date = defaultdict(int)

    if habit_ids:
        completions = HabitCompletion.query.filter(
            HabitCompletion.habit_id.in_(habit_ids),
            HabitCompletion.date >= aligned_start,
            HabitCompletion.date <= aligned_end
        ).all()

        for completion in completions:
            counts_by_date[completion.date.isoformat()] += 1

    relevant_counts = []
    cursor = requested_start
    while cursor <= today:
        relevant_counts.append(counts_by_date.get(cursor.isoformat(), 0))
        cursor += timedelta(days=1)

    max_count = max(relevant_counts, default=0)

    def level_for_count(count):
        if count <= 0:
            return 0
        if max_count <= 1:
            return 4
        ratio = count / max_count
        if ratio <= 0.25:
            return 1
        if ratio <= 0.5:
            return 2
        if ratio <= 0.75:
            return 3
        return 4

    heatmap = []
    cursor = aligned_start

    while cursor <= aligned_end:
        count = counts_by_date.get(cursor.isoformat(), 0)
        in_requested_range = requested_start <= cursor <= today

        heatmap.append({
            "date": cursor.isoformat(),
            "count": count if in_requested_range else 0,
            "level": level_for_count(count) if in_requested_range else 0,
            "weekday": cursor.weekday(),   # 0=Пн ... 6=Вс
            "in_range": in_requested_range
        })

        cursor += timedelta(days=1)

    return jsonify({
        "success": True,
        "days_requested": days,
        "range": {
            "requested_start": requested_start.isoformat(),
            "requested_end": today.isoformat(),
            "aligned_start": aligned_start.isoformat(),
            "aligned_end": aligned_end.isoformat()
        },
        "heatmap": heatmap
    })