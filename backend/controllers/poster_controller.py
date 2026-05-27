from backend.services.data_store import get_records


def build_qi_blood_poster(record_id: str | None = None) -> dict:
    records = get_records()
    record = next((item for item in records if item.get("id") == record_id), records[-1] if records else None)
    verse = "云开见月，气血长虹" if record and record.get("score", 0) >= 90 else "静水深流，日日精进"
    return {"poster": {"title": "长者气血海报", "seal": "功成一刻", "verse": verse, "record": record}}
