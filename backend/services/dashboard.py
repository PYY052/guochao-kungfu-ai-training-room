from datetime import datetime, timedelta, timezone


def parse_iso(value: str) -> datetime:
    cleaned = value.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(cleaned)
    except ValueError:
        return datetime.now(timezone.utc)


def build_dashboard(records: list[dict]) -> dict:
    now = datetime.now(timezone.utc)
    start_of_week = now - timedelta(days=now.weekday())
    start_of_week = start_of_week.replace(hour=0, minute=0, second=0, microsecond=0)
    today_key = now.date().isoformat()

    weekly = [record for record in records if parse_iso(record.get("createdAt", "")) >= start_of_week]
    today = [record for record in records if record.get("createdAt", "")[:10] == today_key]
    power = sum(round(float(record.get("score", 0)) * float(record.get("duration", 0)) * 0.8) for record in records)

    sorted_records = sorted(records, key=lambda item: parse_iso(item.get("createdAt", "")), reverse=True)

    return {
        "stats": {
            "weekMinutes": sum(float(record.get("duration", 0)) for record in weekly),
            "todayCalories": sum(float(record.get("calories", 0)) for record in today),
            "power": power,
        },
        "heatmap": build_heatmap(records),
        "records": sorted_records[:10],
    }


def build_heatmap(records: list[dict]) -> list[dict]:
    now = datetime.now(timezone.utc)
    days = []
    for offset in range(34, -1, -1):
        date = now - timedelta(days=offset)
        key = date.date().isoformat()
        minutes = sum(
            float(record.get("duration", 0))
            for record in records
            if record.get("createdAt", "")[:10] == key
        )
        days.append({"date": key, "minutes": minutes, "level": min(4, int((minutes + 7) // 8))})
    return days
