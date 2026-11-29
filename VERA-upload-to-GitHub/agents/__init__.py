"""Registry of VERA's seven specialist legal departments."""
from __future__ import annotations

from typing import Dict, List

from agents.base import Department
from agents import banking, civil, general_legal, housing, human_rights, medical, women_protection

DEPARTMENTS: Dict[str, Department] = {
    d.key: d
    for d in (
        medical.DEPARTMENT,
        banking.DEPARTMENT,
        general_legal.DEPARTMENT,
        housing.DEPARTMENT,
        civil.DEPARTMENT,
        women_protection.DEPARTMENT,
        human_rights.DEPARTMENT,
    )
}

DEFAULT_DEPARTMENT = "general_legal"


def get_department(key: str) -> Department:
    return DEPARTMENTS.get(key, DEPARTMENTS[DEFAULT_DEPARTMENT])


def department_keys() -> List[str]:
    return list(DEPARTMENTS.keys())
