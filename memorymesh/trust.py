"""Source reliability. Higher = more trusted when sources conflict."""

SOURCE_TRUST = {
    "system_of_record": 0.95,
    "official_config": 0.95,
    "documentation": 0.80,
    "engineer": 0.70,
    "manager": 0.70,
    "email": 0.60,
    "chat": 0.45,
    "rumor": 0.25,
    "unknown": 0.40,
}


def trust_for(source_type: str) -> float:
    return SOURCE_TRUST.get((source_type or "unknown").lower(), SOURCE_TRUST["unknown"])
