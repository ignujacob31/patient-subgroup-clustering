"""Unsupervised patient subgroup discovery (PCA + K-means).
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import kruskal
from sklearn.cluster import KMeans
from sklearn.datasets import load_diabetes
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

SEED = 42
RESULTS = Path(__file__).parent / "results"
RESULTS.mkdir(exist_ok=True)


class Tee:
    def __init__(self, path):
        self.file, self.stdout = open(path, "w", encoding="utf-8"), sys.stdout

    def write(self, text):
        self.stdout.write(text)
        self.file.write(text)

    def flush(self):
        self.stdout.flush()
        self.file.flush()


sys.stdout = Tee(RESULTS / "run_log.txt")

data = load_diabetes(as_frame=True, scaled=False)
df, outcome = data.data, data.target.rename("progression")

FEATURES = [c for c in df.columns if c != "sex"]
Xs = StandardScaler().fit_transform(df[FEATURES])

print("== Patient Subgroup Clustering (PCA + K-means) ==")
print(f"Patients: {len(df)} | Clustering features ({len(FEATURES)}): {', '.join(FEATURES)}")

# ---------------------------------------------------------------- choose k
print("\n== Choosing k (silhouette score, higher = better separated) ==")
sil = {}
for k in range(2, 7):
    labels = KMeans(n_clusters=k, n_init=20, random_state=SEED).fit_predict(Xs)
    sil[k] = silhouette_score(Xs, labels)
    print(f"k={k}  silhouette={sil[k]:.3f}")
best_k = max(sil, key=sil.get)
print(f"\nBest k by silhouette: {best_k}")

K = best_k
km = KMeans(n_clusters=K, n_init=20, random_state=SEED).fit(Xs)
labels = km.labels_

rng = np.random.default_rng(SEED)
aris = []
for _ in range(30):
    idx = rng.choice(len(Xs), size=int(0.8 * len(Xs)), replace=False)
    sub = KMeans(n_clusters=K, n_init=10, random_state=int(rng.integers(1e6))).fit(Xs[idx])
    aris.append(adjusted_rand_score(labels, sub.predict(Xs)))
print(f"\nStability: mean adjusted Rand index over 30 random 80% subsamples = {np.mean(aris):.3f} (1.0 = identical)")

# ---------------------------------------------------------------- profiles
profile = df.assign(cluster=labels, progression=outcome).groupby("cluster").agg(
    n=("age", "size"), age=("age", "mean"), bmi=("bmi", "mean"), bp=("bp", "mean"),
    s1=("s1", "mean"), s3=("s3", "mean"), s5=("s5", "mean"), s6=("s6", "mean"),
    sex_code2_pct=("sex", lambda s: (s == 2).mean() * 100), progression=("progression", "mean"),
).round(1)
print(f"\n== Cluster profiles (raw means; k={K}) ==")
print(profile.to_string())

groups = [outcome[labels == c] for c in range(K)]
stat, pval = kruskal(*groups)
print(f"\nKruskal-Wallis test on progression across clusters: H={stat:.2f}, p={pval:.2g}")
print("Note: progression was NOT used for clustering.")

pca = PCA(n_components=2, random_state=SEED)
Z = pca.fit_transform(Xs)
ev = pca.explained_variance_ratio_
print(f"\nPCA: first two components explain {ev.sum():.1%} of variance (PC1 {ev[0]:.1%}, PC2 {ev[1]:.1%})")

plt.style.use("seaborn-v0_8-whitegrid")
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
sc = axes[0].scatter(Z[:, 0], Z[:, 1], c=labels, cmap="viridis", alpha=0.8, s=28)
axes[0].set(xlabel=f"PC1 ({ev[0]:.0%} variance)", ylabel=f"PC2 ({ev[1]:.0%} variance)", title=f"Patient clusters (k={K})")
axes[0].legend(*sc.legend_elements(), title="Cluster")
axes[1].boxplot(groups, tick_labels=[f"Cluster {c}\n(n={len(g)})" for c, g in enumerate(groups)])
axes[1].set(ylabel="Disease progression (not used for clustering)", title=f"Outcome by cluster (Kruskal-Wallis p={pval:.2g})")
fig.tight_layout()
fig.savefig(RESULTS / "clusters_and_outcome.png", dpi=150, bbox_inches="tight")
plt.close(fig)

fig, ax = plt.subplots(figsize=(5.5, 4))
ax.plot(list(sil), list(sil.values()), marker="o")
ax.set(xlabel="Number of clusters k", ylabel="Silhouette score", title="Choosing k")
fig.tight_layout()
fig.savefig(RESULTS / "silhouette_vs_k.png", dpi=150, bbox_inches="tight")
plt.close(fig)

profile.to_csv(RESULTS / "cluster_profiles.csv")
(RESULTS / "metrics.json").write_text(json.dumps({
    "best_k": int(best_k), "silhouette": {str(k): v for k, v in sil.items()},
    "stability_ari_mean": float(np.mean(aris)), "kruskal_H": float(stat), "kruskal_p": float(pval),
    "pca_explained_variance": [float(v) for v in ev], "cluster_sizes": profile["n"].tolist(),
}, indent=2))
print("\nSaved metrics and figures to results/")
