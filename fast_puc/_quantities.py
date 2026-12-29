"""Read values with units from Pint and Astropy.

Neither package is imported here: a value can only come from a package that the calling
program has already imported.
"""

from __future__ import annotations

import sys
from typing import Any, NamedTuple

SUPERSCRIPTS = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")

# Units that are not used with SI prefixes. Units with ° or dB are excluded as well.
NO_PREFIX_UNITS = {
    *("%", "‰", "ppm", "ppb"),
    *("min", "h", "hr", "d", "day", "wk", "week", "fortnight", "month", "a", "yr", "year"),
    *("deg", "arcmin", "arcsec", "′", "″"),
    *("in", "ft", "yd", "mi", "nmi", "oz", "lb"),
}


class _Factor(NamedTuple):
    """One unit of a product, e.g. cm⁻² in J/cm²."""

    unit: Any  # unit object of the package
    symbol: str
    power: Any
    base: Any  # unit object without SI prefix


class Quantity(NamedTuple):
    """Value with a unit that is ready to receive an SI prefix."""

    magnitude: Any
    unit: str
    power: int | None  # power of the first unit, None if it cannot take a prefix
    target: Any  # unit object that belongs to magnitude


def _is_pint(value: Any) -> bool:
    cls = getattr(sys.modules.get("pint"), "Quantity", None)
    return cls is not None and isinstance(value, cls)


def _is_astropy(value: Any) -> bool:
    cls = getattr(sys.modules.get("astropy.units"), "Quantity", None)
    return cls is not None and isinstance(value, cls)


def is_quantity(value: Any) -> bool:
    """Check whether a value is a Pint or Astropy quantity."""
    return _is_pint(value) or _is_astropy(value)


def _get_pint_factors(value: Any) -> list[_Factor]:
    registry = value._REGISTRY
    factors = []
    for name, power in value.unit_items():
        unit = registry.Unit(name)
        prefix, base, _ = registry.parse_unit_name(name)[0]
        factors.append(_Factor(unit, f"{unit:~P}", power, registry.Unit(base) if prefix else unit))
    return factors


def _get_astropy_factors(value: Any) -> list[_Factor]:
    units = sys.modules["astropy.units"]
    if isinstance(value, units.function.FunctionQuantity):
        raise TypeError("Logarithmic Astropy units are not supported")
    factors = []
    for unit, power in zip(value.unit.bases, value.unit.powers):
        base = unit
        if isinstance(unit, units.PrefixUnit):
            base = unit.represents.bases[0]
        # Astropy does not define these as prefixed units
        if base == units.kg:
            base = units.g
        elif base == units.cm:
            base = units.m
        factors.append(_Factor(unit, unit.to_string("unicode"), power, base))
    return factors


def _get_factors(value: Any) -> list[_Factor]:
    return _get_pint_factors(value) if _is_pint(value) else _get_astropy_factors(value)


def _takes_prefix(factor: _Factor) -> bool:
    symbol = factor.symbol
    return (
        factor.power > 0
        and factor.power == int(factor.power)
        and symbol not in NO_PREFIX_UNITS
        and "°" not in symbol
        and not symbol.startswith("dB")
    )


def _write_power(symbol: str, power: Any) -> str:
    symbol = symbol.replace("μ", "µ")  # Greek mu to micro sign, as used by puc
    if power == 1:
        return symbol
    if power == int(power):
        return symbol + str(int(power)).translate(SUPERSCRIPTS)
    return f"{symbol}^{float(power):.3g}"


def _write_unit(factors: list[_Factor]) -> str:
    """Write a unit such as J/cm². The first factor stays in front."""
    numerator = [_write_power(f.symbol, f.power) for f in factors if f.power > 0]
    if not numerator:
        return "·".join(_write_power(f.symbol, f.power) for f in factors)
    denominator = ["/" + _write_power(f.symbol, -f.power) for f in factors if f.power < 0]
    return "·".join(numerator) + "".join(denominator)


def read_quantity(value: Any, unit: str = "") -> Quantity:
    """Split a quantity into magnitude and unit.

    The first unit that takes a prefix is moved to the front and loses its present
    prefix, all other units are kept: nJ/cm² becomes J/cm².

    Args:
        value: Pint or Astropy quantity
        unit: Name of the unit to convert to, empty to keep the unit of value
    """
    if unit:
        value = value.to(unit)
    factors = _get_factors(value)
    index = next((i for i, factor in enumerate(factors) if _takes_prefix(factor)), None)
    power = None if factors else 1  # a plain number takes a prefix, like in puc(1000)
    if index is not None:
        first = factors.pop(index)
        power = int(first.power)
        if first.base != first.unit:
            # Keep all other units, so that only the first prefix is converted
            target = first.base**first.power
            for factor in factors:
                target = target * factor.unit**factor.power
            value = value.to(target)
            first = next(f for f in _get_factors(1 * first.base) if f.power == 1)._replace(
                power=power
            )
        factors.insert(0, first)

    magnitude, target = (
        (value.magnitude, value.units) if _is_pint(value) else (value.value, value.unit)
    )
    return Quantity(magnitude, _write_unit(factors), power, target)


def get_magnitude(value: Any, target: Any) -> Any:
    """Get the number of a quantity in the given unit."""
    value = value.to(target)
    return value.magnitude if _is_pint(value) else value.value


def get_ratio(value: Any) -> Any:
    """Get the number of a dimensionless quantity, e.g. 0.5 for 50 %."""
    return get_magnitude(value, "dimensionless" if _is_pint(value) else "")
