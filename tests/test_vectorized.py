import numpy as np
import pytest

from fast_puc import puc


def test_vector_input_list():
    assert puc([900e-6, 1000e-6, 1100e-6], "m") == ["900µm", "1000µm", "1100µm"]
    assert puc([1.0, 2.0], "W") == ["1W", "2W"]
    assert puc([-1e-3, 1e-3], "m") == ["-1mm", "1mm"]
    assert puc([0, 1e-3], "m") == ["0mm", "1mm"]


def test_vector_input_numpy():
    assert puc(np.array([1e-3, 2e-3]), "m") == ["1mm", "2mm"]
    # 2D input flattens to a flat list
    assert puc(np.array([[1e-3], [2e-3]]), "m") == ["1mm", "2mm"]


def test_vector_single_element():
    assert puc([5], "m") == ["5m"]
    assert puc(np.array([[5e-3]]), "m") == ["5mm"]
    assert puc([1.0321e-6], "m", precision=5) == ["1032.1nm"]
    assert puc([0.5], "%") == ["50%"]
    assert puc([100], "dB") == ["20dB"]
    assert puc([5], "m", verbose=True) == [("5m", 0, "")]
    # Zero-dimensional arrays are scalars
    assert puc(np.array(5), "m") == "5m"


def test_vector_verbose():
    assert puc(np.array([1e-3, 2e-3]), "m", verbose=True) == [
        ("1mm", -3, "m"),
        ("2mm", -3, "m"),
    ]


def test_vector_db_and_percent():
    assert puc([10, 101], "dB") == ["10dB", "20dB"]
    assert puc([0.5, 0.911], "%") == ["50%", "91.1%"]


def test_vector_filecompatible_and_separator():
    assert puc([1030e-9, 1000e-9], "!m") == ["1p03um", "1um"]
    assert puc([1e-3, 2e-3], " m") == ["1 mm", "2 mm"]


def test_vector_precision_scalar():
    assert puc([1.234, 2.345], "m", precision=2) == ["1.2m", "2.3m"]


def test_vector_dynamic_precision():
    assert puc([1.001, 1.002, 1.003], "m", precision=[1.001, 1.002, 1.003]) == [
        "1001mm",
        "1002mm",
        "1003mm",
    ]


def test_vector_special_case_precision():
    assert puc([1032.1e-9, 1000e-9], "m", precision=5) == ["1032.1nm", "1000nm"]


def test_vector_scientific_notation():
    assert puc([1e20, 2.5e20], "m") == ["1e+20m", "2.5e+20m"]
    assert puc([1e-20, 2e-20], "m") == ["1e-20m", "2e-20m"]


@pytest.mark.parametrize(
    "values, expected",
    [
        # The smallest value defines the prefix
        ([1e-3, 2], ["1mm", "2000mm"]),
        ([1, 1.5, 2], ["1m", "1.5m", "2m"]),
        ([1e-9, 1], ["1nm", "1000000000nm"]),
        # Enough digits to see the differences
        ([999.9, 1000.2], ["999.9m", "1000.2m"]),
        ([1001.5, 1002.5], ["1001.5m", "1002.5m"]),
        ([1000.5, 1001.5], ["1000.5m", "1001.5m"]),
        ([1.01, 1.02], ["1.01m", "1.02m"]),
        # Smaller prefix instead of more than two decimals
        ([1.0321e-6, 1.0322e-6], ["1032.1nm", "1032.2nm"]),
        # There is no prefix below atto
        ([1.032e-18, 1.0321e-18], ["1.032am", "1.0321am"]),
        # Rounding errors are treated as zero
        ([-1, 1e-17, 1], ["-1m", "0m", "1m"]),
        ([0.3, 0.1 + 0.2], ["300mm", "300mm"]),
        ([0, 0], ["0m", "0m"]),
        ([np.nan, 1e-3], ["nanmm", "1mm"]),
    ],
)
def test_vector_shared_layout(values, expected):
    assert puc(values, "m") == expected


def test_vector_explicit_precision_is_literal():
    assert puc([1.0321e-6, 1.0322e-6], "m", precision=3) == ["1.03µm", "1.03µm"]
    assert puc([123, 4567], "m", precision=1) == ["100m", "4600m"]


def test_vector_layout_for_db_and_percent():
    assert puc([0.5, 0.50001], "%") == ["50%", "50.001%"]
    assert puc([1, 10, 101], "dB") == ["0dB", "10dB", "20dB"]
    assert puc(0.5, "%", precision=[0.5, 0.50001]) == "50%"
