# Out-of-sample read: volatility forecasts (RESULT_VOL.json)

Commit 6180400236ba472cd6e972c3d70627748e0b403d; lock READ_VOL.lock. Primary target: close-to-close residual variance.

## Primary

```
{
 "test": "stocks H=22, C1 vs S0, one-sided panel DM, close-to-close target",
 "p": 0.5489195646304044,
 "alpha": 0.002272727272727273,
 "gain": -0.0008903431334664913,
 "t": -0.12293209437178972,
 "realised_over_forecast_C1": 0.9967564267047289,
 "stop_hit_C1": 0.03600070219582486,
 "theory": 0.033652525779463906,
 "upper_90_gain": 0.01102260880798977,
 "one_percent_of_S0": 0.0024130030036674296,
 "verdict": "inconclusive",
 "precision_estimate": true
}
```

## Equal-weight combination C1 / fund rule S0, QLIKE ratio on the primary target

| Class | H1 | H5 | H22 | H55 |
|---|---|---|---|---|
| stock | 0.990 | 0.996 | 1.004 | 1.045 |
| etf | 0.939 | 0.829 | 0.947 | 1.267 |
| index | 0.957 | 0.847 | 0.910 | 1.055 |
| crypto | 0.955 | 0.902 | 0.884 | 0.966 |
