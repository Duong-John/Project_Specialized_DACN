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

### 3.4. Tối ưu Hiệu năng Mô phỏng An toàn Tuyệt đối & Tách bạch Phép đo Overhead (`RQ6 / H5`)

Trong mô phỏng *iteration-level continuous batching* (ghép mẻ liên tục theo từng bước sinh token) như `vLLM`, `Sarathi-Serve` hay `SGLang`, `SarathiReplicaScheduler._get_next_batch()` được gọi lại ở **mỗi bước decode (~10 ms)**. Việc tính lại toàn bộ cấu trúc đồ thị DAG (*topological sort*, đường găng `C`, `D`, `U`) bằng Python thuần trên từng nhịp ~10 ms cho kịch bản 64 nút gây lãng phí CPU lớn khi chạy RART đa luồng, đồng thời không phản ánh cách các hệ thống thực tế triển khai (*event-driven state update* — chỉ cập nhật khi có sự kiện đổi trạng thái). Do đó, mã nguồn áp dụng **3 tối ưu bảo toàn 100.00% hành vi lập lịch** và **tách bạch 2 chỉ số đo Overhead cho RQ6**:

1. **Bộ đệm DAG hướng sự kiện, Trích xuất Lười (*Lazy Extraction*) & Welford $O(1)$ trong [observation_wrapper.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/observation_wrapper.py):**
   - Trong một lượt quét duy nhất (`_compute_workflow_dag_snapshot`), hệ thống chỉ tính đúng nhóm đặc trưng đang được bật bởi `policy_cfg` (`need_c`, `need_d`, `need_u`, `need_rem_w`) và lưu đệm theo khóa trạng thái tối tiểu:
     $$\text{sig}(w) = \big(|\mathcal{C}_t(w)|,\; |\text{revealed}(w)|,\; t_{\text{key}},\; h_{\text{key}},\; \text{c\_variant},\; \text{feat\_mask}\big)$$
   - **Tối ưu khóa cache & thống kê trực tuyến bảo toàn độ chính xác toán học:**
     - `OnlineToolStats` dùng thuật toán **Welford trực tuyến $O(1)$** (`ddof=0`, đẳng thức đại số với `np.mean`/`np.std`) thay vì quét lại mảng lịch sử $O(N^2)$ mỗi khi hoàn tất lời gọi công cụ.
     - Khóa `h_key` (`wf_history.version`) chỉ được đưa vào `sig` khi `need_u` bật ở chế độ `frontier_only` (nơi duy nhất dùng phân phối sống sót $\hat{\mathbb{P}}(N > k \mid N \ge k)$), tránh xóa bộ đệm oan ở các chế độ `full` / `partial_h1` / `partial_h2`. Tương tự, khóa `t_key` (`tool_stats.version`) chỉ kích hoạt khi tập con thực sự cần `C` (khác `depth`) hoặc `U` trên workflow có cạnh công cụ.
     - **Khóa an toàn 2 bẫy của *Lazy Feature Extraction*:** *(i)* Ở chế độ `full`, bất cứ khi nào `"P"` bật (`P = S_w / (S_w + R_w)`), hệ thống luôn giữ `need_rem_w = True` và chỉ bỏ *Kahn topo-sort* của `C` khi `"C"` tắt; *(ii)* Khi gọi từ `fifo` (callback Bước 1.5 *Phase A Characterization*), hệ thống luôn trích xuất trọn bộ cả 6 biến `(C, D, P, R, W, U)`.
   - **Bất biến tuyệt đối không được cache (*Never-Cached Signals*):** Các đại lượng biến thiên theo thời gian thực hoặc theo số lần thử lại (`retry`) gồm **`W(w, t)`** (*Waiting Time*), **`call_wait_s`**, **`P`** (*Progress* phụ thuộc `attained_service_s`), **`flip_p_eta`** và **`autellix_attained_s`** luôn được tính trực tiếp $O(1)$ tại mỗi lần gọi. Ngoài ra, các baseline cấp yêu cầu / chỉ dùng quá khứ (`sjf`, `req_priority`, `autellix`) bỏ qua hoàn toàn bước quét đồ thị DAG để giữ nguyên độ phức tạp $O(1)$/yêu cầu đúng bản chất thuật toán. Nhờ đó, điểm ưu tiên và WCT bảo toàn **khớp từng bit (*bit-exact*)**, đồng thời `mean_decision_overhead_us` của các tập con nhỏ (không chứa `C`/`D`/`U`) phản ánh đúng chi phí tính toán thực tế hơn.
   - **Chống chạy trùng tập con nội bộ trong Bước 2 ([run_vidur_experiments.py](file:///extend/Project_Specialized/Simulator/run_vidur_experiments.py)):** Trong cùng một phiên chạy `step2` (cùng tuyệt đối `n_trials = 60`, `load_multiplier`, `batch_size_cap`, tập Calibration/Test), bộ đệm `evaluated_cache[(sorted_feats, c_var, w_var)]` tái sử dụng trực tiếp kết quả khi *Greedy Forward Selection* gặp lại đúng tập 4 biến đã tối ưu ở *Leave-One-Out* (ví dụ `loo_no_D` và `fwd_C_P_R_W`), tiết kiệm 2–4 bộ RART mà giữ nguyên **100.00% ngân sách tối ưu công bằng** giữa mọi tập con.

2. **Bỏ qua sắp xếp tiền điều kiện an toàn tuyệt đối (*Strictly Safe Pre-Sort Short-Circuit*) trong [replica_scheduler.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/replica_scheduler.py):**
   - Trước khi gọi `_reorder_request_queue(rho_t)` trong `_get_next_batch()`, hàm `_can_possibly_admit_from_queue()` kiểm tra xem `SarathiReplicaScheduler` gốc có **bất kỳ khả năng nào** nạp thêm yêu cầu mới từ `_request_queue` ở nhịp hiện tại hay không.
   - **Chứng minh an toàn (0% sai lệch so với `SarathiReplicaScheduler` gốc):**
     - **Không bao giờ bỏ qua khi có nguy cơ *Preemption*:** Nếu số khối KV-cache trống `free_blocks < n_decodes` (số yêu cầu đang decode cần tối đa 1 block/bước), hàm trả về `True` ngay lập tức để không bỏ sót nhịp có thể giải phóng bộ nhớ sau thu hồi.
     - **Chỉ bỏ qua trong 3 trường hợp chắc chắn 100% hàng đợi không thể nạp thêm:**
       1. Số yêu cầu đang giữ bộ nhớ đạt ngưỡng `batch_size_cap` hoặc số yêu cầu đang decode đạt `_max_micro_batch_size`;
       2. Tổng ngân sách token của các yêu cầu đang chạy (`n_decodes + running_prefill_tokens`) đã lấp đầy hoàn toàn `chunk_size`;
       3. Bộ nhớ trống ngay cả khi trừ đi tối thiểu 1 block vẫn nhỏ hơn ngưỡng `watermark_blocks` (`free_blocks - 1 < _watermark_blocks`).
     - **Cấm tuyệt đối kiểm tra `_request_queue[0]` trước khi sắp xếp:** Mã nguồn **không bao giờ** đọc độ dài prompt của phần tử đầu hàng đợi hiện tại để quyết định bỏ qua, nhằm tránh sai lệch chí mạng khi một yêu cầu ngắn hơn nhưng có độ ưu tiên cao hơn đang nằm phía sau hàng đợi hoàn toàn có thể lọt vừa bộ nhớ VRAM sau khi sắp xếp.
     - Khi chạy Bước 1.5 (`characterization_callback is not None`), nhánh kiểm tra bỏ qua được tắt để giữ nguyên toàn bộ mẫu trích xuất đặc trưng.

3. **Tách bạch 2 phép đo Overhead cho RQ6 / H5 (chống sai lệch báo cáo do caching):**
   - Vì bộ đệm hướng sự kiện làm giảm mạnh thời gian trích xuất trung bình trong quá trình chạy mô phỏng, báo cáo đồ án tách rõ **hai thước đo bổ trợ nhau**:
     1. ***Amortized Online Overhead*** (`mean_decision_overhead_us` / `amortized_online_overhead_us` trong quá trình chạy Vidur có bật `use_event_cache=True`): phản ánh chi phí vận hành thực tế trên hệ thống *production* có cơ chế cập nhật trạng thái theo sự kiện.
     2. ***Uncached Per-Update Recomputation Microbenchmark*** (`run_uncached_overhead_microbenchmark` với `use_event_cache=False`, lưu tại `equivalence_check.json` và `Results/vidur/Full_DAG/step2_ablation_rart/overhead_microbenchmark.json`): đo chi phí tính lại đồ thị từ đầu (*cold recomputation*) theo lưới kích thước đồ thị $v \in \{4, 8, 16, 32, 64\}$ và độ dài hàng đợi $|\mathcal{R}_t| \in \{4, 16, 32\}$ ở cả hai chế độ `full` và `partial_h1` cho các chính sách `sjf`, `heft`, `s_min_adaptive`, `full_state_rart`.

4. **Log tiến trình RART trực tuyến & Chế độ kiểm thử nhanh `--quick` ([rart_optimizer.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/rart_optimizer.py), [run_vidur_experiments.py](file:///extend/Project_Specialized/Simulator/run_vidur_experiments.py)):**
   - Mọi vòng tối ưu Optuna TPE và CMA-ES đều in log thời gian thực theo từng trial (`flush=True`: số trial, loss hiện tại, best loss, thời gian vòng và tổng thời gian đã chạy) để quan sát rõ tiến độ, tránh hiện tượng màn hình im lặng dễ nhầm lẫn là treo tiến trình.
   - Cờ `--quick` mặc định giới hạn `max_workflows = 50` workflow/kịch bản (6 kịch bản đại diện, 10 trial) giúp kiểm tra toàn luồng trong ~40–60 giây/chặng, trong khi chạy thực nghiệm chính thức (không có `--quick`) luôn giữ **nguyên 100% tất cả 200 workflow/kịch bản** (có thể tùy chỉnh bằng `--max-workflows N` nếu cần thử nghiệm riêng).

### 3.5. Hiệu chuẩn Giới hạn Batch TBT-SLO & Hệ số Tải *Continuous Batching* (`--batch-size-cap`, `--load-multiplier`)

- **Cơ sở vật lý của khoảng cách tải (*Batch-1 Proxy vs. Continuous Batching*):**
  - Ở Mục 3.1 ([burstgpt_loader.py](file:///extend/Project_Specialized/Dataset/dataset_builder/burstgpt_loader.py#L244)), mốc thời gian đến của các workflow trong `Dataset/processed/` được chuẩn hóa theo năng lực phục vụ nối tiếp ở **batch size = 1**: $\text{mean\_iat} = \overline{W}_{\text{batch}=1} / \rho$.
  - Trên GPU **A100 80GB** chạy **Meta-Llama-3-8B** (`GQA-8` dùng KV-cache rất gọn, ~60 GB VRAM trống) với **Sarathi Continuous Batching**:
    1. Nếu để trần batch tối đa thô `batch_size_cap = 128` cùng tải nhỏ (`M = 1x–6x`), kích thước batch trung bình chỉ đạt `5–6 / 118` (~5% sức chứa). Dù `gpu_utilization` lên ~99%, mọi request mới vẫn vào batch ngay sau ~10–20 ms → hàng đợi chờ `_request_queue` gần như luôn rỗng trên Tier 1 và Tier 3.
    2. Trong vận hành thực tế các hệ thống LLM Agent tương tác (*Sarathi-Serve*, *vLLM*, *Continuum*), cụm GPU luôn áp trần số chuỗi chạy song song `batch_size_cap` (`max_num_seqs`) để bảo vệ **TBT-SLO** (*Time-Between-Tokens*).
  - Khi đặt trần chuẩn tương tác **`batch_size_cap = B`** (`B = 16`, tham số chuẩn nguyên bản của `SarathiSchedulerConfig`), năng lực phục vụ thực của GPU tăng theo công thức lý thuyết hàng đợi:
    $$\mu_{\text{eff}}(B) \approx \frac{B}{\gamma(B)} \cdot \mu_{\text{batch}=1} \implies M_{\text{batch}} = \frac{B}{\gamma(B)}$$
    với $\gamma(B) \approx 1.15\text{--}1.35$ là hệ số chậm hóa nhẹ của mỗi bước decode khi tăng batch từ $1 \to B$. Với $B = 16$, giá trị chuẩn hóa **`--load-multiplier 14.0`** đưa tải thực $\rho_{\text{real}}$ của *Continuous Batching* khớp trở lại đúng dải mục tiêu $\rho \in \{0.4, 0.7, 0.9\}$ trên cả 3 tầng:
    - $\rho = 0.4$: tải nhẹ (batch dưới trần, ít xếp hàng);
    - $\rho = 0.7$: tải trung bình có cạnh tranh hàng đợi rõ rệt;
    - $\rho = 0.9$: cận bão hòa, tạo hàng đợi chờ nhiều giây trên cả Tier 1, Tier 2, Tier 3 và kích hoạt trọn dải áp lực $\rho_t \in [0, 1]$ mà không làm nổ hàng đợi (*strictly stable*).
- **Giải pháp chuẩn hóa ở tầng Simulator (0% rò rỉ tập Test, giữ nguyên 100% lõi Vidur & `Dataset/processed/`):**
  - Điểm vào [run_vidur_experiments.py](file:///extend/Project_Specialized/Simulator/run_vidur_experiments.py) cung cấp 2 cờ CLI đồng bộ cho toàn bộ các chặng:
    - `--batch-size-cap` (mặc định **`16`**, truyền thẳng vào `SarathiSchedulerConfig` gốc; đặt `128` nếu muốn trần tối đa thô).
    - `--load-multiplier` (mặc định **`14.0`** trên 1× A100; Bước 4.5 đa GPU tự động nhân tuyến tính `M_batch * num_gpus` để bảo toàn tuyệt đối *weak-scaling invariance*).
  - **Các bất biến khoa học được bảo toàn 100%:**
    1. Tỷ lệ tải tương đối giữa $\rho \in \{0.4, 0.7, 0.9\}$ trên mọi tầng và mọi họ workflow giữ nguyên tuyệt đối;
    2. Cấu trúc xung lưu lượng thực từ `BurstGPT` (*burstiness / CV*) giữ nguyên tuyệt đối;
    3. Hằng số nội tại `H_age_s`, `isolated_wct_proxy_s`, và bộ nhớ VRAM A100 80GB (`MemoryPlanner`) nguyên bản của Vidur hoàn toàn không bị bóp méo;
    4. **Đầu dò hiệu chuẩn chỉ dùng tập Calibration (`run_load_calibration_probe`):** Chặng `--stage equivalence` tự động quét $M_{\text{batch}} \in \{1.0, 8.0, 12.0, 14.0, 16.0\}$ bằng FIFO trên 3 kịch bản **Calibration** $\rho = 0.9$ (Tier 1, Tier 2, Tier 3) và ghi bảng bão hòa thực nghiệm vào `equivalence_check.json` (0% rò rỉ tập Test). Cả `batch_size_cap` và `load_multiplier` đều được ghi tường minh vào mọi tệp JSON kết quả từng chặng.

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

### Bước 1 (BẮT BUỘC — Chặng 1): Chạy Cổng Kiểm định Tương đương 100%, Đầu dò Bão hòa Tải & Microbenchmark RQ6
```bash
python Simulator/run_vidur_experiments.py --stage equivalence --workers 8
```
**Tiêu chí vượt cổng (kiểm tra trong `Results/vidur/Full_DAG/equivalence_check.json`):**
- `equivalence_passed: true` và mọi `max_abs_diffs` bằng `0.0`.
- `zero_oracle_leakage_passed: true`.
- Xem bảng `continuous_batching_load_probe` (`batch_size_cap = 16`, $M_{\text{batch}} \in \{1, 8, 12, 14, 16\}$ trên tập Calibration $\rho=0.9$) để xác nhận cặp thông số `--batch-size-cap` (mặc định `16`) và `--load-multiplier` (mặc định `14.0`) tạo hàng đợi cạnh tranh rõ rệt trên cả 3 tầng mà vẫn ổn định.
- Xem thời gian chạy 1 kịch bản 200 workflows (`wall_clock_s`, `amortized_online_overhead_us`) và bảng `uncached_overhead_microbenchmark` ($v \in \{4..64\}, |\mathcal{R}_t| \in \{4, 16, 32\}$).

### Bước 2 — Chạy kiểm thử nhanh toàn luồng (`--quick`, ~40–60 giây/chặng) trước khi chạy Full
Khuyên chạy nhanh trước 1 vòng với cờ `--quick` (6 kịch bản đại diện, 50 workflows/kịch bản, 10 trial, có log trực tiếp từng trial) để xác minh định dạng đầu ra trên cả `Full_DAG/` và `Partial_DAG/`:
```bash
python Simulator/run_vidur_experiments.py --stage step1 --quick --workers 8
python Simulator/run_vidur_experiments.py --stage step2 --quick --workers 8
python Simulator/run_vidur_experiments.py --stage step3 --quick --workers 8
python Simulator/run_vidur_experiments.py --stage step4 --quick --workers 8
python Simulator/run_vidur_experiments.py --stage step4_5 --quick --workers 8
```

### Bước 3 — Chạy Trục Thực nghiệm Chính Đầy đủ (Bỏ `--quick`)
Sau khi kiểm tra `--quick` sạch 100%, chạy tuần tự từng chặng chính (mỗi chặng tự đọc cấu hình tối ưu của chặng trước từ `Results/vidur/`, tự dùng mặc định `--batch-size-cap 16 --load-multiplier 14.0`, đủ **200 workflow/kịch bản**).

Ngân sách tối ưu Optuna TPE được chuẩn hóa đồng đều theo số chiều tham số (bảo đảm **100% công bằng RART** giữa mọi tập con trong cùng một bước): **`40` trials** cho các mô hình tĩnh 1–5 tham số (Bước 1, 2, 3, Pareto) và **`60` trials** cho mô hình thích nghi 9 tham số (Bước 4; Tiny MLP CMA-ES dùng `60` evals). Trên **Ryzen 7 9800X3D (8C/16T, 64GB RAM)** khuyên dùng `--workers 14` (tận dụng đa luồng SMT để rút 18 kịch bản Calibration từ 3 đợt xuống 2 đợt ngắn):

```bash
# Kiểm chứng lại nhanh Cổng Tương đương 100.00% sau các tối ưu bit-exact (~15s)
python Simulator/run_vidur_experiments.py --stage equivalence --workers 14

# Chặng 2 — Full DAG (lưu vào Results/vidur/Full_DAG/)
python Simulator/run_vidur_experiments.py --stage step1 --workers 14 --rart-trials 40
python Simulator/run_vidur_experiments.py --stage step1_5 --workers 14
python Simulator/run_vidur_experiments.py --stage step2 --workers 14 --rart-trials 40

# Chặng 2–3 — Partial Info, Adaptive & HPC Multi-GPU (lưu vào Results/vidur/Partial_DAG/)
python Simulator/run_vidur_experiments.py --stage step3 --workers 14 --rart-trials 40
python Simulator/run_vidur_experiments.py --stage step4 --workers 14 --rart-trials 60
python Simulator/run_vidur_experiments.py --stage step4_5 --workers 14

# Mở rộng sau khi trục chính ổn định (Lớp 2 Tiny MLP 60 evals, Pareto Mục tiêu c 40 trials; thêm --include-70b nếu muốn chạy TP=4 Llama-3-70B)
python Simulator/run_vidur_experiments.py --stage extensions --workers 14 --rart-trials 40
```

*(Khi xong, thoát môi trường ảo bằng lệnh `deactivate`.)*

---

## 5. Kết luận
Bộ mã nguồn mở rộng [Simulator/vidur_agentic/](file:///extend/Project_Specialized/Simulator/vidur_agentic/) và bộ điều phối [Simulator/run_vidur_experiments.py](file:///extend/Project_Specialized/Simulator/run_vidur_experiments.py) kết nối khép kín đầu ra `Dataset/processed/` của Mục 3.1 với lõi `microsoft/vidur` nguyên bản, đáp ứng trọn vẹn từ Chặng 1 (Equivalence Gate) tới Bước 4.5 (HPC Multi-GPU `1×/2×/4× A100`) và xuất dữ liệu chuẩn hóa sẵn sàng cho **Mục 3.3 (Phân tích số liệu & Trực quan hóa)** tại `Results/vidur/`.
