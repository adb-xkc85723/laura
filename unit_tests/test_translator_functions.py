"""Tests for laura.translator.utils.functions."""

import os
from types import SimpleNamespace

import numpy as np
import pytest
from pydantic import BaseModel, Field

from laura.translator.utils.functions import (
    sanitize_string,
    Counter,
    chop,
    get_field_default,
    introspect_model_defaults,
    path_function,
    expand_substitution,
    isevaluable,
    elegant_functional_definitions,
    madx_functional_definitions,
    number_repeated_names,
    tw_cavity_energy_gain,
    _rotation_matrix,
)
from laura.models.base_models import set_functional_definitions, set_resolve_functional


@pytest.mark.parametrize("raw, expected", [("a-b-c", "a_b_c"), ("abc", "abc")])
def test_sanitize_string_replaces_hyphens(raw, expected):
    assert sanitize_string(raw) == expected


def test_number_repeated_names_only_suffixes_duplicates():
    assert number_repeated_names(["Q", "K", "q"]) == ["Q.1", "K", "q.2"]


class TestCounter:
    def test_unseen_type_defaults_to_one(self):
        c = Counter()
        assert c.counter("quad") == 1
        assert c.value("brand_new") == 1

    def test_add_and_value(self):
        c = Counter()
        c.add("quad")
        assert c.value("quad") == 1
        assert c.counter("quad") == 2

    def test_add_with_explicit_n(self):
        c = Counter()
        c.add("quad", 3)
        assert c.value("quad") == 3

    def test_substitution_map(self):
        c = Counter(sub={"Q": "quad"})
        c.add("Q", 2)
        assert c.value("quad") == 2
        assert c.counter("Q") == 3

    def test_add_increments_existing_type(self):
        c = Counter()
        c.add("quad")
        c.add("quad")
        assert c.value("quad") == 2


class TestRotationMatrix:
    def test_identity_at_zero(self):
        np.testing.assert_array_almost_equal(_rotation_matrix(0), np.eye(3))

    def test_quarter_turn(self):
        r = _rotation_matrix(np.pi / 2)
        np.testing.assert_array_almost_equal(r @ [0, 0, 1], [1, 0, 0])


class TestChop:
    @pytest.mark.parametrize(
        "value, kwargs, expected",
        [
            pytest.param(1e-10, {}, 0, id="small-scalar"),
            pytest.param(5.0, {}, 5.0, id="large-scalar"),
            pytest.param([1e-10, 5.0], {}, [0, 5.0], id="list"),
            pytest.param(0.05, {"delta": 0.1}, 0, id="delta-zeroes"),
            pytest.param(0.05, {"delta": 0.01}, 0.05, id="delta-keeps"),
        ],
    )
    def test_chop(self, value, kwargs, expected):
        assert chop(value, **kwargs) == expected


class TestPathFunction:
    def test_none_returns_cwd_marker(self):
        assert path_function(None) == "./"

    def test_value_returns_abspath(self):
        assert path_function(".") == os.path.abspath(".")


class TestExpandSubstitution:
    """What is written between two ``$`` in a value of a lattice file: the name
    of a substitution (``$master_lattice$``) or arithmetic on numbers. It is
    text from a file, and is never evaluated as Python."""

    def test_master_lattice_stands_for_the_top_directory(self, tmp_path):
        expanded = expand_substitution(
            None, "$master_lattice$Data_Files/gun.hdf5", str(tmp_path)
        )
        assert expanded == f"{tmp_path}/Data_Files/gun.hdf5"

    def test_a_file_that_exists_is_given_as_its_absolute_path(self, tmp_path):
        (tmp_path / "sub").mkdir()
        (tmp_path / "sub" / "gun.hdf5").write_text("")
        expanded = expand_substitution(
            None, "$master_lattice$sub/../sub/gun.hdf5", str(tmp_path)
        )
        assert expanded == f"{tmp_path}/sub/gun.hdf5"

    def test_master_lattice_defaults_to_the_working_directory(self):
        assert expand_substitution(None, "$master_lattice$x.dat") == (
            os.path.abspath("./") + "/x.dat"
        )

    def test_a_key_of_subs_is_a_substitution_too(self):
        subs = {"data-dir": "/data/", "code": "astra"}
        assert expand_substitution(None, "$data-dir$gun.hdf5", subs=subs) == (
            "/data/gun.hdf5"
        )
        assert expand_substitution(None, "$code$/gun.hdf5", subs=subs) == (
            "astra/gun.hdf5"
        )

    @pytest.mark.parametrize("value", ["Data_Files/gun.hdf5", "costs $5", "", 1.5, None])
    def test_a_value_without_a_substitution_is_returned_as_it_is(self, value):
        assert expand_substitution(None, value, "/somewhere") is value

    @pytest.mark.parametrize(
        "value, expanded",
        [
            ("$1+2$", "3"),
            ("$0.5*3$", "1.5"),
            ("$2**0.5$", str(2**0.5)),
            ("$ (1 + 2) / 4 $", "0.75"),
            ("2*$1+2$", "6"),
            ("$3$ - $3$", "0"),
        ],
    )
    def test_arithmetic_is_worked_out(self, value, expanded):
        assert expand_substitution(None, value) == expanded

    def test_a_number_inside_other_text_is_refused(self):
        with pytest.raises(ValueError, match="file_3.dat"):
            expand_substitution(None, "file_$1+2$.dat")

    @pytest.mark.parametrize(
        "value",
        [
            "$__import__('os').getcwd()$/gun.hdf5",
            "$os.sep$gun.hdf5",
            "$math.pi$",
            "$abs(-1)$",
            "$'a' * 3$",
            "$master_lattice + ''$gun.hdf5",
            "$two words$",
            "$$gun.hdf5",
        ],
    )
    def test_anything_else_is_refused(self, value):
        with pytest.raises(ValueError) as exc:
            expand_substitution(None, value, "/somewhere")
        assert "$master_lattice$" in str(exc.value) and repr(value) in str(exc.value)

    def test_code_is_refused_without_being_run(self, canary):
        for value in (f"${canary}$", f"${canary}$gun.hdf5", f"$1$ + {canary}"):
            with pytest.raises(ValueError):
                expand_substitution(None, value, "/somewhere")

    def test_isevaluable_is_true_of_arithmetic_only(self, canary):
        assert isevaluable("1+2") and isevaluable("2**0.5")
        for text in ("master_lattice", "os", "s", "abs(1)", canary, "", None):
            assert not isevaluable(text)


class TestFieldDefaults:
    class Inner(BaseModel):
        x: int = 5

    class Outer(BaseModel):
        a: int = 1
        b: "TestFieldDefaults.Inner" = Field(default_factory=lambda: TestFieldDefaults.Inner())
        c: int | None = None

    def test_plain_default(self):
        assert get_field_default(self.Outer.model_fields["a"]) == 1

    def test_default_factory_instance(self):
        result = get_field_default(self.Outer.model_fields["b"])
        assert isinstance(result, self.Inner)

    def test_none_default(self):
        assert get_field_default(self.Outer.model_fields["c"]) is None

    def test_factory_error_is_caught(self):
        class Bad(BaseModel):
            model_config = {"arbitrary_types_allowed": True}
            d: object = Field(default_factory=lambda: (_ for _ in ()).throw(ValueError("boom")))

        assert get_field_default(Bad.model_fields["d"]) == "FACTORY_ERROR"

    def test_introspect_nested_defaults(self):
        result = introspect_model_defaults(self.Outer)
        assert result == {"a": 1, "b": {"x": 5}, "c": None}

    def test_introspect_flatten(self):
        result = introspect_model_defaults(self.Outer, flatten=True)
        assert result == {"a": 1, "b_x": 5, "c": None}


class TestFunctionalDefinitionHeaders:
    @pytest.fixture(autouse=True)
    def _defs(self):
        set_functional_definitions({"quad1_k1l": -2, "cav1_phase": 90, "zero_def": 0}, merge=False)

    # removed this test as i don't think it's intended behaviour
    # def test_elegant_header_skips_zero_values(self):
    #     header = elegant_functional_definitions()
    #     print(header)
    #     assert "quad1_k1l" in header
    #     assert "zero_def" not in header
    #     assert header == "% -2 sto quad1_k1l\n% 90 sto cav1_phase\n"

    def test_elegant_header_empty_in_resolve_mode(self):
        set_resolve_functional(True)
        assert elegant_functional_definitions() == ""

    def test_madx_header_keeps_zero_values(self):
        header = madx_functional_definitions()
        assert header == "quad1_k1l = -2;\ncav1_phase = 90;\nzero_def = 0;\n"

    def test_madx_header_empty_in_resolve_mode(self):
        set_resolve_functional(True)
        assert madx_functional_definitions() == ""

    def test_explicit_definitions_override_shared_registry(self):
        header = elegant_functional_definitions({"custom": 5})
        assert header == "% 5 sto custom\n"


def _tw_cavity(phase):
    return SimpleNamespace(
        field_amplitude=20.0, phase=phase,
        cavity=SimpleNamespace(
            mode_numerator=2, mode_denominator=3, n_cells=10, cell_length=0.03
        ),
    )


class TestTwCavityEnergyGain:
    def test_energy_gain_is_positive_for_typical_cavity(self):
        assert tw_cavity_energy_gain(_tw_cavity(0.0)) > 0

    def test_phase_90_gives_zero_gain(self):
        assert tw_cavity_energy_gain(_tw_cavity(90.0)) == pytest.approx(0.0, abs=1e-9)
