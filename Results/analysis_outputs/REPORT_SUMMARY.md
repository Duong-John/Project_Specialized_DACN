# Báo cáo Tổng hợp Phân tích Kết quả Thực nghiệm Toàn cảnh (`REPORT_SUMMARY`)

- **Thời điểm tổng hợp (UTC):** `2026-12-13T03:26:58.201705+00:00`
- **Nguồn dữ liệu thô:** `/extend/Project_Specialized/Results/vidur` & `/extend/Project_Specialized/Dataset/processed`
- **Thư mục hình & bảng:** `/extend/Project_Specialized/Results/analysis_outputs/figures` | `/extend/Project_Specialized/Results/analysis_outputs/tables`

---

## 1. Trạng thái Hoàn thiện các Chặng Thực nghiệm

| Mã Chặng | Mô tả | Trạng thái | Ghi chú |
| :--- | :--- | :---: | :--- |
| `dataset` | Dataset & Proxy Calibration | **✅ DONE** | READY |
| `equivalence` | Chặng 1 — Equivalence & Load Probe | **✅ DONE** | READY |
| `step1` | Bước 1 — 6 Baselines (Full DAG) | **✅ DONE** | READY |
| `step1_5` | Bước 1.5 — Phase A Characterization | **✅ DONE** | READY |
| `step2` | Bước 2 — Full DAG RART Ablation | **✅ DONE** | READY (partial curve k=[1, 4, 5]; missing k=2,3 supplement) |
| `step3` | Bước 3 — Full Adaptive Partial Stress-Test | **✅ DONE** | READY |
| `step4` | Bước 4 — Partial DAG Adaptive RART Ablation | **✅ DONE** | READY (partial curve k=[1, 4, 5]; optional k=2,3 supplement) |
| `step4_1` | Bước 4.1 — 2x2 Factorial (U & ρ_t) | **✅ DONE** | READY |
| `step4_5` | Bước 4.5 — HPC Multi-GPU Scalability | **✅ DONE** | READY |
| `extensions` | Extensions — Pareto (c), Layer-2 Tiny MLP, 70B | **✅ DONE** | READY |

---

## 2. Nền tảng Dữ liệu, Cổng Tương đương & Chi phí Không Cache (`Module 0`)

- **Dataset:** `116` kịch bản, `overlap_count = 0`, Proxy $O(1)$ đạt $R^2 = 0.999966$ (`MAPE = 2.48%`), `react_memoryless` 100% dưới ngưỡng dead-zone `-0.05`: **True**.
- **Equivalence Gate:** `passed = True`, `zero_oracle = True`, cấu hình tải chuẩn `batch_size_cap = 16`, `M_batch = 14.0x`, thời gian chạy 200-wf = `2.621s` (amortized overhead `28.5341 µs/req`).
- **Hình:** `figures/fig0_1_load_calibration_probe.png`, `figures/fig0_2_rq6_uncached_overhead.png`

---

## 3. Bước 1 — 6 Baselines trên `Full DAG` (72 Kịch bản Test)

| Chính sách | Loss L (95% Bootstrap CI) | NormMean | NormP95 | Mean WCT (s) | P95 WCT (s) | Jain Fairness | Overhead (µs/req) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **FIFO** | **2.0000** `[2.000, 2.000]` | 1.0000 | 1.0000 | 73.93 | 126.15 | 0.8720 | 0.00 |
| **SJF** | **2.1318** `[2.055, 2.226]` | 0.9232 | 1.2085 | 73.08 | 195.09 | 0.8511 | 5.67 |
| **Req-Priority** | **2.0909** `[2.023, 2.176]` | 0.9293 | 1.1616 | 72.86 | 179.60 | 0.8942 | 6.13 |
| **Autellix (PLAS)** | **2.4123** `[2.290, 2.543]` | 1.0992 | 1.3131 | 77.66 | 159.97 | 0.8558 | 5.50 |
| **HEFT (rank_u)** | **3.4757** `[3.133, 3.842]` | 1.6110 | 1.8647 | 160.94 | 306.93 | 0.7041 | 12.55 |
| **Full-State RART** | **1.7040** `[1.633, 1.775]` | 0.8396 | 0.8643 | 51.77 | 97.06 | 0.8829 | 22.67 |

**Kiểm định ghép cặp Wilcoxon (`Full-State RART` vs. từng Baseline trên 72 kịch bản):**

| Đối thủ | Thắng / Hòa / Thua | Giảm trung vị (%) | Wilcoxon $p$-value |
| :--- | :---: | :---: | :---: |
| FIFO | `59 / 12 / 1` | +9.63% | `3.52e-13 ***` |
| SJF | `59 / 12 / 1` | +10.28% | `4.20e-12 ***` |
| Req-Priority | `59 / 12 / 1` | +9.17% | `3.05e-12 ***` |
| Autellix (PLAS) | `64 / 8 / 0` | +23.17% | `2.23e-13 ***` |
| HEFT (rank_u) | `62 / 8 / 2` | +44.30% | `1.11e-12 ***` |

- **Hình:** `fig1_1_baselines_overall_ci.png`, `fig1_2_baselines_by_tier_and_load.png`, `fig1_3_baselines_hpc_fairness.png`, `fig1_4_baselines_families.png`, `fig1_5_baselines_tier1_ofat.png`

---

## 4. Bước 1.5 — Chẩn đoán Đặc trưng (`Phase A`, Spearman/Kendall)

- **Tương quan Spearman tổng thể (N=14400 workflows):** `C` = `+0.466`, `D` = `-0.299`, `P` = `-0.173`, `R` = `+0.624`, `W` = `+0.806`, `U` = `+0.232`
- **Nghịch lý Simpson trên `D`:** Tổng thể `-0.298767`, nhưng trong từng tầng: `tier1_parametric` = `-0.074074`, `tier2_real_lifted` = `-0.020327`, `tier3_dynamic_agentic` = `0.141175` $\Rightarrow$ dự báo chính xác tính dư thừa của `D`.
- **Hình:** `fig2_1_spearman_kendall_simpson.png`, `fig2_2_feature_vs_wct_profiles.png`

---

## 5. Bước 2 — RART Ablation trên `Full DAG` & Phản biện Lớp 1

- **$S_{\min}^{\mathrm{Full}}$ (dừng sớm 95%):** `['P']` | `full_5` Test Loss = `1.7040` | Biến thể tốt nhất trên Test = `swap_W_linear_add` (`1.6855`).
- **Độ phủ đường cong $k$:** `available_k = [1, 4, 5]` *(chưa ghép bổ sung `k = 2, 3` — sẽ tự động vẽ đủ khi chạy `--merge-supplement`)*.
- **Hình:** `fig3_1_full_ablation_single_loo.png`, `fig3_2_full_pareto_k_curve.png`, `fig3_3_swap_test_layer1.png`, `fig3_4_step2_stratified_heatmap.png`

---

## 6. Bước 3 — `Full Adaptive (Full-5 + U + ρ_t)` vs. 7 Baselines qua 6 Chế độ Che mờ & Nhiễu

| Chế độ Quan sát / Nhiễu | FIFO | Req-Priority | Autellix (PLAS) | HEFT (rank_u) | Full-5 Static (Full) | Full-5 Static (Partial) | Proposed Full Adaptive |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `full_clean` | 2.0000 | 2.0909 | 2.4123 | 3.4757 | 1.7040 | 1.7087 | 1.7027 |
| `partial_h2_n10` | 2.0000 | 2.0864 | 2.4123 | 3.4333 | 1.7074 | 1.7107 | 1.7048 |
| `partial_h1_n30` | 2.0000 | 2.0846 | 2.4123 | 3.3691 | 1.7124 | 1.7077 | 1.7131 |
| `frontier_n30` | 2.0000 | 2.0846 | 2.4123 | 2.7068 | 1.7240 | 1.7137 | 1.7277 |
| `partial_h1_half` | 2.0000 | 2.0865 | 2.4123 | 3.3838 | 1.7131 | 1.7120 | 1.7093 |
| `partial_h1_double` | 2.0000 | 2.0781 | 2.4123 | 3.3292 | 1.7134 | 1.7104 | 1.7077 |

**Kiểm định Wilcoxon (`Proposed Full Adaptive` vs. FIFO & Static trên các chế độ chính):**

| Chế độ | Đối thủ | Thắng/Hòa/Thua | Giảm trung vị (%) | Wilcoxon $p$-value |
| :--- | :--- | :---: | :---: | :---: |
| `full_clean` | FIFO | `59/12/1` | +9.87% | `6.28e-13 ***` |
| `full_clean` | Full-5 Static (Full) | `21/33/18` | -0.01% | `0.9463 (ns)` |
| `full_clean` | Full-5 Static (Partial) | `30/27/15` | +0.16% | `0.0091 **` |
| `partial_h2_n10` | FIFO | `59/12/1` | +8.83% | `1.11e-12 ***` |
| `partial_h2_n10` | Full-5 Static (Full) | `25/31/16` | +0.02% | `0.2191 (ns)` |
| `partial_h2_n10` | Full-5 Static (Partial) | `33/24/15` | +0.29% | `0.0100 *` |
| `partial_h1_n30` | FIFO | `60/12/0` | +8.93% | `4.52e-13 ***` |
| `partial_h1_n30` | Full-5 Static (Full) | `18/30/24` | -0.00% | `0.6414 (ns)` |
| `partial_h1_n30` | Full-5 Static (Partial) | `18/26/28` | -0.05% | `0.2863 (ns)` |
| `frontier_n30` | FIFO | `57/13/2` | +7.77% | `3.18e-12 ***` |
| `frontier_n30` | Full-5 Static (Full) | `15/32/25` | -0.08% | `0.0414 *` |
| `frontier_n30` | Full-5 Static (Partial) | `11/27/34` | -0.45% | `0.0004 **` |
| `partial_h1_half` | FIFO | `60/12/0` | +8.90% | `5.79e-13 ***` |
| `partial_h1_half` | Full-5 Static (Full) | `24/25/23` | -0.01% | `0.7237 (ns)` |
| `partial_h1_half` | Full-5 Static (Partial) | `22/29/21` | +0.01% | `0.4726 (ns)` |
| `partial_h1_double` | FIFO | `58/13/1` | +8.90% | `1.54e-12 ***` |
| `partial_h1_double` | Full-5 Static (Full) | `22/33/17` | -0.01% | `0.6862 (ns)` |
| `partial_h1_double` | Full-5 Static (Partial) | `24/30/18` | +0.04% | `0.3344 (ns)` |

- **Hình:** `fig4_1_partial_degradation_curves.png`, `fig4_2_step3_adaptive_vs_static_stratified.png`, `fig4_3_step3_learned_weights.png`

---

## 7. Bước 4 — Fresh Adaptive RART Ablation trên `Partial DAG`

- **$S_{\min}^{\mathrm{Partial}}$:** `['P']` | `full_5_adaptive` (H1=`1.7131`, Frontier=`1.7277`) | Tốt nhất H1: `loo_no_D` (`1.7025`), Tốt nhất Frontier: `loo_no_C` (`1.7058`).
- **Hình:** `fig5_1_partial_ablation_h1_vs_frontier.png`, `fig5_2_partial_k_curve_and_weights.png`

---

## 8. Bước 4.1 — Ma trận Kiểm chứng `2 × 2` Tách riêng `U` và `ρ_t`

- **Tập biến kiểm chứng (`--features`):** `['C', 'P', 'R', 'W']`

| Chế độ | `+U Only` vs Static | `+ρ_t Only` vs Static | `+U + ρ_t` vs Static |
| :--- | :---: | :---: | :---: |
| `full_clean` | +0.06% | +0.21% | +0.17% |
| `partial_h1_n30` | +0.19% | +0.21% | +0.35% |
| `frontier_n30` | +0.42% | +0.00% | +0.21% |

- **Hình:** `fig6_1_factorial_2x2_regimes.png`, `fig6_2_factorial_2x2_stratified_heatmap.png`

---

## 9. Bước 4.5 (Đa GPU HPC) & Mở rộng (`Extensions`)

- **Bước 4.5 (`1×/2×/4× A100`, features=`['C', 'P', 'R', 'W']`):** Đã xuất `fig7_1_multigpu_scalability.png` & `tab7_step4_5_scalability.csv`.
- **Extensions (Pareto c + Layer-2 Tiny MLP):** Đã xuất `fig8_1_pareto_and_mlp_crosscheck.png` & `tab8_extensions.csv`.

---

## 10. Ma trận Ánh xạ Bằng chứng theo Câu hỏi Nghiên cứu (`RQ1–RQ6` & `H1–H5`)

| RQ / Giả thuyết | Bằng chứng định lượng & Biểu đồ đối ứng | Trạng thái |
| :--- | :--- | :---: |
| **RQ1 / H1** (Workflow vs. Request) | `Step 1` (`fig1_1`–`fig1_4`, `tab1_wilcoxon_tests.csv`) + `Step 1.5` (`fig2_1`, `fig2_2`) | ✅ Đủ dữ liệu |
| **RQ2 / H2** (Minimal Sufficient State) | `Step 2` (`fig3_1`–`fig3_4`) cho Full DAG + `Step 4` (`fig5_1`, `fig5_2`) cho Partial DAG | ✅ Đủ cả 2 nhánh |
| **RQ3 / H3** (Partial Info & Noise Fragility) | `Step 3` (`fig4_1`–`fig4_3`, `tab4_step3_wilcoxon.csv`) qua 6 chế độ | ✅ Đủ dữ liệu |
| **RQ4 / H4** (Adaptive `U` & `ρ_t` Isolation) | `Step 3` (`fig4_3`) + `Step 4.1` (`fig6_1`, `fig6_2`, `tab6_step4_1_factorial_wilcoxon.csv`) | ✅ Đủ dữ liệu |
| **RQ5 / D9** (HPC Multi-GPU Scalability) | `Step 4.5` (`fig7_1_multigpu_scalability.png`, `tab7_step4_5_scalability.csv`) | ✅ Đủ dữ liệu |
| **RQ6 / H5** (3-Dim Overhead & Uncached Cost) | `Module 0` (`fig0_2_rq6_uncached_overhead.png`) + `Step 2` (`fig3_2_full_pareto_k_curve.png`) | ✅ Đủ dữ liệu |
