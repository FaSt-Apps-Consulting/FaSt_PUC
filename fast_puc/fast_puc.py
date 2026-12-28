"""puc converts floats to strings with correct SI prefixes."""

from __future__ import annotations

import re
from typing import Any, NamedTuple

import numpy as np

from fast_puc import _quantities

# Constants for special units and characters
MICRO_SYMBOL = "µ"
SUPERSCRIPTS = "⁰¹²³⁴⁵⁶⁷⁸⁹"
DB_UNIT = "dB"
PERCENT_UNIT = "%"
# Numbers from here on are written in scientific notation
POSITIONAL_LIMIT = 1e9
DEFAULT_PRECISION = 3
# Array elements this much smaller than the largest one are rounding errors
NOISE_LEVEL = 0.999e-9
FILE_REPLACEMENTS = {
    MICRO_SYMBOL: "u",
    ".": "p",
    "/": "p",
    " ": "_",
    "·": "-",
    "*": "-",
    "^": "",
    "°": "deg",
    "Ω": "Ohm",
    "⁻": "-",
    **{superscript: str(digit) for digit, superscript in enumerate(SUPERSCRIPTS)},
}
# First unit of a string and its power, e.g. m², m^2 or m**2
FIRST_UNIT = re.compile(rf"[^\W\d_{SUPERSCRIPTS}]+(?:(?:\^|\*\*)(-?\d+)|([⁻{SUPERSCRIPTS}]+))?")


def _make_filecompatible(string: str) -> str:
    """Apply the filename-safe character replacements to a string."""
    for old, new in FILE_REPLACEMENTS.items():
        string = string.replace(old, new)
    return string


# SI prefix definitions: (exponent threshold, multiplier, prefix symbol)
SI_PREFIXES = [
    (-19, 0, ""),  # below this, no prefix
    (-16, -18, "a"),  # atto
    (-13, -15, "f"),  # femto
    (-10, -12, "p"),  # pico
    (-7, -9, "n"),  # nano
    (-4, -6, "µ"),  # micro
    (-1, -3, "m"),  # milli
    (2, 0, ""),  # no prefix
    (5, 3, "k"),  # kilo
    (8, 6, "M"),  # mega
    (11, 9, "G"),  # giga
    (14, 12, "T"),  # tera
    (17, 15, "P"),  # peta
]


def _get_unit_power(unit: str) -> int | None:
    """Get the power of the first unit, None if the unit cannot take a prefix."""
    if unit.startswith("1/"):
        return None
    match = FIRST_UNIT.match(unit)
    if match is None:
        return 1
    power = match[1] or match[2] or "1"
    for digit, superscript in enumerate(SUPERSCRIPTS):
        power = power.replace(superscript, str(digit))
    power = int(power.replace("⁻", "-"))
    return power if power > 0 else None


def _to_text(value: float, digits: int) -> str:
    """Format a number with the given significant digits.

    Scientific notation is only used for very large and very small numbers.
    """
    string = f"{value:.{digits}g}"
    if "e" in string and 1 <= abs(value) < POSITIONAL_LIMIT:
        string = f"{float(string):.0f}"
    return string


class _Layout(NamedTuple):
    """Shared formatting for all elements of an array."""

    mult: int  # exponent of the shared prefix, including the power of the unit
    prefix: str
    last_digit: int  # exponent of the last digit shown, before applying the prefix
    noise: float  # values up to this magnitude are treated as zero
    scientific: bool


def _exponent(value: float, digits: int) -> int:
    """Get the decimal exponent of a value after rounding to significant digits."""
    return int(f"{value:.{digits - 1}e}".split("e")[1])


def _get_last_digit(values: np.ndarray, noise: float, last_digit: int) -> int:
    """Lower the exponent of the last digit until all different values look different."""
    distinct = np.unique(np.where(np.abs(values) > noise, values, 0))
    steps = np.diff(distinct)
    steps = steps[steps > noise]
    if steps.size == 0:
        return last_digit
    # The offset absorbs floating point errors, e.g. 1.02 - 1.01 = 0.00999...
    needed = int(np.floor(np.log10(steps.min()) + 1e-6))
    last_digit = min(last_digit, needed)
    # Rounding halves hides or distorts steps, e.g. 1001.5 and 1002.5 both become 1002
    scaled = distinct * 10.0**-last_digit
    if needed <= last_digit and np.abs(scaled - np.round(scaled)).max() > 0.49:
        last_digit -= 1
    return last_digit


def _get_layout(values: np.ndarray, precision: int | None, power: int | None) -> _Layout:
    """Find one prefix and one rounding that suit all values.

    Args:
        values: Values that are shown together
        precision: Significant digits of the smallest value. None selects the default and
            adds digits until all different values can be told apart.
        power: Power of the unit with the prefix, None for no prefix
    """
    values = values[np.isfinite(values)]
    magnitudes = np.abs(values)
    noise = float(magnitudes.max(initial=0) * NOISE_LEVEL)
    magnitudes = magnitudes[magnitudes > noise]
    if magnitudes.size == 0:
        return _Layout(0, "", 0, noise, False)

    digits = DEFAULT_PRECISION if precision is None else max(precision, 1)
    smallest = float(magnitudes.min())
    exponent = _exponent(smallest, digits)
    last_digit = exponent - digits + 1
    if precision is None:
        last_digit = _get_last_digit(values, noise, last_digit)

    mult, prefix = get_prefix(exponent, power)
    in_range = mult <= exponent < mult + 3
    if power == 1 and in_range and mult - last_digit > 2 and mult > SI_PREFIXES[1][1]:
        # 1032.1 nm instead of 1.0321 µm
        mult, prefix = get_prefix(mult - 3)

    scaled = smallest * 10.0**-mult
    return _Layout(mult, prefix, last_digit, noise, not 1e-4 <= scaled < POSITIONAL_LIMIT)


def _format_in_layout(value: float, layout: _Layout) -> str:
    """Format the number of a single array element, without prefix and unit."""
    if not np.isfinite(value):
        return f"{value:g}"
    if abs(value) <= layout.noise:
        return "0"
    if layout.scientific:
        digits = _exponent(abs(value), 1) - layout.last_digit + 1
        return f"{value * 10.0**-layout.mult:.{max(digits, 1)}g}"
    decimals = layout.mult - layout.last_digit
    string = f"{np.round(value * 10.0**-layout.mult, decimals):.{max(decimals, 0)}f}"
    if "." in string:
        string = string.rstrip("0").rstrip(".")
    return "0" if string == "-0" else string


def _format_si_element(
    val: float, precision: float, separator: str, unit: str, power: int | None
) -> tuple[str, int, str]:
    """Format a single value with SI prefix.

    Args:
        val: Value to format (can be positive or negative)
        precision: Number of significant digits
        separator: Separator between value and unit
        unit: Unit string
        power: Power of the unit with the prefix, None for no prefix

    Returns:
        Tuple of (formatted string with SI prefix, multiplier, prefix)
    """
    # save sign status
    sign = 1
    if val < 0:
        sign = -1
    val = np.abs(val)

    # Handle zero case explicitly
    if val == 0:
        return "0" + separator + unit, 0, ""

    with np.errstate(divide="ignore", invalid="ignore"):
        exponent = np.floor(np.log10(val))

    # round value to appropriate length
    if np.isfinite(exponent):
        val = np.round(val * 10 ** (-exponent - 1 + precision)) * 10 ** -(-exponent - 1 + precision)
    with np.errstate(divide="ignore", invalid="ignore"):
        exponent = np.floor(np.log10(val))

    # Fix special case
    if power == 1 and int(precision) in [4, 5]:
        # 1032.1 nm instead of 1.0321 µm
        exponent -= 3

    mult, prefix = get_prefix(exponent, power)

    number = _to_text(sign * val * 10 ** (-mult), int(precision))
    return number + separator + prefix + unit, mult, prefix


def _split_quantity(
    value: Any, unit: str, precision: Any, takes_ratio: bool
) -> tuple[Any, str, int | None, Any]:
    """Get number, unit, power of the unit and unitless precision for a quantity."""
    has_unit = _quantities.is_quantity(precision)
    if not has_unit and precision is not None and np.ndim(precision) > 0:
        raise TypeError("precision needs a unit if value has a unit")
    if takes_ratio:
        precision = _quantities.get_ratio(precision) if has_unit else precision
        return _quantities.get_ratio(value), unit, None, precision
    quantity = _quantities.read_quantity(value, unit)
    if has_unit:
        precision = _quantities.get_magnitude(precision, quantity.target)
    return quantity.magnitude, quantity.unit, quantity.power, precision


def puc(
    value: float | np.ndarray | list[float] | tuple[float, ...] | Any = 0,
    unit: str = "",
    precision: float | np.ndarray | list[float] | None = None,
    verbose: bool = False,
    filecompatible: bool = False,
) -> str | tuple[str, int, str] | list[str] | list[tuple[str, int, str]]:
    """Format values with SI unit prefixes.

    A scalar returns a single string. A list or NumPy array returns a flat list of
    strings that share one prefix and one rounding, so that they can be compared.
    The prefix suits the smallest non-zero value.

    Pint and Astropy quantities bring their own unit. ``unit`` is then only needed for
    modifiers, or to convert the quantity to another unit.

    With ``verbose=True`` the same shapes hold, but each element is a
    ``(string, multiplier, prefix)`` tuple.

    Args:
        value: Number, array of numbers, or Pint or Astropy quantity to format
        unit: Unit string with optional modifiers (" ", "_", "!", "dB", "%")
        precision: Number of significant digits. By default, 3 digits are used, and
            arrays get more if this is needed to tell their values apart. For arrays,
            the number refers to the smallest value. If precision is an array, value is
            formatted as if it was part of that array.
        verbose: If True, return additional formatting information
        filecompatible: If True, return filename-safe string

    Returns:
        Formatted string (or list of strings) if verbose=False, otherwise
        (string, multiplier, prefix) tuple (or list of tuples)

    Raises:
        ValueError: If value is complex or cannot be converted to float
        TypeError: If only one of value and an array as precision has a unit
    """
    # Validate inputs
    if not isinstance(unit, str):
        raise TypeError("unit must be a string")
    if not isinstance(verbose, bool):
        raise TypeError("verbose must be a boolean")
    if not isinstance(filecompatible, bool):
        raise TypeError("filecompatible must be a boolean")

    # Read modifiers from the unit
    separator = ""
    if " " in unit:
        separator = " "
        unit = unit.replace(" ", "")
    elif "_" in unit:
        separator = "_"
        unit = unit.replace("_", "")

    if "!" in unit:
        filecompatible = True
        unit = unit.replace("!", "")

    # Split values with units (Pint, Astropy) into number and unit
    takes_ratio = unit in (DB_UNIT, PERCENT_UNIT)
    power = None if takes_ratio else _get_unit_power(unit)
    if _quantities.is_quantity(value):
        value, unit, power, precision = _split_quantity(value, unit, precision, takes_ratio)
    elif _quantities.is_quantity(precision):
        raise TypeError("precision can only have a unit if value has a unit")
    elif isinstance(value, (list, tuple)) and any(map(_quantities.is_quantity, value)):
        raise TypeError("Lists of quantities are not supported, use one array with a unit")

    # Convert value to float array
    if np.iscomplexobj(value):
        raise ValueError("Cannot format complex values, use e.g. abs(value) or value.real")
    try:
        val = np.squeeze(np.asarray(value)).astype(float)
    except (ValueError, TypeError) as e:
        raise ValueError(f"Cannot convert value '{value}' to float: {e!s}")

    is_scalar = val.ndim == 0

    # Array that defines the shared layout, None for a scalar on its own
    reference = None if is_scalar else val
    digits = None
    if precision is not None and np.ndim(precision) > 0:
        reference = np.asarray(precision, dtype=float)
    elif precision is not None:
        digits = int(precision)

    if takes_ratio and unit == DB_UNIT:
        val = 10 * np.log10(val)
        reference = None if reference is None else 10 * np.log10(reference)
    elif takes_ratio:
        val = 100 * val
        reference = None if reference is None else 100 * reference

    if reference is not None:
        layout = _get_layout(reference.ravel(), digits, power)
        results = [
            (
                _format_in_layout(v, layout) + separator + layout.prefix + unit,
                layout.mult,
                layout.prefix,
            )
            for v in np.atleast_1d(val).ravel().tolist()
        ]
    elif takes_ratio:
        number = _to_text(val, DEFAULT_PRECISION if digits is None else digits)
        results = [(number + separator + unit, 0, "")]
    else:
        digits = DEFAULT_PRECISION if digits is None else digits
        results = [_format_si_element(val, digits, separator, unit, power)]

    # Convert strings to be filename compatible
    if filecompatible:
        results = [(_make_filecompatible(string), mult, prefix) for string, mult, prefix in results]

    if is_scalar:
        string, mult, prefix = results[0]
        if verbose:
            return string, mult, prefix
        return string

    if verbose:
        return results
    return [string for string, _, _ in results]


def get_prefix(exponent: float, power: int | None = 1) -> tuple[int, str]:
    """Get the SI prefix for a given exponent.

    Args:
        exponent: The exponent of the number in base 10
        power: Power of the unit with the prefix, e.g. 2 for m². None for no prefix.

    Returns:
        Tuple of (multiplier, prefix_symbol). The multiplier includes the power,
        e.g. -6 for mm².
    """
    if power is None:
        return 0, ""
    # Prefixes of m² are six digits apart, so 0.5m² is shorter than 500000mm².
    # Allow values down to 0.01 for m² and down to 0.001 for m³ and above.
    leeway = min(power, 3) if power > 1 else 0
    # The first entry only marks the lower end of the range
    if exponent < SI_PREFIXES[1][1] * power - leeway:
        return 0, ""
    for _, mult, prefix in SI_PREFIXES[1:-1]:
        if exponent < (mult + 3) * power - leeway:
            return mult * power, prefix
    _, mult, prefix = SI_PREFIXES[-1]
    if exponent < (mult + 3) * power:
        return mult * power, prefix
    return 0, ""  # default case for very large numbers
