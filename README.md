<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/banner-dark.jpg">
  <img src="figures/banner-light.jpg" alt="Human influence on humid heat in Java. Group project 2024, extended in 2026.">
</picture>

The body cools itself by evaporating sweat, and humid air slows that down. Wet-bulb temperature, the lowest temperature that air can reach by evaporation, combines heat and humidity in one number. This project estimates how much of the present humid heat over Java is attributable to human influence on the climate. It compares climate model runs that include human influence with runs of the same models that leave it out.

## Results

Human influence added 0.7 °C to the mean wet-bulb temperature over Java in 2001 to 2020 (median of eight models, range 0.7 to 1.1 °C). The added amount in the warmest month of the year is similar, with a wider range of 0.6 to 1.2 °C. In the runs with natural influences only, wet-bulb temperature in 2001 to 2020 is within 0.1 °C of its 1961 to 1980 level. The ERA5 reanalysis shows a rise of 0.5 °C between the same periods, inside the 0.4 to 0.8 °C range of the runs with human influence.

The most extreme month since 1959 was April 1998, at 25.4 °C, closely followed by May 2016. Both came at the end of a strong El Niño. In the climate of 2022 a month like that has a chance of about 1 in 20 each year. Without human influence the chance is below 1 in 1,000 with all eight models. Days with a mean of 25 °C or more occurred 23 times per year in 2001 to 2020. With the human contribution removed from the same daily record, at most one such day per year remains.

## Temperature change, 1950 to 2020

![Wet-bulb temperature over Java in ERA5 and in two sets of model runs](figures/series.png)

*Yearly mean over the Java box. Lines are the mean of eight models, and shading covers 90% of the single runs. The dip in the blue line around 1992 follows the Pinatubo eruption.*

## Extreme months and days

![Chance of the record month, and the number of humid-hot days, with and without human influence](figures/extremes.png)

*Left: distribution of the month with the highest wet-bulb temperature in a year, fitted to ERA5. Right: days per year with a daily mean of 25 °C or more, 2001 to 2020. The bar and the line show the median and the range of the eight models.*

## Spatial pattern

![Map of the wet-bulb temperature added by human influence over Indonesia](figures/map.png)

*Median of eight models, 2001 to 2020. The models have cells of roughly 100 to 280 km, so the map is interpolated for display and shows no local detail.*

Humidity rises together with temperature. Specific humidity over Java is 0.8 g/kg higher with human influence, and air temperature is 0.8 °C higher. More of the added heat falls on southern Sumatra and Kalimantan than on the sea around them.

## Method

1. Take eight CMIP6 models that offer both historical runs and `hist-nat` runs, in which only the sun and volcanoes change. Use up to five runs per model, and continue the historical runs from 2015 to 2020 with the SSP2-4.5 scenario.
2. Calculate wet-bulb temperature from temperature, humidity and pressure by solving the heat balance of evaporating water. The result agrees within 0.3 °C with the formula of Stull (2011).
3. Average over the box 105 to 115.5° E and 5 to 9.8° S, and subtract the two sets of runs for 2001 to 2020. Every model counts once.
4. Fit a normal distribution to the warmest month of each year in ERA5, with a mean that moves with global temperature. The chance of the record month follows from this fit, and the counterfactual chance from the same fit moved down by the human contribution.

Monthly means are enough for the models. In ERA5, wet-bulb temperature calculated from monthly means differs from the mean of six-hourly values by less than 0.01 °C.

### Changes from the 2024 version

The first version was a group project at Institut Teknologi Bandung in 2024. We calculated wet-bulb temperature over the same box with four CMIP6 models, corrected their bias with ERA5 and counted future days above 27.5 °C in four SSP scenarios. That level was crossed in only nine grid-cell days in 30 years, so small changes became very large percentages. The 2026 version is new code. It uses a level that is reached every year, reports differences in degrees, and studies the cause of past change instead of future change.

## How to run

```bash
pip install -r requirements.txt
python scripts/run_analysis.py      # writes results/ and figures/
pytest
python scripts/download_cmip6.py    # optional, rebuilds the model data (a few minutes)
python scripts/download_era5.py     # optional, rebuilds the ERA5 data (about 45 GB of traffic)
```

## Limitations

- The box covers Java and the sea around it. Cities on land reach higher values than this mean, and the heat added by cities themselves is not part of the models.
- ERA5 humidity in the 1960s and 1970s rests on few observations over Indonesia. From 1979 on, the warmest month rises by 0.5 °C per degree of global warming, against 0.7 °C over the full record.
- The chance of the record month without human influence lies far in the tail of the fitted distribution. I therefore give an upper limit and no exact ratio.
- BCC-CSM2-MR and MRI-ESM2-0 have only one run with human influence up to 2020, so their contribution is less certain.
- `hist-nat` runs also leave out aerosols from human activity. The added heat is the net effect of warming by greenhouse gases and cooling by aerosols.

## Data

- [CMIP6](https://pcmdi.llnl.gov/CMIP6/), read from the public copy on Google Cloud: BCC-CSM2-MR, CESM2, CNRM-CM6-1, CanESM5, GFDL-ESM4, HadGEM3-GC31-LL, IPSL-CM6A-LR and MRI-ESM2-0. The counterfactual runs belong to the Detection and Attribution Model Intercomparison Project (DAMIP).
- [ERA5](https://cds.climate.copernicus.eu/), Copernicus Climate Change Service, from the 1.5° copy of [WeatherBench 2](https://weatherbench2.readthedocs.io/). This contains modified Copernicus Climate Change Service information.
- [GISTEMP v4](https://data.giss.nasa.gov/gistemp/), NASA, for global temperature.
- Land shapes from Natural Earth.

## Author

Shulhan Al Khalidy. The 2024 version was a group project with Gunawan Muhammad Akbar, Marchelius Johannes Manurung and Muhammad Arkan at Institut Teknologi Bandung. The 2026 version is my own extension. The code is released under the [MIT Licence](LICENSE).
