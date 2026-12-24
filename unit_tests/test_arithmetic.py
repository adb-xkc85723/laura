"""Arithmetic written in a lattice file is worked out without ``eval``.

``laura.utils.arithmetic.evaluate`` takes numbers, ``+ - * / // % **``,
parentheses and the names it is given, with the results Python gives, and
refuses everything else: what a lattice file says must never be run as code."""

import pytest

from laura.utils.arithmetic import evaluate


ARITHMETIC = [
    "1",
    "1.5",
    "1e-3",
    "-2",
    "+2",
    "1+2",
    "1 + 2",
    " 1+2 ",
    "3-5",
    "2*3",
    "1/2",
    "4/2",
    "7//2",
    "7%3",
    "2**10",
    "2**0.5",
    "2**-1",
    "-2**2",
    "(1+2)*3",
    "1+2*3",
    "((1.0))",
    "1e3/(2+3)**2 - 4%3",
    "0.1+0.2",
    "10/3",
    "-(-3)",
    "7.5//2",
    "-7//2",
    "-7%3",
]


def test_the_value_is_the_one_python_gives():
    for expression in ARITHMETIC:
        value, expected = evaluate(expression), eval(expression)  # a literal of this file
        assert value == expected and type(value) is type(expected), expression


def test_a_name_it_is_given_stands_for_its_value():
    names = {"angle": 0.3}
    for expression in ("angle", "angle/2", "-angle/2", "2*angle", "angle*0.5", "(angle)"):
        expected = eval(expression, {}, names)  # a literal of this file
        assert evaluate(expression, names) == expected, expression


REFUSED = [
    ("", "empty"),
    ("1 +", "not an expression"),
    ("some words", "not an expression"),
    ("angle", "'angle'"),  # a name it was not given
    ("abs(-1)", "call"),
    ("math.pi", "attribute"),
    ("[1, 2][0]", "subscript"),
    ("'1'", "'1'"),
    ("True", "True"),
    ("None", "None"),
    ("1j", "1j"),
    ("1 if 2 else 3", "conditional"),
    ("lambda: 1", "lambda"),
    ("[i for i in (1, 2)]", "comprehension"),
    ("1 < 2", "comparison"),
    ("1 and 2", "and"),
    ("~1", "~"),
    ("1 << 2", "<<"),
    ("1, 2", "tuple"),
    ("(x := 1)", ":="),
    ("1; 2", "not an expression"),
    ("1/0", "division by zero"),
    ("(-8)**0.5", "complex"),
    ("9**9**9", "too large"),
    ("2.0**99999", "too large"),
    ("((10**1000)**1000)**1000", "too large"),
]


def test_anything_else_is_refused_with_the_reason():
    for expression, says in REFUSED:
        with pytest.raises(ValueError) as exc:
            evaluate(expression)
            pytest.fail(f"took {expression!r}")
        assert says in str(exc.value), expression
        assert repr(expression) in str(exc.value), expression


def test_code_is_refused_without_being_run(canary):
    for expression in (canary, f"1 + {canary}", f"angle if {canary} else 0"):
        with pytest.raises(ValueError):
            evaluate(expression, {"angle": 0.1})


def test_what_is_not_text_is_refused():
    for value in (None, 1.5, b"1"):
        with pytest.raises(ValueError, match="text"):
            evaluate(value)
            pytest.fail(f"took {value!r}")


def test_a_name_must_stand_for_a_number():
    with pytest.raises(ValueError, match="'angle'"):
        evaluate("angle", {"angle": "0.1"})


def test_the_package_calls_neither_eval_nor_exec():
    """What a lattice file says reaches many corners of the package; none of
    them may hand text to the interpreter."""
    import ast
    from pathlib import Path

    import laura

    calls = []
    for path in sorted(Path(laura.__file__).parent.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in ("eval", "exec")
            ):
                calls.append(f"{path.name}:{node.lineno}")
    assert calls == []
