"""Segmentação de clientes por recência, frequência e valor (RFM) com k-means."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

N_SEGMENTS = 4

SEGMENT_INFO = {
    "Campeões": (
        "Compram com frequência, há pouco tempo e gastam mais.",
        "Programa de fidelização, acesso antecipado a lançamentos.",
    ),
    "Leais": (
        "Compram com regularidade, com valor médio.",
        "Recomendações de produtos complementares para subir o ticket.",
    ),
    "Ocasionais": (
        "Poucas compras, mas recentes. Muitos são clientes novos.",
        "Incentivo à segunda compra nas primeiras semanas.",
    ),
    "Inativos": (
        "Não compram há muito tempo.",
        "Campanha de reativação; se não responderem, retirar das campanhas pagas.",
    ),
}
SEGMENT_ORDER = list(SEGMENT_INFO)


def rfm_matrix(rfm: pd.DataFrame) -> np.ndarray:
    raw = np.column_stack(
        [
            np.log1p(rfm["recency_days"].to_numpy(dtype=float)),
            np.log1p(rfm["frequency"].to_numpy(dtype=float)),
            np.log1p(rfm["monetary"].to_numpy(dtype=float)),
        ]
    )
    return StandardScaler().fit_transform(raw)


def name_clusters(rfm: pd.DataFrame, labels: np.ndarray) -> dict[int, str]:
    """Dá nome aos clusters a partir do perfil de cada um, não da ordem do k-means."""
    profile = (
        rfm.assign(cluster=labels)
        .groupby("cluster")[["recency_days", "frequency", "monetary"]]
        .median()
    )
    remaining = list(profile.index)
    names: dict[int, str] = {}

    value = (
        profile["frequency"].rank() + profile["monetary"].rank() - profile["recency_days"].rank()
    )
    champions = int(value.idxmax())
    names[champions] = "Campeões"
    remaining.remove(champions)

    inactive = int(profile.loc[remaining, "recency_days"].idxmax())
    names[inactive] = "Inativos"
    remaining.remove(inactive)

    loyal = int(profile.loc[remaining, "frequency"].idxmax())
    names[loyal] = "Leais"
    remaining.remove(loyal)
    for c in remaining:
        names[int(c)] = "Ocasionais"
    return names


@dataclass
class SegmentationResult:
    customers: pd.DataFrame
    profile: pd.DataFrame
    k_scores: pd.DataFrame


def run(rfm: pd.DataFrame, seed: int = 0) -> SegmentationResult:
    X = rfm_matrix(rfm)
    rng = np.random.default_rng(seed)
    sample = rng.choice(len(X), size=min(4000, len(X)), replace=False)

    scores = []
    for k in range(2, 8):
        km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(X)
        scores.append(
            {
                "k": k,
                "inertia": float(km.inertia_),
                "silhouette": float(silhouette_score(X[sample], km.labels_[sample])),
            }
        )

    km = KMeans(n_clusters=N_SEGMENTS, n_init=10, random_state=seed).fit(X)
    names = name_clusters(rfm, km.labels_)
    customers = rfm[["customer_id", "recency_days", "frequency", "monetary"]].copy()
    customers["segment"] = [names[int(c)] for c in km.labels_]

    total_rev = customers["monetary"].sum()
    profile = (
        customers.groupby("segment")
        .agg(
            customers=("customer_id", "size"),
            median_recency_days=("recency_days", "median"),
            median_frequency=("frequency", "median"),
            avg_monetary=("monetary", "mean"),
            revenue=("monetary", "sum"),
        )
        .reindex(SEGMENT_ORDER)
        .dropna(subset=["customers"])
        .reset_index()
    )
    profile["customer_share"] = profile["customers"] / profile["customers"].sum()
    profile["revenue_share"] = profile["revenue"] / total_rev
    profile["description"] = profile["segment"].map(lambda s: SEGMENT_INFO[s][0])
    profile["action"] = profile["segment"].map(lambda s: SEGMENT_INFO[s][1])
    return SegmentationResult(customers, profile, pd.DataFrame(scores))
