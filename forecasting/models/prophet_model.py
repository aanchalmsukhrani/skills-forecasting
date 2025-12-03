# forecasting/models/prophet_model.py

from __future__ import annotations

from typing import List

import numpy as np
import pandas as pd

try:
    from prophet import Prophet  # `pip install prophet`
    HAVE_PROPHET = True
except ImportError:
    HAVE_PROPHET = False


def _fallback_forecast(series: pd.Series, horizon_months: int) -> List[float]:
    """Simple fallback when Prophet is not installed."""
    series = series.dropna()
    if len(series) == 0:
        return [0.0] * horizon_months
    mean_val = float(series.mean())
    return [mean_val] * horizon_months


def forecast_with_prophet(
    series: pd.Series,
    horizon_months: int = 12,
) -> List[float]:
    """
    Prophet forecast on monthly demand.
    Expects a datetime index and a numeric series.
    """
    if not HAVE_PROPHET:
        return _fallback_forecast(series, horizon_months)

    series = series.dropna()
    if len(series) < 6:
        return _fallback_forecast(series, horizon_months)

    df = pd.DataFrame({"ds": series.index, "y": series.values})
    model = Prophet(growth="linear", weekly_seasonality=False, daily_seasonality=False)
    model.fit(df)

    future = model.make_future_dataframe(periods=horizon_months, freq="MS")
    forecast = model.predict(future)
    tail = forecast.tail(horizon_months)

    return [float(v) for v in tail["yhat"].values]
