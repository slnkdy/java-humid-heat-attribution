"""How much warmer, and how much more likely, with human influence than without."""

import numpy as np
from scipy import stats


def model_difference(table, column, first, last):
    """Mean of the runs with all influences minus the mean of the runs with natural influences only, per model."""
    window = table[table["year"].between(first, last)]
    means = window.groupby(["model", "experiment", "member"])[column].mean().groupby(["model", "experiment"]).mean()
    means = means.unstack()
    return means["all"] - means["natural"]


def fit_with_warming(values, warming):
    """Normal distribution whose mean follows global warming: value = a + b * warming + noise."""
    slope, intercept = np.polyfit(warming, values, 1)
    noise = values - (intercept + slope * warming)
    return intercept, slope, noise.std(ddof=2)


def chances(level, centre, spread, shift):
    """Yearly chance of reaching a level today, and in a climate that is cooler by `shift`."""
    return stats.norm.sf(level, centre, spread), stats.norm.sf(level, centre - shift, spread)


def share_above(values, level):
    return float(np.mean(np.asarray(values) >= level))
