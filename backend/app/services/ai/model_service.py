from __future__ import annotations

import pickle
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from sklearn.linear_model import SGDClassifier
from sklearn.preprocessing import StandardScaler

from backend.app.core.config import Settings
from backend.app.schemas.ai import PredictionResponse
from backend.app.services.ai.feature_engineering import FEATURE_COLUMNS


@dataclass
class TradeQualityModelService:
    settings: Settings
    scaler: StandardScaler = field(init=False)
    classifier: SGDClassifier = field(init=False)
    classes_: np.ndarray = field(default_factory=lambda: np.array([0, 1]))
    trained: bool = field(default=False)

    def __post_init__(self) -> None:
        self.scaler = StandardScaler()
        self.classifier = SGDClassifier(loss="log_loss", max_iter=1000, tol=1e-3, random_state=42)
        self._model_path = Path(self.settings.model_dir) / "trade_quality.pkl"
        self._model_path.parent.mkdir(parents=True, exist_ok=True)
        self._load()

    def _load(self) -> None:
        if not self._model_path.exists():
            return
        with self._model_path.open("rb") as handle:
            payload = pickle.load(handle)
        self.scaler = payload["scaler"]
        self.classifier = payload["classifier"]
        self.trained = payload["trained"]

    def _save(self) -> None:
        with self._model_path.open("wb") as handle:
            pickle.dump(
                {"scaler": self.scaler, "classifier": self.classifier, "trained": self.trained},
                handle,
            )

    def _to_matrix(self, feature_dict: dict[str, float]) -> np.ndarray:
        vector = [feature_dict.get(name, 0.0) for name in FEATURE_COLUMNS]
        return np.asarray(vector, dtype=float).reshape(1, -1)

    def predict(self, feature_dict: dict[str, float]) -> PredictionResponse:
        features = self._to_matrix(feature_dict)
        if not self.trained:
            trend_bias = feature_dict.get("trend_bias", 0.0) * 0.55
            pattern_bias = feature_dict.get("pattern_bias", 0.0) * 0.35
            macd_bias = float(np.tanh(feature_dict.get("macd_hist", 0.0) * 3500)) * 0.30
            momentum_bias = float(np.tanh(feature_dict.get("momentum_5", 0.0) * 500)) * 0.20
            volume_bias = max(min(feature_dict.get("volume_ratio", 1.0) - 1.0, 1.0), -1.0) * 0.10
            rsi = feature_dict.get("rsi_14", 50.0)
            if rsi >= 60:
                rsi_bias = 0.15
            elif rsi <= 40:
                rsi_bias = -0.15
            else:
                rsi_bias = (rsi - 50.0) / 100.0

            heuristic_score = float(
                np.tanh(trend_bias + pattern_bias + macd_bias + momentum_bias + volume_bias + rsi_bias)
            )
            heuristic_probability = round((heuristic_score + 1) / 2, 4)
            return PredictionResponse(
                label="approve" if heuristic_probability >= 0.50 else "reject",
                score=round(heuristic_score, 4),
                probability=heuristic_probability,
                confidence=round(abs(heuristic_score), 4),
                model_name="heuristic_bootstrap",
                timestamp=datetime.now(UTC),
            )

        scaled = self.scaler.transform(features)
        probabilities = self.classifier.predict_proba(scaled)[0]
        probability = float(probabilities[1])
        score = float(probability * 2 - 1)
        return PredictionResponse(
            label="approve" if probability >= 0.55 else "reject",
            score=round(score, 4),
            probability=round(probability, 4),
            confidence=round(abs(score), 4),
            model_name="incremental_sgd",
            timestamp=datetime.now(UTC),
        )

    def partial_fit(self, samples: list[dict[str, float]], labels: list[int]) -> None:
        if not samples:
            return
        matrix = np.vstack([self._to_matrix(sample) for sample in samples]).reshape(len(samples), -1)
        self.scaler.partial_fit(matrix)
        scaled = self.scaler.transform(matrix)
        self.classifier.partial_fit(scaled, np.asarray(labels), classes=self.classes_)
        self.trained = True
        self._save()
