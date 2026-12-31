"""Layer rules. Each folder of app/ may only import the folders listed for it, so dependencies point one way:

api -> services -> repository / ml -> model.   core holds config, errors and the wiring.
"""
import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[2] / "app"
WEB_FRAMEWORKS = {"fastapi", "starlette", "uvicorn"}

ALLOWED = {
    "model": {"model", "core.exceptions"},
    "schema": {"schema", "model"},
    "repository": {"repository", "model", "core.exceptions"},
    "ml": {"ml", "model", "core.exceptions", "core.config"},
    "services": {"services", "repository", "ml", "model", "schema", "core.exceptions"},
    "api": {"api", "services", "schema", "core.dependencies", "core.exceptions"},
}


def app_imports(path: Path):
    """Yield every import inside app/ as a dotted name relative to app, e.g. 'model.student'."""
    package = list(path.relative_to(APP).with_suffix("").parts)[:-1]
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.level:
            base = package[: len(package) - (node.level - 1)]
            yield ".".join(base + ([node.module] if node.module else []))
        elif isinstance(node, ast.ImportFrom) and (node.module or "").startswith("app."):
            yield node.module.removeprefix("app.")


def third_party(path: Path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level:
            yield (node.module or "").split(".")[0]


def allowed(target: str, rules: set[str]) -> bool:
    return any(target == rule or target.startswith(rule + ".") for rule in rules)


@pytest.mark.parametrize("layer", sorted(ALLOWED))
def test_layer_imports_only_allowed_layers(layer):
    for path in (APP / layer).rglob("*.py"):
        for target in app_imports(path):
            assert allowed(target, ALLOWED[layer]), f"{path.relative_to(APP)} imports {target}"


@pytest.mark.parametrize("layer", ["model", "schema", "repository", "ml", "services"])
def test_only_api_and_core_know_the_web_framework(layer):
    for path in (APP / layer).rglob("*.py"):
        used = set(third_party(path)) & WEB_FRAMEWORKS
        assert not used, f"{path.relative_to(APP)} imports {used}"


def test_api_never_touches_repositories_directly():
    for path in (APP / "api").rglob("*.py"):
        assert not any(t.startswith("repository") for t in app_imports(path)), path.name


def test_only_the_container_creates_concrete_classes():
    wiring = {p.name for p in (APP / "core").glob("*.py") if any(t.startswith("repository") for t in app_imports(p))}
    assert wiring == {"container.py"}
