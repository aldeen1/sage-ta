"""Derived features: arithmetic formulas over the base features.

A formula from the LLM is checked and evaluated on a restricted syntax tree, never with eval or exec,
so an LLM answer cannot run any code.
"""
from __future__ import annotations

import ast
import math
import operator
import re
from dataclasses import dataclass
from typing import Mapping

from ..core.exceptions import UnsafeExpression

NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]{2,40}$")
MAX_EXPRESSION_LENGTH = 120
OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
}


@dataclass(frozen=True)
class DerivedFeature:
    name: str
    expression: str


@dataclass(frozen=True)
class FeatureDescription:
    """What the LLM is told about one base feature: meaning and range, never a student's value."""

    name: str
    meaning: str
    minimum: float
    maximum: float


CREDIT_RATIO = DerivedFeature("rasio_kemajuan_kredit", "sks_lulus / (sks_lulus + sks_tertunda)")


def validate(feature: DerivedFeature, allowed_names: set[str]) -> None:
    if not NAME_PATTERN.match(feature.name) or feature.name in allowed_names:
        raise UnsafeExpression(f"nama fitur tidak valid: {feature.name!r}")
    if len(feature.expression) > MAX_EXPRESSION_LENGTH:
        raise UnsafeExpression("rumus terlalu panjang")
    _check(_parse(feature.expression).body, allowed_names)


def evaluate(expression: str, values: Mapping[str, float]) -> float:
    """Compute a formula for one row. Division by zero gives nan."""
    return _compute(_parse(expression).body, values)


def _parse(expression: str) -> ast.Expression:
    try:
        return ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise UnsafeExpression(f"rumus tidak dapat dibaca: {exc.msg}") from exc


def _check(node: ast.AST, names: set[str]) -> None:
    if isinstance(node, ast.BinOp) and type(node.op) in (*OPERATORS, ast.Div):
        _check(node.left, names)
        _check(node.right, names)
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        _check(node.operand, names)
    elif isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return
    elif isinstance(node, ast.Name) and node.id in names:
        return
    else:
        raise UnsafeExpression(f"unsur tidak diizinkan: {type(node).__name__}")


def _compute(node: ast.AST, values: Mapping[str, float]) -> float:
    if isinstance(node, ast.BinOp):
        left = _compute(node.left, values)
        right = _compute(node.right, values)
        if isinstance(node.op, ast.Div):
            return left / right if right != 0 else math.nan
        return OPERATORS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp):
        value = _compute(node.operand, values)
        return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        return float(values[node.id])
    raise UnsafeExpression(f"unsur tidak diizinkan: {type(node).__name__}")
