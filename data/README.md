# Data

## Dataset used on the model page

| | |
|---|---|
| Title | LoRa Field-Test P2P CAN Telemetry Dataset |
| Creator | Ruben Croall |
| Publisher | Kaggle, version 1 (published 2026-03-27) |
| DOI / URL | https://doi.org/10.34740/kaggle/dsv/15388911 · https://www.kaggle.com/datasets/rubencroall/lora-can-telemetry-dataset |
| Licence | Creative Commons Attribution 4.0 International (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/ |
| Downloaded | 2026-12-10 |

**IEEE reference**

[1] R. Croall, "LoRa Field-Test P2P CAN Telemetry Dataset," Kaggle, version 1, 2026. [Online]. Available: https://doi.org/10.34740/kaggle/dsv/15388911

**How the licence conditions are met.** CC BY 4.0 allows reuse and redistribution if the creator is credited, the licence is linked, and changes are stated. The creator and licence are credited here and on the model and code pages.

**Changes made.** The files were extracted unchanged from the Kaggle zip archive. `README_kaggle.md` is the creator's original README, renamed so that it does not clash with this file. No data file was edited. In memory, `code/model.py` removes lost packets, converts power from dBm to real units (nW and mW) and bandwidth from Hz to kHz, and averages the received power per configuration.

## Files

| File | Content |
|---|---|
| `measurements.csv` | One row per transmitted packet (100800 rows). This is the file used by `code/model.py`. |
| `packet_loss_by_config.csv` | Packet error rate per configuration. Not used. |
| `manifest.csv` | Source-file index per configuration. Not used. |
| `experiment_constants.csv` | Fixed campaign settings: frequency, coding rate, antennas and so on. |
| `airtime_by_sf_bw_payload.csv` | Airtime lookup table. Not used. |
| `README_kaggle.md` | Original dataset README by the creator. |

The Week 10 slides use a different file, `code/ccpp.csv` (Combined Cycle Power Plant, UCI, CC BY 4.0, https://doi.org/10.24432/C5002N, converted from XLSX to CSV). It is not used on the model page.

## Target and features

- **Target:** received power (nW), converted from `rssi` (dBm) with P(mW) = 10^(P(dBm)/10) and averaged over the received packets of each configuration.
- **Features:** `distance_m` (m), `sf` (spreading factor 7–12), bandwidth (kHz, from `bw_hz`), transmit power (mW, from `tp_dbm`).
