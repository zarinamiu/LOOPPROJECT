import sqlite3
from pathlib import Path


def get_db_path():
    project_root = Path(__file__).resolve().parents[2]

    possible_paths = [
        project_root / "instance" / "app.db",
        project_root / "app.db",
        project_root / "backend" / "app.db",
    ]

    for path in possible_paths:
        if path.exists():
            return path

    return possible_paths[0]


def column_exists(cursor, table_name, column_name):
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = cursor.fetchall()
    return any(col[1] == column_name for col in columns)


def add_column_if_not_exists(cursor, table_name, column_sql, column_name):
    if not column_exists(cursor, table_name, column_name):
        cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_sql}")
        print(f"✅ Added column: {column_name}")
    else:
        print(f"ℹ️ Column already exists: {column_name}")


def main():
    db_path = get_db_path()
    print(f"Using DB: {db_path}")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "theme_mode VARCHAR(20) NOT NULL DEFAULT 'dark'",
            "theme_mode"
        )
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "default_habit_color VARCHAR(20) DEFAULT '#6366f1'",
            "default_habit_color"
        )
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "favorite_palette_color VARCHAR(20) DEFAULT '#7c3aed'",
            "favorite_palette_color"
        )
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "ai_recommendations_enabled BOOLEAN DEFAULT 1",
            "ai_recommendations_enabled"
        )
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "daily_email_reminders BOOLEAN DEFAULT 0",
            "daily_email_reminders"
        )
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "default_habit_priority VARCHAR(20) DEFAULT 'medium'",
            "default_habit_priority"
        )
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "default_habit_type VARCHAR(20) DEFAULT 'daily'",
            "default_habit_type"
        )
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "dashboard_show_ai_block BOOLEAN DEFAULT 1",
            "dashboard_show_ai_block"
        )
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "dashboard_show_today_block BOOLEAN DEFAULT 1",
            "dashboard_show_today_block"
        )
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "compact_mode BOOLEAN DEFAULT 0",
            "compact_mode"
        )
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "week_starts_on_monday BOOLEAN DEFAULT 1",
            "week_starts_on_monday"
        )
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "timezone_name VARCHAR(64) DEFAULT 'Europe/Moscow'",
            "timezone_name"
        )
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "daily_reminder_hour INTEGER DEFAULT 9",
            "daily_reminder_hour"
        )
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "daily_goal_target INTEGER DEFAULT 3",
            "daily_goal_target"
        )
        add_column_if_not_exists(
            cursor,
            "user_settings",
            "max_habits_on_dashboard INTEGER DEFAULT 10",
            "max_habits_on_dashboard"
        )

        conn.commit()
        print("✅ DB fix completed successfully")

    except Exception as e:
        conn.rollback()
        print("❌ DB fix error:", e)
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()