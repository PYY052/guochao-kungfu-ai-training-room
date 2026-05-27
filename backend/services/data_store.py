import json
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def read_json(file_name: str, fallback: Any) -> Any:
    file_path = DATA_DIR / file_name
    if not file_path.exists():
        return fallback
    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def write_json(file_name: str, data: Any) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    file_path = DATA_DIR / file_name
    with file_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def get_exercises() -> list[dict]:
    return read_json("exercises.json", [])


def get_records() -> list[dict]:
    return read_json("records.json", [])


def save_records(records: list[dict]) -> None:
    write_json("records.json", records)


def get_health() -> dict:
    return read_json("health.json", {"balanceSamples": [], "asymmetrySamples": [], "radar": {}})
