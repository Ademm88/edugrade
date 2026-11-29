import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from security_utils import looks_like_sqli  # noqa: E402


def test_detects_union_select():
    assert looks_like_sqli("x' UNION SELECT username, password_hash FROM users --")


def test_detects_boolean_injection():
    assert looks_like_sqli("' OR 1=1 --")


def test_ignores_normal_input():
    assert not looks_like_sqli("Maths")
    assert not looks_like_sqli("Réseaux avancés")


def test_empty_value():
    assert not looks_like_sqli("")
    assert not looks_like_sqli(None)
