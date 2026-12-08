"""Fail-closed alignment and permission gates for Murphy/Nison evidence."""

DIRECTIONAL = {"BULLISH", "BEARISH"}


def derive_knowledge_alignment(murphy_direction: object, nison_direction: object) -> str:
    """Require explicit same-direction Nison confirmation of a Murphy direction."""
    murphy = str(murphy_direction or "").strip().upper()
    nison = str(nison_direction or "").strip().upper()
    if murphy not in DIRECTIONAL:
        return "NEEDS_REVIEW"
    if nison == "CONFLICTED":
        return "NISON_CONTRADICTION"
    if nison not in DIRECTIONAL:
        return "NEEDS_REVIEW"
    if nison != murphy:
        return "NISON_CONTRADICTION"
    return "ALIGNED"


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
