# forecasting/models/lstm_model.py

from __future__ import annotations

from typing import List

import numpy as np
import pandas as pd

try:
    import torch
    from torch import nn

    HAVE_TORCH = True
except ImportError:
    HAVE_TORCH = False


def _fallback_forecast(series: pd.Series, horizon_months: int) -> List[float]:
    series = series.dropna()
    last = float(series.iloc[-1]) if len(series) else 0.0
    return [last] * horizon_months


class SimpleLSTM(nn.Module):
    def __init__(self, input_size=1, hidden_size=32, num_layers=1, output_size=1):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True)
        self.fc = nn.Linear(hidden_size, output_size)

    def forward(self, x):
        out, _ = self.lstm(x)
        out = self.fc(out[:, -1, :])
        return out


def forecast_with_lstm(series: pd.Series, horizon_months: int = 12) -> List[float]:
    """
    Tiny LSTM that learns on the last N points of a single time-series.
    For this project, this is more for demonstration than SOTA accuracy.
    """
    if not HAVE_TORCH:
        return _fallback_forecast(series, horizon_months)

    series = series.dropna()
    if len(series) < 12:
        return _fallback_forecast(series, horizon_months)

    data = series.values.astype("float32")
    window = 6
    X, y = [], []
    for i in range(len(data) - window):
        X.append(data[i : i + window])
        y.append(data[i + window])
    X = np.array(X)
    y = np.array(y)

    X_t = torch.from_numpy(X).unsqueeze(-1)  # (batch, seq, 1)
    y_t = torch.from_numpy(y).unsqueeze(-1)

    model = SimpleLSTM()
    criterion = nn.MSELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)

    model.train()
    for _ in range(50):  # small number of epochs for speed
        optimizer.zero_grad()
        output = model(X_t)
        loss = criterion(output, y_t)
        loss.backward()
        optimizer.step()

    # Auto-regressive forecasting
    model.eval()
    history = data[-window:].tolist()
    preds: List[float] = []
    for _ in range(horizon_months):
        inp = torch.tensor(history[-window:], dtype=torch.float32).unsqueeze(0).unsqueeze(-1)
        with torch.no_grad():
            pred = model(inp).item()
        preds.append(float(pred))
        history.append(pred)

    return preds
