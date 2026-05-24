from datetime import datetime, date, timedelta
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from database import db


class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    habits = db.relationship(
        "Habit",
        backref="user",
        lazy=True,
        cascade="all, delete-orphan"
    )

    settings = db.relationship(
        "UserSettings",
        backref="user",
        uselist=False,
        cascade="all, delete-orphan"
    )

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


class UserSettings(db.Model):
    __tablename__ = "user_settings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)

    default_habit_color = db.Column(db.String(7), nullable=False, default="#6366f1")
    favorite_palette_color = db.Column(db.String(7), nullable=False, default="#6366f1")
    ai_recommendations_enabled = db.Column(db.Boolean, default=True)
    daily_email_reminders = db.Column(db.Boolean, default=False)
    default_habit_priority = db.Column(db.String(20), default="medium")
    default_habit_type = db.Column(db.String(20), default="good")
    dashboard_show_ai_block = db.Column(db.Boolean, default=True)
    dashboard_show_today_block = db.Column(db.Boolean, default=True)
    compact_mode = db.Column(db.Boolean, default=False)
    week_starts_on_monday = db.Column(db.Boolean, default=True)
    timezone_name = db.Column(db.String(64), default="Europe/Moscow")
    daily_reminder_hour = db.Column(db.Integer, default=9)
    daily_goal_target = db.Column(db.Integer, default=3)
    max_habits_on_dashboard = db.Column(db.Integer, default=12)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "default_habit_color": self.default_habit_color,
            "favorite_palette_color": self.favorite_palette_color,
            "ai_recommendations_enabled": self.ai_recommendations_enabled,
            "daily_email_reminders": self.daily_email_reminders,
            "default_habit_priority": self.default_habit_priority,
            "default_habit_type": self.default_habit_type,
            "dashboard_show_ai_block": self.dashboard_show_ai_block,
            "dashboard_show_today_block": self.dashboard_show_today_block,
            "compact_mode": self.compact_mode,
            "week_starts_on_monday": self.week_starts_on_monday,
            "timezone_name": self.timezone_name,
            "daily_reminder_hour": self.daily_reminder_hour,
            "daily_goal_target": self.daily_goal_target,
            "max_habits_on_dashboard": self.max_habits_on_dashboard
        }


class Habit(db.Model):
    __tablename__ = "habits"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)

    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)

    # Тип привычки: good / bad
    type = db.Column(db.String(20), default="good", nullable=False)

    # daily / weekly / monthly / custom_weekdays / once
    frequency = db.Column(db.String(30), default="daily", nullable=False)

    # для weekly: сколько раз в неделю целимся
    target_count = db.Column(db.Integer, default=1)

    # для custom_weekdays: "0,1,2" (пн=0 ... вс=6)
    target_days = db.Column(db.String(50), nullable=True)

    # для once
    target_date = db.Column(db.Date, nullable=True)

    priority = db.Column(db.String(20), default="medium", nullable=False)
    color = db.Column(db.String(7), default="#6366f1", nullable=False)
    icon = db.Column(db.String(50), default="fa-check", nullable=False)

    is_active = db.Column(db.Boolean, default=True, nullable=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )

    completions = db.relationship(
        "HabitCompletion",
        backref="habit",
        lazy=True,
        cascade="all, delete-orphan"
    )

    def parse_target_days(self):
        if not self.target_days:
            return []
        try:
            days = []
            for item in self.target_days.split(","):
                item = item.strip()
                if item == "":
                    continue
                num = int(item)
                if 0 <= num <= 6:
                    days.append(num)
            return sorted(list(set(days)))
        except ValueError:
            return []

    def is_due_on(self, check_date: date) -> bool:
        if not self.is_active:
            return False

        if self.frequency == "daily":
            return True

        if self.frequency == "weekly":
            return True

        if self.frequency == "monthly":
            return True

        if self.frequency == "custom_weekdays":
            return check_date.weekday() in self.parse_target_days()

        if self.frequency == "once":
            return self.target_date == check_date

        return False

    def is_completed_on(self, check_date: date) -> bool:
        return HabitCompletion.query.filter_by(
            habit_id=self.id,
            date=check_date
        ).first() is not None

    def get_current_streak(self) -> int:
        """
        Считает серию подряд по "должным датам".
        Для daily/custom_weekdays/once — по датам, где привычка должна была быть.
        Для weekly/monthly — считаем по периодам:
        - weekly: последовательные недели, где цель выполнена
        - monthly: последовательные месяцы, где есть хотя бы 1 выполнение
        """
        today = date.today()

        if self.frequency in ("daily", "custom_weekdays", "once"):
            streak = 0
            current = today

            # Если сегодня не due, ищем последнюю due-дату до сегодня
            while current >= self.created_at.date():
                if self.is_due_on(current):
                    break
                current -= timedelta(days=1)

            while current >= self.created_at.date():
                if self.is_due_on(current):
                    if self.is_completed_on(current):
                        streak += 1
                    else:
                        break
                current -= timedelta(days=1)

            return streak

        if self.frequency == "weekly":
            return self._get_weekly_streak()

        if self.frequency == "monthly":
            return self._get_monthly_streak()

        return 0

    def _get_weekly_streak(self) -> int:
        today = date.today()
        streak = 0

        def week_bounds(d: date):
            start = d - timedelta(days=d.weekday())
            end = start + timedelta(days=6)
            return start, end

        cursor = today
        while True:
            week_start, week_end = week_bounds(cursor)

            completions_count = HabitCompletion.query.filter(
                HabitCompletion.habit_id == self.id,
                HabitCompletion.date >= week_start,
                HabitCompletion.date <= week_end
            ).count()

            goal = max(self.target_count or 1, 1)
            if completions_count >= goal:
                streak += 1
                cursor = week_start - timedelta(days=1)
            else:
                break

            if week_start <= self.created_at.date():
                break

        return streak

    def _get_monthly_streak(self) -> int:
        today = date.today()
        streak = 0

        year = today.year
        month = today.month

        while True:
            if month == 1:
                month_start = date(year, 1, 1)
                next_month_start = date(year + 1, 1, 1)
            else:
                month_start = date(year, month, 1)
                next_month_start = date(year, month + 1, 1)

            count = HabitCompletion.query.filter(
                HabitCompletion.habit_id == self.id,
                HabitCompletion.date >= month_start,
                HabitCompletion.date < next_month_start
            ).count()

            if count > 0:
                streak += 1
            else:
                break

            month -= 1
            if month == 0:
                month = 12
                year -= 1

            if date(year, month, 1) < date(self.created_at.year, self.created_at.month, 1):
                break

        return streak

    def today_status(self):
        today = date.today()
        return {
            "is_due_today": self.is_due_on(today),
            "completed_today": self.is_completed_on(today)
        }

    def to_dict(self):
        status = self.today_status()
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "type": self.type,
            "frequency": self.frequency,
            "target_count": self.target_count,
            "target_days": self.parse_target_days(),
            "target_date": self.target_date.isoformat() if self.target_date else None,
            "priority": self.priority,
            "color": self.color,
            "icon": self.icon,
            "is_active": self.is_active,
            "streak": self.get_current_streak(),
            "is_due_today": status["is_due_today"],
            "completed_today": status["completed_today"],
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }


class HabitCompletion(db.Model):
    __tablename__ = "habit_completions"

    id = db.Column(db.Integer, primary_key=True)
    habit_id = db.Column(db.Integer, db.ForeignKey("habits.id"), nullable=False, index=True)
    date = db.Column(db.Date, nullable=False, index=True)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    notes = db.Column(db.Text, nullable=True)

    __table_args__ = (
        db.UniqueConstraint("habit_id", "date", name="_habit_date_uc"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "habit_id": self.habit_id,
            "date": self.date.isoformat(),
            "completed_at": self.completed_at.isoformat(),
            "notes": self.notes
        }