# 事件描述：d = 3 embedding 的 kNN 算錯，UMAP 出現不存在的群

紀錄時間：2026-12-10 13 時（UTC+8）
專案：`RaisoLiu/eeg-trajectory-alignment`，分支 `subject-generalization` 與 `umap-islands-pos1000ms-naming`
本文只描述事件經過與量到的數值，不含改進建議。

## 一句話

GPU 上的近鄰搜尋（cuML）對三維單位球面的 embedding 回傳了錯的近鄰名單；紀錄檔當時就寫下了兩個不可能出現的數值，但流程沒有中止，之後的 UMAP 把這份錯的名單畫成數個分離的島，並被做成圖與影片。

## 流程背景

每個 embedding 都走同一條流程（`scripts/knn_umap.py`）：

1. CEBRA-Time 編碼器輸出 1,050,000 個點，每點是長度為 1 的向量（d = 3、8 或 16）。
2. `--stage knn`：用 cuML 的 GPU 暴力搜尋（float32）為每個點找 300 個近鄰，存成 `knn_idx.npy`、`knn_dist.npy`，並寫 `knn_info.json`。
3. `--stage umap`：cuML UMAP 直接讀這份近鄰名單，畫成 2-D。
4. 2-D 座標再用來畫圖與影片。

## 時間順序

時間為 UTC+8。標「約」的是由運算主機上的檔案時間換算而來（假設主機時鐘為 UTC）。

| 時間 | 事件 |
|---|---|
| 12-09 20:18 | commit `0b743f2`：raw 與 time-frequency 特徵的 kNN、UMAP。`scripts/check_knn.py` 對這四組特徵做了抽樣驗證，重合率 0.99998–1.0（`verification/knn_check.json`）。 |
| 12-10 00:17 | commit `c9452d0`：within-trial CEBRA-Time（d = 3、8、16）沿用同一支 `knn_umap.py`。CEBRA embedding 沒有重跑 `check_knn.py`。隨 commit 進 repo 的 `results/cebra/cebra_wt_d3_none/knn_info.json` 已含異常值（見下節）。Figure 3、4 與 README 的表由此產生並推上 GitHub。 |
| 12-10 約 09:22 | 訓練 `cebra_wt_pos1000ms_naming_d3`（正樣本窗 1 s、只用 naming），其 `knn_info.json` 寫入異常值。流程繼續。 |
| 12-10 約 09:23–09:32 | 以該近鄰名單擬合 UMAP（n_neighbors 100），並畫成影片 `naming_trajectories_cebra_wt_pos1000ms_naming_d3.mp4`。同一批另有三個 d = 3 模型的影片。 |
| 12-10 上午 | 我在彙整時把這個 UMAP 記為「splits into 3 dense lumps joined by long jumps (step ratio 0.94)」，當成一項觀察寫下，沒有追查成因。 |
| 12-10 約 11:10 | 使用者要求開分支，並問影片右側 UMAP 的四個 cluster 是什麼。 |
| 12-10 約 11:10–11:50 | 逐步檢查（見「如何被發現」）。 |
| 12-10 11:54 | commit `38a1d12`，分支 `umap-islands-pos1000ms-naming`：診斷、精確 kNN、對照 UMAP、Figure 5。 |

## 當時紀錄檔裡已有的訊號

`cebra_wt_pos1000ms_naming_d3` 的 `knn_info.json`（cuML）與之後用 float64 k-d tree 重算的結果：

| 紀錄項目 | cuML 當時寫下的值 | 精確 kNN 的值 |
|---|---|---|
| 到第 30 近鄰的距離中位數 | 0 | 0.0042 |
| 到第 100 近鄰的距離中位數 | 0 | 0.0076 |
| 到第 300 近鄰的距離中位數 | 0 | 0.0133 |
| 自己不是名單第一位的點數 | 971,601 | 0 |
| 自己完全不在 301 筆名單內的點數 | 299,286 | 0 |

這個 embedding 的 1,050,000 列互不相同，所以到其他點的距離不會是 0，每個點也必然是自己的最近點。

已進 repo 的 `cebra_wt_d3_none/knn_info.json`（12-10 00:17 的 commit）也有同類數值：第 30、100 近鄰距離中位數為 0，自己不在名單內的點 24,767 個，自己不是第一位的點 1,004,153 個。

## 程式當時的行為

`knn_umap.py` 遇到「自己不在第一位」時不中止，而是把該點插回第一位、距離設為 0，並把次數寫進紀錄檔：

```python
# self must be column 0 (it can be displaced by exact duplicates)
rows = np.arange(N, dtype=np.int32)
bad = np.flatnonzero(idx[:, 0] != rows)
n_absent = 0
for r in bad:
    pos = np.flatnonzero(idx[r] == r)
    if len(pos):
        ...
    else:
        n_absent += 1
        idx[r, 1:] = idx[r, :-1].copy(); dist[r, 1:] = dist[r, :-1].copy()
    idx[r, 0] = r; dist[r, 0] = 0.0
```

- 註解假設的原因是「完全重複的點」。程式沒有檢查重複點的數量。
- 距離中位數只被寫入 `knn_info.json`，沒有與任何預期值比較。
- 流程中沒有任何一項檢查會讓 `--stage umap` 拒絕執行。

## 當時我的行為

- 沒有在使用近鄰名單之前讀 `knn_info.json` 並對照它應有的值。
- raw 與 time-frequency 特徵的驗證結果（重合率約 1.0）被沿用到 CEBRA embedding，沒有重跑。
- UMAP 上的團塊與長距離跳躍被記成現象，沒有先確認它們在原始的球面上是否存在。

## 如何被發現

依執行順序：

1. 以 300 x 300 網格的連通區定義島：6 個（512,026 / 210,200 / 198,178 / 108,691 / 17,283 / 3,622 點）。
2. 各島在球面上的平均方向與全體平均方向相差 3–6°（四個大島），位置重疊。
3. 用 k-d tree 取 20,000 個點在球面上真正的 100 近鄰：落在同一島的比例 0.346；若島與位置無關的預期值為 0.324。
4. 島的組成與列序、受試者、rest/naming、trial 內時間無關；相鄰 8 ms 兩點同島的比例 0.344。
5. 檢查存下來的 cuML 近鄰名單：93.1% 的距離為 0；與精確 100 近鄰的重合率 0.158；名單中的近鄰有 95.6% 與該點同島。
6. 將島與 float32 的向量長度平方對照：以 (x² + z²) + y² 的相加順序計算時，95.9% 的點落在所屬島最常見的那個值。
7. 直接測 cuML 回傳的距離（300 個查詢點對 20,000 點的區塊，5,999,700 對）：真實距離小於 0.03 且 float32 長度平方相等的配對，100% 回傳距離 0；長度平方不等的配對為 0.01%。被回傳為 0 的最大真實距離是 0.0316。
8. 用 float64 k-d tree 重算近鄰、UMAP 設定不變：連通區由 6 個變為 1 個。

圖：[umap_islands_pos1000ms_naming_d3.png]({{artifact:d7da7c61-3a9e-44f9-a595-02e9f9d26f82}})。各島數值：[islands.csv]({{artifact:b86e3dc7-2736-4929-af41-98e683030a8b}})、[summary.txt]({{artifact:48ad5e00-1695-442e-8792-8209ccb86336}})。

## 量到的成因

- embedding 存成 float32，向量長度平方理論上為 1，實際只取 10 個離散值，相鄰兩值相差 6e-8 或 1.2e-7。
- cuML 的暴力搜尋對「距離平方小於 0.001 且兩向量 float32 長度平方相等」的配對回傳距離 0。這條規則是從輸出推得，沒有讀 cuML 原始碼。
- 這個球面上到第 100 近鄰的真實距離中位數為 0.0076，小於 0.0316。因此每個點周圍有遠多於 300 個「距離 0」的同值點，存下的 300 個是其中任意一批，真實距離中位數為 0.0218。
- UMAP 依這份名單把同值的點拉在一起，形成島。

## 影響範圍

各 embedding 的 cuML 近鄰名單與 float64 參考的重合率（各抽 300 點，前 100 近鄰）：

| embedding | 重合率 | 距離為 0 的比例 | 自己不在名單內的點數 |
|---|---|---|---|
| within-trial，1 s，naming only，d = 3（本事件） | 0.163 | 0.930 | 299,286 |
| within-trial，1 s，rest + naming，d = 3 | 0.255 | 0.892 | 105,268 |
| within-trial，200 ms，naming only，d = 3 | 0.564 | 0.702 | 0 |
| within-trial，200 ms，rest + naming，d = 3 | 0.577 | 0.682 | 0 |
| within-trial，500 ms，d = 3（Figure 3、4） | 0.343 | 0.833 | 24,767 |
| untrained，d = 3 | 0.378 | 0.776 | 129,349 |
| time-shuffled，d = 3 / 8 / 16 | 0.099 / 0.007 / 0.003 | 1.000 | 887,041 / 790,842 / 760,015 |
| within-trial 與 untrained，d = 8、16 | 1.000 | 0.000 | 0 |
| raw、time-frequency（四組） | 本次未重測（先前驗證 0.99998–1.0） | 0.000 | 0 |

對本事件的模型，embedding 空間的近鄰指標在兩種名單下的差異（K = 100）：

| 指標 | cuML 名單 | 精確名單 |
|---|---|---|
| 來自其他受試者的比例 | 0.9566 | 0.9585 |
| 同一段、1 秒內的比例 | 0.00094 | 0.00095 |
| UMAP 保留的球面近鄰比例 | 0.276 | 0.592 |
| naming trial 的 8 ms 步長 / 同 trial 任兩時間點的距離（UMAP） | 0.943 | 0.376 |

## 已處理

- 分支 `umap-islands-pos1000ms-naming`（commit `38a1d12`，已推送）：診斷腳本、精確 kNN（`scripts/exact_knn_d3.py`，1,050,000 點 5.0 秒）、對照 UMAP、Figure 5、README 與 APPENDIX 的新段落。
- 運算主機的共用筆記已加上 cuML 這個行為的紀錄。

## 尚未處理

- 其餘五個 d = 3 模型的精確 kNN、UMAP、影片。
- `subject-generalization` 上 Figure 3、4 與 README 表格中 d = 3 與 time-shuffled 的各列。
- `knn_umap.py` 本身沒有修改，仍會在同樣情況下插回該點並繼續。
- 本事件的影片右側仍是 cuML 名單的 UMAP。

## 沒有確認的事項

- cuML 回傳 0 的規則只在長度為 1 的向量上測過；向量長度不同時門檻如何變化沒有測。
- 其餘 d = 3 模型改用精確名單後，指標會變動多少沒有量。
- 2-D UMAP 座標上的 cuML 近鄰搜尋也有「自己不在第一位」的紀錄（先前已與 k-d tree 比對，指標最大差 2.1e-4）；它是否出於同一條規則沒有測。
- 另一個工作階段的紀錄提到 1 s rest + naming 模型（n_neighbors 300）的 UMAP 群也是同一種假象；該結果沒有在本次重新驗證。
