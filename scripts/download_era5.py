"""Rebuild data/era5_* from ERA5 on a 1.5 degree grid, read from the WeatherBench 2 copy on Google Cloud.

Dewpoint is read from the hourly store, because the six-hourly store holds only missing values for it.
"""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import xarray as xr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from download_cmip6 import java_mean
from humidheat.wetbulb import saturation_humidity, wet_bulb

STORE = ("https://storage.googleapis.com/weatherbench2/datasets/era5/"
         "1959-2023_01_10-{}-240x121_equiangular_with_poles_conservative.zarr")
NAMES = {"2m_temperature": "tas", "2m_dewpoint_temperature": "dew", "surface_pressure": "ps"}


def read(name, hours):
    """One variable at 00, 06, 12 and 18 UTC over Indonesia."""
    field = xr.open_zarr(STORE.format(f"{hours}h"), consolidated=True, chunks=None)[name]
    field = field.rename(latitude="lat", longitude="lon").sortby("lat")
    step = field.encoding["chunks"][0]
    field = field.sel(lat=slice(-12, 8), lon=slice(93, 143), time=slice("1959", "2022"))
    parts = [field.isel(time=slice(i, i + step)) for i in range(0, field.sizes["time"], step)]
    with ThreadPoolExecutor(16) as pool:
        return xr.concat(pool.map(lambda part: part.load()[::6 // hours], parts), "time")


def main():
    data = xr.Dataset({short: read(name, 1 if short == "dew" else 6) for name, short in NAMES.items()})
    data = data.transpose("time", "lat", "lon")
    data["huss"] = saturation_humidity(data.dew, data.ps)
    data["tw"] = xr.apply_ufunc(wet_bulb, data.tas, data.huss, data.ps)
    monthly = data.resample(time="MS").mean()
    monthly["tw_from_means"] = xr.apply_ufunc(wet_bulb, monthly.tas, monthly.huss, monthly.ps)
    java = java_mean(monthly[["tw", "tw_from_means", "tas", "huss", "ps"]]).to_dataframe()
    java.round(6).to_csv(ROOT / "data" / "era5_java_monthly.csv")
    java_mean(data.tw).resample(time="1D").mean().to_dataframe().round(3).to_csv(ROOT / "data" / "era5_java_daily.csv.gz")
    recent = data[["tw", "tas"]].sel(time=slice("2001", "2020")).mean("time")
    recent.astype("f4").to_netcdf(ROOT / "data" / "era5_map.nc")


if __name__ == "__main__":
    main()
