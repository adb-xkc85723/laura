"""Arithmetic written in a lattice file, worked out without ``eval``.

A lattice file may write a number as an expression: a dipole edge angle as
``angle/2``, a value between two ``$`` as ``$0.5*3$``. That text comes from a
file, so it is parsed and its syntax tree walked; handing it to :func:`eval`
would run whatever Python the file held.
"""

from __future__ import annotations

import ast
import operator
from typing import Mapping, Optional, Union

Number = Union[int, float]

_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}

MAX_EXPONENT = 1024
"""The largest exponent ``**`` takes: ``9**9**9`` would otherwise be worked
out, for as long as that takes. (No float has a larger one.)"""

MAX_BITS = 4096
"""The largest whole number a step may give, in bits, for the same reason."""

_WHAT = {
    ast.Call: "a call",
    ast.Attribute: "an attribute",
    ast.Subscript: "a subscript",
    ast.IfExp: "a conditional",
    ast.Lambda: "a lambda",
    ast.Compare: "a comparison",
    ast.BoolOp: "'and'/'or'",
    ast.NamedExpr: "an assignment (:=)",
    ast.Tuple: "a tuple",
    ast.List: "a list",
    ast.Dict: "a dict",
    ast.Set: "a set",
    ast.ListComp: "a comprehension",
    ast.SetComp: "a comprehension",
    ast.DictComp: "a comprehension",
    ast.GeneratorExp: "a comprehension",
    ast.JoinedStr: "an f-string",
}


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def evaluate(expression: str, names: Optional[Mapping[str, Number]] = None) -> Number:
    """
    The value of an arithmetic expression, as Python would give it.

    Parameters
    ----------
    expression:
        Numbers, ``+ - * / // % **``, unary ``+`` and ``-``, parentheses, and
        the names in ``names``. Nothing else: no calls, attributes,
        subscripts, strings or other names.
    names:
        The names the expression may use, and the number each stands for.

    Raises
    ------
    ValueError
        If ``expression`` is anything else, saying what in it is not taken,
        or cannot be worked out (a division by zero, a result that is too
        large or not real). Nothing of it is executed.
    """
    names = names or {}

    def refuse(reason: str) -> ValueError:
        allowed = "numbers, + - * / // % ** and parentheses"
        if names:
            allowed += f", and {', '.join(repr(name) for name in names)}"
        return ValueError(
            f"{expression!r} is not arithmetic that LAURA works out: {reason}. "
            f"It takes {allowed}."
        )

    def value_of(node: ast.AST) -> Number:
        if isinstance(node, ast.Constant):
            if _is_number(node.value):
                return node.value
            raise refuse(f"it holds {node.value!r}")
        if isinstance(node, ast.Name):
            if node.id in names and _is_number(names[node.id]):
                return names[node.id]
            raise refuse(f"it holds the name {node.id!r}")
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
            return _UNARY[type(node.op)](value_of(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
            left, right = value_of(node.left), value_of(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
                raise refuse(f"the power {right} is too large")
            result = _BINARY[type(node.op)](left, right)
            if not _is_number(result):
                raise refuse("it has a complex value")
            if isinstance(result, int) and result.bit_length() > MAX_BITS:
                raise refuse("its value is too large")
            return result
        if isinstance(node, (ast.UnaryOp, ast.BinOp)):
            raise refuse(f"it holds the operator {ast.unparse(node.op)!r}")
        what = _WHAT.get(type(node), f"'{ast.unparse(node)}'")
        raise refuse(f"it holds {what}")

    if not isinstance(expression, str):
        raise refuse("it is not text")
    if not expression.strip():
        raise refuse("it is empty")
    try:
        tree = ast.parse(expression.strip(), mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        raise refuse("it is not an expression") from None
    try:
        return value_of(tree.body)
    except ZeroDivisionError:
        raise refuse("it is a division by zero") from None
    except OverflowError:
        raise refuse("its value is too large") from None
    except RecursionError:
        raise refuse("it is nested too deeply") from None
