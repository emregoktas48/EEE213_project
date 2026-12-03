# Data

## Combined Cycle Power Plant (used on the model page)

- **Source:** P. Tüfekci and H. Kaya, "Combined Cycle Power Plant," UCI Machine Learning Repository, 2014. https://archive.ics.uci.edu/dataset/294/combined+cycle+power+plant, doi:10.24432/C5002N
- **Licence:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **File in this repository:** `code/ccpp.csv`, converted from the original XLSX to CSV (header line + 9,568 rows), no other changes.
- **Features:** AT ambient temperature (°C), V exhaust vacuum (cm Hg), AP ambient pressure (mbar), RH relative humidity (%).
- **Target:** PE, net hourly electrical energy output of the plant (MW).
- **Choice:** the power-plant data from Week 09, as allowed by the course; it is open, documented and has a physical target.
- **Split:** first 7,654 rows training, last 1,914 rows test (course split).

The numerical problem (RC charging) uses no dataset; its parameters are stated on [numerical.md](../numerical.md).
