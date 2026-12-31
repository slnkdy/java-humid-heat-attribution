"""How much of the humid heat over Java comes from human influence on the climate?"""

import sys
from pathlib import Path

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import cartopy.io.shapereader as shapereader
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from humidheat import attribution as at

ZERO = 273.15
NOW, EARLY, BASE = (2001, 2020), (1961, 1980), (1961, 1990)
HOT_DAY = 25.0
INK, MUTED, GRID = "#191919", "#666666", "#e4e3dd"
HUMAN, NATURAL = "#d1495b", "#2a78b5"
plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.spines.top": False,
                     "axes.spines.right": False, "grid.color": GRID, "axes.axisbelow": True})


def load():
    models = pd.read_csv(ROOT / "data" / "models_java.csv.gz")
    monthly = pd.read_csv(ROOT / "data" / "era5_java_monthly.csv", index_col="time", parse_dates=True)
    daily = pd.read_csv(ROOT / "data" / "era5_java_daily.csv.gz", index_col="time", parse_dates=True)["tw"] - ZERO
    warming = pd.read_csv(ROOT / "data" / "global_temperature.csv", index_col="year")["anomaly"]
    year = monthly.index.year
    era5 = pd.DataFrame({"tw_max": monthly["tw"].groupby(year).max() - ZERO, "tw": monthly["tw"].groupby(year).mean() - ZERO,
                         "tas": monthly["tas"].groupby(year).mean() - ZERO,
                         "huss": monthly["huss"].groupby(year).mean() * 1000})
    return models, monthly, era5, daily, warming.rolling(4, min_periods=1).mean()


def change(series, early=EARLY, now=NOW):
    return series.loc[now[0]:now[1]].mean() - series.loc[early[0]:early[1]].mean()


def model_changes(models):
    """Change between the two periods in each model and experiment, for comparison with ERA5."""
    yearly = models.groupby(["model", "experiment", "year"])["tw"].mean().unstack("year")
    return (yearly.loc[:, NOW[0]:NOW[1]].mean(axis=1) - yearly.loc[:, EARLY[0]:EARLY[1]].mean(axis=1)).unstack()


def series_figure(models, era5):
    fig, ax = plt.subplots(figsize=(9.5, 4.4), layout="constrained")
    for name, colour, label in (("natural", NATURAL, "Models, natural influences only"),
                                ("all", HUMAN, "Models, with human influence")):
        runs = models[models["experiment"] == name].pivot(index="year", columns=["model", "member"], values="tw")
        runs = runs - runs.loc[BASE[0]:BASE[1]].mean()
        each = runs.T.groupby("model").mean().T
        ax.fill_between(runs.index, runs.quantile(0.05, axis=1), runs.quantile(0.95, axis=1), color=colour, alpha=0.18,
                        linewidth=0)
        ax.plot(each.index, each.mean(axis=1), color=colour, linewidth=2, label=label)
    observed = era5["tw"] - era5["tw"].loc[BASE[0]:BASE[1]].mean()
    ax.plot(observed.index, observed, color=INK, linewidth=1.4, marker="o", markersize=3, label="ERA5 reanalysis")
    ax.set(ylabel="Wet-bulb temperature, difference\nfrom 1961 to 1990 (°C)", xlim=(1950, 2023))
    ax.grid(axis="y")
    ax.legend(frameon=False, loc="upper left")
    fig.savefig(ROOT / "figures" / "series.png", dpi=150)
    plt.close(fig)


def map_figure(maps):
    fine = maps.interp(lat=np.arange(-10.5, 6.01, 0.1), lon=np.arange(94.5, 141.01, 0.1), method="cubic")
    fig = plt.figure(figsize=(11, 4.9), layout="constrained")
    ax = fig.add_subplot(projection=ccrs.PlateCarree())
    ax.set_extent([94.6, 141, -10.5, 6])
    levels = np.arange(0.64, 0.97, 0.04)
    shade = ax.contourf(fine.lon, fine.lat, fine, levels=levels, cmap="YlOrRd", extend="both")
    countries = shapereader.Reader(shapereader.natural_earth("50m", "cultural", "admin_0_countries"))
    neighbours = [r.geometry for r in countries.records() if r.attributes["ADM0_A3"] != "IDN"]
    ax.add_geometries(neighbours, ccrs.PlateCarree(), facecolor="#f4f3ef", edgecolor="#a9a69c", linewidth=0.6)
    ax.add_feature(cfeature.COASTLINE.with_scale("50m"), linewidth=0.7, edgecolor=INK)
    ax.plot([104.9, 115.6, 115.6, 104.9, 104.9], [-9.8, -9.8, -4.9, -4.9, -9.8], color=INK, linewidth=1.3,
            transform=ccrs.PlateCarree())
    ax.text(105.2, -9.5, "Java box", fontsize=9)
    ax.spines["geo"].set_visible(False)
    fig.colorbar(shade, ax=ax, shrink=0.6, label="Added wet-bulb temperature (°C)")
    fig.savefig(ROOT / "figures" / "map.png", dpi=150)
    plt.close(fig)


def extremes_figure(when, daily, fit, shifts):
    centre, spread, level = fit
    middle, least, most = shifts.median(), shifts.min(), shifts.max()
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.2), width_ratios=[1.5, 1], layout="constrained")
    x = np.linspace(centre - 2.4, centre + 1, 400)
    for shift, colour, label in ((middle, NATURAL, "Without human\ninfluence"), (0, HUMAN, "Climate of\n2022")):
        y = stats.norm.pdf(x, centre - shift, spread)
        left.fill_between(x, y, color=colour, alpha=0.3, linewidth=0)
        left.plot(x, y, color=colour, linewidth=2)
        left.text(centre - shift, y.max() * 1.03, label, ha="center", va="bottom", color=INK)
    left.axvline(level, color=INK, linewidth=1.2)
    left.text(level + 0.03, stats.norm.pdf(0, 0, spread) * 0.75, f"Record,\n{when}\n{level:.1f} °C", va="top")
    left.set(xlabel="Wet-bulb temperature of the most humid-hot month (°C)", yticks=[],
             ylim=(0, stats.norm.pdf(0, 0, spread) * 1.25))
    left.spines["left"].set_visible(False)

    years = np.arange(NOW[0], NOW[1] + 1)
    recent = daily[daily.index.year.isin(years)]
    counts = [at.share_above(recent - s, HOT_DAY) * 365.25 for s in (0, middle, least, most)]
    right.bar([0, 1], counts[:2], width=0.55, color=[HUMAN, NATURAL])
    right.errorbar([1], [counts[1]], yerr=[[counts[1] - counts[3]], [counts[2] - counts[1]]], color=INK, capsize=4, linewidth=1.2)
    for i, text in enumerate((f"{counts[0]:.0f}", f"{counts[3]:.1f} to {counts[2]:.1f}")):
        right.text(i, max(counts[i], counts[2] * i) + 0.5, text, ha="center")
    right.set_xticks([0, 1], ["Observed", "Without human\ninfluence"], color=INK)
    right.set_ylabel(f"Days per year at {HOT_DAY:.0f} °C or more")
    right.grid(axis="y")
    fig.savefig(ROOT / "figures" / "extremes.png", dpi=150)
    plt.close(fig)
    return counts


def main():
    for name in ("figures", "results"):
        (ROOT / name).mkdir(exist_ok=True)
    models, monthly, era5, daily, warming = load()

    columns = {"tw_max": "wet_bulb_warmest_month", "tw": "wet_bulb_mean", "tas": "temperature", "huss": "humidity_g_per_kg"}
    added = pd.DataFrame({new: at.model_difference(models, old, *NOW) for old, new in columns.items()})
    added.loc["median"] = added.median()
    added.round(2).to_csv(ROOT / "results" / "added_by_human_influence.csv")
    shifts = added["wet_bulb_warmest_month"].drop("median")

    changes = model_changes(models)
    changes.loc["ERA5", "all"] = change(era5["tw"])
    changes.round(2).to_csv(ROOT / "results" / "change_1961-1980_to_2001-2020.csv")

    peak = era5["tw_max"]
    intercept, slope, spread = at.fit_with_warming(peak, warming.reindex(peak.index))
    centre, level = intercept + slope * warming[2022], peak.max()
    rows = []
    for name, shift in [("smallest", shifts.min()), ("median", shifts.median()), ("largest", shifts.max())]:
        today, without = at.chances(level, centre, spread, shift)
        rows.append({"model": name, "added": shift, "chance_2022": today, "chance_without": without})
    chances = pd.DataFrame(rows)
    chances.to_csv(ROOT / "results" / "record_month.csv", index=False, float_format="%.3g")

    series_figure(models, era5)
    map_figure(xr.open_dataset(ROOT / "data" / "models_map.nc")["tw"].median("model"))
    counts = extremes_figure(monthly["tw"].idxmax().strftime("%B %Y"), daily, (centre, spread, level), shifts)
    early = at.share_above(daily.loc["1959":"1978"], HOT_DAY) * 365.25

    warm = era5.reindex(range(1979, 2023))
    summary = {
        "record_month": monthly["tw"].idxmax().strftime("%Y-%m"), "record_c": level,
        "second_month": monthly["tw"].nlargest(2).index[1].strftime("%Y-%m"), "second_c": monthly["tw"].nlargest(2).iloc[1] - ZERO,
        "era5_change_wet_bulb": change(era5["tw"]), "era5_change_temperature": change(era5["tas"]),
        "models_all_low": changes["all"].drop("ERA5").min(), "models_all_high": changes["all"].drop("ERA5").max(),
        "models_natural_low": changes["natural"].min(), "models_natural_high": changes["natural"].max(),
        "record_return_years_2022": 1 / chances["chance_2022"].iloc[0], "record_chance_without_highest": chances["chance_without"].max(),
        "days_1959_1978": early, "days_2001_2020": counts[0], "days_without_low": counts[3], "days_without_high": counts[2],
        "wet_bulb_per_global_degree_1959": slope, "wet_bulb_per_global_degree_1979": at.fit_with_warming(warm["tw_max"], warming.reindex(warm.index))[1],
        "monthly_mean_error_c": (monthly["tw_from_means"] - monthly["tw"]).abs().mean()}
    pd.Series(summary, name="value").to_csv(ROOT / "results" / "summary.csv", index_label="name", float_format="%.4g")
    print(added.round(2).to_string(), changes.round(2).to_string(), chances.to_string(), pd.Series(summary).to_string(), sep="\n\n")


if __name__ == "__main__":
    main()
