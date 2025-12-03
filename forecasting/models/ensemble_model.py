# forecasting/models/ensemble_model.py

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

import numpy as np
import pandas as pd

from .arima_model import forecast_arima
from .prophet_model import forecast_with_prophet
from .lstm_model import forecast_with_lstm
from .transformer_model import forecast_with_transformer


@dataclass
class EnsembleResult:
    horizon_months: int
    mean_forecast: float
    std_forecast: float
    confidence: float          # 0–1
    emergence_score: float     # >1 = rising fast, <1 = flat/declining
    velocity: float            # slope of last 6 months


def _compute_confidence(preds: List[float]) -> float:
    if not preds:
        return 0.0
    std = float(np.std(preds))
    # Heuristic: lower variance => higher confidence
    return float(np.exp(-std / (np.mean(preds) + 1e-6)))


def _compute_velocity(series: pd.Series) -> float:
    """Simple linear slope on the last few points as a 'velocity' proxy."""
    s = series.dropna()
    if len(s) < 3:
        return 0.0
    y = s.values.astype("float32")
    x = np.arange(len(y))
    # least squares slope
    slope, _ = np.polyfit(x, y, 1)
    return float(slope)


def ensemble_forecast(
    series: pd.Series,
    horizon_months: int,
) -> EnsembleResult:
    """
    Run ARIMA, Prophet, LSTM, Transformer and ensemble their forecasts.
    We only use the *last* step (horizon_months-th month ahead) for now.
    """
    preds_last: List[float] = []

    arima_preds = forecast_arima(series, horizon_months)
    preds_last.append(arima_preds[-1])

    prophet_preds = forecast_with_prophet(series, horizon_months)
    preds_last.append(prophet_preds[-1])

    lstm_preds = forecast_with_lstm(series, horizon_months)
    preds_last.append(lstm_preds[-1])

    transformer_preds = forecast_with_transformer(series, horizon_months)
    preds_last.append(transformer_preds[-1])

    mean_forecast = float(np.mean(preds_last))
    std_forecast = float(np.std(preds_last))
    confidence = _compute_confidence(preds_last)

    velocity = _compute_velocity(series)
    # Emergence score: how big the ensemble forecast is relative to recent mean
    recent_mean = float(series.tail(6).mean()) if len(series) else 0.0
    emergence_score = (
        mean_forecast / (recent_mean + 1e-6) if recent_mean > 0 else 1.0
    )

    return EnsembleResult(
        horizon_months=horizon_months,
        mean_forecast=mean_forecast,
        std_forecast=std_forecast,
        confidence=confidence,
        emergence_score=emergence_score,
        velocity=velocity,
    )
