# FaSt_PUC

FaSt_PUC is a Python package that provides pretty unit conversion with automatic SI prefix selection. It intelligently formats numbers with appropriate metric prefixes (like k, M, G, µ, n, etc.) to make them more readable.

## Features

- Automatic selection of SI prefixes from atto (a) to peta (P)
- Support for custom unit strings
- Special formatting options for percentages and decibels
- File name compatible output
- Configurable precision
- Support for NumPy arrays, with one common prefix for all elements
- Support for quantities from [Pint](https://pint.readthedocs.io) and [Astropy](https://docs.astropy.org/en/stable/units/)
- No external dependencies except NumPy

## Installation

Install using pip:

```bash
pip install fast-puc
```

## Basic Usage

Import the package and call the main function:

```python
import numpy as np
from fast_puc import puc

# Basic number formatting
puc(1.0001)         # "1"
puc(1.0001, "m")    # "1m"
puc(0.991e-6, "s")  # "991ns"
puc(1030e-9, "m")   # "1.03µm"
puc(999.999, "W")   # "1kW"

# Use it in f-strings
x = 1030e-9
f"Wavelength: {puc(x, ' m')}"  # "Wavelength: 1.03 µm"
```

### Arrays

All elements of an array share one prefix, which suits the smallest non-zero value. Digits are added until different values can be told apart.

```python
puc([1e-3, 2], "m")                    # ["1mm", "2000mm"]
puc([900e-6, 1000e-6, 1100e-6], "m")   # ["900µm", "1000µm", "1100µm"]
puc([1.0321e-6, 1.0322e-6], "m")       # ["1032.1nm", "1032.2nm"]
puc([1.0321e-6, 1.0322e-6], "m", precision=3)  # ["1.03µm", "1.03µm"]

# Format one value as if it was part of an array, e.g. in a loop
puc(2, "m", precision=np.array([1e-3, 2]))  # "2000mm"
```

Values about a billion times smaller than the largest one are treated as rounding errors and shown as zero.

## Advanced Features

### Custom Separators and Special Formats

```python
# Custom separators
puc(1.0001, " m")   # "1 m"    # with space separator
puc(1.0001, "_m")   # "1_m"    # with underscore separator

# Special formats
puc(0.911, "%")     # "91.1%"  # convert to percent
puc(1001, "dB")     # "30dB"   # convert to dB
puc(1030e-9, "!m")  # "1p03um" # file name compatible with special character !

# Powers
puc(1e-6, "m²")     # "1mm²"   # also m^2 and m**2
puc(0.5, "m²")      # "0.5m²"  # shorter than 500000mm²
```

### Precision Control

```python
puc(1.2345, "m", precision=2)      # "1.2m"
puc(0.012345, "m", precision=2)    # "12mm"
puc(0.000123456, "m", precision=5) # "123460nm"
```

### Pint and Astropy

Quantities bring their own unit. Neither package is required to use FaSt_PUC.

```python
import pint
ureg = pint.UnitRegistry()

puc(ureg.Quantity(5000, "mm"))           # "5m"
puc(ureg.Quantity(5, "nJ/cm**2"), " ")   # "5 nJ/cm²"  # add a separator
puc(ureg.Quantity(5000, "1/s"), "Hz")    # "5kHz"      # convert to another unit

from astropy import units as u

puc(1.03e-6 * u.m)         # "1.03µm"
puc([1, 2000] * u.mm)      # ["1mm", "2000mm"]
```

Only the prefix of the first unit is changed. Units such as min, °C, % or 1/s do not get a prefix.

### Advanced Options

The `puc` function accepts several optional parameters:

```python
puc(value,               # Number, array or quantity
    unit="",            # Unit string with optional modifiers
    precision=None,     # Number of significant digits (default: 3, arrays: as needed)
    verbose=False,      # Return additional formatting info
    filecompatible=False) # Make output safe for filenames
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

Licensed under MIT License. See [LICENSE](LICENSE) for details.

## Author

Written by Fabian Stutzki (fast@fast-apps.de)

For more information, visit [https://www.fast-apps.de](https://www.fast-apps.de)