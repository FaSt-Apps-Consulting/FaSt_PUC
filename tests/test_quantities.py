import subprocess
import sys

import astropy.units as u
import numpy as np
import pint
import pytest

from fast_puc import puc

ureg = pint.UnitRegistry()


@pytest.fixture(params=["pint", "astropy"])
def quantity(request):
    """Create a quantity with either package."""
    return ureg.Quantity if request.param == "pint" else u.Quantity


@pytest.mark.parametrize(
    "value, unit, expected",
    [
        (1.0321e-6, "m", "1.03µm"),
        (0, "mm", "0m"),
        # The present prefix is replaced
        (5, "mm", "5mm"),
        (5000, "mm", "5m"),
        (3, "cm", "30mm"),
        (999.999, "W", "1kW"),
        (3e4, "keV", "30MeV"),
        (20, "mbar", "20mbar"),
        (1, "hPa", "100Pa"),
        (2, "ml", "2ml"),
        (1000, "g", "1kg"),
        (1, "kg", "1kg"),
        (2, "mg", "2mg"),
        (3, "kohm", "3kΩ"),
        # Only the first unit changes
        (3, "km/h", "3km/h"),
        (5, "nJ/cm**2", "5nJ/cm²"),
        (5000, "J/um", "5kJ/µm"),
        (1, "kg*m/s**2", "1kg·m/s²"),
        (1000, "W*h", "1kW·h"),
        (2, "V/Hz**(0.5)", "2V/Hz^0.5"),
        # Powers
        (1e-6, "m**2", "1mm²"),
        (2, "mm**2", "2mm²"),
        # No prefix
        (5000, "1/s", "5000s⁻¹"),
        (0.01, "min", "0.01min"),
        (0.5, "deg", "0.5" + "{deg}"),
        (50, "percent", "50%"),
        (1500, "", "1.5k"),
    ],
)
def test_quantity(quantity, value, unit, expected):
    degree = "deg" if quantity is ureg.Quantity else "°"
    assert puc(quantity(value, unit)) == expected.replace("{deg}", degree)


def test_modifiers(quantity):
    q = quantity(1.0321e-6, "m")
    assert puc(q, " ") == "1.03 µm"
    assert puc(q, "_") == "1.03_µm"
    assert puc(q, "!") == "1p03um"
    assert puc(q, precision=5) == "1032.1nm"
    assert puc(q, verbose=True) == ("1.03µm", -6, "µ")
    assert puc(quantity(5, "nJ/cm**2"), "!") == "5nJpcm2"


def test_conversion(quantity):
    assert puc(quantity(5, "mm"), "m") == "5mm"
    assert puc(quantity(5, "mm"), " mm") == "5 mm"
    assert puc(quantity(5000, "1/s"), "Hz") == "5kHz"
    assert puc(quantity(5, "mJ") / quantity(1, "ns"), " W") == "5 MW"
    with pytest.raises((pint.DimensionalityError, u.UnitConversionError)):
        puc(quantity(5, "mm"), "s")


def test_ratio(quantity):
    ratio = quantity(1, "mm") / quantity(2, "mm")
    assert puc(ratio, "%") == "50%"
    assert puc(quantity(50, "percent"), "%") == "50%"
    assert puc(quantity(1, "m") / quantity(1, "mm"), "dB") == "30dB"
    with pytest.raises((pint.DimensionalityError, u.UnitConversionError)):
        puc(quantity(5, "mm"), "%")


def test_array(quantity):
    q = quantity(np.array([1, 2000]), "mm")
    assert puc(q) == ["1mm", "2000mm"]
    assert puc(quantity(np.array([1.0321, 1.0322]), "um")) == ["1032.1nm", "1032.2nm"]
    # An array as precision may have another prefix
    assert puc(quantity(2, "m"), precision=q) == "2000mm"
    assert puc(quantity(np.array([10, 50]), "percent")) == ["10%", "50%"]


def test_errors(quantity):
    q = quantity(np.array([1, 2]), "mm")
    with pytest.raises(TypeError, match="precision"):
        puc(1, "m", precision=q)
    with pytest.raises(TypeError, match="precision"):
        puc(q, precision=[1, 2])
    with pytest.raises(TypeError, match="Lists of quantities"):
        puc([quantity(1, "mm"), quantity(2, "m")])
    with pytest.raises(ValueError, match="complex"):
        puc(quantity(1 + 1j, "V"))


def test_value_is_not_modified(quantity):
    q = quantity(np.array([1.0, 2000.0]), "mm")
    puc(q)
    assert puc(q) == ["1mm", "2000mm"]


def test_special_units():
    log_ureg = pint.UnitRegistry(autoconvert_offset_to_baseunit=True)
    assert puc(log_ureg.Quantity(20, "dBm"), " ") == "20 dBm"
    assert puc(ureg.Quantity(20.5, "degC"), " ") == "20.5 °C"
    assert puc(20.5 * u.deg_C, " ") == "20.5 °C"
    with pytest.raises(TypeError, match="Logarithmic"):
        puc(20 * u.mag(u.ct / u.s))


def test_packages_are_optional():
    code = (
        "import sys; sys.modules['pint'] = sys.modules['astropy'] = None\n"
        "from fast_puc import puc; assert puc(5e-3, 'm') == '5mm'\n"
        "assert 'astropy.units' not in sys.modules"
    )
    subprocess.run([sys.executable, "-c", code], check=True)
