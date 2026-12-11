"""Master Holistic Report Builder: synthesizes all completed stages into REPORT_SUMMARY.md."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from .config import AnalysisPaths, REGIME_ORDER, policy_label
from .loader import ExperimentDataBundle
from .stats_utils import format_p_value


def build_holistic_report(
    bundle: ExperimentDataBundle,
    module_outputs: Dict[str, Dict[str, Any]],
) -> Path:
    """Compile all generated metrics, statistical tests, and figure/table links into REPORT_SUMMARY.md."""
    paths: AnalysisPaths = bundle.paths
    paths.ensure_output_dirs()
    lines: List[str] = []

    lines.append("# Báo cáo Tổng hợp Phân tích Kết quả Thực nghiệm Toàn cảnh (`REPORT_SUMMARY`)\n")
    lines.append(f"- **Thời điểm tổng hợp (UTC):** `{datetime.now(timezone.utc).isoformat()}`")
    lines.append(f"- **Nguồn dữ liệu thô:** `{paths.results_dir}` & `{paths.dataset_dir}`")
    lines.append(f"- **Thư mục hình & bảng:** `{paths.figures_dir}` | `{paths.tables_dir}`\n")
    lines.append("---\n")

    # 1. Stage availability dashboard
    lines.append("## 1. Trạng thái Hoàn thiện các Chặng Thực nghiệm\n")
    lines.append("| Mã Chặng | Mô tả | Trạng thái | Ghi chú |")
    lines.append("| :--- | :--- | :---: | :--- |")
    for key, st in bundle.statuses.items():
        badge = "✅ DONE" if st.available else "⏳ PENDING"
        lines.append(f"| `{key}` | {st.title} | **{badge}** | {st.note} |")
    lines.append("")

    # 2. Module 0: Dataset & Equivalence
    m0 = module_outputs.get("dataset", {}).get("highlights", {})
    if m0:
        lines.append("---\n")
        lines.append("## 2. Nền tảng Dữ liệu, Cổng Tương đương & Chi phí Không Cache (`Module 0`)\n")
        ds = m0.get("dataset", {})
        eq = m0.get("equivalence", {})
        if ds:
            lines.append(
                f"- **Dataset:** `{ds.get('total_scenarios')}` kịch bản, `overlap_count = {ds.get('overlap_count')}`, "
                f"Proxy $O(1)$ đạt $R^2 = {ds.get('proxy_r2', 0):.6f}$ (`MAPE = {ds.get('proxy_mape_pct', 0):.2f}%`), "
                f"`react_memoryless` 100% dưới ngưỡng dead-zone `-0.05`: **{ds.get('react_memoryless_all_below_deadzone')}**."
            )
        if eq:
            lines.append(
                f"- **Equivalence Gate:** `passed = {eq.get('passed')}`, `zero_oracle = {eq.get('zero_oracle')}`, "
                f"cấu hình tải chuẩn `batch_size_cap = {eq.get('batch_size_cap')}`, `M_batch = {eq.get('load_multiplier')}x`, "
                f"thời gian chạy 200-wf = `{eq.get('bench_wall_s')}s` (amortized overhead `{eq.get('bench_overhead_us')} µs/req`)."
            )
        lines.append("- **Hình:** `figures/fig0_1_load_calibration_probe.png`, `figures/fig0_2_rq6_uncached_overhead.png`\n")

    # 3. Module 1: Step 1 Baselines
    m1 = module_outputs.get("step1", {}).get("highlights", {})
    if m1 and m1.get("overall"):
        lines.append("---\n")
        lines.append("## 3. Bước 1 — 6 Baselines trên `Full DAG` (72 Kịch bản Test)\n")
        lines.append("| Chính sách | Loss L (95% Bootstrap CI) | NormMean | NormP95 | Mean WCT (s) | P95 WCT (s) | Jain Fairness | Overhead (µs/req) |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        for p, v in m1["overall"].items():
            ci = v["ci_loss"]
            lines.append(
                f"| **{policy_label(p)}** | **{v['loss_L']:.4f}** `[{ci[1]:.3f}, {ci[2]:.3f}]` | "
                f"{v['norm_mean_wct']:.4f} | {v['norm_p95_wct']:.4f} | {v['mean_wct_avg_s']:.2f} | "
                f"{v['p95_wct_avg_s']:.2f} | {v['jains_fairness']:.4f} | {v['mean_overhead_us']:.2f} |"
            )
        lines.append("")
        wrows = m1.get("wilcoxon_vs_baselines", [])
        if wrows:
            lines.append("**Kiểm định ghép cặp Wilcoxon (`Full-State RART` vs. từng Baseline trên 72 kịch bản):**\n")
            lines.append("| Đối thủ | Thắng / Hòa / Thua | Giảm trung vị (%) | Wilcoxon $p$-value |")
            lines.append("| :--- | :---: | :---: | :---: |")
            for wr in wrows:
                lines.append(
                    f"| {policy_label(wr['policy_b'])} | `{wr['wins']} / {wr['ties']} / {wr['losses']}` | "
                    f"{wr['median_rel_reduction_pct']:+.2f}% | `{format_p_value(wr['wilcoxon_p'])}` |"
                )
            lines.append("")
        lines.append(
            "- **Hình:** `fig1_1_baselines_overall_ci.png`, `fig1_2_baselines_by_tier_and_load.png`, "
            "`fig1_3_baselines_hpc_fairness.png`, `fig1_4_baselines_families.png`, `fig1_5_baselines_tier1_ofat.png`\n"
        )

    # 4. Module 2: Step 1.5 Characterization
    m2 = module_outputs.get("step1_5", {}).get("highlights", {})
    if m2:
        lines.append("---\n")
        lines.append("## 4. Bước 1.5 — Chẩn đoán Đặc trưng (`Phase A`, Spearman/Kendall)\n")
        sp = m2.get("overall_spearman", {})
        sd = m2.get("simpson_D", {})
        lines.append(
            f"- **Tương quan Spearman tổng thể (N={m2.get('num_workflow_samples', 'n/a')} workflows):** "
            + ", ".join(f"`{k}` = `{v:+.3f}`" for k, v in sp.items() if v is not None)
        )
        if sd:
            bt = sd.get("by_tier", {})
            lines.append(
                f"- **Nghịch lý Simpson trên `D`:** Tổng thể `{sd.get('overall')}`, nhưng trong từng tầng: "
                + ", ".join(f"`{t}` = `{v}`" for t, v in bt.items())
                + " $\\Rightarrow$ dự báo chính xác tính dư thừa của `D`."
            )
        lines.append("- **Hình:** `fig2_1_spearman_kendall_simpson.png`, `fig2_2_feature_vs_wct_profiles.png`\n")

    # 5. Module 3: Step 2 Full DAG Ablation
    m3 = module_outputs.get("step2", {}).get("highlights", {})
    if m3:
        lines.append("---\n")
        lines.append("## 5. Bước 2 — RART Ablation trên `Full DAG` & Phản biện Lớp 1\n")
        lines.append(
            f"- **$S_{{\\min}}^{{\\mathrm{{Full}}}}$ (dừng sớm 95%):** `{m3.get('s_min_full')}` | "
            f"`full_5` Test Loss = `{m3.get('full_5_test_loss', 0):.4f}` | "
            f"Biến thể tốt nhất trên Test = `{m3.get('best_overall_label')}` (`{m3.get('best_overall_test_loss', 0):.4f}`)."
        )
        lines.append(
            f"- **Độ phủ đường cong $k$:** `available_k = {m3.get('available_k')}` "
            + ("(đủ `k = 1..5`)" if m3.get("has_k23") else "*(chưa ghép bổ sung `k = 2, 3` — sẽ tự động vẽ đủ khi chạy `--merge-supplement`)*.")
        )
        lines.append(
            "- **Hình:** `fig3_1_full_ablation_single_loo.png`, `fig3_2_full_pareto_k_curve.png`, "
            "`fig3_3_swap_test_layer1.png`, `fig3_4_step2_stratified_heatmap.png`\n"
        )

    # 6. Module 4: Step 3 Partial Stress-Test
    m4 = module_outputs.get("step3", {}).get("highlights", {})
    if m4 and m4.get("stress_summary"):
        lines.append("---\n")
        lines.append("## 6. Bước 3 — `Full Adaptive (Full-5 + U + ρ_t)` vs. 7 Baselines qua 6 Chế độ Che mờ & Nhiễu\n")
        ss = m4["stress_summary"]
        regs = [r for r in REGIME_ORDER if r in ss]
        show_pols = [
            p for p in ("fifo", "req_priority", "autellix", "heft", "full_state_static_full", "full_state_static_partial", "proposed_full_adaptive")
            if regs and p in ss[regs[0]]
        ]
        lines.append("| Chế độ Quan sát / Nhiễu | " + " | ".join(policy_label(p) for p in show_pols) + " |")
        lines.append("| :--- | " + " | ".join(":---:" for _ in show_pols) + " |")
        for reg in regs:
            vals = [f"{ss[reg][p]['loss_L']:.4f}" for p in show_pols]
            lines.append(f"| `{reg}` | " + " | ".join(vals) + " |")
        lines.append("")
        w3 = [w for w in m4.get("wilcoxon", []) if w["policy_b"] in ("fifo", "full_state_static_full", "full_state_static_partial")]
        if w3:
            lines.append("**Kiểm định Wilcoxon (`Proposed Full Adaptive` vs. FIFO & Static trên các chế độ chính):**\n")
            lines.append("| Chế độ | Đối thủ | Thắng/Hòa/Thua | Giảm trung vị (%) | Wilcoxon $p$-value |")
            lines.append("| :--- | :--- | :---: | :---: | :---: |")
            for wr in w3:
                lines.append(
                    f"| `{wr['obs_regime']}` | {policy_label(wr['policy_b'])} | "
                    f"`{wr['wins']}/{wr['ties']}/{wr['losses']}` | {wr['median_rel_reduction_pct']:+.2f}% | `{format_p_value(wr['wilcoxon_p'])}` |"
                )
            lines.append("")
        lines.append(
            "- **Hình:** `fig4_1_partial_degradation_curves.png`, `fig4_2_step3_adaptive_vs_static_stratified.png`, "
            "`fig4_3_step3_learned_weights.png`\n"
        )

    # 7. Module 5: Step 4 Partial Ablation
    m5 = module_outputs.get("step4", {}).get("highlights", {})
    lines.append("---\n")
    lines.append("## 7. Bước 4 — Fresh Adaptive RART Ablation trên `Partial DAG`\n")
    if m5:
        lines.append(
            f"- **$S_{{\\min}}^{{\\mathrm{{Partial}}}}$:** `{m5.get('s_min_partial')}` | "
            f"`full_5_adaptive` (H1=`{m5.get('full_5_h1', 0):.4f}`, Frontier=`{m5.get('full_5_frontier', 0):.4f}`) | "
            f"Tốt nhất H1: `{m5.get('best_h1_label')}` (`{m5.get('best_h1_loss', 0):.4f}`), "
            f"Tốt nhất Frontier: `{m5.get('best_frontier_label')}` (`{m5.get('best_frontier_loss', 0):.4f}`)."
        )
        lines.append("- **Hình:** `fig5_1_partial_ablation_h1_vs_frontier.png`, `fig5_2_partial_k_curve_and_weights.png`\n")
    else:
        lines.append("- ⏳ *PENDING — Chạy lại `python Results/analyze_results.py` sau khi Bước 4 hoàn tất.*\n")

    # 8. Module 6: Step 4.1 2x2 Factorial
    m6 = module_outputs.get("step4_1", {}).get("highlights", {})
    lines.append("---\n")
    lines.append("## 8. Bước 4.1 — Ma trận Kiểm chứng `2 × 2` Tách riêng `U` và `ρ_t`\n")
    if m6 and m6.get("deltas_vs_static"):
        lines.append(f"- **Tập biến kiểm chứng (`--features`):** `{m6.get('selected_features')}`\n")
        lines.append("| Chế độ | `+U Only` vs Static | `+ρ_t Only` vs Static | `+U + ρ_t` vs Static |")
        lines.append("| :--- | :---: | :---: | :---: |")
        for reg, d in m6["deltas_vs_static"].items():
            lines.append(
                f"| `{reg}` | {d['only_u']['rel_reduction_pct']:+.2f}% | "
                f"{d['only_rho']['rel_reduction_pct']:+.2f}% | {d['both_u_rho']['rel_reduction_pct']:+.2f}% |"
            )
        lines.append("\n- **Hình:** `fig6_1_factorial_2x2_regimes.png`, `fig6_2_factorial_2x2_stratified_heatmap.png`\n")
    else:
        lines.append("- ⏳ *PENDING — Chạy lại `python Results/analyze_results.py` sau khi Bước 4.1 hoàn tất.*\n")

    # 9. Module 7 & 8: Step 4.5 & Extensions
    m7 = module_outputs.get("step4_5", {}).get("highlights", {})
    lines.append("---\n")
    lines.append("## 9. Bước 4.5 (Đa GPU HPC) & Mở rộng (`Extensions`)\n")
    if m7:
        lines.append(f"- **Bước 4.5 (`1×/2×/4× A100`, features=`{m7.get('selected_features')}`):** Đã xuất `fig7_1_multigpu_scalability.png` & `tab7_step4_5_scalability.csv`.")
    else:
        lines.append("- **Bước 4.5:** ⏳ *PENDING*")
    m8 = module_outputs.get("extensions", {}).get("highlights", {})
    if m8:
        lines.append("- **Extensions (Pareto c + Layer-2 Tiny MLP):** Đã xuất `fig8_1_pareto_and_mlp_crosscheck.png` & `tab8_extensions.csv`.")
    else:
        lines.append("- **Extensions:** ⏳ *PENDING*")

    # 10. RQ1-RQ6 & H1-H5 Evidence Matrix
    lines.append("\n---\n")
    lines.append("## 10. Ma trận Ánh xạ Bằng chứng theo Câu hỏi Nghiên cứu (`RQ1–RQ6` & `H1–H5`)\n")
    lines.append("| RQ / Giả thuyết | Bằng chứng định lượng & Biểu đồ đối ứng | Trạng thái |")
    lines.append("| :--- | :--- | :---: |")
    lines.append(
        f"| **RQ1 / H1** (Workflow vs. Request) | `Step 1` (`fig1_1`–`fig1_4`, `tab1_wilcoxon_tests.csv`) + `Step 1.5` (`fig2_1`, `fig2_2`) | "
        f"{'✅ Đủ dữ liệu' if bundle.statuses['step1'].available else '⏳ Chờ'} |"
    )
    lines.append(
        f"| **RQ2 / H2** (Minimal Sufficient State) | `Step 2` (`fig3_1`–`fig3_4`) cho Full DAG + `Step 4` (`fig5_1`, `fig5_2`) cho Partial DAG | "
        f"{'✅ Đủ cả 2 nhánh' if (bundle.statuses['step2'].available and bundle.statuses['step4'].available) else '🔄 Có Full DAG, chờ Step 4 / k=2,3'} |"
    )
    lines.append(
        f"| **RQ3 / H3** (Partial Info & Noise Fragility) | `Step 3` (`fig4_1`–`fig4_3`, `tab4_step3_wilcoxon.csv`) qua 6 chế độ | "
        f"{'✅ Đủ dữ liệu' if bundle.statuses['step3'].available else '⏳ Chờ'} |"
    )
    lines.append(
        f"| **RQ4 / H4** (Adaptive `U` & `ρ_t` Isolation) | `Step 3` (`fig4_3`) + `Step 4.1` (`fig6_1`, `fig6_2`, `tab6_step4_1_factorial_wilcoxon.csv`) | "
        f"{'✅ Đủ dữ liệu' if bundle.statuses['step4_1'].available else '🔄 Có Step 3, chờ Step 4.1'} |"
    )
    lines.append(
        f"| **RQ5 / D9** (HPC Multi-GPU Scalability) | `Step 4.5` (`fig7_1_multigpu_scalability.png`, `tab7_step4_5_scalability.csv`) | "
        f"{'✅ Đủ dữ liệu' if bundle.statuses['step4_5'].available else '⏳ Chờ'} |"
    )
    lines.append(
        f"| **RQ6 / H5** (3-Dim Overhead & Uncached Cost) | `Module 0` (`fig0_2_rq6_uncached_overhead.png`) + `Step 2` (`fig3_2_full_pareto_k_curve.png`) | "
        f"{'✅ Đủ dữ liệu' if (bundle.statuses['equivalence'].available and bundle.statuses['step2'].available) else '⏳ Chờ'} |"
    )

    report_path = paths.out_dir / "REPORT_SUMMARY.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path
