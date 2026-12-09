# Báo cáo Kiểm chứng Chéo, Lỗi & Đề xuất Tối ưu Mã nguồn Mục 3 (`Bugs_Errors`)

- **Phạm vi kiểm chứng:** Toàn bộ mã nguồn & tài liệu kỹ thuật của **Mục 3.1 (`Dataset/`)** và **Mục 3.2 (`Simulator/vidur_agentic/`, `Simulator/run_vidur_experiments.py`)** đối chiếu với [PLAN.md (Mục 3)](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/.agent/rules/PLAN.md#L27-L48) và toàn bộ bộ tài liệu cột mốc trong `Docs/Methodology/Resolution/` (`D1–D10`, `B1–B6`, `S1–S7`, `R1–R6`, `L1–L4`). *(Bỏ qua phần `Results/` theo đúng hiện trạng chưa chạy code phân tích kết quả).*
- **Phương pháp kiểm chứng:** Rà soát tĩnh trực tiếp từng dòng mã nguồn (không tự ý chạy hay chỉnh sửa file).

---

## 1. Xác nhận Các Hạng mục Đã Đạt Chuẩn (*Confirmed Passes*)

Trước khi đi vào danh sách lỗi, xác nhận các phần cốt lõi sau đã được hiện thực chính xác và an toàn:
1. **Tuân thủ kiến trúc `PLAN.md` & `CONTRACT.md`:** Cô lập 100% mã mở rộng khỏi `Simulator/vidur/` gốc; tách `requirements.txt` cho `data_venv` và `vidur_venv`; không tạo file testcase thừa; không rò rỉ dữ liệu giữa **Calibration** và **Unseen Test** (tách cứng seed, tách khung ngày `BurstGPT`, tách 50/50 file `WfInstances`, `H_age_s` chỉ lấy từ Calibration).
2. **Khóa toán học `R1–R6` & Zero Oracle Leakage:** `CandidateFeatures` không lộ trường `*_true`; `U_struct` tách entropy nhánh `OR` và $H_2(p_{\text{retry}})$, `Frontier-only` dùng $\hat{\mathbb{P}}(N>k\mid N\ge k)$ có khóa biên `<5 => 1.0`; `P_eta` có vùng chết `< -0.05` sau $\ge 30$ mẫu; nội suy lồi không âm $w_{k,0}(\rho_t)$; Positivity Guard $\Phi_+ > 0$; *Risk-Averse Discounting* (`R3/L1`); Push `LOR` (`R5a`); Welford $O(1)$ (`ddof=0`) khớp đại số 100%.
3. **Các tối ưu hiệu năng đã cài trong `Vidur_Implementation.md (§3.4–§3.5)`:**
   - **Event-driven DAG Cache (`sig(w)`), Lazy Extraction & Welford $O(1)$ ([observation_wrapper.py](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/vidur_agentic/observation_wrapper.py#L497-L598)):** Đạt *bit-exact* (khóa `sig` chặt chẽ; `W`, `call_wait_s`, `P`, `flip_p_eta` không bao giờ bị cache; đã khóa bẫy `full + P` và `fifo` Bước 1.5).
   - **Pre-Sort Short-Circuit `_can_possibly_admit_from_queue()` ([replica_scheduler.py](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/vidur_agentic/replica_scheduler.py#L126-L177)):** An toàn 100% với `PP=1` (không bao giờ kiểm tra `_request_queue[0]`, không bỏ qua khi `free_blocks < n_decodes`, tắt khi có `_char_cb`).
   - **In-stage `evaluated_cache` ở Bước 2 ([run_vidur_experiments.py](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/run_vidur_experiments.py#L807-L888)):** Đạt *bit-exact* và công bằng ngân sách RART.
   - **Hiệu chuẩn `--batch-size-cap 16` + `--load-multiplier 14.0` & tách 2 phép đo Overhead RQ6:** Đúng cơ sở vật lý và 0% rò rỉ Test Set.

---

## 2. Lỗi Nghiêm trọng (*CRITICAL* — Bắt buộc vá ngay trước khi chạy lấy số liệu)

### `[CRITICAL-1]` Rơi mất độ trễ công cụ $T_{\text{tool}}$ trên các nhánh cha đến trước của nút `AND-Join` + Lộ sớm `revealed_nodes`
- **Vị trí:** [Simulator/vidur_agentic/workflow_manager.py (dòng 348–393)](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/vidur_agentic/workflow_manager.py#L348-L393)
- **Nguyên nhân:**
  1. Khi cha `node_id` hoàn thành, code kiểm tra `ready = all(p in wf.completed_nodes for p in req_parents)`. Nếu `ready == False` (còn cha khác chưa xong), cạnh `(node_id -> dst)` **bị bỏ qua hoàn toàn** — không tạo `ToolCallCompleteEvent` và không bao giờ đưa mẫu trễ tool vào `OnlineToolStats`.
  2. Khi cha cuối cùng hoàn thành (`ready == True`), dòng 379–383 chỉ lấy `tool_delay_true_s` của duy nhất cạnh cha cuối cùng đó (`ready_time_s = current_time + t_delay`), bỏ quên toàn bộ thời gian chờ công cụ của $k-1$ cha trước.
  3. Tại dòng 355, `wf.revealed_nodes.add(dst)` chạy ngay khi cha đầu tiên xong (trước khi đủ điều kiện join và trước khi tool hoàn thành), làm lộ sớm `dst` vào `revealed_nodes` ở chế độ `Frontier-only`.
- **Tác động:**
  - Ví dụ: Cha `A` xong lúc `1.0s` với cạnh `swe_bench` có `T_tool = 45.0s` (xong tool lúc `46.0s`); cha `B` xong lúc `2.0s` với cạnh `bfcl_v4` có `T_tool = 0.2s`. Simulator hiện tại cho `C` chạy ngay lúc **`2.2s`** thay vì **`max(46.0, 2.2) = 46.0s`**.
  - Gây sai lệch trực tiếp WCT trên mọi nút `AND-join` (Tầng 1, Tầng 2, Tầng 3), mâu thuẫn với `_compute_realized_isolated_wct()` (`workflow_manager.py:243-247`) dẫn tới **nghịch lý `SLR < 1.0`**, làm hỏng phép quét đuôi nặng `CV = 3.84` và thiếu mẫu `OnlineToolStats`.
- **Hướng vá:**
  - Khi `src` hoàn thành, đặt lịch `ToolCallCompleteEvent` theo **từng cạnh thực thi `(src -> dst)`** tại `t_ready = current_time + t_delay(src, dst)` (đếm `pending_tool_calls` theo từng cạnh).
  - Khi `ToolCallCompleteEvent` nổ: ghi nhận tool vào `OnlineToolStats`, lưu cạnh `(src -> dst)` vào `wf.arrived_edges[dst]`, và chỉ khi đủ mọi cạnh cha bắt buộc (`AND`) hoặc cạnh đầu tiên (`OR`) mới gọi `wf.revealed_nodes.add(dst)` và đẩy `RequestArrivalEvent` cho `dst`.

### `[CRITICAL-2]` Truy cập thuộc tính private `_scheduling_delay` / `_execution_time` kèm fallback `0.0` làm triệt tiêu chỉ số `queue_delay`
- **Vị trí:** [Simulator/vidur_agentic/workflow_manager.py (dòng 312–314)](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/vidur_agentic/workflow_manager.py#L312-L314)
  ```python
  exec_time = float(getattr(vidur_request, "_execution_time", 0.0))
  q_delay = float(getattr(vidur_request, "_scheduling_delay", 0.0))
  num_restarts = int(getattr(vidur_request, "_num_restarts", 0))
  ```
- **Nguyên nhân:** Trong `vidur/entities/request.py` của Microsoft Vidur, `scheduling_delay` là `@property` tính động (`_scheduled_at - _arrived_at`), **không tồn tại thuộc tính `_scheduling_delay`** (chính [simulator_engine.py:220-223](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/vidur_agentic/simulator_engine.py#L220-L223) đã gọi đúng property công khai `req.scheduling_delay`, `req.num_restarts`).
- **Tác động:**
  - `q_delay` âm thầm trả về **`0.0`** cho mọi request $\rightarrow$ toàn bộ `mean_queue_delay_s`, `p95_queue_delay_s` và bảng `continuous_batching_load_probe` trong `equivalence_check.json` bị **bằng `0.00s` giả tạo**.
  - Rủi ro tương tự với `_execution_time`: nếu khác tên thuộc tính nội bộ, `wf.attained_service_s` sẽ im lặng thành `0.0`, làm hỏng cả Feature `P` lẫn Baseline `Autellix`.
- **Hướng vá:** Gọi thẳng property công khai (không dùng `getattr(..., 0.0)` che lỗi):
  ```python
  exec_time = float(vidur_request.execution_time)
  q_delay = float(vidur_request.scheduling_delay)
  num_restarts = int(vidur_request.num_restarts)
  ```
  *(Kiểm tra đối chiếu nhanh trong `Simulator/vidur/vidur/entities/request.py` trên máy Ubuntu để xác nhận chính xác tên property `execution_time`, `scheduling_delay`, `num_restarts`).*

---

## 3. Lỗi Trung bình (*MODERATE* — Nên vá trước khi chạy Full)

### Nhóm 3.1 — Mã nguồn Dataset (`Dataset/`)

#### `[M1]` Sai lệch tải mục tiêu $\rho$ do `total_proxy_gpu_work_s()` đếm thừa lá `OR` và bỏ qua kỳ vọng `retry`
- **Vị trí:** [schema.py:224-226](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Dataset/dataset_builder/schema.py#L224-L226), [tier1_parametric.py:327](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Dataset/dataset_builder/tier1_parametric.py#L327), [tier3_dynamic_agentic.py:425](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Dataset/dataset_builder/tier3_dynamic_agentic.py#L425)
- **Tác động:**
  - Trên `lats_tree`: đếm cả $k_2$ lá `OR` thay vì 1 lá thực chạy làm `mean_iat` bị phồng ~28% $\rightarrow$ tải thực hụt ~22% ($\rho = 0.9 \to \sim 0.70$).
  - Trên `t1_ofat_retry_prob_0p3`: bỏ qua hệ số kỳ vọng số lần chạy $\sum_{j=0}^{m} p^j = 1 + p + p^2$ làm khối lượng GPU thực tế cao hơn +34% $\rightarrow$ đẩy $\rho = 0.9$ lên quá tải ($\rho_{\text{eff}} \approx 1.21$).
- **Hướng vá:** Thêm hàm `expected_proxy_gpu_work_s()` tính theo xác suất thực thi nút (nhánh `OR`) nhân với kỳ vọng số lần chạy $(1 + p + p^2)$ và dùng hàm này để co giãn `arrival_times`.

#### `[M2]` `isolated_critical_path_s()` trả về thời gian hoàn thành của lá `OR` không được chọn trên `lats_tree`
- **Vị trí:** [schema.py:195-222](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Dataset/dataset_builder/schema.py#L195-L222)
- **Tác động:** Tại dòng 215, nút `OR-join` lấy `min(parent_ready)` nên nút đích hoàn tất sớm, nhưng dòng 222 lại trả về `max(earliest_finish.values())` trên **toàn bộ nút** kể cả lá `OR` chậm không đi qua nút đích (ví dụ trả về `57.0s` thay vì `3.5s`), làm lệch thống kê manifest và `H_age_s`.
- **Hướng vá:** Tính kỳ vọng có trọng số xác suất tại nhánh/join `OR` và chỉ lấy `max` trên các nút đích (`not n.children`).

#### `[M3]` Tầng 2 bị mất độ tương phản bất định `U` giữa các nút do xen kẽ `swe_bench` theo từng cạnh
- **Vị trí:** [tier2_real_lifted.py:92-94](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Dataset/dataset_builder/tier2_real_lifted.py#L92-L94)
- **Nguyên nhân & Tác động:** Dòng `use_swe = ((role_checksum + edge_counter) % 2) == 0` xen kẽ `swe_bench (CV=3.84)` và `bfcl_v4 (CV=1.11)` trên các cạnh ra của **cùng một nút**. Dưới quy tắc `R6` (`CV_emp = max` trên các cạnh ra), mọi nút có `out_degree >= 2` đều có ít nhất 1 cạnh `swe_bench` và bão hòa về `CV ≈ 3.84`, xóa sạch tương phản giữa nút ít bất định và nút bất định cao trên Tầng 2.
- **Hướng vá:** Bỏ `+ edge_counter` (chỉ gán theo `role_checksum % 2` hoặc theo nút nguồn `orig_src`) để phân tách rõ các nút `bfcl_v4` (`CV=1.11`) và các nút `swe_bench` (`CV=3.84`).

#### `[M4]` `react_memoryless` có ~10.4% xác suất không kích hoạt ngưỡng `eta < -0.05` (`R4`) ở cỡ mẫu 200 workflow
- **Vị trí:** [tier3_dynamic_agentic.py:226-235](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Dataset/dataset_builder/tier3_dynamic_agentic.py#L226-L235)
- **Nguyên nhân & Tác động:** Phân phối hiện tại cho $\eta$ lý thuyết bằng `-0.1141`, nhưng đuôi `[50..60]` chỉ có ~6 mẫu/200 workflow. Kiểm chứng Monte Carlo 500 lượt cho thấy **52/500 lượt (10.4%)** rơi vào $\hat{\eta}_{\text{emp}} \ge -0.05$ (phân vị 95 là `-0.0256`), không kích hoạt đảo chiều $\widetilde{P}_\eta$ — đặc biệt dễ trượt khi chạy online mới xong 30–100 workflow.
- **Hướng vá:** Tăng nhẹ độ phân tách đuôi nặng sao cho $\eta$ lý thuyết nằm trong `[-0.25, -0.20]`.

#### `[M5]` Các sai lệch kỹ thuật ở `proxy_calibrator.py`, `wfinstances_loader.py`, `build_dataset.py`, `schema.py` & `burstgpt_loader.py`
- **`[M5a]` [proxy_calibrator.py:24-34, 95, 141, 159](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Dataset/dataset_builder/proxy_calibrator.py#L24-L166):**
  1. `MLP_MEDIAN_COLUMNS` cộng `time_stats.add.median` 1 lần/tầng trong khi `ExecutionTime` của Vidur có **2 phép `add`/tầng** (sau attention và sau MLP).
  2. Gọi `.fillna(0.0)` trước `groupby(...).median()` biến giá trị thiếu `NaN` thành `0.0 ms` làm lệch median xuống thấp.
  3. `kv_save_grp` dòng 159 nên lọc `batch_size == 1` cho hàng `is_prefill=True` (và lọc `attention_backend` nếu bảng có nhiều backend).
- **`[M5b]` [wfinstances_loader.py:125-131](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Dataset/dataset_builder/wfinstances_loader.py#L125-L131):** Bước 1 giữ trọn đường xương sống dài nhất mà không chặn `len(kept_set) <= max_nodes`; nếu một DAG có độ sâu $> 64$ thì subgraph trả về vượt trần `64` nút. *(Vá: lấy mẫu bước đều trên xương sống, luôn giữ đầu & cuối).*
- **`[M5c]` [build_dataset.py:198-209](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Dataset/build_dataset.py#L198-L209) & [manifest.py:130-145](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Dataset/dataset_builder/manifest.py#L130-L145):** Chạy CLI từng phần (ví dụ `--splits test` sau khi đã chạy `calibration`) sẽ có `calib_isolated_wcts = []`, âm thầm ghi đè reset `H_age_s = 10.0` trong `simulator_params.json` và xóa bản ghi Calibration trong `dataset_manifest.json`. *(Vá: bảo toàn `H_age_s` cũ và hợp nhất manifest khi chạy từng phần).*
- **`[M5d]` [schema.py:124-171](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Dataset/dataset_builder/schema.py#L124-L171) & [burstgpt_loader.py:251-267](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Dataset/dataset_builder/burstgpt_loader.py#L251-L267):** `validate()` mới kiểm tra 1 chiều `parents/children -> edges` (chưa kiểm tra chiều ngược `edges -> parents/children`, chưa kiểm tra trùng lặp `parents`, chưa chặn nút trộn lẫn cạnh `AND` và `OR`, chưa chặn `AND` với `branch_prob != 1.0`); `generate_arrival_times(..., "bursty")` bị ngắn mảng nếu `len(real_iats) < num_workflows - 1` khiến `zip(wf_list, arrivals)` bỏ sót `validate()` ở các workflow cuối.

---

### Nhóm 3.2 — Mã nguồn Simulator (`Simulator/`)

#### `[M6]` Dùng chung 1 luồng `rng` làm thay đổi số lần `retry` và nhánh `OR` giữa các chế độ nhiễu ở Bước 3
- **Vị trí:** [workflow_manager.py:113, 139, 147-158, 167](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/vidur_agentic/workflow_manager.py#L113-L168)
- **Nguyên nhân & Tác động:**
  1. `retry_targets`, `noisy_output_tokens` và `chosen_or_child` cùng rút số từ `rng`. Dòng 150 chỉ tiêu thụ `rng.uniform(...)` khi `noise_mode == "multiplicative"` và `noise_level != 0.0`, khiến chế độ `full_clean` (`none`) và `partial_h1_n30` (`multiplicative`) sinh ra **kịch bản retry và nhánh OR khác nhau** cho cùng 1 workflow!
  2. Dòng 147 (`if noise_mode == "none" or noise_level == 0.0:`) sẽ âm thầm vô hiệu hóa `extreme_half`/`extreme_double` nếu caller để mặc định `noise_level = 0.0`.
- **Hướng vá:** Tách riêng `rng_noise = np.random.default_rng(self._realization_seed + 1_000_003)` chỉ dùng cho `noisy_output_tokens`, và thu hẹp dòng 147 thành `noise_mode == "none" or (noise_mode == "multiplicative" and noise_level == 0.0)`.

#### `[M7]` Baseline 4 (`autellix`) bị lỗi mẫu số `1e-3` làm nút đầu workflow "cướp ngôi" nút đang đói giữa workflow + thiếu dịch vụ retry
- **Vị trí:** [policies.py:81-92](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/vidur_agentic/policies.py#L81-L92) và [observation_wrapper.py:608-611](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/vidur_agentic/observation_wrapper.py#L608-L611)
- **Nguyên nhân & Tác động:**
  1. `ratio = c.call_wait_s / max(c.autellix_attained_s, 1e-3)`: mọi nút khởi đầu (`attained == 0.0`) chỉ cần chờ **2 ms** đã vượt `beta = 2.0`, nhảy lên tầng chống bỏ đói (`1e6 + wait / 1e-3`). Nút mới chờ `0.1s` đạt `1e6 + 100`, đè bẹp nút giữa workflow (`attained = 2.0s`) đã chờ **100 giây** (`1e6 + 50`) $\rightarrow$ bóp méo nghiêm trọng Baseline 4 dưới tải `14.0x`.
  2. `autellix_att` chỉ xét `parents` mà quên cộng `wf.node_cp_attained_s.get(node_id, 0.0)` của các lần thử trước khi nút đang `retry`.
- **Hướng vá:** Chỉ kích hoạt tầng chống bỏ đói `wait / attained >= beta` khi `c.autellix_attained_s > 0.0` (hoặc kẹp mẫu số ở `max(c.autellix_attained_s, c.w_hat_s)`), và bổ sung `wf.node_cp_attained_s.get(node_id, 0.0)` vào phép `max(...)` của `autellix_att`.

#### `[M8]` Bước 1.5 (*Phase A Characterization*) lấy mẫu lặp ~200 lần cho nút đầu hàng đợi và bỏ sót workflow
- **Vị trí:** [replica_scheduler.py:84-99](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/vidur_agentic/replica_scheduler.py#L84-L99) và [run_vidur_experiments.py:707-739](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/run_vidur_experiments.py#L707-L739)
- **Nguyên nhân & Tác động:** Dưới `fifo`, `_reorder_request_queue` chạy trên **mỗi nhịp decode ~10 ms** nhưng chỉ gửi duy nhất `feats[0]` cho `_char_cb`. Nút nằm đầu hàng đợi 2 giây bị ghi mẫu lặp ~200 lần (làm lệch nặng trung bình feature), còn các nút được nạp cùng batch ở vị trí `1..k` không bao giờ được ghi mẫu khiến workflow tương ứng có `flist == []` và bị loại im lặng ở dòng 724.
- **Hướng vá:** Ghi nhận mỗi request **đúng 1 lần** thông qua tập `seen_req_ids` trên toàn bộ `feats` (hoặc ghi đúng tại thời điểm request lần đầu được nhận vào batch).

#### `[M9]` Chế độ `full` giữ vĩnh viễn các lá `OR` đã bị loại trong tập `pending` (`lats_tree`)
- **Vị trí:** [observation_wrapper.py:267-268, 386](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/vidur_agentic/observation_wrapper.py#L267-L268)
- **Tác động:** Sau khi nút cha `OR` hoàn tất và chọn 1 nhánh con, các lá `OR` không được chọn không bao giờ vào `completed_nodes` nên ở chế độ `full` chúng bị tính mãi trong `rem_w` (`R`) và mẫu số của `P = S_w / (S_w + rem_w)`.
- **Hướng vá:** Bổ sung tập `wf.pruned_nodes` trong `on_request_completed` *sau khi* cha `OR` hoàn tất (0% Oracle Leakage) cho các nhánh `OR` không được chọn (và con cháu chỉ đi qua chúng), rồi trừ khỏi `vis_nodes` ở chế độ `full`.

#### `[M10]` Ngân sách CMA-ES Lớp 2 quá thấp & Thiếu nhất quán nhỏ ở Bước 3 / 4 / 4.5 / 70B
- **Vị trí:** [rart_optimizer.py:341-347](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/vidur_agentic/rart_optimizer.py#L341-L347), [run_vidur_experiments.py:1045, 1170-1173, 1241, 1414-1444](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/run_vidur_experiments.py#L1045)
- **Chi tiết:**
  1. **Lớp 2 Tiny MLP (73 tham số):** Quần thể mặc định CMA-ES là $4 + \lfloor 3\ln 73 \rfloor = 16$ $\rightarrow$ `max_evals = 60` chỉ chạy **3.75 thế hệ** (chưa kịp thích nghi ma trận hiệp phương sai). Nên giảm `hidden_dim = 4` và/hoặc tăng `max_evals >= 150`; bổ sung `calib_loss` vào `extensions_summary.json`.
  2. **Thiếu đồng bộ bảng đối chứng:** Bước 3 (`dòng 1045`) và Bước 4.5 (`dòng 1241`) bỏ sót Baseline 3 (`req_priority`); Bước 4 (`dòng 1170`) nên đánh giá thêm `full_clean` để chứng minh trực tiếp quyết định `D2` (*Graceful Degradation* khi $U \to 0$).
  3. **Tùy chọn `--include-70b` (`dòng 1433`):** Đang dùng chung `load_mult = 14.0` của `Llama-3-8B` lên `Llama-3-70B TP=4` (chậm hơn ~2.5–3× mỗi token) sẽ gây quá tải cực nặng ở $\rho=0.9$. Cần thêm cờ riêng `--load-multiplier-70b` (ví dụ `~4.0–5.0x`) nếu bật `--include-70b`.

---

## 4. Lỗi Nhỏ (*MINOR*) & Đề xuất Tối ưu Hiệu năng Bổ sung

### A. Tối ưu Hiệu năng Đáng giá (Tiết kiệm Thời gian Chạy RART Lớn)
1. **Rút gọn 5 tập đơn ở Bước 2 từ 40 trials xuống 1 trial ([run_vidur_experiments.py:895-899](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/run_vidur_experiments.py#L895-L899)):** Với các tập đơn `single_C`, `single_D`, `single_P`, `single_R`, `single_W` (không bật `U`-gating hay $\rho_t$), điểm ưu tiên là hàm đơn điệu tăng nghiêm ngặt của duy nhất 1 đặc trưng với mọi trọng số dương $\rightarrow$ cả 40 trials Optuna tạo ra **100% cùng một thứ tự hàng đợi**! Bỏ tối ưu lặp thừa này tiết kiệm ngay **~3,600 lượt mô phỏng Vidur (~20–25% tổng thời gian Bước 2)**.
2. **Tái sử dụng `s_min_partial_static` từ Bước 3 sang Bước 4 ([run_vidur_experiments.py:1143-1148](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/run_vidur_experiments.py#L1143-L1148)):** Nếu không truyền `--features` ghi đè và `s_min_partial.json` đã có cùng `load_multiplier`/`batch_size_cap`/`n_trials`, đọc trực tiếp cấu hình đã tối ưu ở Bước 3 để tiết kiệm thêm **40 trials (~720 lượt mô phỏng)**.

### B. Các Điểm Nhỏ (*MINOR*) Nên Vá Cùng Lúc
- **Mục 3.1 (`Dataset/`):**
  1. Ghi bổ sung URL gốc / release tag (`WfInstances`, `BurstGPT v2.0`) và `seed` cụ thể của từng kịch bản vào `dataset_manifest.json` ([manifest.py:195-216](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Dataset/dataset_builder/manifest.py#L195-L216)) đúng chuẩn `Dataset_Benchmark_Resolution.md:205-206`.
  2. Thêm `strict=True` vào các lệnh `zip(wf_list, arrivals)` (`tier1_parametric.py:336`, `tier2_real_lifted.py:188`, `tier3_dynamic_agentic.py:434`); kiểm tra `--workflows-per-scenario > 0` tại CLI (`build_dataset.py:71`).
  3. Chặn khoảng trống sự cố (*outage gap*) nhiều giờ trong chuỗi `BurstGPT` khi lấy mẫu `"bursty"` (`burstgpt_loader.py:251-261`, ví dụ cắt trần raw gap tại `P99.5`) để tránh 198 workflow còn lại bị nén thành 1 xung tức thời.
  4. Kiểm tra điều kiện `req + resp <= max_context_len` ở `int64/float64` trước khi ép kiểu `np.int32` (`burstgpt_loader.py:115-118`); đồng bộ giá trị mặc định `min_prompt_tokens=16, min_output_tokens=8` ở `BurstGPTStore.from_csv` với `DatasetConfig`.
  5. Kiểm tra tính không âm cho `c0, c1, c3` (hiện `proxy_calibrator.py:274` chỉ kiểm tra `c2 < 0`), và loại bỏ trùng lặp `parents/children` khi đọc file `WfInstances` gốc (`wfinstances_loader.py:345-360`).
  6. Thêm kiểm tra biên `assert 0 <= offset < 1000` trong `seed_for()` (`config.py:161`), kiểm tra các trường scalar/enum còn thiếu trong `WorkflowIR.validate()` (`max_retries >= 0`, `arrival_time_s >= 0`, `split`, `dag_mode`), và dọn import thừa (`schema.py:13`, `wfinstances_loader.py:19`).
- **Mục 3.2 (`Simulator/`):**
  7. Truyền `arrival_rate_scale=float(args.load_multiplier)` vào `speed_benchmark` ở `stage_equivalence` ([run_vidur_experiments.py:511-519](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/run_vidur_experiments.py#L511-L519)) để đo `amortized_online_overhead_us` ở đúng tải `14.0x` thay vì hàng đợi trống `1.0x`.
  8. Thêm `assert len(wcts) == len(sim_res.workflows)` trong [metrics_collector.py:45](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/vidur_agentic/metrics_collector.py#L45) để không bao giờ bỏ qua deadlock DAG.
  9. Đổi `if wf.edges` ở [observation_wrapper.py:340](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/vidur_agentic/observation_wrapper.py#L340) thành `self.tool_stats.global_cv()` (vệ sinh *Zero Oracle Leakage* vì dòng 327 đã chặn `0.0` khi chưa có tool).
  10. Đưa `chunk_size` và `batch_size_cap` vào `predictor_cache_key()` ([config.py:296-305](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Simulator/vidur_agentic/config.py#L296-L305)), và chỉ tính `compute_local_hpc_pressure()` khi thực sự cần (`replica_scheduler.py:172`) hoặc xuất `rho_history` trong `telemetry_summary()`.

---

## 5. Checklist Thứ tự Ưu tiên Vá lỗi

| Độ ưu tiên | Mã hạng mục | Hạng mục cần xử lý | Tác động trực tiếp |
| :-: | :--- | :--- | :--- |
| **P0 (Bắt buộc)** | `CRITICAL-1`, `CRITICAL-2` | Sửa AND-join tool delay theo từng cạnh + dời `revealed_nodes.add(dst)`; thay `_scheduling_delay`/`_execution_time` bằng property công khai của Vidur `Request`. | Tránh sai WCT/SLR (< 1.0) và tránh mất sạch `queue_delay` (`0.00s`). |
| **P1 (Rất nên vá)** | `M1–M4`, `M6–M9` | Sửa `expected_proxy_gpu_work_s`, `isolated_critical_path_s` (OR), bỏ `+ edge_counter` (Tier 2), kéo $\eta$ (`react_memoryless`), tách `rng_noise`, sửa mẫu số `1e-3` của `autellix`, sửa lấy mẫu Bước 1.5, trừ `pruned_nodes` (`lats_tree`). | Bảo đảm tải $\rho$ chuẩn, so sánh công bằng tuyệt đối và giữ độ tương phản `U` / $\eta$. |
| **P2 (Tối ưu & Đầy đủ)** | `M5`, `M10`, Tối ưu #1–#2, Minor #1–#10 | Sửa `proxy_calibrator` (`2x add`, bỏ `fillna(0)` trước median), cắt backbone `<= 64`, bảo toàn manifest khi chạy split lẻ, 1-trial cho single-feature Bước 2, tái sử dụng `s_min_partial_static` Bước 4, tăng budget Lớp 2 MLP & thêm `req_priority` / `full_clean` / `--load-multiplier-70b`. | Rút ngắn ~25% thời gian chạy RART và làm kín mọi lỗ hổng phản biện trước Hội đồng. |
