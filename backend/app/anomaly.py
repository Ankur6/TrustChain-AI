from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest


class SyntheticBaselineAnomalyDetector:
    """Isolation Forest trained on generated *normal-like demo events*.

    This is a hackathon prototype baseline, not a production security model.
    Its output is a relative anomaly index (0-100), never a probability.
    Replace the synthetic baseline with a documented, authorized dataset before
    making real-world claims.
    """

    feature_names = (
        "login_hour",
        "failed_logins_24h",
        "geo_distance_km",
        "device_trust_score",
        "network_anomaly_score",
    )

    def __init__(self, random_state: int = 42) -> None:
        rng = np.random.default_rng(random_state)
        count = 2500
        normal_events = np.column_stack(
            [
                np.clip(rng.normal(9.5, 2.1, count), 0, 23),
                np.clip(rng.poisson(0.18, count), 0, 4),
                np.clip(rng.lognormal(1.3, 1.0, count), 0, 120),
                np.clip(rng.normal(0.94, 0.055, count), 0.65, 1.0),
                np.clip(rng.beta(1.2, 16, count), 0, 0.55),
            ]
        )
        self.model = IsolationForest(
            n_estimators=160,
            contamination=0.04,
            random_state=random_state,
            n_jobs=-1,
        )
        self.model.fit(normal_events)
        self._reference_scores = self.model.score_samples(normal_events)
        self._low_reference = float(np.quantile(self._reference_scores, 0.005))
        self._normal_cutoff = float(np.quantile(self._reference_scores, 0.05))
        self.status = "ready (synthetic demo baseline)"

    def score(self, features: dict[str, float]) -> float:
        row = np.array([[features[name] for name in self.feature_names]], dtype=float)
        raw_score = float(self.model.score_samples(row)[0])

        # Scores below the lower-tail reference cutoff map toward 100.
        # Scores in the central/normal reference range map to 0.
        span = max(self._normal_cutoff - self._low_reference, 1e-9)
        relative_anomaly = ((self._normal_cutoff - raw_score) / span) * 100
        return round(float(np.clip(relative_anomaly, 0, 100)), 1)
