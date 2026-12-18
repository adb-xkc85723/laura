import builtins

import pytest

try:
    # RF-Track's import-time update check segfaults in its bundled libssl once
    # pybdsim's libraries are loaded, so it must be imported first.
    import RF_Track  # noqa: F401
except ImportError:
    pass

from laura.models.base_models import set_functional_definitions, set_resolve_functional


@pytest.fixture(autouse=True)
def _reset_functionals():
    """Functional definitions and the resolve flag are module globals; start and end every test clean."""
    set_functional_definitions({}, merge=False)
    set_resolve_functional(False)
    yield
    set_functional_definitions({}, merge=False)
    set_resolve_functional(False)


_CANARY = "_laura_canary"


@pytest.fixture
def canary():
    """Python source that leaves a mark if anything evaluates it; the test
    fails afterwards if the mark is there. For text a lattice file supplies,
    which must never be run as code."""
    yield f"__import__('builtins').__dict__.__setitem__('{_CANARY}', True)"
    ran = hasattr(builtins, _CANARY)
    if ran:
        delattr(builtins, _CANARY)
    assert not ran, "text from a lattice file was executed as Python"
