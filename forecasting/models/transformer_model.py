# forecasting/models/transformer_model.py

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


class SimpleTransformer(nn.Module):
    def __init__(self, d_model=32, nhead=4, num_layers=1):
        super().__init__()
        encoder_layer = nn.TransformerEncoderLayer(d_model=d_model, nhead=nhead, batch_first=True)
        self.encoder = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)
        self.fc_in = nn.Linear(1, d_model)
        self.fc_out = nn.Linear(d_model, 1)

    def forward(self, x):
        x = self.fc_in(x)
        x = self.encoder(x)
        x = self.fc_out(x[:, -1, :])
        return x


def forecast_with_transformer(series: pd.Series, horizon_months: int = 12) -> List[float]:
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

    X_t = torch.from_numpy(X).unsqueeze(-1)
    y_t = torch.from_numpy(y).unsqueeze(-1)

    model = SimpleTransformer()
    criterion = nn.MSELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)

    model.train()
    for _ in range(40):
        optimizer.zero_grad()
        output = model(X_t)
        loss = criterion(output, y_t)
        loss.backward()
        optimizer.step()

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
