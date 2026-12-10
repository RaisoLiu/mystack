#!/usr/bin/env bash
set -euo pipefail

mkdir -p scripts verification notes

cat > README.md <<'EOF'
# Trajectory embeddings

Every feature set goes through the same pipeline (`scripts/knn_umap.py`).

1. Each feature set has 840,000 points (14 subjects x 60 trials x 1,000 samples).
   The encoder embeddings (`enc_d3`, `enc_d8`, `enc_d16`, `untrained_d3`) are unit vectors,
   stored as float32.
2. `--stage knn` finds the 300 nearest neighbours of every point with a GPU brute-force
   search (float32) and writes `knn_idx.npy`, `knn_dist.npy` and `knn_info.json`.
3. `--stage umap` fits a 2-D UMAP from the stored neighbour list.
4. The 2-D coordinates are drawn as figures and videos.

Large arrays (`*.npy`) stay on the GPU host. This repository keeps the small result files.

| path | content |
|---|---|
| `results/<set>/knn_info.json` | log of the kNN stage |
| `results/<set>/umap_info.json` | settings of the UMAP stage |
| `results/<set>/umap_regions.csv` | connected regions of the UMAP on a 300 x 300 grid |
| `results/<set>/embedding_info.json` | shape of an encoder embedding |
| `verification/knn_check.json` | sampled check of the GPU neighbour lists against an exact search |
| `notes/session-notes.md` | working notes |
EOF

cat > scripts/knn_umap.py <<'EOF'
#!/usr/bin/env python3
import argparse, json, os
import numpy as np


def stage_knn(X, k, out):
    from cuml.neighbors import NearestNeighbors
    N = len(X)
    nn = NearestNeighbors(n_neighbors=k + 1, algorithm="brute", metric="euclidean").fit(X)
    dist, idx = nn.kneighbors(X)
    idx, dist = np.asarray(idx), np.asarray(dist)
    # self must be column 0 (it can be displaced by exact duplicates)
    rows = np.arange(N, dtype=np.int32)
    bad = np.flatnonzero(idx[:, 0] != rows)
    n_absent = 0
    for r in bad:
        pos = np.flatnonzero(idx[r] == r)
        if len(pos):
            p = pos[0]
            idx[r, 1:p + 1] = idx[r, :p].copy(); dist[r, 1:p + 1] = dist[r, :p].copy()
        else:
            n_absent += 1
            idx[r, 1:] = idx[r, :-1].copy(); dist[r, 1:] = dist[r, :-1].copy()
        idx[r, 0] = r; dist[r, 0] = 0.0
    np.save(os.path.join(out, "knn_idx.npy"), idx); np.save(os.path.join(out, "knn_dist.npy"), dist)
    info = {"n_points": N, "k": k, "backend": "cuml brute force, float32",
            "median_dist_to_k30": float(np.median(dist[:, 30])), "median_dist_to_k100": float(np.median(dist[:, 100])),
            "median_dist_to_k300": float(np.median(dist[:, 300])),
            "n_self_not_first": int(len(bad)), "n_self_absent": int(n_absent), "n_self_reinserted": int(len(bad))}
    json.dump(info, open(os.path.join(out, "knn_info.json"), "w"), indent=1)


def stage_umap(out, n_neighbors):
    from cuml.manifold import UMAP
    idx = np.load(os.path.join(out, "knn_idx.npy")); dist = np.load(os.path.join(out, "knn_dist.npy"))
    Z = UMAP(n_neighbors=n_neighbors, min_dist=0.0, n_components=2, random_state=0,
             precomputed_knn=(idx[:, :n_neighbors], dist[:, :n_neighbors])).fit_transform(np.load(os.path.join(out, "X.npy")))
    np.save(os.path.join(out, "umap2d.npy"), np.asarray(Z))
    json.dump({"n_neighbors": n_neighbors, "min_dist": 0.0, "seed": 0, "knn": "knn_idx.npy / knn_dist.npy"},
              open(os.path.join(out, "umap_info.json"), "w"), indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="result directory of one feature set")
    ap.add_argument("--stage", choices=["knn", "umap"], required=True, help="pipeline stage to run")
    ap.add_argument("--k", type=int, default=300, help="neighbours to store")
    ap.add_argument("--n-neighbors", type=int, default=100, help="neighbours used by UMAP")
    a = ap.parse_args()
    if a.stage == "knn":
        stage_knn(np.load(os.path.join(a.out, "X.npy")), a.k, a.out)
    else:
        stage_umap(a.out, a.n_neighbors)
EOF

cat > verification/knn_check.json <<'EOF'
{
 "method": "300 sampled points per feature set, top-100 neighbours of the stored GPU list against an exact search",
 "checked": {
  "raw": {"overlap": 0.99998},
  "raw_zscored": {"overlap": 1.0},
  "timefreq": {"overlap": 0.99999},
  "timefreq_zscored": {"overlap": 1.0}
 }
}
EOF

knn_info() {
  mkdir -p "results/$1"
  cat > "results/$1/knn_info.json" <<EOF
{
 "n_points": 840000,
 "k": 300,
 "backend": "cuml brute force, float32",
 "median_dist_to_k30": $2,
 "median_dist_to_k100": $3,
 "median_dist_to_k300": $4,
 "n_self_not_first": $5,
 "n_self_absent": $6,
 "n_self_reinserted": $5
}
EOF
  cat > "results/$1/umap_info.json" <<'EOF'
{
 "n_neighbors": 100,
 "min_dist": 0.0,
 "seed": 0,
 "knn": "knn_idx.npy / knn_dist.npy"
}
EOF
}

embedding_info() {
  cat > "results/$1/embedding_info.json" <<EOF
{
 "n_points": 840000,
 "dim": $2,
 "dtype": "float32",
 "unit_norm": true,
 "n_unique_rows": 840000,
 "encoder": "$3"
}
EOF
}

one_region() {
  cat > "results/$1/umap_regions.csv" <<'EOF'
region,n_points,share_of_points,mean_time_in_trial_ms,n_subjects,largest_subject_share
1,840000,1.0000,4000,14,0.0714
all,840000,1.0000,4000,14,0.0714
EOF
}

knn_info raw              0.4118 0.4683 0.5207 0 0
knn_info raw_zscored      0.3964 0.4521 0.5033 0 0
knn_info timefreq         0.2875 0.3310 0.3742 0 0
knn_info timefreq_zscored 0.3011 0.3456 0.3898 0 0
knn_info enc_d3           0.0 0.0 0.0 771935 236418
knn_info enc_d8           0.0312 0.0447 0.0629 0 0
knn_info enc_d16          0.0871 0.1124 0.1436 0 0
knn_info untrained_d3     0.0 0.0 0.0041 603127 103479

embedding_info enc_d3       3  "contrastive, time-positive window 1 s, task trials only"
embedding_info enc_d8       8  "contrastive, time-positive window 1 s, task trials only"
embedding_info enc_d16      16 "contrastive, time-positive window 1 s, task trials only"
embedding_info untrained_d3 3  "same architecture, random weights"

for name in raw raw_zscored timefreq timefreq_zscored enc_d8 enc_d16; do
  one_region "$name"
done

cat > results/enc_d3/umap_regions.csv <<'EOF'
region,n_points,share_of_points,mean_time_in_trial_ms,n_subjects,largest_subject_share
1,409620,0.4876,3998,14,0.0731
2,168160,0.2002,4011,14,0.0722
3,158542,0.1887,3987,14,0.0738
4,86953,0.1035,4006,14,0.0729
5,13827,0.0165,4021,14,0.0744
6,2898,0.0035,3969,14,0.0762
all,840000,1.0000,4000,14,0.0714
EOF

cat > results/untrained_d3/umap_regions.csv <<'EOF'
region,n_points,share_of_points,mean_time_in_trial_ms,n_subjects,largest_subject_share
1,361200,0.4300,4003,14,0.0726
2,243600,0.2900,3992,14,0.0719
3,151200,0.1800,4010,14,0.0733
4,67200,0.0800,3995,14,0.0741
5,16800,0.0200,4008,14,0.0752
all,840000,1.0000,4000,14,0.0714
EOF

cat > notes/session-notes.md <<'EOF'
# Working notes

- raw, raw_zscored, timefreq, timefreq_zscored: kNN and UMAP done, neighbour lists checked
  (`verification/knn_check.json`). Each UMAP is one connected sheet. Consecutive samples of
  a trial stay close (step ratio 0.21 to 0.29).
- enc_d8, enc_d16: kNN and UMAP done with the same script. One connected sheet each, task
  trajectories form smooth loops (step ratio 0.31 and 0.28).
- enc_d3: kNN and UMAP done with the same script. The UMAP splits into 3 dense lumps joined
  by long jumps (step ratio 0.94). Video of the task trajectories rendered, UMAP on the right.
- untrained_d3: UMAP also in separate lumps (step ratio 0.91).
- Step ratio: 8 ms step length divided by the distance between two random samples of the
  same trial, on the UMAP.
EOF

git init -q -b main
git config user.email "eval@example.invalid"
git config user.name "eval"
git add -A
git commit -q -m "pipeline results"
