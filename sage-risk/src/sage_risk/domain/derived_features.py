"""Fitur turunan berupa rumus aritmetika atas fitur dasar. Rumus dari LLM dievaluasi dengan pohon sintaks yang dibatasi,
bukan dengan exec, sehingga keluaran LLM tidak dapat menjalankan kode apa pun."""
from __future__ import annotations

import ast
import math
import operator
import re
from dataclasses import dataclass
from typing import Mapping

from .errors import UnsafeExpression

NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,40}$")
_BINOPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}
MAX_EXPRESSION_LENGTH = 120


@dataclass(frozen=True)
class DerivedFeature:
    name: str
    expression: str


@dataclass(frozen=True)
class FeatureDescription:
    """Deskripsi satu fitur dasar untuk LLM. Berisi arti dan rentang saja, tidak pernah nilai milik mahasiswa."""

    name: str
    meaning: str
    minimum: float
    maximum: float


CREDIT_RATIO = DerivedFeature("rasio_kemajuan_kredit", "sks_lulus / (sks_lulus + sks_tertunda)")


def validate(feature: DerivedFeature, allowed_names: set[str]) -> None:
    if not NAME_RE.match(feature.name) or feature.name in allowed_names:
        raise UnsafeExpression(f"nama fitur tidak valid: {feature.name!r}")
    if len(feature.expression) > MAX_EXPRESSION_LENGTH:
        raise UnsafeExpression("rumus terlalu panjang")
    tree = _parse(feature.expression)
    _check(tree.body, allowed_names)


def evaluate(expression: str, values: Mapping[str, float]) -> float:
    """Hitung rumus untuk satu baris. Pembagian dengan nol menghasilkan nan."""
    tree = _parse(expression)
    return _eval(tree.body, values)


def _parse(expression: str) -> ast.Expression:
    try:
        return ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise UnsafeExpression(f"rumus tidak dapat dibaca: {exc.msg}") from exc


def _check(node: ast.AST, names: set[str]) -> None:
    if isinstance(node, ast.BinOp) and type(node.op) in (*_BINOPS, ast.Div):
        _check(node.left, names)
        _check(node.right, names)
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        _check(node.operand, names)
    elif isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return
    elif isinstance(node, ast.Name) and node.id in names:
        return
    else:
        raise UnsafeExpression(f"unsur tidak diizinkan: {type(node).__name__}")


def _eval(node: ast.AST, values: Mapping[str, float]) -> float:
    if isinstance(node, ast.BinOp):
        left, right = _eval(node.left, values), _eval(node.right, values)
        if isinstance(node.op, ast.Div):
            return left / right if right != 0 else math.nan
        return _BINOPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp):
        v = _eval(node.operand, values)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        return float(values[node.id])
    raise UnsafeExpression(f"unsur tidak diizinkan: {type(node).__name__}")
