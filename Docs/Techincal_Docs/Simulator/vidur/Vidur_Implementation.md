# Tài liệu Thiết kế & Hướng dẫn Hiện thực Simulator `Vidur` (Mục 3.2 — `Vidur_Implementation`)

## 1. Mở đầu & Nguyên tắc Kiến trúc

Tài liệu này mô tả tường minh toàn bộ thiết kế tích hợp **3 điểm móc sạch** lên bộ mô phỏng **`microsoft/vidur` (MLSys '24)**, cách hiện thực 6 Baselines + Giải thuật Lập lịch Thích nghi Họ 2, quy trình tối ưu **RART** (*Remove And Re-tune* — tối ưu lại tham số cho từng tập con đặc trưng) song song đa luồng, và hướng dẫn cài đặt môi trường ảo `Simulator/vidur_venv` cùng cách chạy thủ công trên Ubuntu cho **Mục 3.2** trong [PLAN.md](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L42-L47).

**Cam kết nguyên bản cốt lõi (`S3`, `S6`):**
- Thư mục [Simulator/vidur/](file:///extend/Project_Specialized/Simulator/vidur/) được giữ **nguyên bản 100%** (không sửa bất kỳ dòng mã nào trong lõi phần cứng GPU, *Continuous Batching*, *Chunked Prefill* kiểu Sarathi, *Block-based KV-Cache `MemoryPlanner`*, *Preemption*, hay `LORGlobalScheduler`).
- Toàn bộ phần mở rộng của Đồ án được cô lập hoàn toàn trong gói [Simulator/vidur_agentic/](file:///extend/Project_Specialized/Simulator/vidur_agentic/) và điểm vào dòng lệnh [Simulator/run_vidur_experiments.py](file:///extend/Project_Specialized/Simulator/run_vidur_experiments.py).

---

## 2. Cấu trúc Thư mục & Vai trò từng Module

```text
Simulator/
├── vidur/                             # Mã nguồn Microsoft Vidur gốc (MLSys '24, KHÔNG SỬA)
├── vidur_venv/                        # Môi trường ảo Python riêng cho Mục 3.2 (tạo thủ công)
├── vidur_cache/                       # Cache Random Forest ExecutionTimePredictor của Vidur
├── requirements.txt                   # Phụ thuộc Vidur + optuna, scipy, cma
├── run_vidur_experiments.py           # CLI điều phối toàn bộ Chặng 1 -> Chặng 3
└── vidur_agentic/                     # Gói mở rộng 3 điểm móc sạch của Đồ án
    ├── __init__.py
    ├── config.py                      # ObservationMode, PolicyConfig, SimulatorParams, VidurRuntimeConfig
    ├── workflow_manager.py            # Điểm móc 1 (Ground Truth): nạp WorkflowIR, retry/OR, mở khóa AND/OR
    ├── observation_wrapper.py         # Điểm móc 1 (Scheduler): trích xuất 8 Features, 0% Oracle Leakage
    ├── policies.py                    # 6 Baselines + Giải thuật Họ 2 (R1-R6) + Layer-2 Tiny MLP
    ├── replica_scheduler.py           # Điểm móc 3: WorkflowPriorityReplicaScheduler(SarathiReplicaScheduler)
    ├── events.py                      # Điểm móc 2: ToolCallCompleteEvent
    ├── simulator_engine.py            # Điểm móc 2: AgenticSimulator + Cổng Kiểm định Tương đương 100%
    ├── metrics_collector.py           # 4 nhóm chỉ số (Workflow, HPC, Fairness, 3-dim Overhead) + L(S)
    └── rart_optimizer.py              # Optuna TPE song song (ProcessPoolExecutor bền vững) + CMA-ES

Results/vidur/                         # Đầu ra thí nghiệm theo đúng PLAN.md §3.2
├── Full_DAG/
│   ├── equivalence_check.json         # Chặng 1: Kiểm định 100.00% tương đương & Zero-Oracle-Leakage
│   ├── step1_baselines/               # Bước 1: 6 Baselines trên Full DAG Test
│   ├── step1_5_characterization/      # Bước 1.5 (Phase A): Tương quan Spearman/Kendall với WCT
│   └── step2_ablation_rart/           # Bước 2 (Phase B): Ablation -> S_min^Full + Swap Test Lớp 1
└── Partial_DAG/
    ├── step3_partial_stress/          # Bước 3 (Phase C): Full->H2->H1->Frontier + Nhiễu -> S_min^Partial
    ├── step4_adaptive/                # Bước 4 (Phase D): Proposed Adaptive (S_min^Partial + U + rho_t)
    ├── step4_5_hpc_scalability/       # Bước 4.5: Mở rộng đa GPU 1x / 2x / 4x A100 Push LOR
    └── extensions/                    # Mở rộng: Lớp 2 Tiny MLP, Pareto (c), tùy chọn TP=4 Llama-3-70B
```

---

## 3. Chi tiết Kiến trúc 3 Điểm móc & Khóa Toán học (`R1–R6`)

### 3.1. Điểm móc 1 — Tách biệt Ground Truth & Vỏ Quan sát ([workflow_manager.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/workflow_manager.py), [observation_wrapper.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/observation_wrapper.py))
- **Tái hiện công bằng (*Deterministic Realizations*):** Số lần *retry*, nhánh chọn `OR` và sai số nhân độ dài sinh token $\hat{L}_{\text{out}}$ (`0%`, `±10%`, `±30%`, `×0.5`, `×2.0`) được rút mẫu tất định theo `realization_seed` duy nhất — bảo đảm mọi chính sách đối chứng và giải thuật đề xuất đối mặt **chính xác cùng một kịch bản thực thi**.
- **Bảo chứng *Zero Oracle Leakage*:** `ObservationWrapper` chỉ trả về `CandidateFeatures` (hoàn toàn không chứa `output_tokens_true`, `tool_delay_true_s`, `retry_targets` hay `chosen_or_child`), lọc đồ thị con đúng cửa sổ $\mathcal{I}_t \in \{\text{full}, \text{partial\_h1}, \text{partial\_h2}, \text{frontier\_only}\}$, và quy đổi độ dài sang giây bằng hàm Proxy $O(1)$ từ `Dataset/processed/simulator_params.json`.
- **Khóa toán học trực tuyến (`R1`, `R4`, `R6`):**
  - `OnlineToolStats`: *Empirical CDF* theo từng `tool_type` (cold-start $K = 30$), lấy $\max$ trên các cạnh ra nhìn thấy được và fallback toàn cục ở nút đích / `Frontier-only` (`R6`).
  - `U_struct`: tách entropy nhánh chọn `OR` ($\sum P_{\text{OR}} = 1$) và entropy nhị phân $H_2(p_{\text{retry}})$ ở chế độ `Partial`; dùng **xác suất sống sót thực nghiệm** $\hat{\mathbb{P}}(N > k \mid N \ge k)$ kèm khóa biên `count(N >= k) < 5 => 1.0` ở chế độ `Frontier-only` (`R1`).
  - `OnlineEtaEstimator`: ước lượng $\hat{\eta}_{\text{emp}} = -\text{Corr}(k, N-k)$ riêng theo từng `source_family`, chỉ đảo chiều $\widetilde{P}_\eta = 1 - \widetilde{P}$ khi đủ $\ge 30$ workflow hoàn tất cùng họ **và** $\hat{\eta}_{\text{emp}} < -0.05$ (*dead-zone*, `R4`).
  - `Waiting Time (W)`: chốt cứng $\tau_w = a_w$ (*thời điểm workflow đến hệ thống*) chia cho `H_age_s` từ `simulator_params.json` (`R6`).

### 3.2. Điểm móc 2 — Vòng lặp Sự kiện & `ToolCallCompleteEvent` ([events.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/events.py), [simulator_engine.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/simulator_engine.py))
- Trong `microsoft/vidur` gốc, lời gọi LLM hoàn tất bên trong `BatchEndEvent.handle_event()` (`event._batch.completed_requests`). `AgenticSimulator` lắng nghe ngay sau `BatchEndEvent`, cập nhật tập nút đã xong $\mathcal{C}_t$, kiểm tra *retry* và hội tụ `AND`/`OR`, rồi đặt lịch `ToolCallCompleteEvent(t_ready = t_now + T_tool_true)` vào hàng đợi ưu tiên `heapq`.
- **Tăng tốc RART không làm sai lệch mô phỏng:**
  - Bộ đệm `_PREDICTOR_CACHE` huấn luyện/nạp `RandomForrestExecutionTimePredictor` của `Vidur` **duy nhất 1 lần cho mỗi tiến trình worker**, sau đó tái sử dụng nguyên bản trong RAM qua hàng trăm lượt chạy Optuna.
  - Truyền đồng hồ `SimulationClock` cập nhật trước mỗi sự kiện xuống Điểm móc 3 mà không sửa chữ ký hàm `on_schedule()` của `Vidur`.
  - Chạy `SimulationConfig` của Vidur trong thư mục tạm `TemporaryDirectory` với đường dẫn tuyệt đối tới `Simulator/vidur/data/profiling/...` để không phát sinh hàng trăm thư mục rỗng trên ổ đĩa.

### 3.3. Điểm móc 3 — `WorkflowPriorityReplicaScheduler` & 6 Baselines + Họ 2 ([policies.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/policies.py), [replica_scheduler.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/replica_scheduler.py))
- Kế thừa trực tiếp `SarathiReplicaScheduler` (giữ nguyên 100% logic *Continuous Batching*, *Chunked Prefill*, *MemoryPlanner* KV-cache, và *Preemption*) và giữ nguyên **100% `LORGlobalScheduler` (Push `LOR`)** cho đa GPU Bước 4.5 (`R5a`).
- Tính áp lực phần cứng HPC cục bộ trực tiếp từ nội bộ replica (`S4`, `R6`):
  $$\rho_t = \max\!\left(\frac{\text{num\_allocated\_blocks}}{\text{num\_blocks}},\; \min\!\left(1.0,\; \frac{\text{pending\_tokens}}{\text{chunk\_size} \cdot 4}\right)\right)$$
- Tính hàm ưu tiên **Họ 2**:
  $$\text{Score}(r, t) = \big(1 + \theta_W \log(1 + W(w, t))\big) \cdot \big(\epsilon_0 + \Phi(r, t; U, \rho_t)\big)$$
  với nội suy lồi không âm $w_{k,0}(\rho_t) = (1 - \rho_t)w_k^{\text{low}} + \rho_t w_k^{\text{high}}$ (`R4`) và cổng chiết khấu tránh rủi ro $w_k(U, \rho_t) = w_{k,0}(\rho_t)\exp(-\lambda_k U)$ cho $k \in \{C, D, R\}$ (`R3`, ghi nhận giới hạn tại [Limitation.md — L1](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Limitation.md)).
- Đo thời gian ra quyết định thực tế bằng `time.perf_counter_ns()` trên mỗi lần sắp xếp hàng đợi để thu thập `mean_decision_overhead_us` và `p95_decision_overhead_us` (trả lời **RQ6 / H5**).

---

## 4. Hướng dẫn Tạo Môi trường Ảo (`vidur_venv`) & Chạy Thủ công trên Ubuntu

> [!IMPORTANT]
> Theo đúng quy định trong [CONTRACT.md](file:///extend/Project_Specialized/.agent/rules/CONTRACT.md#L12) và [PLAN.md (§3.2)](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L45), toàn bộ các lệnh cài đặt `Simulator/vidur_venv` và chạy thực nghiệm dưới đây **do bạn chủ động thực hiện thủ công** tại thư mục gốc dự án (`/extend/Project_Specialized`). Yêu cầu đã chạy xong Mục 3.1 (đã có `Dataset/processed/`).

### Bước 0 — Tạo môi trường ảo `Simulator/vidur_venv` & cài `Vidur` (Chỉ làm 1 lần)
```bash
# 1. Tạo và kích hoạt môi trường ảo riêng cho Simulator
python3 -m venv Simulator/vidur_venv
source Simulator/vidur_venv/bin/activate

# 2. Cập nhật pip và cài toàn bộ thư viện phụ thuộc (Vidur + Optuna + SciPy + CMA-ES)
pip install --upgrade pip
pip install -r Simulator/requirements.txt

# 3. Cài mã nguồn Microsoft Vidur gốc ở chế độ editable (không cài đè dependency)
pip install -e Simulator/vidur --no-deps
```
*(Lưu ý Git: nên bổ sung `Simulator/vidur_venv/` và `Simulator/vidur_cache/` vào `.gitignore` ở thư mục gốc để không commit thư viện ảo lên Git).*

### Bước 1 (BẮT BUỘC — Chặng 1): Chạy Cổng Kiểm định Tương đương 100% & Đo Tốc độ
```bash
python Simulator/run_vidur_experiments.py --stage equivalence
```
**Tiêu chí vượt cổng (kiểm tra trong `Results/vidur/Full_DAG/equivalence_check.json`):**
- `equivalence_passed: true` và mọi `max_abs_diffs` bằng `0.0`.
- `zero_oracle_leakage_passed: true`.
- Xem thời gian chạy 1 kịch bản 200 workflows (`wall_clock_s`) để xác nhận thông số `--workers 8`.

### Bước 2 — Chạy kiểm thử nhanh toàn luồng (`--quick`, ~1–2 phút/chặng) trước khi chạy Full
Khuyên chạy nhanh trước 1 vòng với cờ `--quick` để xác minh định dạng đầu ra trên cả `Full_DAG/` và `Partial_DAG/`:
```bash
python Simulator/run_vidur_experiments.py --stage step1 --quick --workers 8
python Simulator/run_vidur_experiments.py --stage step2 --quick --workers 8
python Simulator/run_vidur_experiments.py --stage step3 --quick --workers 8
python Simulator/run_vidur_experiments.py --stage step4 --quick --workers 8
python Simulator/run_vidur_experiments.py --stage step4_5 --quick --workers 8
```

### Bước 3 — Chạy Trục Thực nghiệm Chính Đầy đủ (Bỏ `--quick`)
Sau khi kiểm tra `--quick` sạch 100%, chạy tuần tự từng chặng chính (mỗi chặng tự đọc cấu hình tối ưu của chặng trước từ `Results/vidur/`):
```bash
# Chặng 2 — Full DAG (lưu vào Results/vidur/Full_DAG/)
python Simulator/run_vidur_experiments.py --stage step1 --workers 8 --rart-trials 60
python Simulator/run_vidur_experiments.py --stage step1_5 --workers 8
python Simulator/run_vidur_experiments.py --stage step2 --workers 8 --rart-trials 60

# Chặng 2–3 — Partial Info, Adaptive & HPC Multi-GPU (lưu vào Results/vidur/Partial_DAG/)
python Simulator/run_vidur_experiments.py --stage step3 --workers 8 --rart-trials 60
python Simulator/run_vidur_experiments.py --stage step4 --workers 8 --rart-trials 100
python Simulator/run_vidur_experiments.py --stage step4_5 --workers 8

# Mở rộng sau khi trục chính ổn định (Lớp 2 Tiny MLP, Pareto Mục tiêu c; thêm --include-70b nếu muốn chạy TP=4 Llama-3-70B)
python Simulator/run_vidur_experiments.py --stage extensions --workers 8 --rart-trials 60
```

*(Khi xong, thoát môi trường ảo bằng lệnh `deactivate`.)*

---

## 5. Kết luận
Bộ mã nguồn mở rộng [Simulator/vidur_agentic/](file:///extend/Project_Specialized/Simulator/vidur_agentic/) và bộ điều phối [Simulator/run_vidur_experiments.py](file:///extend/Project_Specialized/Simulator/run_vidur_experiments.py) kết nối khép kín đầu ra `Dataset/processed/` của Mục 3.1 với lõi `microsoft/vidur` nguyên bản, đáp ứng trọn vẹn từ Chặng 1 (Equivalence Gate) tới Bước 4.5 (HPC Multi-GPU `1×/2×/4× A100`) và xuất dữ liệu chuẩn hóa sẵn sàng cho **Mục 3.3 (Phân tích số liệu & Trực quan hóa)** tại `Results/vidur/`.
