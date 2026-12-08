"""Fail-closed alignment and permission gates for Murphy/Nison evidence."""

DIRECTIONAL = {"BULLISH", "BEARISH"}
_ALLOWED_NISON_STATUSES = {"PASS", "FAIL", "NOT_EVALUABLE"}
_DIRECTION_ALIASES = {
    "BUY": "BULLISH", "BULL": "BULLISH", "BULLISH": "BULLISH",
    "SELL": "BEARISH", "BEAR": "BEARISH", "BEARISH": "BEARISH",
    "BUY_CANDIDATE": "BULLISH", "SELL_CANDIDATE": "BEARISH",
}


def _direction(value: object) -> str | None:
    return _DIRECTION_ALIASES.get(str(value or "").strip().upper())


def summarize_nison_evidence(records: list[dict]) -> dict:
    """Preserve Nison PASS/FAIL/NOT_EVALUABLE semantics per timestamp."""
    passed: set[str] = set()
    failed: set[str] = set()
    not_evaluable_count = 0
    unknown_direction_count = 0
    rule_ids: set[str] = set()
    for record in records:
        status = str(record.get("status", "")).strip().upper()
        if status not in _ALLOWED_NISON_STATUSES:
            raise ValueError(f"Unsupported Nison evaluator status: {status!r}")
        rule_id = record.get("rule_id")
        if rule_id is not None and str(rule_id).strip():
            rule_ids.add(str(rule_id).strip())
        direction = _direction(record.get("direction", record.get("directional_confirmation")))
        if status == "NOT_EVALUABLE":
            not_evaluable_count += 1
        elif direction is None:
            unknown_direction_count += 1
        elif status == "PASS":
            passed.add(direction)
        elif status == "FAIL":
            failed.add(direction)
    return {
        "pass_directions": sorted(passed),
        "fail_directions": sorted(failed),
        "not_evaluable_count": not_evaluable_count,
        "unknown_direction_count": unknown_direction_count,
        "rule_ids": sorted(rule_ids),
        "rule_count": len(rule_ids),
        "record_count": len(records),
    }


def _direction_set(values: object) -> set[str]:
    if values is None:
        return set()
    if isinstance(values, str):
        values = values.split("|")
    try:
        return {str(value).strip().upper() for value in values if str(value).strip().upper() in DIRECTIONAL}
    except TypeError:
        return set()


def derive_knowledge_alignment_from_nison_evidence(
    murphy_direction: object, pass_directions: object, fail_directions: object,
) -> str:
    """Require a PASS for Murphy's direction and reject explicit contradictions."""
    murphy = str(murphy_direction or "").strip().upper()
    passed = _direction_set(pass_directions)
    failed = _direction_set(fail_directions)
    if murphy not in DIRECTIONAL:
        return "NEEDS_REVIEW"
    if murphy in failed or any(direction != murphy for direction in passed):
        return "NISON_CONTRADICTION"
    if murphy in passed:
        return "ALIGNED"
    return "NEEDS_REVIEW"


def derive_knowledge_alignment(murphy_direction: object, nison_direction: object) -> str:
    """Backward-compatible single-direction alignment helper."""
    if str(nison_direction or "").strip().upper() == "CONFLICTED":
        return "NISON_CONTRADICTION"
    return derive_knowledge_alignment_from_nison_evidence(
        murphy_direction, [nison_direction] if nison_direction else [], []
    )


def trade_permission_gate(
    *, risk_pass: bool, handoff_abstain: bool, alignment_state: str,
    no_trade_reasons: list[str],
) -> bool:
    """Permit only when risk, knowledge alignment, and Brain evidence gates pass."""
    return bool(
        risk_pass
        and not handoff_abstain
        and str(alignment_state).strip().upper() == "ALIGNED"
        and not no_trade_reasons
    )
