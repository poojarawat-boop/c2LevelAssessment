"""Access control: which document teams a caller team may see."""

from sk_assistant.constants import TEAM_FINANCE, TEAM_GENERAL, TEAM_HR


def visible_teams_for_caller(caller_team: str) -> frozenset[str]:
    if caller_team == TEAM_HR:
        return frozenset({TEAM_HR, "all"})
    if caller_team == TEAM_FINANCE:
        return frozenset({TEAM_FINANCE, "all"})
    if caller_team == TEAM_GENERAL:
        return frozenset({"all"})
    return frozenset()


def caller_may_access_doc(caller_team: str, doc_team: str) -> bool:
    return doc_team in visible_teams_for_caller(caller_team)