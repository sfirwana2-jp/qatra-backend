from app.database import init_db, get_connection

init_db()

areas = [
    "النصيرات",
    "البريج",
    "دير البلح",
    "خان يونس",
    "غزة"
]

water_types = [
    "مياه شرب",
    "مياه استخدام"
]

statuses = [
    "available",
    "soon",
    "empty",
    "nothing"
]

with get_connection() as db:

    for i in range(50):

        name = f"نقطة تجريبية {i + 1}"
        area = areas[i % 5]
        time = f"{8 + i // 5:02d}:30"
        water_type = water_types[(i // 5) % 2]
        status = statuses[i % 4]

        exists = db.execute(
            "SELECT id FROM water_points WHERE name = ?",
            (name,)
        ).fetchone()

        if not exists:
            db.execute("""
                INSERT INTO water_points
                (name, area, time, type, status)
                VALUES (?, ?, ?, ?, ?)
            """, (name, area, time, water_type, status))

    total = db.execute(
        "SELECT COUNT(*) FROM water_points"
    ).fetchone()[0]

    print("Total records:", total)