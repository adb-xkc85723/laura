# Changelog

## Unreleased

### Security
* Text from a lattice file is no longer executed as Python. Two places passed it to `eval()`: `expand_substitution()` (and `isevaluable()`), which every translator calls on a field-map, wakefield, laser-profile or crystal-data file name and on a solenoid's `S0L`, evaluated whatever stood between two `$` in the value; and a dipole's `entrance_edge_angle` / `exit_edge_angle` string was evaluated with the builtins in reach. An element file such as `field_definition: "$__import__('os').system('...')$map.hdf5"` therefore ran its payload when the lattice was exported.
  Both now go through the new `laura.utils.arithmetic.evaluate`, which parses the text and walks its syntax tree instead of evaluating it. It takes numbers, `+ - * / // % **`, unary `+` and `-`, parentheses and, for an edge angle, the name `angle`; anything else -- a call, an attribute, a subscript, a string, any other name -- is a `ValueError` that says what is not taken, and nothing of it is run. Between two `$` a value may hold the name of a substitution (`$master_lattice$`, or a key of the `subs` argument), which is replaced as before, or arithmetic on numbers, which is worked out as before; anything else now raises `ValueError` (it used to be run, or to have its `$` signs dropped). An edge angle that is not arithmetic on `angle` gives the existing "Could not evaluate edge angle" warning and 0, as an unparsable one always did; that now includes calls such as `abs(angle)`. `isevaluable()` is true of arithmetic only.
  No expression in use changes value: the only things found between two `$` in the example lattices, this repository's tests and SIMBA's lattice files are substitution names (`$master_lattice$`), and the only edge-angle expressions are `angle` and `angle/2`; the old and the new code give the same result for every one of them. A unit test now fails if any module of the package calls `eval()` or `exec()`.
  SIMBA has its own copy of the same pattern (`simba/FrameworkHelperFunctions.py`: `isevaluable` and `expand_substitution`, whose result `Codes/ASTRA/ASTRA.py` evaluates again), which this does not change.

## [v1.0.0](https://github.com/astec-stfc/laura/releases/tag/v1.0.0) (12/08/2026)

### What's Changed
* Add update, dynamics and setpoint/readback linking to ControlVariable by @adb-xkc85723 in https://github.com/astec-stfc/laura/pull/3
* Add functional definitions for elements by @adb-xkc85723 in https://github.com/astec-stfc/laura/pull/1
* MAD-X export support added by @adb-xkc85723 in https://github.com/astec-stfc/laura/pull/4
* Added linkML schema and optional json validation by @titchjones in https://github.com/astec-stfc/laura/pull/5

**Full Changelog**: https://github.com/astec-stfc/laura/compare/0.4...v1.0.0
