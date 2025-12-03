# forecasting/models/arima_model.py

from __future__ import annotations

from typing import List

import numpy as np
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA


def forecast_with_arima(
    series: pd.Series,
    horizon_months: int = 12,
    order: tuple[int, int, int] = (1, 1, 1),
) -> List[float]:
    """
    Fit a simple ARIMA model and forecast `horizon_months` steps ahead.
    - `series` is indexed by datetime and contains demand (counts).
    - If the series is too short, fall back to naive "last value" forecast.
    """
    series = series.dropna()
    if len(series) < 6:
        # Too short for a real ARIMA; just repeat the last known value
        last = float(series.iloc[-1]) if len(series) else 0.0
        return [last] * horizon_months

    try:
        model = ARIMA(series, order=order)
        fitted = model.fit()
        forecast = fitted.forecast(steps=horizon_months)
        return [float(x) for x in forecast]
    except Exception:
        # In case ARIMA fails for some edge case
        last = float(series.iloc[-1]) if len(series) else 0.0
        return [last] * horizon_months


# Backwards-compatible alias used by ensemble_model.py
def forecast_arima(*args, **kwargs):
    return forecast_with_arima(*args, **kwargs)
