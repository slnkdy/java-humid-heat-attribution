"""Wet-bulb temperature from temperature (K), specific humidity (kg/kg) and pressure (Pa)."""

import numpy as np

CP_DRY, EPSILON = 1004.6, 0.622


def vapour_pressure(temperature):
    """Saturation vapour pressure over water in Pa (Bolton 1980)."""
    celsius = temperature - 273.15
    return 611.2 * np.exp(17.67 * celsius / (celsius + 243.5))


def saturation_humidity(temperature, pressure):
    e = vapour_pressure(temperature)
    return EPSILON * e / (pressure - (1 - EPSILON) * e)


def wet_bulb(temperature, humidity, pressure, steps=28):
    """Solve cp (T - Tw) = L (qs(Tw) - q) by bisection. Air that evaporates water cools until it is saturated."""
    low, high = temperature - 60.0, temperature + 0.0
    for _ in range(steps):
        middle = (low + high) / 2
        latent = 2.501e6 - 2370 * (middle - 273.15)
        cooling = CP_DRY * (1 + 0.84 * humidity) * (temperature - middle)
        too_low = cooling > latent * (saturation_humidity(middle, pressure) - humidity)
        low, high = np.where(too_low, middle, low), np.where(too_low, high, middle)
    return (low + high) / 2


def stull(temperature, humidity, pressure):
    """The empirical formula of Stull (2011), valid near sea level."""
    celsius = temperature - 273.15
    e = humidity * pressure / (EPSILON + (1 - EPSILON) * humidity)
    rh = 100 * e / vapour_pressure(temperature)
    return (celsius * np.arctan(0.151977 * np.sqrt(rh + 8.313659)) + np.arctan(celsius + rh)
            - np.arctan(rh - 1.676331) + 0.00391838 * rh ** 1.5 * np.arctan(0.023101 * rh) - 4.686035) + 273.15
