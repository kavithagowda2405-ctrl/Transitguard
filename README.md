## Project status

| Part | Status |
|---|---|
| Literature study, objectives, scope | Done |
| Estimator and time-to-limit prediction | Done, tested (31 automated tests pass) |
| Simulator (5 scenarios x 4 runs = 20 runs) | Done |
| Alarm comparison (5 methods) | Done, simulated data |
| Estimator error vs. time constant (sensitivity) | Done, simulated data |
| Offline logging, SHA-256 hashing, store-and-forward sync | Done in software |
| Plots and sample PDF report | Done |
| GPS (NEO-6M) | Simulated track done; hardware test planned, pending guide approval |
| ESP32 firmware (Wokwi) | In progress |
| Hardware build, probe calibration, step test, real experiments | Planned |

## Results (simulated data only)

### Alarm comparison (20 runs, 12 with a real limit crossing)

| Method | False alarms | Missed alarms | Mean lead time |
|---|---|---|---|
| Air threshold | 12 | 0 | 9.9 min |
| Moving average | 4 | 0 | 8.6 min |
| Linear extrapolation | 82 | 0 | 38.6 min* |
| Payload model, no door logic | 4 | 0 | 6.6 min |
| **Payload model, door-aware** | **0** | **0** | 6.1 min |

*Linear extrapolation raises alarms from sensor noise, so its long lead time is not a real advantage.

Definitions are fixed in `python/evaluate_alarms.py`. The air threshold warns
earlier only because air temperature changes before the payload does, so lead
time must be read together with false alarms.

### Estimator error when the time constant is wrong (true tau = 1800 s)

| tau in model (s) | Mean abs error (C) | RMSE (C) | Max error (C) |
|---|---|---|---|
| 900 | 0.888 | 1.562 | 5.358 |
| 1350 | 0.407 | 0.712 | 2.391 |
| **1800** | **0.040** | **0.050** | **0.187** |
| 2250 | 0.340 | 0.599 | 1.983 |
| 2700 | 0.613 | 1.101 | 3.437 |

## Limitations (please read)
- All results above come from synthetic data. They test the code and are not experimental results.
- The simulator uses the same type of model as the estimator, so it favours our method.
- tau = 1800 s is a placeholder until a real step test is done.
- The door-aware result depends on the hold times we chose (180 s hold, 120 s open limit) and must be confirmed with real data.
- Dummy payload only. Not a certified device, and no claim about vaccine potency or safety.