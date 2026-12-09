# Kế hoạch Hiện thực Mục 3.1: Chuẩn bị Dataset 3 Tầng (`WorkflowIR`) & Tham số Simulator

## 1. Mô tả Mục tiêu (*Goal Description*)

Hiện thực hóa trọn vẹn **Mục 3.1** trong [PLAN.md](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L29-L40), tuân thủ 100% các quyết định đã chốt trong [Dataset_Benchmark_Resolution.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md), [Simulator_Resolution.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Simulator_Resolution.md), [Respone_Self_Review_2.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Respone_Self_Review_2.md) và [Limitation.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Limitation.md):

1. **Hiệu chuẩn tham số vật lý cho Simulator (`simulator_params.json`):** Khớp offline hàm chi phí giải tích bậc 2 $O(1)$ (`Continuum §5.2`) trực tiếp từ bảng đo phần cứng thật của `Vidur` (`a100 / Meta-Llama-3-8B / TP=1`) để vừa dùng cho tầng Scheduler ở Mục 3.2, vừa dùng tính tỷ số $\text{CCR}_{\text{tool}} = \bar{T}_{\text{tool}} / \bar{T}_{\text{LLM}}$ và hệ số tải đến $\rho$ trong khâu sinh Dataset.
2. **Xây dựng bộ mã nguồn sinh dữ liệu chuẩn hóa `WorkflowIR` tại `Dataset/`** (ngang cấp với `WfInstances/` và `BurstGPT/`) phủ đủ **3 tầng Benchmark**, tách cứng **Calibration Set** vs. **Unseen Test Set** (0% rò rỉ dữ liệu), và xuất kèm `dataset_manifest.json` kiểm định toàn bộ thống kê.
3. **Viết tài liệu thiết kế & hướng dẫn chạy thủ công** tại [Dataset_Implementation.md](file:///extend/Project_Specialized/Docs/Techincal_Docs/Dataset/Dataset_Implementation.md).

### Kết quả Khảo sát Thực tế Dữ liệu & Lõi `Vidur` (Trước khi thiết kế)
- **`BurstGPT_3.csv` ([BurstGPT_3.csv](file:///extend/Project_Specialized/Dataset/BurstGPT/BurstGPT_3.csv)):** Gồm **5,344,021 dòng** (8 cột: `Timestamp, Session ID, Elapsed time, Model, Request tokens, Response tokens, Total tokens, Log Type`; xuống dòng `\r\n`; `Timestamp` trải dài ~110 ngày từ `19,440,110` đến `28,943,983`).
- **`WfInstances` ([WfInstances](file:///extend/Project_Specialized/Dataset/WfInstances)):** Cả 6 họ mục tiêu đều dùng chuẩn `WfFormat 1.6` (`workflow.specification.tasks` + `workflow.execution.tasks`), quy mô thực tế:
  - *Nhóm Sâu:* `pegasus/montage` (17 file, 58–9,805 tasks), `pegasus/soykb` (10 file, **96–676 tasks**).
  - *Nhóm Rộng:* `makeflow/blast` (15 file, 43–303 tasks), `makeflow/bwa` (15 file, **104–1,004 tasks**).
  - *Nhóm Trung gian:* `pegasus/1000genome` (22 file, 52–902 tasks), `pegasus/cycles` (24 file, **67–6,543 tasks**).
- **Giới hạn ngữ cảnh thật của `Vidur` ([model_config.py](file:///extend/Project_Specialized/Simulator/vidur/vidur/config/model_config.py#L97-L110) & [config.py](file:///extend/Project_Specialized/Simulator/vidur/vidur/config/config.py#L527-L538)):**
  - `Llama3_8BModelConfig.max_position_embeddings = 4096` và `prediction_max_tokens_per_request = 4096`.
  - Bảng đo thật `a100 / Meta-Llama-3-8B` gồm `mlp.csv` và `attention.csv` (đơn vị ms/layer, `num_layers = 32`).

---

## 2. Những Điểm Cần Người Dùng Xem Xét & Quyết Định (*User Review Required & Open Questions*)

> [!IMPORTANT]
> **Điểm 1 — Khóa `max_context_len = 4096` theo đúng `Llama3_8BModelConfig` của Vidur:**
> Dù `Llama-3-8B` ngoài thực tế hỗ trợ 8K tokens, mã nguồn gốc `Vidur` cài đặt cứng `max_position_embeddings = 4096` và `prediction_max_tokens_per_request = 4096`. Kế hoạch sẽ lọc cứng `BurstGPT_3.csv` theo điều kiện `Request tokens >= 1`, `Response tokens >= 1`, và `Request tokens + Response tokens <= 4096` để đảm bảo **0% lỗi ngoại suy hoặc crash trên Vidur gốc** (và ghi tỷ lệ lọc vào `dataset_manifest.json`). Bạn có đồng ý giữ trần `4096` này (không sửa `model_config.py` của Vidur gốc) không?

> [!IMPORTANT]
> **Điểm 2 — Quy mô tổ hợp kịch bản Tầng 1 (*OFAT + Core Grid* thay vì tích Descartes toàn phần):**
> Nếu lấy tích Descartes cả 6 trục tham số ở Tầng 1 sẽ sinh ra $>13,000$ kịch bản không khả thi. Kế hoạch đề xuất chia Tầng 1 thành 2 tập gọn và chuẩn khoa học:
> - **`tier1_core_grid` (cho Calibration RART & Test chính):** Tổ hợp 3 trục cốt lõi `shape α ∈ {0.5, 2.0}` × `CV ∈ {0.5, 2.0}` × `load ρ ∈ {0.4, 0.7, 0.9}` (12 kịch bản, neo `v=16, out_degree=2, CCR=1.0, p_retry=0.15`).
> - **`tier1_ofat_sweeps` (cho biểu đồ độ nhạy trên Test):** Vặn lần lượt từng tham số quanh điểm neo chuẩn (`v ∈ {4, 8, 16, 32}`, `α ∈ {0.5, 1.0, 2.0}`, `out_degree ∈ {1, 2, 3, 5}`, `CCR_tool ∈ {0.1, 0.5, 1.0, 3.0}`, `CV ∈ {0.5, 1.0, 2.0, 3.0}`, `p_retry ∈ {0.0, 0.15, 0.30}`, `Poisson vs. Bursty`) $\rightarrow$ tổng cộng **~20 kịch bản OFAT riêng biệt**.
> - **Số workflow mỗi kịch bản:** Đề xuất mặc định **`200 workflows / kịch bản`** (đủ lớn để ổn định phân vị P95/P99 và đo $\hat{\eta}_{\text{emp}}$ sau ngưỡng *cold-start* 30 mẫu, đồng thời chạy rất nhanh khi tối ưu RART trên Vidur). Bạn muốn giữ `200` hay điều chỉnh (ví dụ `150` cho Calibration, `300` cho Test)?

> [!NOTE]
> **Điểm 3 — Quy tắc trích xuất đồ thị con bảo toàn cấu trúc cho `WfInstances` khi $|V| > 64$:**
> Vì 3/6 họ (`soykb` tối thiểu 96 nút, `bwa` tối thiểu 104 nút, `cycles` tối thiểu 67 nút) đều vượt ngưỡng 64 nút, module `wfinstances_loader.py` sẽ tự động áp dụng **trích xuất đồ thị con tất định bảo toàn độ sâu & phân tầng (*Deterministic Level-Stratified Backbone Subgraph Extraction*)** đưa về giới hạn `max_nodes = 64`: luôn giữ trọn 1 đường găng dài nhất từ nguồn tới đích + giữ đủ mọi tầng tô-pô/vai trò, sau đó lấy mẫu tất định các nhánh song song theo tỷ lệ tới khi đạt `<= 64` nút (đảm bảo DAG liên thông, không chu trình, không nút cô lập). Với các file đã `<= 64` nút (`montage 58`, `blast-small 43`, `1000genome 52`), giữ nguyên 100% đồ thị gốc.

---

## 3. Kiến trúc Tổng thể & Quy trình Xử lý Dữ liệu

```mermaid
flowchart TD
    subgraph RawInputs["Nguồn dữ liệu thô & Bảng đo Vidur (Chỉ đọc)"]
        BG["Dataset/BurstGPT/BurstGPT_3.csv (5.34M dòng)"]
        WF["Dataset/WfInstances/ (6 họ WfFormat 1.6)"]
        VP["Simulator/vidur/.../a100/Meta-Llama-3-8B/{mlp,attention}.csv"]
    end

    subgraph CodePkg["Mã nguồn mới tại Dataset/"]
        PC["proxy_calibrator.py (Khớp c0,c1,c2,c3 bậc 2 O(1))"]
        BL["burstgpt_loader.py (Lọc <=4096 & tách ngày Calib/Test)"]
        WL["wfinstances_loader.py (Tách 50/50 file + Subgraph <=64)"]
        T1["tier1_parametric.py (HEFT 6 tham số + Log-normal <=60s)"]
        T2["tier2_real_lifted.py (Rank-Preserving Lifting + Continuum T_tool)"]
        T3["tier3_dynamic_agentic.py (5 mẫu Helium + ReAct eta>0/<=0 + LATS)"]
        MN["manifest.py (Thống kê sanity + dataset_manifest.json)"]
        CLI["build_dataset.py (Entrypoint CLI chạy thủ công)"]
    end

    subgraph Outputs["Đầu ra chuẩn hóa (khi người dùng chạy thủ công)"]
        SP["Dataset/processed/simulator_params.json"]
        CAL["Dataset/processed/calibration/tier{1,2,3}/*.jsonl"]
        TST["Dataset/processed/test/tier{1,2,3}/*.jsonl"]
        MF["Dataset/processed/dataset_manifest.json"]
    end

    VP --> PC --> SP
    BG --> BL
    WF --> WL
    PC --> T1 & T2 & T3
    BL --> T1 & T2 & T3
    WL --> T2
    CLI --> PC & T1 & T2 & T3 & MN
    T1 & T2 & T3 --> CAL & TST
    CAL & TST --> MN --> MF
```

---

## 4. Thay đổi Đề xuất (*Proposed Changes*)

Tuân thủ [PLAN.md (§3.1)](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L29-L40): toàn bộ mã nguồn được đặt tại `Dataset/` (ngang cấp với `WfInstances/` và `BurstGPT/`), **không viết file testcase**, chỉ viết code tường minh kèm kiểm tra logic tĩnh và xuất tài liệu thiết kế tại `Docs/Techincal_Docs/Dataset/Dataset_Implementation.md`.

---

### Thành phần 1: Gói Mã nguồn Sinh Dữ liệu `Dataset/dataset_builder/`

#### [NEW] `Dataset/dataset_builder/__init__.py`
Khởi tạo gói `dataset_builder`.

#### [NEW] `Dataset/dataset_builder/config.py`
Tập trung toàn bộ hằng số bất biến đã khóa qua `B1–B6`, `S1–S7`, `R1–R6`:
- Đường dẫn mặc định tới `WfInstances`, `BurstGPT_3.csv`, bảng đo `Vidur` (`a100 / Meta-Llama-3-8B`), và thư mục đầu ra `Dataset/processed/`.
- `MAX_CONTEXT_LEN = 4096` (khớp `Llama3_8BModelConfig`), `MAX_WF_NODES = 64`, `TOOL_TIMEOUT_S = 60.0`, `KAPPA_REF = 4`, `EPSILON_0 = 0.05`.
- Dải seed tách cứng: `CALIB_SEED_BASE = 1000`, `TEST_SEED_BASE = 2000`.
- Thông số thực đo $T_{\text{tool}}$ từ **Continuum Table 2 (PVLDB '27)**:
  - `swe_bench`: `mean_s = 0.925`, `std_s = 3.550` (`CV ≈ 3.838`)
  - `bfcl_v4`: `mean_s = 1.923`, `std_s = 2.133` (`CV ≈ 1.109`)
- Danh sách 6 họ `WfInstances` phân thành 3 nhóm đối lập (`deep`: `montage, soykb`; `wide`: `blast, bwa`; `intermediate`: `1000genome, cycles`).

#### [NEW] `Dataset/dataset_builder/schema.py`
Định nghĩa cấu trúc dữ liệu `dataclass` chuẩn hóa 100% theo `WorkflowIR` ([Dataset_Benchmark_Resolution.md §2.2](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md#L90-L123)):
- `NodeIR`: `node_id`, `role`, `parents`, `children`, `join_semantics` (`"AND"` / `"OR"`), `prompt_tokens`, `output_tokens_true`, `retry_prob`, `max_retries`, `expected_llm_time_proxy_s` *(chỉ dùng tính thống kê manifest, không truyền vào Scheduler)*.
- `EdgeIR`: `src`, `dst`, `branch_prob`, `branch_group` *(tách rõ nhánh chọn OR vs. nhánh Fork AND theo quyết định `R1`)*, `tool_type`, `tool_delay_true_s`.
- `WorkflowIR`: `workflow_id`, `split` (`"calibration"` / `"test"`), `tier`, `scenario_id`, `source_family`, `arrival_time_s`, `dag_mode` (`"static"` / `"dynamic_revealed"`), `nodes`, `edges`, kèm hàm `validate_dag()` kiểm tra tĩnh: không chu trình (Kahn topological sort), nhất quán `parents`/`children`, `prompt_tokens + output_tokens_true <= 4096`, `0 <= tool_delay_true_s <= 60.0`.

#### [NEW] `Dataset/dataset_builder/proxy_calibrator.py`
Hiện thực **hiệu chuẩn hàm Proxy $O(1)$ bậc 2** (theo `Continuum §5.2` & [Simulator_Resolution.md §3.1](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Simulator_Resolution.md#L72-L76)):
- Đọc trực tiếp `mlp.csv` và `attention.csv` của `a100 / Meta-Llama-3-8B` (lọc `num_tensor_parallel_workers == 1`).
- Tái tạo chính xác công thức cộng thời gian 1 block Transformer (`num_layers = 32`, đơn vị giây) đúng theo [execution_time.py](file:///extend/Project_Specialized/Simulator/vidur/vidur/entities/execution_time.py#L59-L190) của `Vidur`:
  - Thời gian *Prefill* một mình cho $L_{\text{in}}$ tokens: tổng 9 phép tính `mlp.csv(num_tokens=L_in)` + `attn_kv_cache_save` + `attn_prefill(batch=1, kv=0, chunk=L_in)` nhân 32 layers $\times 10^{-3}$.
  - Thời gian *Decode* cho $\hat{L}_{\text{out}}$ tokens: tổng theo bước sinh token của `mlp.csv(num_tokens=1)` + `attn_kv_cache_save(1)` + `attn_decode(batch=1, kv=L_in+step)` nhân 32 layers $\times 10^{-3}$.
- Sinh lưới cặp $(L_{\text{in}}, L_{\text{out}})$ thỏa mãn $L_{\text{in}} + L_{\text{out}} \le 4096$, chạy hồi quy bình phương tối thiểu không âm (*non-negative least squares* / OLS với kiểm tra dương) để tìm 4 hệ số $(c_0, c_1, c_2, c_3)$ của:
  $$\hat{w}_v(L_{\text{in}}, \hat{L}_{\text{out}}) = c_0 + c_1 L_{\text{in}} + c_2 L_{\text{in}}^2 + c_3 \hat{L}_{\text{out}}$$
- Tính sai số khớp $R^2$, MAPE trên lưới đo thật và lưu vào `Dataset/processed/simulator_params.json`.

#### [NEW] `Dataset/dataset_builder/burstgpt_loader.py`
Đọc, lọc và tách phân vùng chống rò rỉ cho `Dataset/BurstGPT/BurstGPT_3.csv`:
- Đọc theo từng khối (*chunked streaming*) để tiết kiệm RAM và chạy nhanh trên 5.34 triệu dòng.
- Lọc cứng: `Request tokens >= 1`, `Response tokens >= 1`, `Request tokens + Response tokens <= 4096`, `Timestamp` hợp lệ; ghi nhận chính xác `total_raw_rows`, `kept_rows`, `filtered_ratio`.
- **Tách tập theo trục thời gian nghiêm ngặt (0% rò rỉ):** Mốc phân chia `t_mid = t_min + 0.5 * (t_max - t_min)` (~55 ngày đầu cho **Calibration**, ~55 ngày sau cho **Unseen Test**).
- Cung cấp 2 hàm tiện ích:
  - `sample_token_pairs(split, n, rng)`: rút mẫu có seed cặp `(L_in, L_out)` và cung cấp bản đã sắp xếp theo khối lượng xử lý $\hat{w}(L_{\text{in}}, L_{\text{out}})$ phục vụ *Rank-Preserving Lifting*.
  - `sample_bursty_arrivals(split, num_workflows, target_load_rho, avg_wf_gpu_work_s, rng)`: trích đoạn chuỗi `inter-arrival` thật từ cột `Timestamp` của phân vùng tương ứng, sau đó co giãn tuyến tính trục thời gian sao cho tốc độ đến trung bình thỏa mãn $\lambda_{\text{arr}} \cdot \bar{W}_{\text{gpu}} = \rho$ (với $\rho \in \{0.4, 0.7, 0.9\}$).

#### [NEW] `Dataset/dataset_builder/wfinstances_loader.py`
Nạp và tách tập 6 họ DAG từ `Dataset/WfInstances/`:
- Quét toàn bộ file `.json` trong 6 thư mục mục tiêu (`pegasus/montage`, `pegasus/soykb`, `makeflow/blast`, `makeflow/bwa`, `pegasus/1000genome`, `pegasus/cycles`).
- Phân tích cấu trúc `WfFormat 1.6`: ghép `workflow.specification.tasks` (quan hệ `parents`/`children`) với `workflow.execution.tasks` (`runtimeInSeconds`).
- **Tách 50% Calibration / 50% Test không giao nhau theo từng họ:** Sắp xếp file theo `(num_tasks, filename)` rồi chia xen kẽ chỉ số chẵn $\rightarrow$ Calibration, lẻ $\rightarrow$ Test (bảo đảm cả 2 tập đều có phân bố kích thước tương đương và **0 file dùng chung**).
- **Trích xuất đồ thị con bảo toàn cấu trúc khi $|V| > 64$:** Tính thứ tự tô-pô và đường găng dài nhất (theo số tầng & `runtimeInSeconds`) $\rightarrow$ khóa trọn 1 chuỗi xương sống từ nguồn tới đích + các nút thắt cổ chai (*singleton stages*) $\rightarrow$ lấy mẫu tất định các nhánh song song theo tỷ lệ từng tầng tới tối đa 64 nút $\rightarrow$ nối lại cạnh cảm sinh hợp lệ và kiểm tra tính liên thông/DAG.

#### [NEW] `Dataset/dataset_builder/tier1_parametric.py`
Hiện thực **Tầng 1 — Parametric Agentic DAG Generator** (kế thừa HEFT §5.2.1):
- Sinh DAG theo 3 tham số cấu trúc: số nút $v$, hệ số hình dạng $\alpha$ (chiều sâu $h \approx \sqrt{v}/\alpha$, chiều rộng trung bình $\approx \sqrt{v}\cdot\alpha$), và bậc ra trung bình `out_degree` (bảo đảm 1 nút nguồn, 1 nút đích, mọi nút đều nằm trên đường đi từ nguồn tới đích).
- Gán `(L_in, L_out)` từ `burstgpt_loader` (đúng phân vùng `calibration` / `test`).
- Sinh $T_{\text{tool}}$ theo phân phối Log-normal chính xác từ trung bình mục tiêu $\mu_{\text{tool}} = \text{CCR}_{\text{tool}} \cdot \bar{T}_{\text{LLM}}$ và hệ số biến thiên `CV`:
  $$\sigma_{\ln} = \sqrt{\ln(1 + \text{CV}^2)}, \qquad \mu_{\ln} = \ln(\mu_{\text{tool}}) - \frac{1}{2}\sigma_{\ln}^2$$
  và cắt trần `min(sample, 60.0)` (`tool_timeout = 60s`).
- Gán `retry_prob`, `max_retries = 2`, thời điểm đến `Poisson` hoặc `Bursty` co giãn theo $\rho$.
- Xuất trọn vẹn `tier1_core_grid` (cho cả Calibration & Test) và `tier1_ofat_sweeps` (cho Test).

#### [NEW] `Dataset/dataset_builder/tier2_real_lifted.py`
Hiện thực **Tầng 2 — Real-Lifted Workflows (`WfInstances` × `BurstGPT` × `Continuum`)**:
- Với mỗi họ trong 3 nhóm (`deep`, `wide`, `intermediate`) và mỗi mức tải $\rho \in \{0.4, 0.7, 0.9\}$:
  - Rút mẫu luân phiên từ danh sách file `WfInstances` thuộc đúng phân vùng `calibration` / `test`.
  - Áp dụng **Deterministic Rank-Preserving Lifting (B4)**: tính phân vị thứ hạng $q_i$ theo `runtimeInSeconds` của từng nút trong DAG gốc, rút $n$ cặp `(L_in, L_out)` từ `BurstGPT` (cố định seed), sắp xếp theo $\hat{w}(L_{\text{in}}, L_{\text{out}})$ và ghép 1–1 theo đúng thứ hạng $q_i$.
  - Gán $T_{\text{tool}}$ cho các cạnh từ 2 cấu hình thực đo **Continuum Table 2** (`swe_bench`: `CV ≈ 3.84` và `bfcl_v4`: `CV ≈ 1.11`), cắt trần `60.0s`.
  - Gán luồng đến `Bursty` từ `BurstGPT` co giãn theo $\rho$.

#### [NEW] `Dataset/dataset_builder/tier3_dynamic_agentic.py`
Hiện thực **Tầng 3 — Dynamic Agentic Suite**:
1. **5 mẫu nguyên thủy kiểu Helium:** `Chain` (tuyến tính 6 bước), `Map-Reduce` (1 planner $\rightarrow$ 4–8 mappers $\rightarrow$ 1 reducer), `Debate` (2–3 vòng tranh luận song song của 3 agent $\rightarrow$ 1 judge), `Reflection` (chuỗi sinh–phản biện có `retry_prob = 0.30`), `Parallel Chains` (3 chuỗi độc lập chạy song song $\rightarrow$ 1 aggregator).
2. **ReAct Động 2 chế độ đối chứng ($\eta$):**
   - `react_memoryful` ($\eta > 0$): độ dài chuỗi $N \sim \text{TruncatedNormal}(\mu=10, \sigma=2, [4, 16])$ (kiểm chứng trực tiếp $\hat{\eta}_{\text{emp}} > 0.3$ giống SWE-Bench/BFCL).
   - `react_memoryless` ($\eta \le 0$): độ dài chuỗi phân phối đuôi nặng kiểu Pareto rời rạc / hỗn hợp hai cực (*bimodal heavy-tailed* $N \in [2, 32]$) để bảo đảm $\hat{\eta}_{\text{emp}} < -0.15$, thử thách cơ chế đảo chiều $\widetilde{P}_\eta$ (quyết định `R4`) và so sánh công bằng với **Autellix**.
3. **Cây tìm kiếm động `LATS` (*Online-Revealed Search Tree*, kế thừa HexAGenT):**
   - Cây tìm kiếm độ sâu 3–4, mỗi nút có phân nhánh động $k \in \{2, 3\}$ (kèm xác suất cắt tỉa/chọn nhánh `OR` và độ trễ tool thực tế kiểu `bfcl_v4` / `swe_bench`, đánh dấu `dag_mode = "dynamic_revealed"`).

#### [NEW] `Dataset/dataset_builder/manifest.py`
Tổng hợp kiểm định và xuất `Dataset/processed/dataset_manifest.json` + cập nhật `H_age` (trung vị thời gian hoàn thành cô lập của các workflow trong *Calibration Set*) vào `Dataset/processed/simulator_params.json`:
- Ghi nhận nguồn gốc dữ liệu thô, ngưỡng lọc `BurstGPT` (`max_context_len = 4096`, tỷ lệ bị loại), `tool_timeout_s = 60.0`, danh sách file `WfInstances` thuộc từng tập (khẳng định tập giao = rỗng), và bảng *sanity stats* cho từng kịch bản (`num_workflows`, `nodes min/median/max`, `actual_ccr_tool`, `actual_tool_cv`, `empirical_eta`, `mean_isolated_wct_s`).

#### [NEW] `Dataset/build_dataset.py`
File thực thi dòng lệnh (CLI) gọn gàng đặt ngay tại `Dataset/build_dataset.py` (ngang cấp `WfInstances/` và `BurstGPT/`), cho phép người dùng tự chạy thủ công từng bước hoặc toàn bộ:
- Tham số hỗ trợ: `--tiers all|1|2|3`, `--splits all|calibration|test`, `--workflows-per-scenario 200`, `--out-dir Dataset/processed`, `--only-proxy`.
- In báo cáo tóm tắt rõ ràng ra màn hình sau khi sinh xong từng tầng (không hộp đen).

---

### Thành phần 2: Tài liệu Kỹ thuật (Theo `PLAN.md §3.1`)

#### [NEW] `Docs/Techincal_Docs/Dataset/Dataset_Implementation.md`
Tài liệu kỹ thuật tường minh bao gồm:
1. Kiến trúc thư mục và trách nhiệm của từng module Python trong `Dataset/`.
2. Chi tiết toán học & công thức trích dẫn (hàm Proxy bậc 2 từ `Vidur`, công thức Log-normal + timeout, *Rank-Preserving Lifting*, trích xuất subgraph bảo toàn cấu trúc, công thức tính $\hat{\eta}_{\text{emp}}$).
3. Mô tả lược đồ JSON `WorkflowIR`, `simulator_params.json` và `dataset_manifest.json`.
4. **Hướng dẫn chạy thủ công từng lệnh trên Ubuntu** (kèm kiểm tra thư viện Python cần thiết `numpy`, `pandas`, cách chạy riêng hiệu chuẩn Proxy, cách sinh từng Tầng và cách đọc kiểm chứng `dataset_manifest.json`).

---

## 5. Kế hoạch Kiểm chứng (*Verification Plan*)

Tuân thủ tuyệt đối **2 quy định ràng buộc** của [PLAN.md (§3.1)](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L29-L40) và [CONTRACT.md (§Quy định chung 2)](file:///extend/Project_Specialized/.agent/rules/CONTRACT.md#L12):
- **Không viết file testcase** (`tests/`).
- **Agent KHÔNG tự ý chạy script sinh dữ liệu.**

### Kiểm chứng Logic Tĩnh (Agent thực hiện sau khi viết code)
1. Rà soát tĩnh toàn bộ logic toán học của 10 module: kiểm tra công thức ghép tầng `Vidur` (`32 layers`, đơn vị `ms -> s`), công thức Log-normal $(\mu_{\ln}, \sigma_{\ln})$, điều kiện tách tập Calibration/Test không giao nhau, điều kiện `validate_dag()` (không chu trình, `L_in + L_out <= 4096`, `T_tool <= 60s`), và dấu hệ số $\eta$ cho `react_memoryful` vs. `react_memoryless`.

### Kiểm chứng Thủ công (Người dùng chạy trên Ubuntu theo hướng dẫn)
Sau khi hoàn tất hiện thực code và tài liệu, tôi sẽ giải thích rõ chức năng từng lệnh để bạn chạy thủ công:
1. Kiểm tra hiệu chuẩn Proxy $O(1)$ trước:
   ```bash
   python3 Dataset/build_dataset.py --only-proxy
   ```
   Kiểm tra `Dataset/processed/simulator_params.json` đạt độ khớp $R^2$ cao và các hệ số $(c_0, c_1, c_2, c_3)$ hợp lý về mặt vật lý.
2. Sinh toàn bộ Dataset 3 tầng & Manifest:
   ```bash
   python3 Dataset/build_dataset.py --tiers all --splits all
   ```
3. Mở kiểm tra nhanh `Dataset/processed/dataset_manifest.json`: xác nhận tập file `WfInstances` giữa Calibration và Test hoàn toàn rời nhau, `max_total_tokens <= 4096`, `max_tool_delay <= 60.0`, và dấu $\hat{\eta}_{\text{emp}}$ dương trên `react_memoryful` / âm trên `react_memoryless`.
