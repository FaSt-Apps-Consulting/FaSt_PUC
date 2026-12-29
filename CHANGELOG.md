## [0.4.0] - 2026-12-29
Breaking changes:
- Arrays share one prefix and one rounding: `puc([1e-3, 2], "m")` returns `["1mm", "2000mm"]`
- Arrays get enough digits to tell different values apart, unless `precision` is a number
- Powers of units are respected: `puc(1e-6, "m²")` returns `1mm²` instead of `1µm²`, `puc(0.5, "m²")` returns `0.5m²`
- Units without a numerator, such as `1/s`, do not get a prefix
- Scientific notation is only used for very large and very small numbers
- Complex values raise a `ValueError`
- Arrays with one element return a list: `puc([5], "m")` returns `["5m"]` instead of `"5m"`
- Pint and Astropy quantities are formatted with their own unit, which was ignored before
- `filecompatible` also replaces `²`, `·`, `*`, `^`, `°`, `Ω` and similar characters
- Removed `format_si_value`, `format_db_value` and `format_percent_value`

Other changes:
- pytest is no longer installed with the package, numpy >= 1.26 is required
- Added type information (`py.typed`)

## [0.3.0] - 2026-09-21
- Vectorized input: `puc()` accepts lists/arrays and returns a list of formatted values
- Per-element dynamic precision when `precision` is an array
- `verbose=True` with vector input returns a list of (string, multiplier, prefix) tuples
- Test suite split into per-group files

## [0.1.0] - 2024-03-26
- Initial release of fast_puc
