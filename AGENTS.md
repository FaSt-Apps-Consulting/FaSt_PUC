# Agent Guide: FaSt_PUC

## Development Commands
- **Test:** `uv run pytest` (uses `pytest`)
- **Lint:** `uvx ruff check .`
- **Format:** `uvx ruff format .`
- **Build:** `uv build`
- **Environment:** Project uses `uv` for dependency management.

## Core Architecture
- **Entrypoint:** `fast_puc.puc` (aliased in `fast_puc/__init__.py`).
- **Logic:** Main SI conversion logic is in `fast_puc/fast_puc.py`.
- **Quantities:** `fast_puc/_quantities.py` splits Pint and Astropy quantities into number and unit. It must not import either package; both are dev dependencies only.
- **SI Prefixes:** Defined in `SI_PREFIXES` constant as `(threshold, multiplier, symbol)`.

## High-Signal Context
- **Array Layout:** All elements of an array share one prefix and one rounding (`_get_layout`). The smallest non-zero value defines the prefix; without an explicit `precision`, digits are added until different values look different. More than two decimals select the next smaller prefix.
- **Array as Precision:** `puc(x[0], precision=x)` formats a value as it would appear in `puc(x)`.
- **Rounding Errors:** Array elements about 1e9 times smaller than the largest one are shown as zero.
- **Unit Modifiers:**
    - Space (` `) or underscore (`_`) in the `unit` string automatically becomes the separator.
    - Exclamation mark (`!`) in the `unit` string enables `filecompatible` mode.
- **Powers:** The power of the first unit counts: `1e-6 m²` is `1mm²`. Values down to 0.01 (`m²`) or 0.001 (`m³`) keep the larger prefix: `0.5m²`, not `500000mm²`. Units without a numerator (`1/s`, `s⁻¹`) get no prefix. The multiplier in `verbose` includes the power.
- **Special Units:** `dB` and `%` have hardcoded specialized formatting logic.
- **Filename Safety:** `filecompatible=True` replaces `µ -> u`, `. -> p`, `/ -> p`, ` -> _`, and characters such as `²`, `·`, `°`, `Ω` (see `FILE_REPLACEMENTS`).
- **Rounding Quirk:** Uses `np.round`, which follows "round half to even" (e.g., `np.round(2.5)` is `2.0`).
- **Precision 4/5 Special Case:** For scalars, if `int(precision)` is 4 or 5, the exponent is adjusted by -3 (e.g., prefers `1032.1 nm` over `1.0321 µm`).
- **Input Types:** A scalar `value` returns one string; a list or NumPy array returns a flat list of strings.
- **Scientific Notation:** Only used for numbers outside the prefix range (see `_to_text`).

## Verification Checklist
- [ ] Run `uvx ruff check .` to ensure no linting regressions.
- [ ] Run `uv run pytest` to verify unit conversion edge cases.
