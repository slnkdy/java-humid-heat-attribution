"""Rebuild data/models_java.csv.gz and data/models_map.nc from the public CMIP6 copy on Google Cloud (about 98 runs)."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from humidheat.wetbulb import wet_bulb

CATALOGUE = "https://storage.googleapis.com/cmip6/pangeo-cmip6.csv"
MODELS = ["BCC-CSM2-MR", "CESM2", "CNRM-CM6-1", "CanESM5", "GFDL-ESM4", "HadGEM3-GC31-LL", "IPSL-CM6A-LR",
          "MRI-ESM2-0"]
VARIABLES = ["tas", "huss", "ps"]
MEMBERS, FIRST, LAST = 5, 1950, 2020
JAVA = dict(lat=slice(-9.8, -4.9), lon=slice(104.9, 115.6))
GRID = dict(lat=np.arange(-10.5, 6.1, 1.5), lon=np.arange(94.5, 142, 1.5))


def java_mean(field):
    field = field.sel(**JAVA)
    return field.weighted(np.cos(np.deg2rad(field.lat))).mean(("lat", "lon"))


def members(table, model, experiment):
    found = [set(table[(table.source_id == model) & (table.experiment_id == experiment) &
                       (table.variable_id == v)].member_id) for v in VARIABLES]
    return {m for m in set.intersection(*found) if "p1f" in m}


def read(table, model, experiment, member):
    fields = {}
    for name in VARIABLES:
        row = table[(table.source_id == model) & (table.experiment_id == experiment) & (table.member_id == member) &
                    (table.variable_id == name)].sort_values("version").iloc[-1]
        store = row.zstore.replace("gs://", "https://storage.googleapis.com/")
        field = xr.open_zarr(store, consolidated=True, chunks=None,
                             decode_times=xr.coders.CFDatetimeCoder(use_cftime=True))[name]
        field = field.sortby("time").sortby("lat").sel(lat=slice(-14, 9), lon=slice(92, 144))
        field = field.isel(time=(field.time.dt.year >= FIRST) & (field.time.dt.year <= LAST)).load()
        month = field.time.dt.year.values * 100 + field.time.dt.month.values
        fields[name] = field.reset_coords(drop=True).assign_coords(time=month).drop_duplicates("time")
    data = xr.Dataset(fields)
    data["tw"] = xr.apply_ufunc(wet_bulb, data.tas, data.huss, data.ps)
    return data[["tw", "tas", "huss"]]


def one_run(job):
    table, model, name, member = job
    if name == "all":
        data = xr.concat([read(table, model, "historical", member), read(table, model, "ssp245", member)], "time")
    else:
        data = read(table, model, "hist-nat", member)
    data = data.drop_duplicates("time")
    box = java_mean(data).to_dataframe()
    year = box.index // 100
    rows = pd.DataFrame({"tw_max": box.tw.groupby(year).max(), "tw": box.tw.groupby(year).mean(),
                         "tas": box.tas.groupby(year).mean(), "huss": box.huss.groupby(year).mean() * 1000,
                         "months": box.tw.groupby(year).size()})
    rows = rows[rows["months"] == 12].drop(columns="months")
    rows.insert(0, "member", member)
    rows.insert(0, "experiment", name)
    rows.insert(0, "model", model)
    recent = data.sel(time=slice(200101, 202012)).mean("time")
    print(model, name, member, flush=True)
    return rows.rename_axis("year").reset_index(), (model, name), recent.interp(**GRID)


def main():
    table = pd.read_csv(CATALOGUE)
    table = table[(table.table_id == "Amon") & table.variable_id.isin(VARIABLES)]
    jobs = []
    for model in MODELS:
        paired = members(table, model, "historical") & members(table, model, "ssp245")
        for name, found in (("all", paired), ("natural", members(table, model, "hist-nat"))):
            ordered = sorted(found, key=lambda m: int(m[1:m.index("i")]))[:MEMBERS]
            jobs += [(table, model, name, member) for member in ordered]
    with ThreadPoolExecutor(8) as pool:
        runs = list(pool.map(one_run, jobs))
    pd.concat([r[0] for r in runs]).round(4).to_csv(ROOT / "data" / "models_java.csv.gz", index=False)
    means = {}
    for _, key, field in runs:
        means.setdefault(key, []).append(field)
    means = {key: xr.concat(fields, "member").mean("member") for key, fields in means.items()}
    maps = xr.concat([means[m, "all"] - means[m, "natural"] for m in MODELS], pd.Index(MODELS, name="model"))
    maps.astype("f4").to_netcdf(ROOT / "data" / "models_map.nc")


if __name__ == "__main__":
    main()
