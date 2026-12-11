# Tài liệu Thiết kế & Hướng dẫn Phân tích Kết quả Thực nghiệm (Mục 3.3 — `Results_Analysis`)

## 1. Mở đầu & Mục tiêu

Tài liệu này đặc tả đầy đủ kiến trúc mã nguồn, cơ sở thống kê, danh mục biểu đồ & bảng dữ liệu đầu ra, và hướng dẫn cài đặt môi trường ảo `Results/analysis_venv` cùng cách chạy thủ công cho **Mục 3.3** trong [PLAN.md (§3.3)](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L48). Toàn bộ thiết kế tuân thủ chặt chẽ [CONTRACT.md](file:///extend/Project_Specialized/.agent/rules/CONTRACT.md), [Methodology_Resolution.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Methodology_Resolution.md) và [Vidur_Implementation.md](file:///extend/Project_Specialized/Docs/Techincal_Docs/Simulator/vidur/Vidur_Implementation.md).

**Nguyên tắc cốt lõi — Nhìn Bức tranh Toàn cảnh thay vì đọc lẻ 1 tệp JSON:**
1. **Chỉ đọc 100% dữ liệu gốc:** Toàn bộ mã nguồn phân tích tuyệt đối không chỉnh sửa hay ghi đè bất kỳ tệp nào trong `Dataset/processed/` và `Results/vidur/`. Mọi biểu đồ, bảng CSV và báo cáo tổng hợp đều xuất gọn vào `Results/analysis_outputs/`.
2. **Phân tầng đa chiều từ dữ liệu từng kịch bản (`metrics_per_scenario.csv`):** Ghép nối tự động mọi tệp `metrics_per_scenario.csv` (72 kịch bản Test × nhiều chế độ quan sát) với `Dataset/processed/dataset_manifest.json` để phân rã kết quả theo **Tầng benchmark (`Tier 1/2/3`)**, **Mức tải ($\rho \in \{0.4, 0.7, 0.9\}$)**, **6 trục OFAT Tầng 1**, **6 họ `WfInstances` Tầng 2**, **8 họ động Tầng 3 (`Helium`, `ReAct memoryful/memoryless`, `LATS`)**, và **đủ 4 nhóm chỉ số (`Workflow`, `HPC`, `Fairness`, `3-Dim Overhead`)**.
3. **Kiểm định thống kê chặt chẽ:** Bổ sung **Khoảng tin cậy 95% *Bootstrap* (`5,000` mẫu lặp)** cho mục tiêu trung bình hình học $\mathcal{L}(S)$, **Kiểm định ghép cặp *Wilcoxon signed-rank*** hai phía trên 72 kịch bản Test, và tỷ số **Thắng / Hòa / Thua (*Win / Tie / Loss*)**.
4. **Tự động phát hiện tiến độ & Chịu thiếu dữ liệu mượt mà (*Graceful Auto-Detection*):** Các chặng đã hoàn tất (`dataset`, `equivalence`, `step1`, `step1_5`, `step2`, `step3`) được phân tích & vẽ ngay lập tức; các chặng chưa hoàn tất hoặc chưa bổ sung (`step2` chưa ghép `k = 2, 3`, `step4` đang chạy, `step4_1`, `step4_5`, `extensions`) tự động bỏ qua sạch sẽ và gắn nhãn `⏳ PENDING` trong `REPORT_SUMMARY.md`. Khi các chặng còn lại chạy xong, chỉ cần chạy lại đúng 1 lệnh duy nhất để tự động cập nhật toàn bộ bộ hình & bảng.

---

## 2. Cấu trúc Thư mục & Vai trò từng Module

Tuân thủ [PLAN.md (§3.3)](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L48), toàn bộ mã nguồn phân tích đặt tại `Results/` ngang cấp với `Results/vidur/`:

```text
Results/
├── vidur/                               # Kết quả thô từ Mục 3.2 (CHỈ ĐỌC)
├── analysis_venv/                       # Môi trường ảo riêng cho Mục 3.3 (tạo thủ công)
├── requirements.txt                     # numpy, pandas, scipy, matplotlib, seaborn
├── analyze_results.py                   # Điểm vào CLI thống nhất (--modules, --pdf, --out-dir)
├── analysis_pkg/
│   ├── __init__.py
│   ├── config.py                        # Chuẩn hình 300 DPI, bảng màu Okabe-Ito nhất quán, nhãn chính sách
│   ├── loader.py                        # Tự động dò các chặng có sẵn + ghép siêu dữ liệu 72 kịch bản Test
│   ├── stats_utils.py                   # Geometric-mean RART L(S), Bootstrap 95% CI, Wilcoxon signed-rank, Win/Tie/Loss
│   ├── mod0_dataset_equiv.py            # Module 0: Audit Dataset, Đầu dò tải M_batch, Microbenchmark RQ6 Uncached
│   ├── mod1_step1_baselines.py          # Module 1: Bước 1 (6 Baselines, CI, Tier×Load, HPC/Fairness, Families, OFAT)
│   ├── mod2_step1_5_char.py             # Module 2: Bước 1.5 (Spearman/Kendall Nghịch lý Simpson + Binned WCT)
│   ├── mod3_step2_ablation.py           # Module 3: Bước 2 (Single/LOO, Pareto k=1..5, Swap Lớp 1, Tier×Load)
│   ├── mod4_step3_partial.py            # Module 4: Bước 3 (Suy giảm 6 chế độ, Phân tầng Tier/Load/ReAct/LATS, Trọng số)
│   ├── mod5_step4_ablation.py           # Module 5: Bước 4 (Partial Adaptive Ablation H1 vs Frontier, k=1..5, Trọng số)
│   ├── mod6_step4_1_factorial.py        # Module 6: Bước 4.1 (Ma trận 2×2 Static/+U/+ρ_t/+U+ρ_t + Wilcoxon + Tier×Load)
│   ├── mod7_step4_5_hpc.py              # Module 7: Bước 4.5 (Đa GPU 1×/2×/4× A100 Throughput, Loss, Queue Delay)
│   ├── mod8_extensions.py               # Module 8: Extensions (Pareto mục tiêu c, Lớp 2 Tiny MLP, tùy chọn 70B)
│   └── report_builder.py                # Tổng hợp báo cáo toàn cảnh REPORT_SUMMARY.md + Ma trận RQ1–RQ6
└── analysis_outputs/                    # Thư mục đầu ra tự sinh khi chạy analyze_results.py
    ├── figures/                         # Biểu đồ PNG 300 DPI (+ PDF vector nếu truyền --pdf)
    ├── tables/                          # Bảng tổng hợp CSV chuẩn sẵn dùng cho báo cáo
    └── REPORT_SUMMARY.md                # Báo cáo tổng quan toàn cảnh theo từng bước & RQ1–RQ6
```

---

## 3. Cơ sở Thống kê & Danh mục Đầy đủ Biểu đồ / Bảng Đầu ra

### 3.1. Công thức Thống kê Áp dụng ([stats_utils.py](file:///extend/Project_Specialized/Results/analysis_pkg/stats_utils.py))
- **Mục tiêu RART trên phân tầng con $\mathcal{M}' \subseteq \{1..72\}$:** Kế thừa trung bình hình học của **FATE (Appendix C.2)** để đảm bảo mọi phân tầng (theo Tier, theo $\rho$, theo họ workflow) đều dùng đúng cùng một thước đo:
  $$\text{NormMean}(\mathcal{M}') = \exp\!\left(\frac{1}{|\mathcal{M}'|}\sum_{m \in \mathcal{M}'} \ln\frac{\text{MeanWCT}_m(S)}{\text{MeanWCT}_m(\text{FIFO})}\right),\quad \mathcal{L}(\mathcal{M}') = \text{NormMean}(\mathcal{M}') + \lambda\,\text{NormP95}(\mathcal{M}')$$
- **Khoảng tin cậy 95% *Bootstrap* (`bootstrap_rart_ci`):** Lấy mẫu lại có hoàn lại `5,000` lần trên vector log-tỷ số các kịch bản Test để trích phân vị `[2.5%, 97.5%]`.
- **Kiểm định ghép cặp *Wilcoxon signed-rank* & *Win/Tie/Loss* (`paired_wilcoxon_and_wtl`):** So sánh cặp điểm tổn thất chuẩn hóa của từng kịch bản giữa hai chính sách $A$ và $B$ (kiểm định phi tham số hai phía, ngưỡng hòa $\pm 0.5\%$), đánh dấu mức ý nghĩa thống kê `*` ($p < 0.05$), `**` ($p < 0.01$), `***` ($p < 10^{-4}$).

### 3.2. Danh mục Biểu đồ & Bảng theo từng Module

| Module | Biểu đồ sinh ra (`analysis_outputs/figures/`) | Bảng CSV (`analysis_outputs/tables/`) | Câu hỏi nghiên cứu |
| :--- | :--- | :--- | :---: |
| **`dataset`** (`mod0`) | `fig0_1_load_calibration_probe.png`, `fig0_2_rq6_uncached_overhead.png` | `tab0_dataset_and_equiv_audit.csv`, `tab0_load_calibration_probe.csv`, `tab0_rq6_uncached_overhead.csv` | Hạ tầng, **RQ6 / H5** |
| **`step1`** (`mod1`) | `fig1_1_baselines_overall_ci.png`, `fig1_2_baselines_by_tier_and_load.png`, `fig1_3_baselines_hpc_fairness.png`, `fig1_4_baselines_families.png`, `fig1_5_baselines_tier1_ofat.png` | `tab1_baselines_stratified.csv`, `tab1_wilcoxon_tests.csv` | **RQ1 / H1** |
| **`step1_5`** (`mod2`) | `fig2_1_spearman_kendall_simpson.png`, `fig2_2_feature_vs_wct_profiles.png` | `tab2_correlations_full.csv` | **RQ1** (Phase A) |
| **`step2`** (`mod3`) | `fig3_1_full_ablation_single_loo.png`, `fig3_2_full_pareto_k_curve.png`, `fig3_3_swap_test_layer1.png`, `fig3_4_step2_stratified_heatmap.png` | `tab3_step2_ablation_full.csv` | **RQ2, RQ6 / H2, H5** |
| **`step3`** (`mod4`) | `fig4_1_partial_degradation_curves.png`, `fig4_2_step3_adaptive_vs_static_stratified.png`, `fig4_3_step3_learned_weights.png` | `tab4_step3_regimes_summary.csv`, `tab4_step3_wilcoxon.csv`, `tab4_step3_stratified_subgroups.csv` | **RQ3, RQ4 / H3, D2** |
| **`step4`** (`mod5`) | `fig5_1_partial_ablation_h1_vs_frontier.png`, `fig5_2_partial_k_curve_and_weights.png` | `tab5_step4_ablation.csv` | **RQ2, RQ4** |
| **`step4_1`** (`mod6`) | `fig6_1_factorial_2x2_regimes.png`, `fig6_2_factorial_2x2_stratified_heatmap.png` | `tab6_step4_1_factorial_summary.csv`, `tab6_step4_1_factorial_wilcoxon.csv` | **RQ5 / H3, H4** |
| **`step4_5`** (`mod7`) | `fig7_1_multigpu_scalability.png` | `tab7_step4_5_scalability.csv` | **RQ5 / D9 (HPC)** |
| **`extensions`** (`mod8`) | `fig8_1_pareto_and_mlp_crosscheck.png` | `tab8_extensions.csv` | **D7 (Pareto), D8 (Lớp 2)** |
| **`report`** | Tổng hợp toàn cảnh tại `Results/analysis_outputs/REPORT_SUMMARY.md` | — | Toàn bộ **RQ1–RQ6** |

---

## 4. Hướng dẫn Tạo Môi trường Ảo (`analysis_venv`) & Chạy Thủ công trên Ubuntu

> [!IMPORTANT]
> Theo đúng quy định trong [CONTRACT.md](file:///extend/Project_Specialized/.agent/rules/CONTRACT.md#L12) và [PLAN.md (§3.3)](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L48), toàn bộ lệnh tạo môi trường ảo và chạy phân tích dưới đây **do bạn thực hiện thủ công** tại thư mục gốc dự án (`/extend/Project_Specialized`). Môi trường `Results/analysis_venv` hoàn toàn độc lập với `Simulator/vidur_venv` (có thể chạy song song ngay trong lúc máy đang chạy `step4` mà không ảnh hưởng gì tới tiến trình mô phỏng!).

### Bước 0 — Tạo môi trường ảo `Results/analysis_venv` (Chỉ làm 1 lần)
```bash
python3 -m venv Results/analysis_venv
source Results/analysis_venv/bin/activate
pip install --upgrade pip
pip install -r Results/requirements.txt
```
*(Lưu ý Git: nên bổ sung `Results/analysis_venv/` vào `.gitignore` ở thư mục gốc dự án.)*

### Bước 1 — Chạy phân tích toàn bộ các chặng đã có sẵn (~15–20 giây)
```bash
# Xuất hình PNG 300 DPI + bảng CSV + REPORT_SUMMARY.md cho mọi chặng đã xong
python Results/analyze_results.py

# Hoặc xuất kèm thêm bản PDF vector sắc nét để chèn trực tiếp vào báo cáo LaTeX/Word:
python Results/analyze_results.py --pdf
```

### Bước 2 — Chạy chọn lọc từng mô-đun (khi chỉ muốn cập nhật nhanh 1 chặng mới chạy xong)
```bash
# Ví dụ: sau khi merge k=2,3 cho step2 hoặc chạy xong step4, step4_1:
python Results/analyze_results.py --modules step2 step4 step4_1 report --pdf
```
*(Lưu ý: khi chạy `report` kèm các mô-đun riêng lẻ, khuyến nghị chạy `python Results/analyze_results.py` không kèm `--modules` ở lần cuối để `REPORT_SUMMARY.md` điền đủ số liệu của tất cả các chặng.)*

---

## 5. Kết luận
Bộ công cụ phân tích & trực quan hóa [Results/analyze_results.py](file:///extend/Project_Specialized/Results/analyze_results.py) cùng gói [Results/analysis_pkg/](file:///extend/Project_Specialized/Results/analysis_pkg/) hoàn thiện khép kín **Mục 3.3**, cho phép kiểm tra bức tranh đa tầng (`Tier × Load × Family × OFAT × HPC × Fairness × Wilcoxon`) ngay lập tức trên các chặng đã hoàn thành (`step1`, `step1_5`, `step2`, `step3`) và tự động mở rộng liền mạch ngay khi `step2` (`k = 2, 3`), `step4`, `step4_1`, `step4_5` và `extensions` hoàn tất.
