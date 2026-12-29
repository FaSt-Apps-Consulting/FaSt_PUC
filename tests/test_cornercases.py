import numpy as np
import pytest

from fast_puc import puc


def test_cornercases():
    assert puc(0, "W") == "0W"
    assert puc(250, "m", precision=2) == "250m"
    assert puc(250e-4, "m", precision=1) == "20mm"  # due to np.round(2.5)=2.0
    assert puc(250e-6, "m", precision=2) == "250µm"
    assert puc(999, "W") == "999W"
    assert puc(999, "W", precision=2) == "1kW"
    assert puc(999.999, "W") == "1kW"
    assert puc(9.999e-4, "W") == "1mW"
    assert puc(999.999999, "m", precision=2) == "1km"


def test_no_scientific_notation_for_everyday_values():
    assert puc(250, "m", precision=1) == "200m"
    assert puc(-250, "m", precision=1) == "-200m"
    assert puc(12.34, "%") == "1230%"
    assert puc(12.34, "%", precision=1) == "1000%"
    assert puc(123456, "m", precision=2) == "120km"
    assert puc(1e20, "m") == "1e+20m"
    assert puc(1e-20, "m") == "1e-20m"


@pytest.mark.parametrize("value", [1 + 2j, [1, 2j], np.array([1 + 0j])])
def test_complex_raises(value):
    with pytest.raises(ValueError, match="complex"):
        puc(value, "m")


def test_nan_and_inf():
    assert puc(float("nan"), "m") == "nanm"
    assert puc(float("inf"), "m") == "infm"
    assert puc([], "m") == []
