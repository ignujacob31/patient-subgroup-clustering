# Patient Subgroup Clustering (PCA + K-means)

Unsupervised discovery of patient subgroups from baseline measurements, followed by a check of whether the
discovered groups differ in a clinical outcome that was **never given to the algorithm**.

> Educational project on a public dataset. Descriptive analysis only; not a clinical tool.

## Execution result

![Terminal output](results/terminal_output.png)

*(Image rendered from the real `results/run_log.txt` produced by `python main.py`.)*

## Dataset

scikit-learn's diabetes dataset: 442 patients; age, sex, BMI, blood pressure and six serum measurements (original units).
Clustering uses the 9 continuous variables (binary `sex` is excluded because it would dominate Euclidean distance after
scaling). Disease progression after one year is held out and used only for interpretation.

## Method

1. Standardise features -> K-means for k = 2..6, choose k by **silhouette score**
2. Check **stability**: re-cluster 30 random 80% subsamples and compare with the full-data clusters (adjusted Rand index)
3. Profile each cluster with raw means, then test whether outcome differs across clusters (Kruskal-Wallis)
4. PCA to 2D for visualisation

## Results

Silhouette by k: k=2: 0.254, k=3: 0.196, k=4: 0.151, k=5: 0.147, k=6: 0.146 -> **k = 2**.
Stability (mean ARI over 30 subsamples): **0.966**. PCA's first two components explain
59% of variance.

| Cluster | Patients | Mean age | Mean BMI | Mean BP | Mean s1 (total cholesterol) | Mean s3 (HDL) | Mean progression |
|---|---|---|---|---|---|---|---|
| 0 | 232 | 53.1 | 28.5 | 100.4 | 206.7 | 43.2 | 188.5 |
| 1 | 210 | 43.4 | 24.0 | 88.3 | 169.7 | 57.1 | 112.0 |

Kruskal-Wallis on progression across clusters: H = 110.9, p = 6.1e-26.

![Clusters and outcome](results/clusters_and_outcome.png)
![Silhouette vs k](results/silhouette_vs_k.png)

## Takeaways and honest caveats

- The algorithm found one subgroup that is **older, higher BMI, higher blood pressure, higher cholesterol and lower HDL**, and
  those patients have a much higher average progression (about 189 vs 112) even though outcome was never used.
- The clusters are **stable** (ARI 0.97) but only **weakly separated** (silhouette 0.25). The data
  looks more like a continuum than two distinct disease types, so treat the split as a convenient grouping.
- The p-value is tiny, but this is not surprising: the clustering variables (BMI, BP, lipids) are the same ones that predict
  progression. The result is **associational and descriptive**, not causal.
- Dataset documentation does not state which `sex` code is female or male, so the table reports "sex code 2 share" in
  `results/cluster_profiles.csv` rather than guessing.

## Run it

```bash
pip install -r requirements.txt
python main.py
python scripts/render_terminal.py "python main.py"
```

## Project structure

```
main.py                    # whole pipeline
scripts/render_terminal.py # turns run_log.txt into terminal_output.png
results/                   # run_log.txt, metrics.json, cluster_profiles.csv, figures, terminal screenshot
```

MIT License.
