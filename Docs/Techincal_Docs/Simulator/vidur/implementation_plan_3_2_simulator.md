# Kế hoạch Hiện thực Mục 3.2: Tích hợp Simulator `microsoft/vidur` & Giải thuật Lập lịch Thích nghi

## 1. Mô tả Mục tiêu (*Goal Description*)

Hiện thực hóa trọn vẹn **Mục 3.2** trong [PLAN.md](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L42-L47), tuân thủ 100% các quyết định đã chốt trong [Methodology_Resolution.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Methodology_Resolution.md) (`D1–D10`), [Simulator_Resolution.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Simulator_Resolution.md) (`S1–S7`), [Respone_Self_Review_2.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Respone_Self_Review_2.md) (`R1–R6`) và [Limitation.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Limitation.md) (`L1–L4`):

1. **Giữ nguyên 100% lõi `Simulator/vidur/`** (*Continuous Batching*, *Chunked Prefill* kiểu Sarathi, *Block-based KV-Cache `MemoryPlanner`*, *Preemption*, *Random Forest `ExecutionTimePredictor`*, và `LORGlobalScheduler` push-based).
2. **Đóng gói toàn bộ phần mở rộng trong `Simulator/vidur_agentic/`** với đúng **3 điểm móc sạch**:
   - **Điểm móc 1 (`WorkflowDAGManager` + `ObservationWrapper`):** Nạp `WorkflowIR` `.jsonl` từ `Dataset/processed/`, bảo chứng **Zero Oracle Leakage** (lọc $\mathcal{I}_t$, tiêm nhiễu $\hat{L}_{\text{out}}$ công bằng theo seed, tính trực tuyến *Empirical CDF* theo `tool_type`, $\hat{\mathbb{P}}(N>k \mid N\ge k)$ có khóa biên $<5 \Rightarrow 1.0$, $\hat{\eta}_{\text{emp}}$ có *dead-zone*, và dùng hàm Proxy $O(1)$ từ `simulator_params.json`).
   - **Điểm móc 2 (`AgenticSimulator` + `ToolCallCompleteEvent`):** Lắng nghe các request hoàn tất từ `BatchEndEvent.handle_event()`, xử lý *retry* / rẽ nhánh `AND`/`OR`, đặt lịch `ToolCallCompleteEvent(t_ready = t_now + T_tool_true)` trước khi nhả nút con vào `RequestArrivalEvent`, và cập nhật đồng hồ mô phỏng `clock.now` cho tầng lập lịch.
   - **Điểm móc 3 (`WorkflowPriorityReplicaScheduler` kế thừa `SarathiReplicaScheduler`):** Giữ nguyên 100% logic phần cứng GPU/KV-cache của Sarathi, chỉ chèn bước sắp xếp lại hàng đợi cục bộ `self._request_queue` theo **6 Baselines** (`FIFO`, `SJF`, `Req-Priority`, `Autellix ATLAS/PLAS`, `HEFT Rank`, `Full-State RART`) hoặc **Giải thuật Chính Họ 2** (`g_W × Φ_+(U, ρ_t)` kèm nội suy lồi $\rho_t$, cổng chiết khấu tránh rủi ro $\exp(-\lambda_k U)$, đảo chiều $\widetilde{P}_\eta$, Swap Test Lớp 1 và đo `time.perf_counter_ns()` cho RQ6).
3. **Bộ điều phối thực nghiệm & tối ưu RART song song (`Simulator/run_vidur_experiments.py`):** Phủ khép kín từ **Chặng 1** (*Cổng Kiểm định Tương đương 100% với Vidur gốc* + *Kiểm tra Zero Oracle Leakage*), **Bước 1 & 1.5** (6 Baselines + Phase A Characterization Spearman/Kendall), **Bước 2 + Lớp 1** (RART Ablation dưới *Full DAG* $\to S_{\min}^{\text{Full}}$ + Swap Test), **Bước 3–4** (*Partial Info / Frontier-only* + DAG động $\to S_{\min}^{\text{Partial}}$ + Adaptive `U`-Gating & $\rho_t$), **Bước 4.5** (Mở rộng đa GPU `1× / 2× / 4× A100` Push `LOR`), và mở rộng (Lớp 2 Tiny MLP, Pareto Mục tiêu c). Xuất kết quả chuẩn hóa vào `Results/vidur/Full_DAG/` và `Results/vidur/Partial_DAG/`.
4. **Môi trường ảo `Simulator/vidur_venv`, `Simulator/requirements.txt` và Tài liệu kỹ thuật** tại [Vidur_Implementation.md](file:///extend/Project_Specialized/Docs/Techincal_Docs/Simulator/vidur/Vidur_Implementation.md).

### Các Phát hiện Quan trọng khi Đọc Mã nguồn `Simulator/vidur/` (Quyết định Thiết kế)
1. **Request hoàn tất trong `BatchEndEvent` (không có `RequestEndEvent` riêng):** Trong [batch_end_event.py](file:///extend/Project_Specialized/Simulator/vidur/vidur/events/batch_end_event.py#L25-L34), sau khi `self._batch.on_batch_end(self.time)` chạy xong, `self._batch.completed_requests` chứa chính xác danh sách các `Request` vừa sinh xong token cuối. Điểm móc 2 bắt ngay sau `BatchEndEvent.handle_event()` trong vòng lặp `heapq` của `AgenticSimulator` sẽ vừa sạch sẽ vừa bảo đảm đồng bộ 100% thời điểm hoàn tất.
2. **Đọc áp lực phần cứng HPC $\rho_t$ trực tiếp từ `SarathiReplicaScheduler`:** Trong [base_replica_scheduler.py](file:///extend/Project_Specialized/Simulator/vidur/vidur/scheduler/replica_scheduler/base_replica_scheduler.py#L54-L82) và [sarathi_replica_scheduler.py](file:///extend/Project_Specialized/Simulator/vidur/vidur/scheduler/replica_scheduler/sarathi_replica_scheduler.py#L156-L186), các thuộc tính `self._num_allocated_blocks`, `self._config.num_blocks`, `self._config.chunk_size` và `self._request_queue` đều truy cập được trực tiếp $\rightarrow$ tính chính xác $\rho_t = \max\big(\text{num\_allocated\_blocks}/\text{num\_blocks},\; \min(1, \text{pending\_tokens}/(\text{chunk\_size} \cdot 4))\big)$ ngay trong `_get_next_batch()`.
3. **Truyền đồng hồ `current_time` mà không sửa `ReplicaScheduleEvent`:** Trong Vidur gốc, `replica_scheduler.on_schedule()` không nhận tham số `time`. `AgenticSimulator` chia sẻ một đối tượng đồng hồ nhẹ `SimulationClock` (`clock.now = event._time`) xuống `WorkflowPriorityReplicaScheduler` trước mỗi sự kiện $\rightarrow$ không cần sửa bất kỳ dòng nào của `Simulator/vidur/`.
4. **Tránh lỗi đường dẫn tương đối & tăng tốc RART gấp 5–10×:**
   - Vidur mặc định dùng đường dẫn tương đối `"./data/profiling/..."` trong `BaseExecutionTimePredictorConfig`; bộ dựng cấu hình của ta sẽ truyền **đường dẫn tuyệt đối** tới `Simulator/vidur/data/profiling/...` để chạy được từ mọi thư mục.
   - `vidur.simulator.Simulator.__init__` đăng ký `atexit.register(self._write_output)` vẽ biểu đồ Plotly/Matplotlib mỗi lần chạy; `AgenticSimulator` tắt hoàn toàn `atexit` plotting và **tái sử dụng `ExecutionTimePredictor` đã huấn luyện (Random Forest)** theo từng tiến trình worker song song, giúp mỗi lượt chạy mô phỏng RART chỉ tốn vài trăm mili-giây thay vì tốn 3–5 giây khởi tạo lại Random Forest!

---

## 2. Những Điểm Cần Người Dùng Xem Xét & Quyết Định (*User Review Required*)

> [!IMPORTANT]
> **Điểm 1 — Cô lập toàn bộ mã nguồn mới tại `Simulator/vidur_agentic/` (giữ nguyên 100% `Simulator/vidur/`):**
> Hiện tại [.gitignore](file:///extend/Project_Specialized/.gitignore#L1) đang bỏ qua `Simulator/vidur/`. Nếu ta sửa trực tiếp bên trong `Simulator/vidur/`, code mới sẽ bị Git bỏ qua và khó kiểm soát ranh giới với mã nguồn Microsoft gốc. Đặt toàn bộ gói mở rộng tại **`Simulator/vidur_agentic/`**, entrypoint tại **`Simulator/run_vidur_experiments.py`**, phụ thuộc tại **`Simulator/requirements.txt`** và môi trường ảo tại **`Simulator/vidur_venv/`** (cài Vidur ở chế độ editable `pip install -e Simulator/vidur`) giúp: *(i)* `Simulator/vidur/` nguyên bản 100% để đối chứng trước Hội đồng, và *(ii)* toàn bộ mã nguồn của đồ án được quản lý gọn trên Git. Bạn đồng ý cấu trúc này không?

> [!IMPORTANT]
> **Điểm 2 — Ngân sách mặc định cho tối ưu RART (`Optuna TPE`) & Song song hóa trên Ryzen 7 9800X3D:**
> Đề xuất các tham số CLI mặc định (có thể ghi đè tùy ý khi chạy):
> - `--workers 8`: chạy song song 8 tiến trình độc lập (mỗi tiến trình giữ sẵn 1 bản `ExecutionTimePredictor` trong RAM để tránh tốn thời gian nạp lại Random Forest; an toàn với 64GB DDR5 và 8C/16T 9800X3D).
> - `--rart-trials 60` cho Bước 2 (*Full DAG*, 1–5 tham số mỗi tập con) và `--rart-trials 100` cho Bước 4 (*Adaptive `U` + $\rho_t$*, 8–12 tham số).
> - Chế độ **nhanh để kiểm chứng pipeline (`--quick`)**: cho phép chạy thử với `10 trials` và tập con đại diện kịch bản để kiểm tra toàn bộ pipeline trong ~1–2 phút trước khi chạy full!

> [!NOTE]
> **Điểm 3 — Quy ước lưu trữ kết quả tại `Results/vidur/` (khớp `PLAN.md §3.2`):**
> Toàn bộ kết quả JSON/CSV/Manifest đầu ra được tách rõ làm 2 thư mục gốc theo đúng `PLAN.md §3.2`:
> - `Results/vidur/Full_DAG/`: Chặng 1 (*Equivalence & Zero-Leakage Gate*), Bước 1 (*6 Baselines*), Bước 1.5 (*Phase A Characterization*), Bước 2 (*RART Feature Ablation $\to S_{\min}^{\text{Full}}$ + Lớp 1 Swap Test + 3-dim Overhead*).
> - `Results/vidur/Partial_DAG/`: Bước 3 (*Partial H=1,2 / Frontier-only + Nhiễu + CV Sweep $\to S_{\min}^{\text{Partial}}$*), Bước 4 (*Adaptive `U`-Gating + $\rho_t$ trên 1× A100*), Bước 4.5 (*Multi-GPU `1× / 2× / 4× A100` Push `LOR`*), và `extensions/` (*Lớp 2 Tiny MLP*, *Pareto Mục tiêu c*).

---

## 3. Kiến trúc Tích hợp 3 Điểm móc & Luồng Dữ liệu

```mermaid
flowchart TD
    subgraph Inputs["Đầu vào đã chuẩn hóa từ Mục 3.1"]
        IR["Dataset/processed/{calibration,test}/tier{1,2,3}/*.jsonl"]
        SP["Dataset/processed/simulator_params.json (Proxy c0..c3, H_age, kappa_ref)"]
    end

    subgraph Plugin["Gói Mở rộng Mới: Simulator/vidur_agentic/"]
        M1["Điểm móc 1: WorkflowDAGManager + ObservationWrapper (Lọc I_t, Nhiễu L_out, Online CDF/Survival/eta, Proxy O(1))"]
        POL["policies.py (6 Baselines + Họ 2: g_W x Phi_+(U, rho_t) + Swap Test + Tiny MLP)"]
        M3["Điểm móc 3: WorkflowPriorityReplicaScheduler (kế thừa SarathiReplicaScheduler, đọc rho_t cục bộ, đo perf_counter_ns)"]
        M2["Điểm móc 2: AgenticSimulator + ToolCallCompleteEvent (lắng nghe BatchEndEvent, xử lý Retry/AND/OR, đẩy T_tool_true)"]
        MET["metrics_collector.py (WCT Mean/P95/P99, SLR, Throughput, GPU/KV Util, Preemptions, Jain Fairness, 3-dim Overhead)"]
        RART["rart_optimizer.py (Optuna TPE song song 8 workers + CMA-ES Lớp 2)"]
    end

    subgraph VidurCore["Lõi Simulator/vidur/ Nguyên bản 100% (KHÔNG SỬA FILE)"]
        LOR["LORGlobalScheduler (Push-based 1x/2x/4x A100)"]
        SAR["SarathiReplicaScheduler (Continuous Batching, Chunked Prefill, MemoryPlanner, Preemption)"]
        RF["RandomForrestExecutionTimePredictor (Cache 1 lần / worker)"]
    end

    subgraph Results["Đầu ra Kết quả: Results/vidur/"]
        RFULL["Results/vidur/Full_DAG/ (Gate, Bước 1, 1.5, 2 + Lớp 1)"]
        RPART["Results/vidur/Partial_DAG/ (Bước 3, 4, 4.5, Mở rộng)"]
    end

    IR & SP --> M1
    M1 -->|"Vector State sạch (0% Oracle Leakage)"| POL
    POL --> M3
    M3 -->|"Ghi đè sắp xếp _request_queue"| SAR
    SAR -.->|"Phản hồi HPC: KV_Block_Util & Batch Pressure -> rho_t"| M3
    LOR --> M3
    SAR <--> RF
    SAR -->|"BatchEndEvent.completed_requests"| M2
    M2 -->|"t_ready = t_now + T_tool_true"| M1
    M2 --> MET
    MET --> RART
    MET & RART --> RFULL & RPART
```

---

## 4. Thay đổi Đề xuất (*Proposed Changes*)

Tuân thủ [PLAN.md (§3.2)](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L42-L47): không viết file testcase (`tests/`), giữ nguyên 100% lõi `Simulator/vidur/`, đặt mã mới tại `Simulator/vidur_agentic/` và `Simulator/run_vidur_experiments.py`, kèm `Simulator/requirements.txt` (cho `vidur_venv`) và tài liệu kỹ thuật tại `Docs/Techincal_Docs/Simulator/vidur/Vidur_Implementation.md`.

---

### Thành phần 1: Môi trường & Cấu hình Vidur (`Simulator/`)

#### [NEW] `Simulator/requirements.txt`
Khai báo đầy đủ thư viện phụ thuộc của `microsoft/vidur` cộng thêm 3 gói phục vụ Mục 3.2 (`optuna` cho RART Bayesian Optimization, `scipy` cho tương quan Spearman/Kendall Bước 1.5, và `cma` cho Lớp phản biện 2 Tiny MLP), kèm hướng dẫn cài `pip install -e Simulator/vidur` bên trong `Simulator/vidur_venv`.

#### [NEW] `Simulator/vidur_agentic/__init__.py`
Khởi tạo gói `vidur_agentic`.

#### [NEW] `Simulator/vidur_agentic/config.py`
Quản lý toàn bộ cấu hình mô phỏng và bảng tham số của giải thuật:
- `ObservationMode`: `"full"`, `"partial_h1"`, `"partial_h2"`, `"frontier_only"`.
- `PolicyConfig`: định danh chính sách (`fifo`, `sjf`, `req_priority`, `autellix`, `heft`, `family2`, `tiny_mlp`), tập đặc trưng hoạt động `active_features` (ví dụ `{"C", "D", "P", "R", "W"}`), bật/tắt `use_u_gating`, `use_load_adaptation`, `use_p_eta_flip`, tùy chọn Swap Test (`c_variant ∈ {"canonical", "depth", "float"}`, `w_variant ∈ {"wf_log", "call_wait", "linear_add"}`), và vector tham số (`w_low`, `w_high`, `lambda_u`, `theta_w`, `theta_req`, `autellix_beta`).
- `VidurRuntimeConfig`: xây dựng `SimulationConfig` của `Vidur` với **đường dẫn tuyệt đối** tới `Simulator/vidur/data/profiling/...`, hỗ trợ `num_replicas ∈ {1, 2, 4}`, `device = "a100"`, `model_name = "meta-llama/Meta-Llama-3-8B"` (và tùy chọn `Meta-Llama-3-70B` `TP=4`), `LORGlobalSchedulerConfig`, `SarathiSchedulerConfig(chunk_size=512, batch_size_cap=128)`, và `MetricsConfig(write_metrics=False, store_plots=False, enable_chrome_trace=False)` để tránh tạo file rác khi chạy hàng trăm lượt RART.

---

### Thành phần 2: Điểm móc 1 — Quản lý DAG & Vỏ Quan sát Chống Rò rỉ (`Simulator/vidur_agentic/`)

#### [NEW] `Simulator/vidur_agentic/workflow_manager.py`
Quản lý trạng thái thật (*ground-truth*) của toàn bộ các workflow trong một lượt mô phỏng:
- Nạp file `.jsonl` `WorkflowIR` và tạo ánh xạ `request_id <-> (wf_id, node_id, attempt)`.
- Tiền sinh *deterministic runtime realizations* (cố định theo `seed` để mọi scheduler gặp **đúng cùng 1 nhánh OR, cùng số lần retry và cùng sai số ước lượng $\hat{L}_{\text{out}}$**, đảm bảo công bằng tuyệt đối theo `Plan110.md §8.6`):
  - Nhánh `OR`: chọn sẵn 1 nhánh con theo `branch_prob` (ẩn hoàn toàn với Scheduler cho tới khi nút cha hoàn tất!).
  - Vòng lặp `retry`: rút mẫu số lần lặp `0..max_retries` theo `retry_prob` (ẩn hoàn toàn với Scheduler cho tới khi nút chạy xong!).
  - Sai số dự đoán độ dài đầu ra $\hat{L}_{\text{out}}$: hỗ trợ chế độ `0%` (Full chính xác), nhiễu nhân đồng đều/Gauss $\pm 10\%\text{–}30\%$ (`HexAGenT Table 5`), và nhiễu cực đoan `×0.5 / ×2.0` (`FATE Table 11`).
- Xử lý sự kiện `on_request_completed(current_time, request)`: cập nhật $\mathcal{C}_t$, tính thời gian dịch vụ tích lũy $S_w(t)$ và **critical-path attained service** (dành riêng cho Baseline `Autellix`), kiểm tra retry, mở khóa nút con theo ngữ nghĩa `AND`/`OR`, và trả về danh sách các `ToolCallSpec(t_ready = current_time + T_tool_true, ...)` mới phát sinh.
- Khi toàn bộ nhánh hoạt động của workflow $w$ hoàn tất, ghi nhận `completed_at_w` $\rightarrow$ tính `WCT_w = completed_at_w - arrival_time_w`.

#### [NEW] `Simulator/vidur_agentic/observation_wrapper.py`
Tầng trích xuất 8 Features trực tuyến với **bảo chứng 0% Oracle Leakage** (đúng `Methodology_Resolution.md §3.2–§3.3` & `R1–R6`):
- **Chỉ nhận thông tin hợp lệ từ `WorkflowDAGManager`:** không bao giờ đọc `output_tokens_true`, `tool_delay_true_s`, hay các nút/cạnh nằm ngoài cửa sổ quan sát $\mathcal{I}_t$.
- **Trạng thái thống kê trực tuyến (chỉ cập nhật sau khi sự kiện hoàn tất):**
  1. `OnlineToolStats`: lưu mẫu $T_{\text{tool}}$ đã quan sát theo từng `tool_type` (kèm kho toàn cục cho *cold-start* $K=30$), cung cấp $\hat{d}_{\text{tool}}$ (trung bình thực nghiệm) và $\text{CV}_{\text{emp}}$ theo quy tắc $\max$ trên các cạnh ra / fallback toàn cục (`R6`).
  2. `OnlineWorkflowSizeStats`: lưu kích thước $N$ của các workflow đã hoàn tất để tính xác suất sống sót thực nghiệm $\hat{\mathbb{P}}(N > k \mid N \ge k)$ cho chế độ `Frontier-only`, với khóa biên mẫu nhỏ `count(N >= k) < 5 => 1.0` (`R1`).
  3. `OnlineEtaEstimator`: cập nhật hệ số nhớ $\hat{\eta}_{\text{emp}} = -\text{Corr}(k, N-k)$ theo từng `source_family` từ các workflow đã hoàn tất; chỉ kích hoạt đảo chiều $\widetilde{P}_\eta = 1 - \widetilde{P}$ khi đủ $\ge 30$ workflow hoàn tất cùng họ **và** $\hat{\eta}_{\text{emp}} < -0.05$ (`R4`).
- **Hàm tính 5 Core States + `U` (đều dùng hàm Proxy $O(1)$ từ `simulator_params.json`):**
  - `C`: *Weighted Remaining Critical Path* (`HEFT rank_u`) trên đồ thị con nhìn thấy $\mathcal{I}_t$; hỗ trợ thêm 2 biến thể Swap Test Lớp 1: `C_depth` (*unweighted topological depth* — Helium) và `C_float` ($1 - \text{TF}/L_{\max}$ — CPM 1959).
  - `D`: *Immediate Unlockable Fan-out* (TOPAS Eq. 11, tách đúng `AND` vs. `OR`, bằng `0` dưới `Frontier-only`).
  - `P`: $S_w / (S_w + \hat{R}_w)$ dưới `full`, hoặc $S_w(t)$ dưới `partial`/`frontier_only` (áp dụng $\widetilde{P}_\eta$ sau chuẩn hóa trong hàng đợi).
  - `R`: $\sum_{u \in \text{Pending}_{\mathcal{I}_t}(w)} \hat{w}_u$ (định hướng $\widetilde{R}_{\text{short}} = 1 - \widetilde{R}$).
  - `W`: chốt cứng $(t - a_w) / H_{\text{age}}$ (`R6`), hỗ trợ thêm 2 biến thể Swap Test Lớp 1: `W_call_wait` ($(t - t_{\text{req\_ready}})/H_{\text{age}}$) và cộng tuyến tính `W_linear_add`.
  - `U`: $U = \max(U_{\text{time}}, U_{\text{struct}}) \in [0, 1]$ với $U_{\text{time}} = \frac{\text{CV}_{\text{emp}}}{1 + \text{CV}_{\text{emp}}}$ và $U_{\text{struct}}$ tách entropy nhánh `OR` / $H_2(p_{\text{retry}})$ ở `Partial` hoặc $\hat{\mathbb{P}}(N > k \mid N \ge k)$ ở `Frontier-only` (`R1`).
- Cung cấp cờ kiểm định tĩnh `verify_zero_oracle_leakage()` xác nhận đối tượng quan sát truyền cho Scheduler không chứa bất kỳ trường `*_true` nào.

---

### Thành phần 3: Điểm móc 2 & 3 — Bộ lập lịch, Sự kiện Tool & Vòng lặp Simulator (`Simulator/vidur_agentic/`)

#### [NEW] `Simulator/vidur_agentic/policies.py`
Hiện thực sạch toàn bộ thuật toán chấm điểm hàng đợi (đều nhận đầu vào là tập vector đặc trưng từ `ObservationWrapper` + áp lực $\rho_t$ từ `ReplicaScheduler` và trả về điểm ưu tiên cho từng request trong $\mathcal{R}_t$):
- **6 Baselines:** `fifo`, `sjf`, `req_priority` (1 tham số aging `theta_req`), `autellix` (*critical-path attained service* + anti-starvation `wait/service >= beta`), `heft` (`C` giảm dần), `full_state_rart` (Họ 2 trên `{C,D,P,R,W}`, trọng số tĩnh).
- **Giải thuật Chính Họ 2 (`Family2Policy`):**
  - Chuẩn hóa trong hàng đợi $\mathcal{R}_t$ về $[0, 1]$ (`min-max` có bảo vệ $\epsilon = 10^{-9}$, tất cả bằng nhau $\Rightarrow 0.5$), áp dụng $\widetilde{R}_{\text{short}} = 1 - \widetilde{R}$ và $\widetilde{P}_\eta$.
  - Nội suy lồi không âm $w_{k,0}(\rho_t) = (1 - \rho_t) w_k^{\text{low}} + \rho_t w_k^{\text{high}}$ (`R4`).
  - Cổng chiết khấu tránh rủi ro $w_k(U, \rho_t) = w_{k,0}(\rho_t)\exp(-\lambda_k U(r, t))$ cho $k \in \{C, D, R\}$ (`R3` / `L1`).
  - Khóa dương $\Phi_+ = \epsilon_0 + \Phi > 0$ rồi nhân $g_W = 1 + \theta_W \log(1 + W)$ (hoặc cộng tuyến tính khi chạy Swap Test `W_linear_add`).
- **Lớp phản biện 2 (`TinyMLPPolicy`):** Mạng nơ-ron 2 lớp gọn nhẹ viết thuần `numpy` (tối ưu bằng CMA-ES, kiến trúc `[d_in -> 8 -> 1]` với `tanh`, `O(1)` tính toán).

#### [NEW] `Simulator/vidur_agentic/replica_scheduler.py`
Hiện thực **Điểm móc 3 — `WorkflowPriorityReplicaScheduler(SarathiReplicaScheduler)`**:
- Kế thừa trực tiếp `SarathiReplicaScheduler`, giữ nguyên **100%** các hàm `_can_allocate_request`, `_allocate_request`, `on_batch_end`, `_get_request_next_num_tokens` và cơ chế *preemption* (`restart()`).
- Đăng ký vào `ReplicaSchedulerRegistry` dưới một loại cấu hình mở rộng (hoặc gắn động trong `AgenticSimulator` mà không cần sửa file `replica_scheduler_type.py` của `Vidur` gốc!).
- Trong `_get_next_batch()`:
  1. Nếu `policy != "fifo"` và `len(self._request_queue) > 1`:
     - Tính tín hiệu áp lực phần cứng cục bộ:
       $$\rho_t = \max\!\left(\frac{\text{num\_allocated\_blocks}}{\text{num\_blocks}},\; \min\!\left(1.0,\; \frac{\text{pending\_tokens}}{\text{chunk\_size} \cdot 4}\right)\right)$$
     - Bấm giờ bằng `time.perf_counter_ns()` quanh `observation_wrapper.extract_batch_features(...) + policy.score_queue(...)` và cộng dồn vào bộ đo **Compute Decision Latency (`µs/req`)**.
     - Sắp xếp lại `self._request_queue` theo thứ tự ưu tiên giảm dần (phá hòa bằng `(req.arrived_at, req.id)`).
  2. Gọi `super()._get_next_batch()` nguyên bản của `SarathiReplicaScheduler`!
- Ghi nhận thống kê phần cứng trực tiếp: chuỗi `KV_Block_Util`, `batch_occupancy`, số lượt `preemption` (`request.num_restarts`), và tổng thời gian GPU bận (*GPU Utilization*).

#### [NEW] `Simulator/vidur_agentic/events.py` & `Simulator/vidur_agentic/simulator_engine.py`
Hiện thực **Điểm móc 2 — `ToolCallCompleteEvent` & `AgenticSimulator`**:
- `ToolCallCompleteEvent(BaseEvent)`: sự kiện đánh thức nút con đúng tại `t_ready = t_now + T_tool_true`, cập nhật `OnlineToolStats` của `ObservationWrapper`, tạo `vidur.entities.Request` tương ứng và trả về `[RequestArrivalEvent(t_ready, req)]`.
- `PredictorCache`: quản lý cache `RandomForrestExecutionTimePredictor` trong RAM theo khóa `(device, model, tp, scheduler_type, block_size, max_tokens)` để **mỗi tiến trình worker chỉ huấn luyện/nạp Random Forest duy nhất 1 lần** cho hàng trăm lượt mô phỏng!
- `AgenticSimulator`:
  - Khởi tạo `Cluster`, `LORGlobalScheduler` nguyên bản (thay thế các replica scheduler bên trong bằng `WorkflowPriorityReplicaScheduler` giữ nguyên 100% `MemoryPlanner` và `ExecutionTimePredictor`), và đẩy các nút nguồn của `WorkflowIR` vào hàng đợi `heapq`.
  - Chạy vòng lặp `heapq` giống hệt `vidur.simulator.Simulator.run()`, cập nhật `clock.now = event._time`, lắng nghe `BatchEndEvent` để gọi `WorkflowDAGManager.on_request_completed(...)` và đẩy `ToolCallCompleteEvent` (hoặc `RequestArrivalEvent` khi $T_{\text{tool}} = 0$) vào `heapq`.
  - Hỗ trợ chế độ **Equivalence Mode** (chạy cùng tập request phẳng 1 nút/workflow qua cả `vidur.simulator.Simulator` nguyên bản và `AgenticSimulator(policy="fifo")` để đối khớp từng request tới sai số `0.0`).

---

### Thành phần 4: Bộ Thu thập Metrics, Tối ưu RART & CLI Chạy Thí nghiệm

#### [NEW] `Simulator/vidur_agentic/metrics_collector.py`
Tính trọn vẹn bộ chỉ số chuẩn trong [Methodology_Resolution.md (§4.3)](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Methodology_Resolution.md#L153-L160):
1. **End-to-End Workflow:** `mean_wct_s`, `p50_wct_s`, `p95_wct_s`, `p99_wct_s`, `workflow_throughput_per_s`, `mean_slr` (*Schedule Length Ratio* = $\text{WCT}_w / \text{WCT}_w^{\text{isolated}}$), `scaled_slo_req95`, `scaled_slo_req99` (HexAGenT Eq. 1).
2. **Hạ tầng HPC (từ lõi Vidur):** `gpu_utilization`, `mean_batch_occupancy`, `mean_kv_block_util`, `max_kv_block_util`, `total_preemptions`, `mean_queue_delay_s`, `p95_queue_delay_s`.
3. **Công bằng & Chống bỏ đói:** `jains_fairness_index` tính trên *Normalized Workflow Slowdown* ($x_w = \text{WCT}_w / \text{WCT}_w^{\text{isolated}}$: $J = \frac{(\sum x_w)^2}{n \sum x_w^2}$) và `max_workflow_slowdown`.
4. **3 chiều Overhead (RQ6 / H5):** `mean_decision_overhead_us`, `p95_decision_overhead_us`, `observability_footprint_num_vars`, và hàm tổng hợp mục tiêu RART $\mathcal{L}(S) = \text{NormMeanWCT}(S) + \lambda \cdot \text{NormP95WCT}(S)$ (trung bình hình học kiểu FATE Appendix C.2).

#### [NEW] `Simulator/vidur_agentic/rart_optimizer.py`
Bộ tối ưu **RART (Remove And Re-tune)** song song đa tiến trình:
- Dùng `optuna` (`TPESampler` cố định seed) với `ProcessPoolExecutor(max_workers=workers)` trên tập **Calibration** để tìm $\boldsymbol{\theta}^*(S)$ tối thiểu hóa $\mathcal{L}(S)$ (có hỗ trợ mục tiêu mở rộng Pareto $\lambda \in \{0.0, 1.0, 3.0\}$).
- Hỗ trợ tối ưu riêng cho: Baseline 3 (`req_priority` — 1 tham số aging), các tập con Bước 2 (`Full DAG` — 1 đến 5 tham số), Swap Test Lớp 1, Bước 4 (`Adaptive U + ρ_t` — nội suy lồi + $\lambda_k$), và Lớp 2 (`TinyMLPPolicy` bằng `cma.CMAEvolutionStrategy`).

#### [NEW] `Simulator/run_vidur_experiments.py`
Điểm vào dòng lệnh (CLI) thống nhất cho toàn bộ lộ trình thực nghiệm, lưu đầu ra sạch vào `Results/vidur/Full_DAG/` và `Results/vidur/Partial_DAG/`:
- `--stage equivalence`: **Chặng 1** — Kiểm định tương đương 100.00% với `Vidur` gốc + Kiểm tra *Zero Oracle Leakage* + Benchmark tốc độ 1 lượt chạy trên 9800X3D.
- `--stage step1`: **Bước 1** — Chạy 6 Baselines trên *Full DAG* Test Set (`Results/vidur/Full_DAG/step1_baselines/`).
- `--stage step1_5`: **Bước 1.5 (Phase A)** — Tính tương quan hạng *Spearman/Kendall* giữa 6 biến trạng thái với WCT và xuất báo cáo `Results/vidur/Full_DAG/step1_5_characterization/`.
- `--stage step2`: **Bước 2 (Phase B)** — RART Feature Ablation (Single-feature, Leave-One-Out, Forward Selection $\to S_{\min}^{\text{Full}}$) + Lớp phản biện 1 (*Swap Test* `C` & `W`) + đo 3 chiều Overhead (`Results/vidur/Full_DAG/step2_ablation_rart/`).
- `--stage step3`: **Bước 3 (Phase C)** — Stress-test `Full → Partial H=1,2 → Frontier-only` + nhiễu $\hat{L}_{\text{out}}$ (`0%, 10%, 30%, ×0.5/×2.0`) + quét CV tool $\to$ đánh giá lại vai trò mỏ neo `P` chốt $S_{\min}^{\text{Partial}}$ (`Results/vidur/Partial_DAG/step3_partial_stress/`).
- `--stage step4`: **Bước 4 (Phase D)** — RART tối ưu và đánh giá **Giải thuật Chính** ($S_{\min}^{\text{Partial}} + U\text{-Gating} + \rho_t$) trên `1× A100 80GB` (`Results/vidur/Partial_DAG/step4_adaptive/`).
- `--stage step4_5`: **Bước 4.5 (HPC Multi-GPU)** — Mở rộng cụm `1× / 2× / 4× A100` (Push `LOR` + Local Priority Queue, giữ nguyên $S_{\min}^{\text{Partial}}$ và tham số đã chốt ở Bước 4, nhân lưu lượng $1\times/2\times/4\times$) (`Results/vidur/Partial_DAG/step4_5_hpc_scalability/`).
- `--stage extensions`: Chạy bổ sung **Lớp phản biện 2** (*Tiny MLP + CMA-ES*), **Mục tiêu (c) Pareto** ($\lambda \in \{0.0, 3.0\}$), và tùy chọn **`4× A100 TP=4 Meta-Llama-3-70B`**.

---

### Thành phần 5: Tài liệu Kỹ thuật (Theo `PLAN.md §3.2`)

#### [NEW] `Docs/Techincal_Docs/Simulator/vidur/Vidur_Implementation.md`
Tài liệu kỹ thuật tường minh bao gồm:
1. Kiến trúc tổng thể `Simulator/vidur/` nguyên bản vs. gói mở rộng `Simulator/vidur_agentic/` (giải thích chi tiết 3 điểm móc và cơ chế truyền đồng hồ / tái sử dụng `ExecutionTimePredictor`).
2. Đặc tả toán học đầy đủ của 6 Baselines, Giải thuật Họ 2 (`R1–R6`), cơ chế chống rò rỉ *Zero Oracle Leakage* và bộ chỉ số HPC/Fairness/Overhead.
3. Cấu trúc thư mục kết quả `Results/vidur/Full_DAG/` và `Results/vidur/Partial_DAG/`.
4. **Hướng dẫn tạo môi trường ảo `Simulator/vidur_venv`, cài đặt `Simulator/requirements.txt` + `pip install -e Simulator/vidur`, và chạy thủ công từng chặng** (`equivalence` $\to$ `step1` $\to$ `step1_5` $\to$ `step2` $\to$ `step3` $\to$ `step4` $\to$ `step4_5`).

---

## 5. Kế hoạch Kiểm chứng (*Verification Plan*)

Tuân thủ tuyệt đối `PLAN.md §3.2` và `CONTRACT.md`: **không tạo file testcase**, **không tự ý chạy bất kỳ script nào**.

### Kiểm chứng Logic Tĩnh (Agent thực hiện sau khi viết code)
1. Rà soát toàn bộ 11 module Python về cú pháp, kiểu dữ liệu, tương thích 100% với các API nội bộ của `Simulator/vidur/` (`SarathiReplicaScheduler`, `LORGlobalScheduler`, `BatchEndEvent`, `SimulationConfig`, `RandomForrestExecutionTimePredictor`).
2. Xác minh tĩnh mọi công thức khớp từng ký hiệu với `Methodology_Resolution.md` và `Respone_Self_Review_2.md` (`R1–R6`): đặc biệt `U_struct` không dùng `revealed_ratio`, `count < 5 => 1.0`, dead-zone $\hat{\eta}_{\text{emp}} < -0.05$, nội suy lồi $\rho_t$, khóa dương $\Phi_+ > 0$, và công thức $\kappa_{\text{ref}} = 4$.

### Kiểm chứng Thủ công (Người dùng tự chạy trong `Simulator/vidur_venv`)
1. **Cài môi trường ảo `Simulator/vidur_venv`** theo hướng dẫn trong `Vidur_Implementation.md`.
2. **Chạy Chặng 1 (Cổng Kiểm định Tương đương & Tốc độ):**
   ```bash
   python Simulator/run_vidur_experiments.py --stage equivalence
   ```
   Xác nhận: *(a)* `equivalence_passed = true` (sai lệch `0.0` giữa Vidur gốc và `AgenticSimulator(fifo)` trên DAG 1 nút), *(b)* `zero_oracle_leakage_passed = true`, và *(c)* xem tốc độ 1 lượt chạy trên Ryzen 7 9800X3D.
3. **Chạy kiểm thử nhanh toàn luồng (`--quick`):**
   ```bash
   python Simulator/run_vidur_experiments.py --stage step1 --quick
   ```
   Kiểm tra các file CSV/JSON xuất ra tại `Results/vidur/Full_DAG/` đầy đủ cột metrics trước khi chạy đầy đủ Bước 1 → Bước 4.5.
