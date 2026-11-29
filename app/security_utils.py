"""Détection simple de motifs d'injection SQL pour la télémétrie (détection, pas protection)."""
import re

_PATTERNS = [
    r"'\s*(or|and)\s+['\d]",       # ' OR 1=1 / ' AND '1'='1
    r"\bunion\b\s+(all\s+)?\bselect\b",
    r"--\s*$",                       # commentaire SQL final
    r";\s*(drop|delete|update|insert)\b",
    r"\bsleep\s*\(",
    r"\bpg_sleep\s*\(",
]
_REGEX = re.compile("|".join(_PATTERNS), re.IGNORECASE)


def looks_like_sqli(value: str) -> bool:
    """Retourne True si la valeur ressemble à une tentative d'injection SQL."""
    return bool(value) and bool(_REGEX.search(value))
