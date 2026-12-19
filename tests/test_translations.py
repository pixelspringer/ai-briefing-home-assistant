"""Tests of the translation files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

COMPONENT = next(
    (Path(__file__).parents[1] / "custom_components").glob("*/manifest.json")
).parent
TRANSLATIONS = sorted((COMPONENT / "translations").glob("*.json"))


def keys(value: Any, path: str = "") -> set[str]:
    if isinstance(value, dict):
        return {
            key
            for name, child in value.items()
            for key in keys(child, f"{path}/{name}")
        }
    return {path}


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def test_english_is_a_copy_of_strings() -> None:
    assert load(COMPONENT / "translations" / "en.json") == load(
        COMPONENT / "strings.json"
    )


@pytest.mark.parametrize("path", TRANSLATIONS, ids=lambda path: path.stem)
def test_same_keys(path: Path) -> None:
    assert keys(load(path)) == keys(load(COMPONENT / "strings.json"))
