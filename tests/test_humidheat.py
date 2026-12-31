import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from humidheat import attribution as at
from humidheat import wetbulb as wb


def test_saturated_air_does_not_cool():
    humidity = wb.saturation_humidity(300.0, 1.0e5)
    assert np.isclose(wb.wet_bulb(300.0, humidity, 1.0e5), 300.0, atol=1e-3)


def test_drier_air_has_a_lower_wet_bulb():
    values = wb.wet_bulb(303.15, np.array([0.008, 0.014, 0.020]), 1.0e5)
    assert (np.diff(values) > 0).all() and values[-1] < 303.15


def test_close_to_the_formula_of_stull():
    for celsius, percent in ((30, 80), (27, 85), (33, 60)):
        temperature = celsius + 273.15
        e = percent / 100 * wb.vapour_pressure(temperature)
        humidity = 0.622 * e / (101325 - 0.378 * e)
        assert abs(wb.wet_bulb(temperature, humidity, 101325.0) - wb.stull(temperature, humidity, 101325.0)) < 0.35


def test_every_model_counts_once():
    rows = [("a", "all", m, 2001, 2.0) for m in range(5)] + [("a", "natural", 0, 2001, 1.0),
            ("b", "all", 0, 2001, 4.0), ("b", "natural", 0, 2001, 1.0)]
    table = pd.DataFrame(rows, columns=["model", "experiment", "member", "year", "tw"])
    assert at.model_difference(table, "tw", 2001, 2001).tolist() == [1.0, 3.0]


def test_fit_finds_the_known_slope():
    warming = np.linspace(0, 1, 200)
    values = 24 + 0.7 * warming + np.random.default_rng(0).normal(0, 0.2, 200)
    intercept, slope, spread = at.fit_with_warming(values, warming)
    assert abs(slope - 0.7) < 0.15 and abs(spread - 0.2) < 0.03


def test_cooler_climate_makes_the_level_rarer():
    today, without = at.chances(25.4, 25.0, 0.25, 0.7)
    assert np.isclose(today, 0.0548, atol=1e-3) and without < today / 100


def test_stored_months_match_the_wet_bulb_function():
    java = pd.read_csv(ROOT / "data" / "era5_java_monthly.csv")
    assert np.allclose(wb.wet_bulb(java["tas"], java["huss"], java["ps"]), java["tw"], atol=0.15)
