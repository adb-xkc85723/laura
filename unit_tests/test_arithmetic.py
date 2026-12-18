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


@pytest.mark.parametrize("expression", ARITHMETIC)
def test_the_value_is_the_one_python_gives(expression):
    value, expected = evaluate(expression), eval(expression)  # a literal of this file
    assert value == expected and type(value) is type(expected)


@pytest.mark.parametrize(
    "expression", ["angle", "angle/2", "-angle/2", "2*angle", "angle*0.5", "(angle)"]
)
def test_a_name_it_is_given_stands_for_its_value(expression):
    angle = 0.3
    value = evaluate(expression, {"angle": angle})
    assert value == eval(expression, {}, {"angle": angle})  # a literal of this file


REFUSED = [
    pytest.param("", "empty", id="empty"),
    pytest.param("1 +", "not an expression", id="unfinished"),
    pytest.param("some words", "not an expression", id="words"),
    pytest.param("angle", "'angle'", id="a_name_it_was_not_given"),
    pytest.param("abs(-1)", "call", id="a_call"),
    pytest.param("math.pi", "attribute", id="an_attribute"),
    pytest.param("[1, 2][0]", "subscript", id="a_subscript"),
    pytest.param("'1'", "'1'", id="a_string"),
    pytest.param("True", "True", id="a_boolean"),
    pytest.param("None", "None", id="none"),
    pytest.param("1j", "1j", id="a_complex_number"),
    pytest.param("1 if 2 else 3", "conditional", id="a_conditional"),
    pytest.param("lambda: 1", "lambda", id="a_lambda"),
    pytest.param("[i for i in (1, 2)]", "comprehension", id="a_comprehension"),
    pytest.param("1 < 2", "comparison", id="a_comparison"),
    pytest.param("1 and 2", "and", id="a_boolean_operation"),
    pytest.param("~1", "~", id="an_operator_it_does_not_take"),
    pytest.param("1 << 2", "<<", id="a_shift"),
    pytest.param("1, 2", "tuple", id="a_tuple"),
    pytest.param("(x := 1)", ":=", id="an_assignment"),
    pytest.param("1; 2", "not an expression", id="two_statements"),
    pytest.param("1/0", "division by zero", id="division_by_zero"),
    pytest.param("(-8)**0.5", "complex", id="a_complex_result"),
    pytest.param("9**9**9", "too large", id="a_power_too_large_to_work_out"),
    pytest.param("2.0**99999", "too large", id="a_float_that_overflows"),
    pytest.param("((10**1000)**1000)**1000", "too large", id="a_whole_number_too_large"),
]


@pytest.mark.parametrize("expression, says", REFUSED)
def test_anything_else_is_refused_with_the_reason(expression, says):
    with pytest.raises(ValueError) as exc:
        evaluate(expression)
    assert says in str(exc.value)
    assert repr(expression) in str(exc.value)


def test_code_is_refused_without_being_run(canary):
    for expression in (canary, f"1 + {canary}", f"angle if {canary} else 0"):
        with pytest.raises(ValueError):
            evaluate(expression, {"angle": 0.1})


@pytest.mark.parametrize("value", [None, 1.5, b"1"])
def test_what_is_not_text_is_refused(value):
    with pytest.raises(ValueError, match="text"):
        evaluate(value)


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
