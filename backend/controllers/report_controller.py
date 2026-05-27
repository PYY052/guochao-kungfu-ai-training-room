from backend.algorithms.health_risk import build_weekly_report
from backend.services.dashboard import build_dashboard
from backend.services.data_store import get_health, get_records


def get_dashboard_report() -> dict:
    return build_dashboard(get_records())


def get_health_report() -> dict:
    return build_weekly_report(get_health(), get_records())
