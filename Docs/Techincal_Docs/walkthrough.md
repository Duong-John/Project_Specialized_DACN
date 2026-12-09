# Tổng kết Hiện thực Mục 3.1: Dataset 3 Tầng (`WorkflowIR`) & Tham số Simulator

## 1. Các File Đã Hiện Thực

Tuân thủ [PLAN.md (§3.1)](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L29-L40), toàn bộ mã nguồn được đặt tại `Dataset/` ngang cấp với `WfInstances/` và `BurstGPT/`, không tạo file testcase, và tài liệu thiết kế được ghi tại `Docs/Techincal_Docs/Dataset/`:

### Mã nguồn tại `Dataset/`
- [config.py](file:///extend/Project_Specialized/Dataset/dataset_builder/config.py): Khóa toàn bộ hằng số bất biến (`max_context_len = 4096` khớp `Llama3_8BModelConfig` của Vidur, `max_wf_nodes = 64`, `tool_timeout_s = 60.0`, `kappa_ref = 4`, `epsilon_0 = 0.05`, thông số thực đo **Continuum Table 2**, và dải seed tách biệt Calibration `1000+` vs. Test `2000+`).
- [schema.py](file:///extend/Project_Specialized/Dataset/dataset_builder/schema.py): Định nghĩa `NodeIR`, `EdgeIR`, `WorkflowIR` kèm hàm kiểm định tĩnh `validate()` (Kahn kiểm tra DAG không chu trình, kiểm tra `L_in + L_out <= 4096`, `0 <= T_tool <= 60.0s`, tổng `branch_prob == 1.0` cho mọi nhóm cạnh `OR`) và `isolated_critical_path_s()`.
- [proxy_calibrator.py](file:///extend/Project_Specialized/Dataset/dataset_builder/proxy_calibrator.py): Khớp hồi quy bình phương tối thiểu cho hàm chi phí $O(1)$ bậc 2 $\hat{w}_v = c_0 + c_1 L_{\text{in}} + c_2 L_{\text{in}}^2 + c_3 \hat{L}_{\text{out}}$ trực tiếp từ `mlp.csv` và `attention.csv` của `a100 / Meta-Llama-3-8B` (`TP=1`, 32 tầng Transformer, bám sát [execution_time.py](file:///extend/Project_Specialized/Simulator/vidur/vidur/entities/execution_time.py)).
- [burstgpt_loader.py](file:///extend/Project_Specialized/Dataset/dataset_builder/burstgpt_loader.py): Đọc luồng `BurstGPT_3.csv` (5.34M dòng), lọc `<= 4096` tokens, tách cứng theo trung điểm thời gian (~55 ngày đầu Calibration / ~55 ngày sau Test), hỗ trợ lấy mẫu sắp xếp theo thứ hạng phục vụ *Rank-Preserving Lifting* và co giãn lưu lượng `Poisson` / `Bursty` theo $\rho \in \{0.4, 0.7, 0.9\}$.
- [wfinstances_loader.py](file:///extend/Project_Specialized/Dataset/dataset_builder/wfinstances_loader.py): Nạp 6 họ `WfFormat 1.6` (`montage, soykb, blast, bwa, 1000genome, cycles`), tách xen kẽ 50/50 không trùng file giữa Calibration và Test, và trích xuất subgraph bảo toàn đường găng/phân tầng `<= 64` nút bằng rút gọn bắc cầu trên bitmask khả đạt.
- [tier1_parametric.py](file:///extend/Project_Specialized/Dataset/dataset_builder/tier1_parametric.py): Tầng 1 — Bộ sinh DAG tham số HEFT (12 kịch bản Core Grid + ~19 kịch bản OFAT Sweeps) kèm hàm lấy mẫu Log-normal cắt trần `60.0s`.
- [tier2_real_lifted.py](file:///extend/Project_Specialized/Dataset/dataset_builder/tier2_real_lifted.py): Tầng 2 — Real-Lifted (`WfInstances × BurstGPT × Continuum Table 2`, 18 kịch bản/tập) với *Deterministic Rank-Preserving Lifting*.
- [tier3_dynamic_agentic.py](file:///extend/Project_Specialized/Dataset/dataset_builder/tier3_dynamic_agentic.py): Tầng 3 — 5 mẫu Helium nguyên thủy, 2 chế độ ReAct đối chứng hệ số nhớ (`react_memoryful` $\eta > 0$ và `react_memoryless` $\eta < -0.05$ đã kiểm chứng điều kiện đóng của $\text{Cov}(k, N-k) > 0$), và cây tìm kiếm động `lats_tree`.
- [manifest.py](file:///extend/Project_Specialized/Dataset/dataset_builder/manifest.py): Xuất `.jsonl`, tính đầy đủ *sanity stats* (bao gồm $\hat{\eta}_{\text{emp}}$), hiệu chuẩn `H_age_s` từ trung vị Calibration và lưu `simulator_params.json` + `dataset_manifest.json`.
- [build_dataset.py](file:///extend/Project_Specialized/Dataset/build_dataset.py): Điểm vào CLI hỗ trợ `--only-proxy`, `--tiers`, `--splits`, `--workflows-per-scenario`, `--out-dir`.
- [requirements.txt](file:///extend/Project_Specialized/Dataset/requirements.txt): File phụ thuộc gọn nhẹ (`numpy`, `pandas`) dùng để cài đặt bên trong môi trường ảo riêng `Dataset/data_venv`.

### Tài liệu Kỹ thuật
- [Dataset_Implementation.md](file:///extend/Project_Specialized/Docs/Techincal_Docs/Dataset/Dataset_Implementation.md): Đặc tả đầy đủ kiến trúc, công thức toán học, lược đồ đầu ra và hướng dẫn chạy thủ công từng bước trên Ubuntu.

---

## 2. Kết quả Rà soát Logic Tĩnh (Không tự chạy script)

1. **Đối chiếu trực tiếp bảng đo `Vidur` (`a100 / Meta-Llama-3-8B`):** Xác nhận tồn tại đầy đủ các hàng `TP=1, batch_size=1, is_prefill=True/False` trong `attention.csv` và `num_tokens=1..32768` trong `mlp.csv` khớp bộ lọc của `proxy_calibrator.py`.
2. **Sửa 2 điểm tinh tế trong quá trình rà soát tĩnh:**
   - Thay `hash(str)` (vốn thay đổi theo `PYTHONHASHSEED` giữa các tiến trình Python) bằng tổng mã ASCII tất định trong `tier2_real_lifted.py` để bảo đảm **100% tất định đa tiến trình**.
   - Bổ sung kẹp sàn `>= 0.05` trước khi chuẩn hóa xác suất nhánh `OR` trong `tier3_dynamic_agentic.py` để loại trừ mọi rủi ro số âm do làm tròn chữ số thập phân.
3. **Kiểm chứng toán học chế độ ReAct `react_memoryless`:** Đã kiểm chứng bất đẳng thức đóng $\frac{\mathbb{E}[N^3]-\mathbb{E}[N]}{6\mathbb{E}[N]} > \frac{(\mathbb{E}[N^2])^2-(\mathbb{E}[N])^2}{4(\mathbb{E}[N])^2}$ cho phân phối đa thang đo `[2..3, 7..10, 20..28, 50..60]` nhằm bảo chứng $\hat{\eta}_{\text{emp}} < -0.05$ kích hoạt đúng quy tắc đảo chiều $\widetilde{P}_\eta$ (`R4`).

---

## 3. Hướng dẫn Bạn Tạo `data_venv` & Chạy Thủ công trên Ubuntu

Tuân thủ [CONTRACT.md](file:///extend/Project_Specialized/.agent/rules/CONTRACT.md#L12) và [PLAN.md (§3.1)](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L40), tôi **chưa tự chạy bất kỳ lệnh tạo venv hay chạy Python nào**. Bạn vui lòng chạy thủ công theo 3 bước sau tại thư mục gốc `/extend/Project_Specialized`:

0. **Tạo và kích hoạt môi trường ảo `Dataset/data_venv` + cài `requirements.txt` (chỉ làm 1 lần):**
   ```bash
   python3 -m venv Dataset/data_venv
   source Dataset/data_venv/bin/activate
   pip install --upgrade pip
   pip install -r Dataset/requirements.txt
   ```

1. **Kiểm tra nhanh hiệu chuẩn Proxy $O(1)$ (~1 giây):**
   ```bash
   python Dataset/build_dataset.py --only-proxy
   ```
   *Mục đích:* Khớp 4 hệ số $(c_0, c_1, c_2, c_3)$ từ bảng đo `Vidur` và xuất `Dataset/processed/simulator_params.json`.

2. **Sinh toàn bộ Dataset 3 Tầng (Calibration & Test) + Manifest (~15–30 giây):**
   ```bash
   python Dataset/build_dataset.py --tiers all --splits all --workflows-per-scenario 200
   ```
   *Mục đích:* Lọc và tách `BurstGPT_3.csv`, nạp 6 họ `WfInstances`, sinh toàn bộ `WorkflowIR` `.jsonl` (tự động chạy `validate()` từng DAG), cập nhật `H_age_s` vào `Dataset/processed/simulator_params.json` và xuất `Dataset/processed/dataset_manifest.json`.


---

# Tổng kết Hiện thực Mục 3.2: Simulator `microsoft/vidur` & Giải thuật Lập lịch Thích nghi

## 1. Các File Đã Hiện Thực (Giữ nguyên 100% `Simulator/vidur/` gốc)

### Mã nguồn tại `Simulator/`
- [requirements.txt](file:///extend/Project_Specialized/Simulator/requirements.txt): Phụ thuộc đầy đủ cho môi trường ảo `Simulator/vidur_venv` (các gói lõi của Vidur + `optuna`, `scipy`, `cma`).
- [config.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/config.py): `ObservationMode`, `PolicyConfig`, `SimulatorParams` (đọc `Dataset/processed/simulator_params.json`), `VidurRuntimeConfig` (dùng đường dẫn tuyệt đối tới bảng đo `a100 / Meta-Llama-3-8B` của Vidur, bật `skip_cpu_overhead_modeling=True`), và `SimulationClock`.
- [workflow_manager.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/workflow_manager.py): **Điểm móc 1 (Ground Truth)** — nạp `WorkflowIR` `.jsonl`, tiền sinh hiện thực tất định (*retry*, nhánh chọn `OR`, sai số $\hat{L}_{\text{out}}$) dùng chung cho mọi policy, mở khóa `AND`/`OR`, tính *critical-path attained service* cho Baseline Autellix.
- [observation_wrapper.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/observation_wrapper.py): **Điểm móc 1 (Scheduler)** — bảo chứng **0% Oracle Leakage** (`verify_zero_oracle_leakage()`), lọc đồ thị theo $\mathcal{I}_t$, thống kê trực tuyến `OnlineToolStats` (cold-start $K=30$, quy tắc $\max$/fallback `R6`), `OnlineWorkflowHistory` ($\hat{\mathbb{P}}(N>k\mid N\ge k)$ kèm khóa biên $<5\Rightarrow 1.0$ theo `R1`, và $\hat{\eta}_{\text{emp}}$ có *dead-zone* `< -0.05` theo `R4`), cùng 2 biến thể Swap Test Lớp 1 cho `C` và `W`.
- [policies.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/policies.py): Hiện thực trọn vẹn **6 Baselines** (`fifo`, `sjf`, `req_priority` RART-tuned `R6`, `autellix`, `heft`, `full_state_rart`), **Giải thuật Chính Họ 2** (nội suy lồi $\rho_t$ `R4`, *Risk-Averse Discounting* $\exp(-\lambda_k U)$ `R3/L1`, khóa dương $\Phi_+ > 0$, đảo chiều $\widetilde{P}_\eta$) và **Lớp phản biện 2 (`TinyMLPPolicy`)**.
- [replica_scheduler.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/replica_scheduler.py): **Điểm móc 3** — `WorkflowPriorityReplicaScheduler(SarathiReplicaScheduler)` giữ nguyên 100% logic phần cứng Sarathi, tính trực tiếp $\rho_t$ cục bộ ($\kappa_{\text{ref}} = 4$), đo `time.perf_counter_ns()` cho **RQ6 / H5**, và sắp xếp hàng đợi cục bộ `_request_queue`.
- [events.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/events.py) & [simulator_engine.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/simulator_engine.py): **Điểm móc 2** — `ToolCallCompleteEvent`, `AgenticSimulator` (giữ nguyên `LORGlobalScheduler` push-based `R5a`, bắt hoàn tất từ `BatchEndEvent`, cache `RandomForrestExecutionTimePredictor` trong RAM mỗi worker), và `run_equivalence_validation_gate()` kiểm định tương đương 100.00% với Vidur gốc.
- [metrics_collector.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/metrics_collector.py): Tính đủ 4 nhóm metrics (`Mean/P50/P95/P99 WCT`, `SLR`, `Scaled-SLO Req95/99`, `Throughput`, `GPU Util`, `Batch Occupancy`, `KV-Cache Util`, `Preemptions`, `Queue Delay`, `Jain's Fairness`, `3-dim Overhead`) và mục tiêu trung bình hình học RART $\mathcal{L}(S)$.
- [rart_optimizer.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/rart_optimizer.py): Tối ưu **RART** song song qua `ProcessPoolExecutor` bền vững (Optuna TPE & CMA-ES).
- [run_vidur_experiments.py](file:///extend/Project_Specialized/Simulator/run_vidur_experiments.py): CLI điều phối toàn bộ 8 chặng (`equivalence`, `step1`, `step1_5`, `step2`, `step3`, `step4`, `step4_5`, `extensions`), lưu sạch vào `Results/vidur/Full_DAG/` và `Results/vidur/Partial_DAG/`.

### Tài liệu Kỹ thuật
- [Vidur_Implementation.md](file:///extend/Project_Specialized/Docs/Techincal_Docs/Simulator/vidur/Vidur_Implementation.md): Đặc tả kiến trúc 3 điểm móc, công thức toán học và hướng dẫn chạy thủ công chi tiết.

---

## 2. Kết quả Rà soát Logic Tĩnh (Không tự chạy script)
1. Xác minh trực tiếp sự tồn tại của `a100_pairwise_nvlink/{all_reduce,send_recv}.csv` và `A100PairwiseNvlinkNodeSKUConfig(num_devices_per_node=4)` khớp 100% cả `TP=1` lẫn tùy chọn `TP=4 Llama-3-70B`; xác nhận `skip_cpu_overhead_modeling=True` tránh lỗi thiếu thư mục `cpu_overhead/`.
2. Phát hiện và sửa ngay 1 điểm mất cân bằng mẫu Calibration trong `discover_scenarios(for_calibration_tuning=True)`: đổi từ lấy 6 kịch bản đầu của Tầng 1 (vốn chỉ lấy `alpha=0.5`) sang `t1[::2]` + chọn đủ 6 họ `WfInstances` xoay vòng 3 mức tải + 6 kịch bản đại diện Tầng 3 (`map_reduce`, `reflection`, `react_memoryful`, `react_memoryless`, `lats_tree` ở tải thấp/cao) $\rightarrow$ tập 18 kịch bản Calibration cân bằng tuyệt đối.

---

## 3. Hướng dẫn Bạn Tạo `vidur_venv` & Chạy Thủ công trên Ubuntu

```bash
# Bước 0: Tạo môi trường ảo Simulator/vidur_venv & cài Vidur gốc (chỉ làm 1 lần)
python3 -m venv Simulator/vidur_venv
source Simulator/vidur_venv/bin/activate
pip install --upgrade pip
pip install -r Simulator/requirements.txt
pip install -e Simulator/vidur --no-deps

# Bước 1 (Chặng 1 - Bắt buộc): Cổng Kiểm định Tương đương 100% & Đo Tốc độ
python Simulator/run_vidur_experiments.py --stage equivalence

# Bước 2 (Khuyên chạy thử nhanh toàn luồng ~1-2 phút/chặng):
python Simulator/run_vidur_experiments.py --stage step1 --quick --workers 8
python Simulator/run_vidur_experiments.py --stage step2 --quick --workers 8
python Simulator/run_vidur_experiments.py --stage step3 --quick --workers 8
python Simulator/run_vidur_experiments.py --stage step4 --quick --workers 8
python Simulator/run_vidur_experiments.py --stage step4_5 --quick --workers 8

# Bước 3: Chạy chính thức đầy đủ (bỏ --quick)
python Simulator/run_vidur_experiments.py --stage step1 --workers 8 --rart-trials 60
python Simulator/run_vidur_experiments.py --stage step1_5 --workers 8
python Simulator/run_vidur_experiments.py --stage step2 --workers 8 --rart-trials 60
python Simulator/run_vidur_experiments.py --stage step3 --workers 8 --rart-trials 60
python Simulator/run_vidur_experiments.py --stage step4 --workers 8 --rart-trials 100
python Simulator/run_vidur_experiments.py --stage step4_5 --workers 8
```
