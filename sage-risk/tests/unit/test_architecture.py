"""Tes aturan ketergantungan clean architecture: lapisan dalam tidak boleh mengimpor lapisan luar atau kerangka kerja."""
import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src" / "sage_risk"
FRAMEWORKS = {"fastapi", "starlette", "uvicorn", "openpyxl", "catboost", "pandas", "numpy", "sklearn", "imblearn", "httpx", "dotenv", "pydantic"}
STDLIB_OK = {"__future__", "dataclasses", "enum", "typing", "abc", "re", "ast", "math", "operator", "uuid"}


def imports(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                yield a.name, 0
        elif isinstance(node, ast.ImportFrom):
            yield (node.module or ""), node.level


def files(layer):
    return sorted((SRC / layer).glob("*.py"))


def resolve(module: str, level: int, path: Path) -> str:
    """Nama modul absolut relatif terhadap paket sage_risk, misalnya 'domain.entities'."""
    if level == 0:
        return module
    parts = list(path.relative_to(SRC).with_suffix("").parts)[:-1]  # paket berkas
    base = parts[: len(parts) - (level - 1)] if level > 1 else parts
    return ".".join(base + ([module] if module else []))


@pytest.mark.parametrize("layer,allowed_inner", [("domain", {"domain"}), ("application", {"domain", "application"})])
def test_inner_layers_depend_only_inward(layer, allowed_inner):
    for path in files(layer):
        for module, level in imports(path):
            top = module.split(".")[0]
            assert top not in FRAMEWORKS, f"{path.name} mengimpor kerangka kerja {top}"
            if level:
                target = resolve(module, level, path).split(".")[0]
                assert target in allowed_inner, f"{path.name} mengimpor lapisan luar {target}"
            else:
                assert top in STDLIB_OK, f"{path.name} mengimpor modul tak diizinkan {top}"


def test_use_cases_do_not_know_concrete_adapters():
    for path in files("application"):
        assert not any("adapters" in module for module, _ in imports(path)), f"{path.name} mengimpor adaptor"


def test_adapters_do_not_import_each_other_except_through_ports():
    for sub in ("excel", "ml", "llm", "memory"):
        for path in (SRC / "adapters" / sub).glob("*.py"):
            for module, level in imports(path):
                if level >= 3:
                    assert not module.startswith("adapters.web"), f"{path.name} bergantung pada adaptor web"


def test_only_composition_root_wires_concrete_adapters():
    wiring = [p.name for p in SRC.glob("*.py") if any(m.startswith("adapters") or (lvl and m.startswith("adapters")) for m, lvl in imports(p))]
    assert wiring == ["main.py"]
