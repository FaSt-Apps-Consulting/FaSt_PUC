import pytest

from fast_puc import puc


@pytest.mark.parametrize(
    "value, unit, expected",
    [
        (1e-6, "m²", "1mm²"),
        (1e-6, "m^2", "1mm^2"),
        (1e-6, "m**2", "1mm**2"),
        (5e-4, "m²", "500mm²"),
        (1, "m²", "1m²"),
        (5000, "m²", "5000m²"),
        (0.5, "m²", "0.5m²"),
        (0.0123, "m²", "0.0123m²"),
        (0.00999, "m²", "9990mm²"),
        (0.009999, "m²", "0.01m²"),
        (123456, "m²", "0.123km²"),
        (1e35, "m²", "100000Pm²"),
        (2.5e6, " m²", "2.5 km²"),
        (1e-9, "m³", "1mm³"),
        (0.5, "m³", "0.5m³"),
        (0.001, "m³", "0.001m³"),
        (1e-4, "m³", "100000mm³"),
        (1e-6, "m²/s", "1mm²/s"),
        # Only the power of the first unit counts
        (1e-3, "J/m²", "1mJ/m²"),
        (1e-3, "V·s²", "1mV·s²"),
        # Without a unit in the numerator, there is no prefix
        (5000, "1/s", "50001/s"),
        (5000, " s⁻¹", "5000 s⁻¹"),
        (5000, " s^-1", "5000 s^-1"),
        # Digits without power sign are part of the name
        (1e-3, "H2", "1mH2"),
        (1e-6, "Ω", "1µΩ"),
    ],
)
def test_powers(value, unit, expected):
    assert puc(value, unit) == expected


def test_powers_array():
    assert puc([1e-6, 2.5e-6], "m²") == ["1mm²", "2.5mm²"]
    assert puc([0.5, 2], "m²") == ["0.5m²", "2m²"]
    # A smaller prefix would add six digits
    assert puc([1.0321e-6, 1.0322e-6], "m²") == ["1.0321mm²", "1.0322mm²"]


def test_powers_precision_and_verbose():
    assert puc(1.0321e-6, "m²", precision=5) == "1.0321mm²"
    assert puc(1e-6, "m²", verbose=True) == ("1mm²", -6, "m")


def test_powers_filecompatible():
    assert puc(1.5e-6, "!m²") == "1p5mm2"
    assert puc(1e-3, "!W·h") == "1mW-h"
    assert puc(20, "!°") == "20deg"
