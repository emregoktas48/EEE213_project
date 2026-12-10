# LoRa Point-to-Point CAN Telemetry Dataset

This dataset accompanies the paper's LoRa telemetry study and contains packet-level measurements plus summary tables for point-to-point LoRa transport of CAN data. The measurements were collected in line-of-sight tests and analyze reliability, RSSI, airtime, timing, and energy across distance and radio configuration.

## Experiment Summary

- Link mode: point-to-point LoRa with no LoRaWAN MAC layer
- Frequency: `869.4 MHz`
- Regulatory band: ETSI sub-band `P` (`869.400-869.650 MHz`)
- Distances: `6.25 m` to `100.0 m` in `6.25 m` steps
- Spreading factors: `SF7` to `SF12`
- Signal bandwidths: `62500`, `125000`, `250000`, `500000 Hz`
- Effective transmit powers: `2`, `12`, `20 dBm`
- Target packets per configuration: `100`
- Fixed campaign settings such as coding rate, preamble, CRC, and supply voltage are listed in `experiment_constants.csv`

## Files

- `measurements.csv`: primary packet-level table, one row per transmitted packet
- `packet_loss_by_config.csv`: one row per exact `(distance_m, sf, bw_hz, tp_dbm)` configuration with packet-loss statistics
- `manifest.csv`: configuration-level index with source filename traceability, packet counts, and timestamp bounds
- `experiment_constants.csv`: fixed experimental constants referenced by the paper
- `airtime_by_sf_bw_payload.csv`: lookup table used to derive `airtime_ms`

## Coverage

- Configurations: 1008
- Packet rows: 100800

## Important Notes

- `tp_dbm` uses effective transmit power. Source filenames retained in `manifest.csv` may still contain `TP22`, but those rows are normalized to `20 dBm` in the exported metadata because the radio output clips at the module's 20 dBm maximum.
- `packet_lost` is a binary packet-level indicator. `per_config` is the measured packet error rate of that packet's exact configuration.
- `airtime_ms` is blank for lost packets where `payload_size_bytes = 0`.
- A known high-PER configuration at `SF10`, `BW = 62.5 kHz`, `TP = 20 dBm` effective is intentionally retained in the dataset for transparency and reproducibility.

## Suggested Entry Points

- Use `measurements.csv` for packet-level modeling, sequence analysis, RSSI analysis, and energy analysis.
- Use `packet_loss_by_config.csv` for direct PER analysis across distance and LoRa configuration.
- Use `manifest.csv` when source-file traceability or time bounds per configuration are needed.

## Column Schema for `measurements.csv`

- `packet_index`: Zero-based packet index within the source measurement file after CFG rows are removed.
- `distance_m`: Measurement distance in meters.
- `sf`: LoRa spreading factor (SF).
- `bw_hz`: LoRa signal bandwidth (BW) in Hz.
- `tp_dbm`: Transmit power (TP) in dBm.
- `payload`: Packet payload string from the original transmission. Comma-separated payloads remain quoted as a single CSV field.
- `packet_lost`: Binary packet-loss indicator: 1 for PACKET_LOST rows, 0 for received packets.
- `per_config`: Measured packet error rate (PER) for the packet's exact configuration: lost_packet_count / packet_count.
- `airtime_ms`: LoRa airtime in milliseconds, looked up from bandwidth, spreading factor, and payload size. Blank for lost packets with payload_size_bytes = 0.
- `payload_size_bytes`: Payload size in bytes.
- `tx_interval_ms`: Inter-packet interval in milliseconds.
- `time_since_tx_init_ms`: Time since the first packet of that distance/configuration in milliseconds.
- `time_since_boot_ms`: Time since transmitter boot in milliseconds.
- `timestamp`: Packet timestamp from the measurement log.
- `rssi`: Measured RSSI in dBm.
- `rssi_corrected`: Antenna-corrected RSSI in dBm.
- `kalman_rssi`: Kalman-filtered RSSI in dBm.
- `sma_rssi`: Simple moving average RSSI in dBm.
- `energy_per_packet_min_mj`: Minimum estimated energy per packet in millijoules.
- `energy_per_packet_max_mj`: Maximum estimated energy per packet in millijoules.
