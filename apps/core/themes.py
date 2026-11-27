"""Developer-maintained appearance registry shared by forms and templates."""
import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def theme_registry():
    path = Path(__file__).resolve().parents[2] / "static/themes/registry.json"
    return json.loads(path.read_text(encoding="utf-8"))


def theme_choices():
    return [(theme["id"], theme["label"]) for theme in theme_registry()]
