# Changelog

## Unreleased

### Security
* Text from a lattice file is no longer executed as Python. A new `laura.utils.arithmetic.evaluate` parses the text and walks its syntax tree instead of evaluating it. It takes numbers, `+ - * / // % **`, unary `+` and `-`, parentheses and, for an edge angle, the name `angle`. Between two `$` a value may hold the name of a substitution (`$master_lattice$`, or a key of the `subs` argument), which is replaced as before, or arithmetic on numbers, which is worked out as before; anything else now raises `ValueError`.

## [v1.0.0](https://github.com/astec-stfc/laura/releases/tag/v1.0.0) (12/08/2026)

### What's Changed
* Add update, dynamics and setpoint/readback linking to ControlVariable by @adb-xkc85723 in https://github.com/astec-stfc/laura/pull/3
* Add functional definitions for elements by @adb-xkc85723 in https://github.com/astec-stfc/laura/pull/1
* MAD-X export support added by @adb-xkc85723 in https://github.com/astec-stfc/laura/pull/4
* Added linkML schema and optional json validation by @titchjones in https://github.com/astec-stfc/laura/pull/5

**Full Changelog**: https://github.com/astec-stfc/laura/compare/0.4...v1.0.0
