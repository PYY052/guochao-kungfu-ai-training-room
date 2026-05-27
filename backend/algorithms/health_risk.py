def avg(items: list[dict], key: str) -> float:
    if not items:
        return 0.0
    return sum(float(item.get(key, 0)) for item in items) / len(items)


def clamp(value: float, min_value: float, max_value: float) -> float:
    return max(min_value, min(max_value, value))


def evaluate_fall_risk(balance_samples: list[dict]) -> dict:
    hold = avg(balance_samples, "singleLegHold")
    sway = avg(balance_samples, "swayFrequency")
    shift = avg(balance_samples, "centerShift")
    risk_score = int(clamp(round((20 - hold) * 3.1 + sway * 12 + shift * 42), 0, 100))
    level = "高" if risk_score >= 68 else "中" if risk_score >= 42 else "低"

    if level == "高":
        suggestion = "建议先进行扶墙金鸡独立与缓慢重心转移训练，必要时请家属陪同。"
    elif level == "中":
        suggestion = "建议增加太极云手与左右重心转移练习，控制动作速度。"
    else:
        suggestion = "平衡状态良好，可继续保持每周 3 次稳定训练。"

    return {
        "level": level,
        "score": risk_score,
        "singleLegHold": round(hold, 1),
        "swayFrequency": round(sway, 2),
        "centerShift": round(shift, 2),
        "suggestion": suggestion,
    }


def evaluate_compensation(asymmetry_samples: list[dict]) -> dict:
    if not asymmetry_samples:
        return {
            "warning": False,
            "forceGap": 0,
            "depthGap": 0,
            "limitedDays": 0,
            "message": "暂无足够样本，建议完成 3 次以上练习后再评估。",
        }

    force_gap = sum(abs(float(item.get("leftForce", 0)) - float(item.get("rightForce", 0))) for item in asymmetry_samples)
    force_gap /= len(asymmetry_samples)
    depth_gap = sum(
        abs(float(item.get("leftSquatDepth", 0)) - float(item.get("rightSquatDepth", 0)))
        for item in asymmetry_samples
    )
    depth_gap /= len(asymmetry_samples)
    limited_days = sum(
        1
        for item in asymmetry_samples
        if min(float(item.get("leftSquatDepth", 0)), float(item.get("rightSquatDepth", 0))) < 0.5
    )
    warning = force_gap > 0.14 or depth_gap > 0.13 or limited_days >= 2

    return {
        "warning": warning,
        "forceGap": round(force_gap * 100, 1),
        "depthGap": round(depth_gap * 100, 1),
        "limitedDays": limited_days,
        "message": "监测到异常代偿发力，存在潜在关节炎/痛风阵痛风险，建议适度休息并降低深蹲幅度。"
        if warning
        else "左右肢体发力基本均衡，未发现明显代偿风险。",
    }


def build_weekly_report(health: dict, records: list[dict]) -> dict:
    fall_risk = evaluate_fall_risk(health.get("balanceSamples", []))
    compensation = evaluate_compensation(health.get("asymmetrySamples", []))
    weekly_minutes = sum(float(record.get("duration", 0)) for record in records)
    avg_score = round(sum(float(record.get("score", 0)) for record in records) / len(records)) if records else 0
    radar = health.get("radar", {})

    return {
        "summary": f"本周累计修行 {weekly_minutes:g} 分钟，平均动作规范度 {avg_score} 分。平衡风险为{fall_risk['level']}风险，建议继续关注下肢稳定性。",
        "fallRisk": fall_risk,
        "compensation": compensation,
        "radar": {
            "shoulderROM": radar.get("shoulderROM", 70),
            "lowerStability": radar.get("lowerStability", 70),
            "trunkFlexibility": radar.get("trunkFlexibility", 70),
            "reactionAgility": radar.get("reactionAgility", 70),
        },
        "doctorView": [
            {"label": "肩关节活动度 ROM", "value": radar.get("shoulderROM", 70), "unit": "分"},
            {"label": "下肢稳定性", "value": radar.get("lowerStability", 70), "unit": "分"},
            {"label": "躯干柔韧性", "value": radar.get("trunkFlexibility", 70), "unit": "分"},
            {"label": "反应敏捷度", "value": radar.get("reactionAgility", 70), "unit": "分"},
        ],
    }
