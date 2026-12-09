# Kế hoạch Kiểm chứng & Vá lỗi Toàn diện Mục 3.1 (`Dataset/`) & Mục 3.2 (`Simulator/`)

## 1. Mục tiêu & Kết quả Kiểm chứng Độc lập `Bugs_Errors.md`

Tài liệu này tổng hợp kết quả **đối chiếu trực tiếp từng dòng mã nguồn** đối với toàn bộ các hạng mục được nêu trong [Bugs_Errors.md](file:///extend/Project_Specialized/Docs/Techincal_Docs/Bugs_Errors.md), bám sát quy chuẩn của [PLAN.md](file:///extend/Project_Specialized/.agent/rules/PLAN.md), [CONTRACT.md](file:///extend/Project_Specialized/.agent/rules/CONTRACT.md) và bộ `Docs/Methodology/Resolution/`.

Qua kiểm chứng độc lập trên mã nguồn thật (bao gồm lõi [request.py](file:///extend/Project_Specialized/Simulator/vidur/vidur/entities/request.py), [execution_time.py](file:///extend/Project_Specialized/Simulator/vidur/vidur/entities/execution_time.py) và [base_execution_time_predictor.py](file:///extend/Project_Specialized/Simulator/vidur/vidur/execution_time_predictor/base_execution_time_predictor.py) của `microsoft/vidur`), kết luận phân loại rõ **3 nhóm**:

| Nhóm | Hạng mục | Kết luận kiểm chứng |
| :--- | :--- | :--- |
| **Lỗi thật — Bắt buộc vá** | `CRITICAL-1`, `M1`, `M2`, `M3`, `M4`, `M5a(2–3)`, `M5b–d`, `M6`, `M7`, `M8`, `M9`, `M10`, `Minor #1–#10` | **Xác nhận 100% là lỗi/thiếu sót thật** ngay trong mã nguồn hiện tại; vá xong sẽ loại bỏ hoàn toàn sai lệch WCT/SLR ở `AND-join`, sai lệch tải $\rho$, mất tương phản `U_time` Tầng 2, bóp méo `Autellix` và lệch lấy mẫu Bước 1.5. |
| **Cảnh báo nhầm (False Alarm) — Không có bug chức năng** | `CRITICAL-2` (`_scheduling_delay`), `M5a(1)` (`2× add_time`) | **Đã kiểm chứng ngược trực tiếp trên lõi Vidur:**<br>1. Trong [request.py#L43-L60](file:///extend/Project_Specialized/Simulator/vidur/vidur/entities/request.py#L43-L60), `_execution_time`, `_scheduling_delay`, `_num_restarts` **có tồn tại** (vì vậy các lần chạy trước đã ghi nhận đúng `q_delay = 26.07s`, không hề bị `0.00s`). Tuy nhiên, vẫn nên chuyển sang gọi property công khai (`req.execution_time`, `req.scheduling_delay`, `req.num_restarts`) để sạch mã và không nuốt lỗi.<br>2. Trong [execution_time.py#L80-L85](file:///extend/Project_Specialized/Simulator/vidur/vidur/entities/execution_time.py#L80-L85) & [base_execution_time_predictor.py#L60](file:///extend/Project_Specialized/Simulator/vidur/vidur/execution_time_predictor/base_execution_time_predictor.py#L60), Vidur cộng `add_time` **đúng 1 lần/tầng** (không phải 2 lần) $\rightarrow$ **giữ nguyên 1× `add_time`** để khớp tuyệt đối với lõi Vidur! |
| **Tối ưu Bit-Exact bổ sung** | Tối ưu `#1` (`1-trial` cho 5 tập đơn Bước 2) & Tối ưu `#2` (tái sử dụng `s_min_partial_static` Bước 3 $\to$ Bước 4) | **Xác nhận 100% bất biến toán học**, tiết kiệm thêm ~25% tổng thời gian chạy Bước 2 và 40 trials ở Bước 4. |

---

## User Review Required

> [!IMPORTANT]
> **Tác động tái sinh dữ liệu Mục 3.1 (`Dataset/processed/`):**
> Các bản vá `M1`, `M2`, `M3`, `M4`, `M5` và `Minor #1–#6` nằm ở tầng tạo dữ liệu [Dataset/dataset_builder/](file:///extend/Project_Specialized/Dataset/dataset_builder/). Sau khi áp dụng bản vá, bạn sẽ cần **chạy lại thủ công `python Dataset/build_dataset.py` trong `(data_venv)`** (~2–3 phút) để cập nhật `Dataset/processed/` (và `simulator_params.json`, `dataset_manifest.json`) trước khi chạy toàn bộ trục thực nghiệm Full của Mục 3.2. Do bạn vừa dừng `step1` ở phút thứ 5 nên đây là thời điểm lý tưởng nhất để vá đồng bộ cả hai tầng!

> [!NOTE]
> **Các thông số giữ nguyên tuyệt đối theo quyết định trước:**
> - Giữ nguyên **100% lõi [Simulator/vidur/](file:///extend/Project_Specialized/Simulator/vidur/)** (không sửa bất kỳ dòng nào của Vidur gốc).
> - Giữ nguyên cấu hình đã chốt: `--batch-size-cap 16`, `--load-multiplier 14.0`, `--rart-trials 40` (Bước 1–3, Extensions) và `60` (Bước 4 Adaptive).
> - Không tạo file testcase thừa theo [PLAN.md (§3.1–3.2)](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L30-L47); kiểm chứng bằng rà soát logic tĩnh + bạn chạy thủ công `build_dataset.py` và `--stage equivalence`.

---

## Proposed Changes

Các chỉnh sửa được chia làm **3 nhóm rõ ràng** theo thứ tự phụ thuộc: **Nhóm A (Dataset 3.1)** $\to$ **Nhóm B (Simulator 3.2)** $\to$ **Nhóm C (Tài liệu Kỹ thuật)**.

---

### Nhóm A — Vá lỗi Mục 3.1 (`Dataset/`)

#### [MODIFY] [config.py](file:///extend/Project_Specialized/Dataset/dataset_builder/config.py)
- Thêm kiểm tra biên `assert 0 <= offset < 1000` trong `seed_for()` (`Minor #6`).
- Lưu thêm hằng số nguồn gốc dữ liệu công khai (`BURSTGPT_SOURCE_URL`, `WFINSTANCES_SOURCE_URL`) phục vụ truy xuất nguồn gốc trong `dataset_manifest.json` (`Minor #1`).

#### [MODIFY] [proxy_calibrator.py](file:///extend/Project_Specialized/Dataset/dataset_builder/proxy_calibrator.py)
- **`M5a(2–3)`:**
  - Giữ nguyên **1× `time_stats.add.median`** (đã kiểm chứng khớp tuyệt đối [execution_time.py#L84](file:///extend/Project_Specialized/Simulator/vidur/vidur/entities/execution_time.py#L84)).
  - Không gọi `.fillna(0.0)` trước `groupby(...).median()` để tránh `NaN` làm tụt median; chỉ loại bỏ dòng thiếu giá trị trước khi gom nhóm.
  - Lọc `batch_size == 1` cho `kv_save_grp` (trên hàng `is_prefill == True` hoặc khi ghép với `batch_size == 1`) và kiểm tra cột `attention_backend` nếu bảng có nhiều backend.
- **`Minor #5`:** Bổ sung kiểm tra tính không âm cho `c1, c3` (bảo đảm độ trễ tăng đơn điệu theo số token) bên cạnh khóa `c2 >= 0`.

#### [MODIFY] [burstgpt_loader.py](file:///extend/Project_Specialized/Dataset/dataset_builder/burstgpt_loader.py)
- **`Minor #4`:** Đồng bộ mặc định `min_prompt_tokens=16, min_output_tokens=8` khớp `DatasetConfig`; kiểm tra `(req + resp) <= max_context_len` trên `float64`/`int64` **trước** khi ép kiểu `np.int32`.
- **`M5d` & `Minor #3`:**
  - Trong `generate_arrival_times(..., "bursty")`: chặn an toàn khi `len(real_iats) < n_gaps` (lặp vòng *wrap-around* hoặc lấy mẫu có hoàn lại để luôn trả về đúng đủ `num_workflows` mốc thời gian).
  - Cắt trần khoảng trống sự cố (*outage gap*) dài bất thường ở phân vị `P99.5` trên cửa sổ `real_iats` trước khi co giãn tuyến tính theo `mean_iat`, tránh trường hợp 1 khoảng mất kết nối nhiều giờ nén 198 workflow còn lại thành 1 xung tức thời.

#### [MODIFY] [wfinstances_loader.py](file:///extend/Project_Specialized/Dataset/dataset_builder/wfinstances_loader.py)
- **`M5b`:** Trong `_extract_structure_preserving_subgraph()`: nếu độ dài đường xương sống dài nhất vượt `max_nodes`, thực hiện lấy mẫu bước đều trên các nút giữa (luôn giữ nút đầu & nút cuối) để bảo chứng `len(kept_set) <= max_nodes`.
- **`Minor #5 & #6`:** Khử trùng lặp `parents`/`children` bằng bảo toàn thứ tự khi đọc file JSON `WfInstances` gốc; dọn import thừa.

#### [MODIFY] [schema.py](file:///extend/Project_Specialized/Dataset/dataset_builder/schema.py)
- **`M1`:** Bổ sung `expected_proxy_gpu_work_s()` tính chính xác xác suất thực thi của từng nút $p_{\text{exec}}(v)$ qua các nhánh `AND`/`OR` (theo thứ tự tô-pô) nhân với kỳ vọng số lần chạy do `retry`:
  $$\mathbb{E}[\text{runs}(v)] = \sum_{j=0}^{m_v} p_{\text{retry}}(v)^j,\qquad W_{\text{exp}} = \sum_{v \in V} p_{\text{exec}}(v)\cdot \mathbb{E}[\text{runs}(v)] \cdot \hat{w}_v$$
- **`M2`:** Sửa `isolated_critical_path_s()` để tính kỳ vọng có trọng số xác suất tại nút `OR-join` (có nhân kỳ vọng `retry` của từng nút) và chỉ lấy `max` trên các **nút đích (*sink nodes*, `not n.children`)**, không lấy nhầm lá `OR` chậm bị bỏ qua.
- **`M5d` & `Minor #6`:** Bổ sung vào `WorkflowIR.validate()`:
  - Kiểm tra đối xứng 2 chiều giữa `edges` và `parents`/`children`, kiểm tra không trùng lặp trong `parents`/`children`;
  - Cấm một nút vừa có cạnh ra `AND` vừa có cạnh ra `OR`, và kiểm tra mọi cạnh `AND` có `branch_prob == 1.0`;
  - Kiểm tra `max_retries >= 0`, `arrival_time_s >= 0`, `split in ("calibration", "test")`, `dag_mode in ("static", "dynamic_revealed")`; dọn import thừa `Optional`.

#### [MODIFY] [tier1_parametric.py](file:///extend/Project_Specialized/Dataset/dataset_builder/tier1_parametric.py)
- **`M1`:** Dùng `wf.expected_proxy_gpu_work_s()` thay cho `total_proxy_gpu_work_s()` khi tính `avg_gpu_work` để chuẩn hóa tốc độ đến đúng tải $\rho$.
- **`Minor #1 & #2`:** Ghi `scenario_seed` vào `metadata`; dùng `zip(wf_list, arrivals, strict=True)`.

#### [MODIFY] [tier2_real_lifted.py](file:///extend/Project_Specialized/Dataset/dataset_builder/tier2_real_lifted.py)
- **`M3`:** Sửa gán hồ sơ tool từ `((role_checksum + edge_counter) % 2) == 0` thành gán nhất quán theo **nút nguồn** (`(role_checksum + src_idx) % 2 == 0`), bảo đảm mọi cạnh ra của cùng một nút chia sẻ cùng loại tool (`bfcl_v4` CV=1.11 hoặc `swe_bench` CV=3.84) $\rightarrow$ khôi phục hoàn toàn độ tương phản bất định `U_time` trên Tầng 2!
- **`M1`, `Minor #1 & #2`:** Dùng `expected_proxy_gpu_work_s()`, ghi `scenario_seed` vào `metadata`, dùng `zip(..., strict=True)`.

#### [MODIFY] [tier3_dynamic_agentic.py](file:///extend/Project_Specialized/Dataset/dataset_builder/tier3_dynamic_agentic.py)
- **`M4`:** Điều chỉnh phân phối đuôi nặng của `react_memoryless` thành hỗn hợp 3 thang độ dài đã kiểm chứng đại số chặt chẽ:
  - `89%` ngắn `[4..6]`, `6%` trung bình `[10..13]`, `5%` đuôi dài `[54..60]` (cho $\eta$ lý thuyết $\approx -0.21$, kỳ vọng ~10 workflow đuôi dài / 200 workflow, bảo đảm kích hoạt chắc chắn ngưỡng $\hat{\eta}_{\text{emp}} < -0.05$ của quyết định `R4` ngay cả khi mới tích lũy 30–100 workflow trực tuyến!).
- **`M1`, `Minor #1 & #2`:** Dùng `expected_proxy_gpu_work_s()` (khắc phục lỗi hụt tải ~22% của `lats_tree`), ghi `scenario_seed` vào `metadata`, dùng `zip(..., strict=True)`.

#### [MODIFY] [build_dataset.py](file:///extend/Project_Specialized/Dataset/build_dataset.py) & [manifest.py](file:///extend/Project_Specialized/Dataset/dataset_builder/manifest.py)
- **`M5c`:** Khi chạy từng phần (`--splits test` hoặc `--tiers`), đọc giữ nguyên `H_age_s` cũ từ `simulator_params.json` nếu không có workflow Calibration mới, và **hợp nhất (merge)** danh sách `scenarios` cũ–mới trong `dataset_manifest.json` theo khóa `(split, scenario_id)`.
- **`Minor #1 & #2`:** Kiểm tra `--workflows-per-scenario > 0` tại CLI; ghi thêm `raw_sources` provenance (URL/tag của `BurstGPT v2.0` và `WfInstances`) cùng `scenario_seed` cho từng kịch bản vào `dataset_manifest.json`.

---

### Nhóm B — Vá lỗi & Tối ưu Mục 3.2 (`Simulator/`)

#### [MODIFY] [workflow_manager.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/workflow_manager.py), [events.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/events.py), [simulator_engine.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/simulator_engine.py)
- **`CRITICAL-1` (Sửa kiến trúc `ToolCallCompleteEvent` theo từng cạnh):**
  - Thêm `arrived_edges: Dict[str, Set[str]]` và `pruned_nodes: Set[str]` vào `WorkflowRuntimeState`; thêm trường `src_node_id: Optional[str]` vào `ToolCallUnlock` (`None` với nút nhập/retry, `node_id` của cha với cạnh thực thi).
  - Trong `on_request_completed`: khi nút `src` hoàn tất, với **mọi cạnh ra được thực thi `(src -> dst)`** (mọi cạnh `AND`, hoặc duy nhất cạnh được chọn `chosen_or_child[src]` của nhánh `OR`), **luôn** tăng `wf.pending_tool_calls += 1` và phát `ToolCallUnlock(ready_time_s = current_time + t_delay(src, dst), src_node_id = src, node_id = dst, ...)`. **KHÔNG** gọi `wf.revealed_nodes.add(dst)` sớm tại đây!
  - Trong `ToolCallCompleteEvent.handle_event()`:
    1. Gọi `self._obs_wrapper.on_tool_observed(tool_type, tool_delay_true_s)` (ghi nhận đủ 100% mẫu trễ công cụ của mọi cạnh).
    2. Gọi `should_submit, finished_wf = self._dag_manager.on_tool_call_complete(self.time, self._unlock)`:
       - Giảm `wf.pending_tool_calls -= 1`.
       - Nếu là `retry` (`src_node_id is None`): luôn mở chạy ngay (`should_submit = True`).
       - Nếu là cạnh `(src -> dst)`: thêm `src` vào `wf.arrived_edges[dst]`. Chỉ khi `dst not in wf.triggered_nodes` **và** đủ điều kiện hội tụ (`OR`: nhận cạnh đầu tiên; `AND`: mọi cha bắt buộc không bị loại `OR` đều đã nằm trong `wf.arrived_edges[dst]`), mới đánh dấu `wf.triggered_nodes.add(dst)`, `wf.revealed_nodes.add(dst)`, `wf.in_flight_requests += 1` và trả về `should_submit = True`.
       - Nếu `not should_submit` (ví dụ cạnh đến trước của `AND-join`, hoặc cạnh đến sau của `OR-join`), kiểm tra xem workflow đã xong chưa (`in_flight_requests == 0 and pending_tool_calls == 0`) để không bao giờ bỏ sót `on_workflow_completed(finished_wf)`!
    3. Chỉ khi `should_submit == True` mới tạo `Request` và trả về `[RequestArrivalEvent(self.time, req)]`.
    4. Trong `simulator_engine.py`: nếu `ToolCallCompleteEvent` trả kết quả `finished_wf` (trường hợp cạnh thừa cuối cùng của `OR-join` xong sau khi nút đích đã hoàn thành), gọi `obs_wrapper.on_workflow_completed(finished_wf)`.
- **`CRITICAL-2` (Clean Refactor):** Trong `workflow_manager.py`, thay `getattr(vidur_request, "_execution_time", 0.0)` / `_scheduling_delay` / `_num_restarts` bằng property công khai chuẩn của Vidur: `float(vidur_request.execution_time)`, `float(vidur_request.scheduling_delay)`, `int(vidur_request.num_restarts)`.
- **`M6` (Tách luồng `rng_noise`):** Dùng `rng_struct = np.random.default_rng(self._realization_seed)` riêng cho `retry_targets` và `chosen_or_child`, tách hẳn `rng_noise = np.random.default_rng(self._realization_seed + 1_000_003)` chỉ cho `noisy_output_tokens`; thu hẹp điều kiện tắt nhiễu thành `noise_mode == "none" or (noise_mode == "multiplicative" and noise_level == 0.0)`.
- **`M9` (Cắt tỉa nhánh `OR` đã bị loại sau khi cha `OR` hoàn tất — 0% Oracle Leakage):** Ngay trong `on_request_completed` *sau khi* nút cha `OR` hoàn tất, thêm các con `OR` không được chọn (và mọi hậu duệ có 100% cha nằm trong `pruned_nodes`) vào `wf.pruned_nodes`.

#### [MODIFY] [observation_wrapper.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/observation_wrapper.py)
- **`M9`:** Trong `_visible_nodes(wf)`: ở chế độ `full`, trả về `set(wf.nodes.keys()) - wf.pruned_nodes`; thêm `len(wf.pruned_nodes)` vào khóa cache `sig(w)` để vô hiệu hóa tức thì ngay khi nhánh `OR` bị cắt tỉa.
- **`M7`:** Trong `extract_batch_features()`: tính `autellix_att` gồm cả dịch vụ tích lũy của các lần thử `retry` trước đó của chính nút hiện tại:
  ```python
  parent_max = max((wf.node_cp_attained_s.get(p, 0.0) for p in wf.nodes[node_id].get("parents", [])), default=0.0)
  autellix_att = max(parent_max, wf.node_cp_attained_s.get(node_id, 0.0))
  ```
- **`Minor #9`:** Tại `_compute_uncertainty` (dòng `340`), bỏ nhánh kiểm tra `if wf.edges` khi fallback sang `self.tool_stats.global_cv()` để giữ vệ sinh *Zero Oracle Leakage* tuyệt đối.

#### [MODIFY] [policies.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/policies.py)
- **`M7`:** Sửa Baseline 4 (`autellix`): chỉ kích hoạt tầng chống bỏ đói (`1e6 + ratio`) khi `c.autellix_attained_s > 0.0` và `c.call_wait_s / c.autellix_attained_s >= beta`. Các nút khởi đầu (`attained == 0.0`) giữ nguyên điểm LAS chuẩn `-0.0` (vốn đã đứng trên mọi nút đang chạy có `attained > 0`, nhưng không bao giờ đè bẹp nút giữa workflow đang thực sự bị đói lâu!).

#### [MODIFY] [replica_scheduler.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/replica_scheduler.py)
- **`M8`:** Thêm tập `self._char_seen_req_ids: Set[int]` để khi `self._char_cb is not None`, ghi nhận mẫu đặc trưng **đúng 1 lần duy nhất cho mỗi `req.id`** trên toàn bộ yêu cầu chưa ghi trong `_request_queue`, chấm dứt hoàn toàn việc lặp ~200 lần nút đầu hàng đợi và bỏ sót các nút vị trí `1..k`.
- **`Minor #10`:** Trả thêm `rho_history` trong `telemetry_summary()` để phục vụ trực quan hóa phân bố áp lực $\rho_t$ ở Mục 3.3.

#### [MODIFY] [config.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/config.py) & [metrics_collector.py](file:///extend/Project_Specialized/Simulator/vidur_agentic/metrics_collector.py)
- **`Minor #10` (`config.py`):** Thêm `self.chunk_size` và `self.batch_size_cap` vào `VidurRuntimeConfig.predictor_cache_key()`.
- **`Minor #8` (`metrics_collector.py`):** Thêm kiểm tra `assert len(wcts) == len(sim_res.workflows)` để phát hiện ngay lập tức nếu có bất kỳ workflow nào bị kẹt (*deadlock*) không hoàn thành.

#### [MODIFY] [run_vidur_experiments.py](file:///extend/Project_Specialized/Simulator/run_vidur_experiments.py)
- **Tối ưu `#1` (1-trial bit-exact cho 5 tập đơn ở Bước 2):** Với `single_C`, `single_D`, `single_P`, `single_R`, `single_W` (không `U`-gating, không $\rho_t$), điểm ưu tiên đơn điệu tăng nghiêm ngặt theo duy nhất 1 đặc trưng $\rightarrow$ chạy đúng 1 lần xác định (`w = 1.0` hoặc `theta_w = 1.0`) thay vì 40 trials Optuna trùng nhau, tiết kiệm ~20–25% thời gian Bước 2.
- **Tối ưu `#2` (Tái sử dụng `s_min_partial_static` từ Bước 3 sang Bước 4):** Lưu `rart_trials` và `max_workflows` trong `s_min_partial.json`; ở Bước 4 nếu không ghi đè `--features` và khớp 100% `(load_multiplier, batch_size_cap, rart_trials, max_workflows)`, tái sử dụng thẳng `s_min_partial_static_policy` (tiết kiệm 40 trials).
- **`M10`:**
  1. **Lớp 2 Tiny MLP:** Dùng `hidden_dim = 4` (37 tham số thay vì 73) và `max_evals = 20 if args.quick else max(trials * 3, 150)` (~10+ thế hệ CMA-ES hội tụ thực chất) + ghi bổ sung `calib_loss` vào `extensions_summary.json`.
  2. **Đồng bộ bảng đối chứng:** Đưa Baseline 3 (`req_priority` đọc từ `step1_baselines/tuned_baselines.json`) vào Bước 3 và Bước 4.5; đánh giá thêm chế độ `full_clean` ở Bước 4 để xác minh trực tiếp *Graceful Degradation* (`D2`).
  3. **Tùy chọn `--include-70b`:** Thêm cờ CLI `--load-multiplier-70b` (mặc định `4.5`) riêng cho `Meta-Llama-3-70B TP=4`.
- **`Minor #7`:** Truyền `arrival_rate_scale=float(args.load_multiplier)` vào `speed_benchmark` trong `stage_equivalence` để đo `amortized_online_overhead_us` đúng tại mật độ tải thực nghiệm `14.0x`.

---

### Nhóm C — Cập nhật Tài liệu Kỹ thuật

#### [MODIFY] [Dataset_Implementation.md](file:///extend/Project_Specialized/Docs/Techincal_Docs/Dataset/Dataset_Implementation.md)
- Ghi chú cập nhật `expected_proxy_gpu_work_s()`, `isolated_critical_path_s()` cho nhánh `OR`/retry, gán tool theo nút nguồn Tầng 2 (`M3`), phân phối `react_memoryless` ổn định $\eta \approx -0.21$ (`M4`), bảo toàn manifest khi chạy split lẻ và lọc khoảng trống `P99.5` của BurstGPT.

#### [MODIFY] [Vidur_Implementation.md](file:///extend/Project_Specialized/Docs/Techincal_Docs/Simulator/vidur/Vidur_Implementation.md)
- Ghi chú cập nhật `ToolCallCompleteEvent` theo từng cạnh (`CRITICAL-1`), tách `rng_noise` (`M6`), chuẩn hóa chống bỏ đói `Autellix` (`M7`), lấy mẫu đúng 1 lần/request ở Bước 1.5 (`M8`), cắt tỉa `pruned_nodes` cho `OR` (`M9`), và 2 tối ưu bit-exact bổ sung (1-trial cho single-feature Bước 2 & tái dùng `s_min_partial_static` Bước 3 $\to$ Bước 4).

---

## Verification Plan

Tuân thủ [PLAN.md (§3.1–3.2)](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L30-L47) và [CONTRACT.md](file:///extend/Project_Specialized/.agent/rules/CONTRACT.md#L12) (không tạo file testcase thừa, không tự ý chạy lệnh):

### 1. Kiểm chứng Logic Tĩnh (Agent thực hiện ngay sau khi sửa mã)
- Rà soát từng hàm sửa đổi đảm bảo không có lỗi cú pháp, thiếu import, sai chữ ký hàm, deadlock `pending_tool_calls`, hoặc rò rỉ Oracle (`CandidateFeatures` và `ObservationWrapper`).

### 2. Kiểm chứng Thủ công (User chạy theo thứ tự sau khi duyệt & hoàn tất vá lỗi)
1. **Tái sinh Dataset sạch (trong `Dataset/data_venv`, ~2–3 phút):**
   ```bash
   source Dataset/data_venv/bin/activate
   python Dataset/build_dataset.py
   deactivate
   ```
   *Xác nhận:* `max_total_tokens_observed <= 4096`, mọi kịch bản `react_memoryless` có `empirical_eta` nằm chắc trong khoảng `[-0.25, -0.15]`, `overlap_count == 0`, không còn lỗi validation.
2. **Kiểm định Cổng Tương đương & Đầu dò Tải mới (trong `Simulator/vidur_venv`, ~20 giây):**
   ```bash
   source Simulator/vidur_venv/bin/activate
   python Simulator/run_vidur_experiments.py --stage equivalence --workers 14
   ```
   *Xác nhận:* `equivalence_passed: true` (`max_abs_diffs == 0.0`), `zero_oracle_leakage_passed: true`, không kích hoạt `assert len(wcts) == len(sim_res.workflows)`.
3. **Chạy nhanh kiểm tra luồng (`--quick`, ~2 phút) cho `step1`, `step1_5`, `step2`:** xác nhận `SLR >= 1.0`, `Autellix` hết lỗi mẫu số `1e-3`, Bước 1.5 không bỏ sót workflow, Bước 2 dùng 1-trial cho 5 tập đơn.
4. **Chạy trọn bộ Trục Thực nghiệm Chính (Full 200 workflows/kịch bản, `--workers 14`, `--rart-trials 40` cho Bước 1–3/Extensions và `60` cho Bước 4).**
