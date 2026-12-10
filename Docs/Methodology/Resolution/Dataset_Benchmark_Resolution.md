# Quyết định Chuẩn hóa Dataset, Benchmark & Formalize Trạng thái (`Dataset_Benchmark_Resolution`)

- **Vị trí trong lộ trình:** [PLAN.md — Mục 2.2.b](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/.agent/rules/PLAN.md#L23) *(Nền tảng Dữ liệu cho Giai đoạn 1 theo Thesis)*.
- **Tài liệu liên kết:** [Methodology_Resolution.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Methodology_Resolution.md) (quyết định `D1–D8`), [Data_Benchmark.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Data_Benchmark.md), và [Other_Methods.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Other_Methods.md).
- **Trạng thái:** Đã khảo sát trực tiếp các kho mã nguồn gốc trên Internet, thảo luận thống nhất và chốt làm chuẩn đầu vào dữ liệu cho bước thiết kế Simulator (**Mục 2.2.c**).

---

## 1. Kết quả Kiểm chứng Thực tế 4 Kho Dữ liệu Mở (Đường dẫn gốc & Schema đại diện)

Qua kiểm chứng trực tiếp trên các kho lưu trữ công khai tại `github.com`, hiện **không tồn tại bất kỳ một bộ dữ liệu mở đơn lẻ nào** chứa sẵn cùng lúc cả 4 thành phần: *(1)* DAG đa nhánh động/tĩnh, *(2)* phân phối token LLM & luồng đến bursty thực tế, *(3)* độ trễ công cụ $T_{\text{tool}}$ nặng đuôi, và *(4)* các Workflow States. Dưới đây là hiện trạng chính xác và cấu trúc đại diện (*schema*) của 4 nguồn chủ lực:

### 1.1. `wfcommons/WfInstances` — Kho DAG Thực tế Chuẩn hóa *(Sẵn sàng tải trực tiếp)*
- **Đường dẫn nguyên gốc:** https://github.com/wfcommons/WfInstances
- **File đại diện đã kiểm chứng:** https://github.com/wfcommons/WfInstances/blob/main/pegasus/montage/montage-chameleon-2mass-005d-001.json
- **Các họ DAG có sẵn trực tiếp trong repo:** `pegasus/` (`montage`, `soykb`, `1000genome`, `cycles`, `epigenomics`, `seismology`, `srasearch`), `makeflow/` (`blast`, `bwa`), `nextflow/`, `snakemake/`, `streamflow/`, và `helloworld/` (`chain`, `fork-join`).
- **Cấu trúc đại diện (`WfFormat 1.6`):**
  ```json
  {
    "schemaVersion": "1.6",
    "workflow": {
      "specification": {
        "tasks": [
          {
            "id": "mProject_ID0000001",
            "parents": [],
            "children": ["mDiffFit_ID0000005"],
            "inputFiles": ["2mass-atlas-980914s-j0820044.fits"],
            "outputFiles": ["p2mass-atlas-980914s-j0820044.fits"]
          }
        ],
        "files": [{ "id": "2mass-atlas-980914s-j0820044.fits", "sizeInBytes": 1529220 }]
      },
      "execution": {
        "tasks": [
          { "id": "mProject_ID0000001", "runtimeInSeconds": 16.712, "avgCPU": 97.6723, "memoryInBytes": 14800000 }
        ]
      }
    }
  }
  ```

### 1.2. `HPMLL/BurstGPT` — Trace Lưu lượng & Độ dài Token LLM Production *(Sẵn sàng tải trực tiếp)*
- **Đường dẫn nguyên gốc:** https://github.com/HPMLL/BurstGPT
- **Bản phát hành đầy đủ (6 file CSV):** https://github.com/HPMLL/BurstGPT/releases/tag/v2.0 (và file mẫu trực tiếp trong repo: https://github.com/HPMLL/BurstGPT/blob/main/data/BurstGPT_1.csv)
- **Cấu trúc đại diện:**
  - *Bản v1 (6 cột):* `Timestamp, Model, Request tokens, Response tokens, Total tokens, Log Type`
    ```csv
    Timestamp,Model,Request tokens,Response tokens,Total tokens,Log Type
    10,ChatGPT,100,20,120,Conversation log
    30,ChatGPT,5000,9000,14000,Conversation log
    ```
  - *Bản v2.0 (`BurstGPT_3.csv`, 8 cột):* Bổ sung thêm `Session ID` (định danh phiên hội thoại nhiều lượt) và `Elapsed time` (tổng thời gian xử lý tính bằng giây). Repo cũng đi kèm `example/preprocess_data/shareGPT.json` chứa cặp độ dài prompt/output.

### 1.3. `mlsys-io/helium_demo` — 5 Mẫu Cấu trúc Agentic Nguyên thủy
- **Đường dẫn nguyên gốc:** https://github.com/mlsys-io/helium_demo
- **Thư mục chương trình benchmark:** https://github.com/mlsys-io/helium_demo/tree/main/benchmark/bench_programs và https://github.com/mlsys-io/helium_demo/tree/main/benchmark/bench_tasks
- **Hiện trạng:** Công khai định nghĩa cấu trúc của 5 mẫu microbenchmark (`map_reduce.py`, `debate.py`, `reflection.py`, `iterative.py`, `parallel.py`) và bài toán `trading.py` (88 LLM ops), cùng các dataset loader (`finqa`, `mmlu`, `tatqa`, `amazon`). Tuy nhiên **không lưu sẵn file execution trace** trong repo (`results/` trống, dữ liệu gốc tải ngoài).

### 1.4. `Hanchenli/vllm-continuum` — Phát hiện Quan trọng về Thiếu Raw Trace
- **Đường dẫn nguyên gốc:** https://github.com/Hanchenli/vllm-continuum
- **Thư mục thực nghiệm đã kiểm chứng:** https://github.com/Hanchenli/vllm-continuum/tree/main/continuum_exp
- **Hiện trạng thực tế:** Repo chứa mã nguồn vLLM tích hợp Continuum và `mini-swe-agent/`, nhưng **KHÔNG commit các file raw trace theo từng lượt** (input/output tokens và độ trễ tool từng bước) cho SWE-Bench, BFCL v4 hay OpenHands; chỉ có file tổng hợp cuối phiên `results.json` (`num_jobs`, `average_duration`, `median_duration`, `percentile_95`, `percentile_99`, `job_durations`).
- **Cách xử lý đã chốt:** Kế thừa trực tiếp **bộ thông số thống kê thực đo $T_{\text{tool}}$ cấp PVLDB '27 từ bài báo Continuum (Table 2 & Fig. 5)** để hiệu chuẩn phân phối độ trễ công cụ đuôi nặng:
  - *SWE-Bench:* trung bình $925\text{ ms}$, độ lệch chuẩn $3550\text{ ms}$ ($\text{CV} \approx 3.84$; top 10% lời gọi chiếm $94.1\%$ tổng độ trễ tool).
  - *BFCL v4 Web Search:* trung bình $1923\text{ ms}$, độ lệch chuẩn $2133\text{ ms}$ ($\text{CV} \approx 1.11$; top 10% chiếm $52.5\%$).

### 1.5. Ma trận Độ phủ Thành phần của 4 Nguồn Mở

| Nguồn gốc | Topology DAG đa nhánh | Luồng đến Bursty (`Timestamp`) | Token LLM thật (`L_in, L_out`) | Độ trễ công cụ $T_{\text{tool}}$ | Nhánh động / Retry | 8 Workflow States |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`wfcommons/WfInstances`** | **Có (thật, đa họ)** | Thiếu | Thiếu | Thiếu | Thiếu (tĩnh) | Thiếu |
| **`HPMLL/BurstGPT`** | Thiếu | **Có (thật)** | **Có (thật)** | Thiếu | Thiếu | Thiếu |
| **`mlsys-io/helium_demo`** | **Có (5 mẫu + Trading)** | Thiếu | Gián tiếp | Thiếu | Thiếu (tĩnh) | Thiếu |
| **`Hanchenli/vllm-continuum`** | Chỉ ReAct tuần tự | Thiếu raw trace | Thiếu raw trace | **Có thống kê PVLDB** | Có (live) | Thiếu |

---

## 2. Nguyên lý Formalize Dataset & Lược đồ Trung gian `WorkflowIR`

### 2.1. Bản chất Hệ thống: Tách bạch *Static/Trace Input* và *Online Derived States*
Một nguyên lý cốt lõi cần khẳng định rõ trước Hội đồng: **8 Workflow States (`Dependency, C, D, P, R, W, U, KV`) KHÔNG PHẢI là các cột dữ liệu tĩnh lưu cứng trong file Dataset.**
- `W` (*Waiting Time*) và `P` (*Workflow Progress*) chỉ sinh ra động trong quá trình mô phỏng, phụ thuộc trực tiếp vào mức tải hàng đợi và quyết định trước đó của Scheduler.
- `C`, `D`, `R`, `U` là các **trạng thái suy xuất trực tuyến (*Online Derived States*)**, phụ thuộc vào tập nút đã hoàn thành $\mathcal{C}_t$, góc nhìn thông tin $\mathcal{I}_t \in \{\text{Full}, \text{Partial-}H, \text{Frontier-only}\}$, và mô hình ước lượng độ trễ tại thời điểm $t$.

Do đó, quá trình **Formalize Dataset** được thiết kế theo kiến trúc **2 tầng sạch sẽ**:
1. **Tầng Đầu vào Vật lý Chuẩn hóa (`WorkflowIR` — Intermediate Representation):** Lưu bản chất độc lập-scheduler của từng workflow (đồ thị, số token thật, độ trễ công cụ thật, xác suất nhánh/retry, thời điểm đến).
2. **Tầng Trích xuất Trạng thái (`State Extractor` + `Observation Wrapper` trong Simulator):** Đọc `WorkflowIR` + trạng thái runtime $(\mathcal{C}_t, \mathcal{I}_t)$ để tính động 8 Features đúng theo [Methodology_Resolution.md (§3)](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Methodology_Resolution.md#L50-L76).

### 2.2. Định dạng Chuẩn `WorkflowIR` (JSON Schema)
Mọi nguồn dữ liệu (cả real-lifted lẫn bộ sinh tổng hợp) đều được chuyển đổi tất định (*deterministic*) về đúng một cấu trúc `WorkflowIR`:

```json
{
  "workflow_id": "wf_montage_0042",
  "tier": "tier2_real_lifted",
  "source_family": "wfcommons_montage_deep",
  "arrival_time_s": 12.48,
  "dag_mode": "dynamic_revealed",
  "nodes": [
    {
      "node_id": "n0",
      "role": "planner",
      "parents": [],
      "children": ["n1", "n2"],
      "join_semantics": "AND",
      "prompt_tokens": 1420,
      "output_tokens_true": 280,
      "retry_prob": 0.10,
      "max_retries": 2
    }
  ],
  "edges": [
    {
      "src": "n0",
      "dst": "n1",
      "branch_prob": 1.0,
      "tool_type": "code_exec",
      "tool_delay_true_s": 1.85
    }
  ]
}
```

### 2.3. Cơ chế `Observation Wrapper` Chống Rò rỉ Tương lai (*Zero Oracle Leakage*)
Để bảo đảm công bằng tuyệt đối khi mô phỏng **Partial Information** (Bước 3–4 trong [Methodology_Resolution.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Methodology_Resolution.md#L140-L162)), Simulator tách cứng quyền đọc dữ liệu:
- **Simulator Engine** đọc `output_tokens_true` và `tool_delay_true_s` để mô phỏng thời gian chạy thật của GPU/Tool.
- **Scheduler** chỉ được phép truy cập qua `Observation Wrapper`:
  1. **Lọc cấu trúc theo $\mathcal{I}_t$:** Chỉ nhìn thấy các nút/cạnh thuộc cửa sổ quan sát (`Full`, `Partial H-hop` với $H \in \{1, 2\}$, hoặc `Frontier-only`). Các nhánh động chưa kích hoạt và số lần retry thực tế bị ẩn hoàn toàn cho đến khi nút cha hoàn thành.
  2. **Ước lượng độ dài đầu ra có sai số kiểm soát ($\hat{L}_{\text{out}}$):** Tạo ước lượng nhiễu nhân $\hat{L}_{\text{out}} = L_{\text{out,true}} \cdot (1 + \delta_{\text{err}})$ với mức sai số $\delta_{\text{err}} \in \pm 10\%\text{–}30\%$ (kế thừa **HexAGenT Table 5**) hoặc phép thử nhiễu cực đoan `×0.5 / ×2.0` (kế thừa **FATE Table 11**).
  3. **Ước lượng $T_{\text{tool}}$ và `U` hoàn toàn online:** Xây dựng *Empirical CDF* không tham số từ lịch sử các lời gọi công cụ đã hoàn tất theo từng `tool_type` (kế thừa **Continuum §4.2** & **SAGA §3.3**, kèm cơ chế *cold-start* $K=30\text{–}100$ mẫu đầu tiên).

### 2.4. Bảng Ánh xạ từ `WorkflowIR` + Runtime $\rightarrow$ 8 Features

| Feature (`Methodology_Resolution.md`) | Trường nguồn từ `WorkflowIR` & Runtime | Quy tắc tính trực tuyến tại thời điểm $t$ |
| :--- | :--- | :--- |
| **1. Dependency / Readiness** | `parents`, `join_semantics` (`AND`/`OR`), $\mathcal{C}_t$ | Tính tập biên sẵn sàng $\mathcal{R}_t = \{v \notin \mathcal{C}_t : \text{đủ điều kiện cha}\}$. |
| **2. Criticality (`C`)** | `children` (trong $\mathcal{I}_t$), `prompt_tokens`, $\hat{L}_{\text{out}} \rightarrow \hat{w}_v$; Empirical $\hat{d}_{\text{tool}}$ | Quy đổi `(L_in, L_out_est)` sang giây $\hat{w}_v$ bằng **Hàm ước lượng độ trễ bậc 2 (*Analytical Quadratic Latency Estimator*) $O(1)$** (khớp offline trên bảng `Vidur`, xem `Simulator_Resolution.md §3.1`), rồi tính đệ quy *Weighted Remaining Critical Path* trên $\mathcal{I}_t$. |
| **3. Downstream Impact (`D`)** | `children` (trong $\mathcal{I}_t$), `parents`, $\mathcal{C}_t$ | Đếm số nút con mở khóa ngay lập tức (*fork* vs. *join*, TOPAS Eq. 11). |
| **4. Workflow Progress (`P`)** | Tập $\mathcal{C}_t$, dịch vụ đã tích lũy $S_w(t)$ | Tự sinh động trong Simulator; ở *Full* tính $S_w/(S_w+\hat{R}_w)$, ở *Partial/Frontier* dùng $S_w(t)$ gắn dấu hệ số nhớ $\eta$. |
| **5. Remaining Work (`R`)** | Tập nút đang chờ trong $\mathcal{I}_t$ và $\hat{w}_u$ | Tổng $\hat{w}_u$ (giây GPU) trên phần đồ thị quan sát được $\mathcal{I}_t$. |
| **6. Waiting Time (`W`)** | `arrival_time_s` ($a_w$), thời điểm hiện tại $t$ | Tự sinh động trong Simulator: chốt cứng tuổi chờ cấp workflow $(t - a_w)/H_{\text{age}}$ ($\tau_w = a_w$). |
| **7. Uncertainty (`U`)** | `branch_prob`, `retry_prob`, *Empirical CDF* theo `tool_type`, lịch sử kích thước workflow $N$ đã hoàn tất | Tính tường minh $U(r,t) = \max\big(\frac{\text{CV}_{\text{emp}}}{1+\text{CV}_{\text{emp}}},\, U_{\text{struct}}\big) \in [0, 1]$ với quy tắc $\max$/fallback cho $\text{CV}_{\text{emp}}$, tách entropy OR/$H_2(p_{\text{retry}})$ ở `Partial`, và $\hat{\mathbb{P}}(N>k\mid N\ge k)$ (khóa biên $<5\Rightarrow 1.0$) ở `Frontier-only` (0% Oracle Leakage, xem `Methodology_Resolution.md §3.2.1`). |
| **8. Cache / KV State** | *(Mở rộng tùy chọn)* `shared_prefix_tokens` | Cố định cấu hình KV nền giống nhau cho mọi scheduler theo quyết định `D3`. |

---

## 3. Kiến trúc Bộ Benchmark 3 Tầng (Đã Chốt)

Để đồng thời bảo chứng **(i) độ kiểm soát tham số độc lập**, **(ii) tính chân thực của đồ thị & lưu lượng production**, và **(iii) đặc thù DAG động của AI Agent**, hệ thống benchmark được tổ chức thành **3 tầng bổ trợ chặt chẽ**:

### 3.1. Tầng 1 — Bộ sinh Tổng hợp Có tham số (*Parametric Agentic DAG Generator*)
Kế thừa trực tiếp bộ sinh chuẩn mực của **HEFT (Topcuoglu et al., 2002, §5.2.1)** và mở rộng thêm các chiều đặc thù của AI Agent (độ trễ công cụ nặng đuôi, nhánh động, vòng retry) với **6 tham số độc lập có thể vặn riêng từng trục**:

| # | Tham số | Nguồn kế thừa | Dải giá trị quét | Mục đích thực nghiệm |
| :-: | :--- | :--- | :--- | :--- |
| **1** | Kích thước đồ thị $v$ | HEFT §5.2.1 | $\{4, 8, 16, 32\}$ nút LLM | Đánh giá khả năng mở rộng và *scheduling overhead*. |
| **2** | Hệ số hình dạng $\alpha$ | HEFT §5.2.1 | $\{0.5\text{ (sâu)}, 1.0\text{ (cân bằng)}, 2.0\text{ (rộng)}\}$ | Quét liên tục từ đồ thị sâu/chuỗi sang rộng/fork-join. |
| **3** | Bậc ra trung bình `out_degree` | HEFT §5.2.1 | $\{1, 2, 3, 5\}$ | Cô lập tác động của feature `Downstream Impact (D)`. |
| **4** | Tỷ số trễ công cụ $\text{CCR}_{\text{tool}} = \bar{T}_{\text{tool}} / \bar{T}_{\text{LLM}}$ | Tổng quát hóa `CCR` (HEFT) | $\{0.1, 0.5, 1.0, 3.0\}$ | Quét từ workload thuần LLM sang workload nặng gọi tool/API. |
| **5** | Độ bất định (`CV`, $p_{\text{branch}}$, $p_{\text{retry}}$) | SAGA Table 10 + Continuum Table 2 + Plan110 §2.4 | $\text{CV} \in \{0.5, 1.0, 2.0, 3.0\}$; $p_{\text{retry}} \in \{0, 0.15, 0.30\}$ | Cô lập tác động của `Uncertainty (U)` và kiểm chứng **Adaptive `U`-Gating** (Bước 3–4). |
| **6** | Tải hệ thống & phân bố đến ($\rho$) | Plan110 §9 + BurstGPT | Poisson vs. Bursty; $\rho \in \{0.4, 0.7, 0.9\}$ | Kiểm chứng **Giả thuyết H4** dưới tải thấp / trung bình / cao. |

- *Gán thuộc tính token & tool cho Tầng 1:* Cặp `(L_in, L_out)` lấy mẫu từ tập `BurstGPT` đã lọc giới hạn ngữ cảnh (`L_in + L_out <= max_context_len` của bảng profiling `Vidur`, cố định seed); $T_{\text{tool}}$ lấy mẫu từ phân phối **Log-normal** khớp theo trung bình mục tiêu $\text{CCR}_{\text{tool}} \cdot \bar{T}_{\text{LLM}}$ và hệ số biến thiên `CV`, **áp trần ngưỡng thực tế `tool_timeout = 60s`** (chống ngoại lai cực đoan phá vỡ phương sai RART).

### 3.2. Tầng 2 — Đồ thị & Lưu lượng Thực tế Nâng chuẩn (*Real-Lifted Workflows: `WfInstances` × `BurstGPT` × `Continuum`*)
Kết hợp topology thật từ `WfInstances`, lưu lượng/token thật từ `BurstGPT` và thống kê $T_{\text{tool}}$ thật từ Continuum Table 2 thông qua **Quy trình Ánh xạ Bảo toàn Thứ hạng (*Deterministic Rank-Preserving Lifting* — phương án (a) đã chốt)**:

1. **Chọn 3 nhóm họ topology đại diện đối lập (tách riêng khi báo cáo theo cảnh báo FATE Table 8):**
   - *Nhóm Sâu / Chuỗi phức tạp:* `Montage`, `SoyKB` (từ `pegasus/`).
   - *Nhóm Rộng / Đối xứng:* `BLAST`, `BWA` (từ `makeflow/`).
   - *Nhóm Trung gian / Hỗn hợp:* `1000Genome`, `Cycles` (từ `pegasus/`).
   *(Giới hạn quy mô chọn các instance có số nút phù hợp bài toán LLM agent, ví dụ 8–64 nút; với instance quá lớn thì trích xuất subgraph bảo toàn cấu trúc có ghi rõ trong manifest).*
2. **Ánh xạ Bảo toàn Thứ hạng (*Rank-Preserving Lifting*) cho `(L_in, L_out)`:**
   - Với một workflow có $n$ nút trong `WfInstances`, tính thứ hạng phân vị $q_i \in [0, 1]$ của từng nút $i$ theo thời lượng thực thi gốc `runtimeInSeconds`.
   - Rút mẫu cố định seed $n$ bản ghi thực từ phân vùng `BurstGPT` tương ứng, sắp xếp theo khối lượng xử lý ước lượng (tổ hợp `Request tokens` và `Response tokens`), sau đó **ghép 1–1 theo đúng thứ hạng $q_i$**.
   - *Giá trị khoa học:* Bảo toàn nguyên vẹn cấu trúc **nút nặng–nút nhẹ và đường găng tự nhiên** của đồ thị khoa học thực tế, đồng thời đảm bảo độ dài prompt/decode tuân theo 100% phân phối production thật của `BurstGPT`.
3. **Ánh xạ Luồng đến Bursty & $T_{\text{tool}}$:**
   - Lấy chuỗi khoảng cách thời gian đến (`inter-arrival`) trực tiếp từ cột `Timestamp` của `BurstGPT` (co giãn hệ số thời gian để đạt đúng mức tải $\rho \in \{0.4, 0.7, 0.9\}$).
   - Gán độ trễ công cụ $T_{\text{tool}}$ trên các cạnh theo phân phối đuôi nặng hiệu chuẩn từ **Continuum Table 2** (*SWE-Bench* `CV ≈ 3.84` và *BFCL v4* `CV ≈ 1.11`), **cắt trần `tool_timeout = 60s`**; mọi mẫu `(L_in, L_out)` từ `BurstGPT` đều được lọc cứng theo `L_in + L_out <= max_context_len` của bảng profiling `Meta-Llama-3-8B` trong `Vidur` (ghi tỷ lệ lọc & giới hạn vào `dataset_manifest.json` và [Limitation.md — L3](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Limitation.md)).

### 3.3. Tầng 3 — Bộ Mẫu AI Agent Động Đặc thù (*Dynamic Agentic Suite*)
Tập trung trực tiếp vào bài toán cốt lõi của đề tài (*DAG động & quan sát một phần* — Bước 3 và Bước 4):
1. **5 Mẫu Agent Nguyên thủy (kế thừa `mlsys-io/helium_demo`):** `Chain`, `Map-Reduce`, `Debate`, `Reflection` (có điều kiện lặp), `Parallel Chains`.
2. **Chuỗi ReAct Động có Vòng Retry (2 chế độ đối chứng theo Continuum §4.1):**
   - *Chế độ Memoryful ($\eta = -\text{Corr}(k, N-k) > 0$):* Phân phối số bước $N$ tập trung / cắt cụt (tương tự SWE-Bench & BFCL), nơi ưu tiên `P` lớn thắng mạnh.
   - *Chế độ Memoryless / Heavy-tailed ($\eta \le 0$):* Phân phối số bước có đuôi nặng (Pareto/Geometric), dùng để kiểm chứng khả năng thích nghi của giải thuật và đối chứng công bằng với baseline **Autellix (PLAS/ATLAS)**.
3. **Cây Tìm kiếm Phân nhánh Động kiểu LATS (*Online-Revealed Search Tree*, kế thừa HexAGenT):**
   - Bắt đầu từ nút gốc; sau khi mỗi nút hoàn tất, hệ thống mới tiết lộ động $k$ nhánh con mở rộng hoặc cắt tỉa nhánh đạt điều kiện dừng — thử thách tối đa cơ chế *Online Reveal* và `Adaptive U-Gating`.

---

## 4. Giao thức Tách tập Calibration / Test & Quản trị Tái lập (`dataset_manifest.json`)

Để phục vụ giao thức **RART (Remove And Re-tune)** đã khóa ở [Methodology_Resolution.md (§4.3)](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Methodology_Resolution.md#L109-L125) với **0% rò rỉ dữ liệu (*zero data leakage*)**:

| Tầng dữ liệu | Tập Calibration (chỉ dùng để RART tối ưu $\boldsymbol{\theta}^*(S)$) | Tập Unseen Test (khóa $\boldsymbol{\theta}^*(S)$, chỉ dùng báo cáo kết quả) |
| :--- | :--- | :--- |
| **Tầng 1 (Parametric)** | Nhóm Seed Calibration (ví dụ `seed ∈ [1000..1099]`). | Nhóm Seed Test hoàn toàn rời nhau (ví dụ `seed ∈ [2000..2099]`). |
| **Tầng 2 (Real-Lifted)** | 50% tập file JSON mỗi họ trong `WfInstances` + **khung ngày đầu** của `BurstGPT` (ví dụ Ngày 1–3). | 50% tập file JSON **chưa từng thấy** còn lại của `WfInstances` + **khung ngày sau** của `BurstGPT` (ví dụ Ngày 4–6). |
| **Tầng 3 (Dynamic Agentic)** | Nhóm Seed Calibration + tập con mẫu token `BurstGPT` phân vùng Calibration. | Nhóm Seed Test + tập con mẫu token `BurstGPT` phân vùng Test. |

### Quy chuẩn `dataset_manifest.json` (Kế thừa FATE Appendix C.4)
Mọi đợt tạo bộ dữ liệu `WorkflowIR` bắt buộc xuất kèm một file `dataset_manifest.json` ghi lại:
- Đường dẫn gốc & phiên bản commit/release của các nguồn thô (`WfInstances`, `BurstGPT`),
- Danh sách chính xác các file & random seed thuộc `calibration` và `test`,
- Bảng thống kê mô tả kiểm định (*sanity stats*): số workflow, số nút min/median/max, `CCR_tool`, `CV` thực tế, hệ số nhớ $\eta$ thực đo trên từng kịch bản, cùng **ngưỡng lọc ngữ cảnh `max_context_len`, tỷ lệ bản ghi `BurstGPT` bị lọc và ngưỡng `tool_timeout = 60s`**.

### Ba Cạm bẫy Dữ liệu cần Kiểm soát Nghiêm ngặt
1. **Chống *Synthetic Overfitting*:** Mọi kết luận chính trong báo cáo đều phải được xác nhận chéo trên cả Tầng 1 (kiểm soát tham số) lẫn Tầng 2–3 (đồ thị/lưu lượng thực tế & agent động).
2. **Chống *Train/Test Leakage*:** Tuyệt đối không dùng chung file `WfInstances`, chung khung giờ `BurstGPT` hay chung seed giữa Calibration và Test.
3. **Chống *Oracle Leakage*:** Kiểm tra đơn vị (*unit test*) đảm bảo `Observation Wrapper` không bao giờ truyền `output_tokens_true`, `tool_delay_true_s` hay nhánh chưa lộ vào bất kỳ hàm tính State nào của Scheduler.

---

## 5. Danh mục Nguồn Thô Cần Tải Thủ công (Khi bước sang Giai đoạn Code)

Theo đúng thỏa thuận gọn nhẹ và quy định không tự ý sao chép mã/dữ liệu GitHub trong [CONTRACT.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/.agent/rules/CONTRACT.md#L19-L21), khi chuyển sang giai đoạn hiện thực, người dùng chỉ cần tải thủ công **2 nguồn gốc duy nhất**:

| # | Nguồn dữ liệu cần tải | Đường dẫn nguyên gốc hợp lệ | Phạm vi nên tải về (gọn nhẹ) | Thư mục lưu dự kiến |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **WfInstances (JSON DAGs)** | https://github.com/wfcommons/WfInstances | 6 thư mục đại diện: `pegasus/montage`, `pegasus/soykb`, `makeflow/blast`, `makeflow/bwa`, `pegasus/1000genome`, `pegasus/cycles` (mỗi họ ~10–20 file JSON cỡ vừa 8–64 tasks). | `Data/raw/wfinstances/` |
| **2** | **BurstGPT (CSV Traces)** | https://github.com/HPMLL/BurstGPT/releases/tag/v2.0 (hoặc `data/BurstGPT_1.csv`) | 1 file CSV chính: `BurstGPT_1.csv` (~48.5 MB) hoặc bản v2.0 `BurstGPT_3.csv` (có thêm `Session ID` cho workload hội thoại nhiều lượt). | `Data/raw/burstgpt/` |

*(Ghi chú: 5 mẫu cấu trúc của `Helium`, mẫu `ReAct/LATS` động và bộ sinh `Parametric Agentic DAGs` sẽ được hiện thực trực tiếp thành các module sinh `WorkflowIR` tái lập theo seed, không cần tải bộ prompt nặng hàng GB từ HuggingFace hay Google Drive).*

---

## 6. Bảng Chốt Quyết định Mục 2.2.b (`B1–B6`)

| Mã | Hạng mục | Quyết định đã chốt |
| :-: | :--- | :--- |
| **B1** | **Nguyên tắc Formalize** | Tách 2 tầng: `WorkflowIR` lưu đặc tính vật lý tĩnh/ngẫu nhiên của workflow; `State Extractor` + `Observation Wrapper` tính động 8 Features trực tuyến (không lưu cứng State trong file dataset). |
| **B2** | **Kiến trúc 3 Tầng** | Kết hợp **Tầng 1** (*Parametric Agentic DAGs* — 6 tham số từ HEFT), **Tầng 2** (*Real-Lifted*: `WfInstances` × `BurstGPT` × `Continuum`), và **Tầng 3** (*Dynamic Agentic*: 5 mẫu Helium + ReAct $\eta>0/\eta\le 0$ + LATS Tree). |
| **B3** | **Xử lý `vllm-continuum`** | Do repo không commit raw per-turn trace, sử dụng trực tiếp bộ thông số thực đo PVLDB '27 (**Continuum Table 2 & Fig. 5**: SWE-Bench `CV ≈ 3.84`, BFCL `CV ≈ 1.11`) để hiệu chuẩn phân phối $T_{\text{tool}}$ đuôi nặng. |
| **B4** | **Quy tắc Lifting `WfInstances`** | Áp dụng **Deterministic Rank-Preserving Lifting** (cách a): ánh xạ nút nặng–nhẹ theo phân vị `runtimeInSeconds` sang phân vị token tương ứng của `BurstGPT` để bảo toàn đường găng tự nhiên của DAG gốc. |
| **B5** | **Chống rò rỉ, Lọc ngoại lai & Tái lập** | Tách cứng *Calibration* vs. *Unseen Test* (khác seed, khác file JSON `WfInstances`, khác khung ngày `BurstGPT`); lọc cứng `L_in + L_out <= max_context_len` của Vidur và cắt trần `tool_timeout = 60s`; mọi tập `WorkflowIR` xuất kèm `dataset_manifest.json` và khóa `Observation Wrapper` chống *Oracle Leakage*. |
| **B6** | **Danh mục tải thủ công** | Chỉ cần tải 2 nguồn gốc gọn nhẹ (`WfInstances` 6 họ đại diện + 1 file CSV `BurstGPT`) sau khi chốt xong toàn bộ phần Phương pháp luận 2.2. |

---

## 7. Kết luận
Tài liệu này chốt hoàn chỉnh chuẩn dữ liệu đầu vào (`WorkflowIR`), quy trình *Deterministic Rank-Preserving Lifting*, bộ benchmark 3 tầng và giao thức tách tập chống rò rỉ cho Giai đoạn 1. Đây là tiền đề trực tiếp để chuyển sang **Mục 2.2.c (`Simulator_Resolution.md`)** — lựa chọn và thiết kế kiến trúc Simulator (đối chiếu đề xuất `LLMServingSim` với các giải pháp mô phỏng nhẹ/tùy biến khác).
