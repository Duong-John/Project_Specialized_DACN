# Tài liệu Thiết kế & Hướng dẫn Hiện thực Dataset (Mục 3.1 — `Dataset_Implementation`)

## 1. Mở đầu & Mục tiêu

Tài liệu này mô tả tường minh kiến trúc mã nguồn, cơ sở toán học, quy tắc tách tập chống rò rỉ dữ liệu và hướng dẫn chạy thủ công cho **Mục 3.1** trong [PLAN.md](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L29-L40). Toàn bộ thiết kế tuân thủ chặt chẽ các quyết định đã khóa tại:
- [Dataset_Benchmark_Resolution.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md) (`B1–B6`)
- [Simulator_Resolution.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Simulator_Resolution.md) (`S1–S7`)
- [Respone_Self_Review_2.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Respone_Self_Review_2.md) (`R1–R6`)
- [Limitation.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Limitation.md) (`L1–L4`)

**Nguyên tắc cốt lõi (`B1`):** Bộ mã nguồn này **không lưu cứng 8 Workflow States** vào file dữ liệu tĩnh. Thay vào đó, nó chuẩn hóa mọi nguồn thô và bộ sinh thành định dạng vật lý độc lập với bộ lập lịch là **`WorkflowIR`** (*Workflow Intermediate Representation* — biểu diễn trung gian của đồ thị công việc) cùng các tham số phần cứng/mô phỏng nền trong `simulator_params.json`. Các biến trạng thái (`C, D, P, R, W, U`) sẽ được tính trực tuyến bởi `State Extractor` và `ObservationWrapper` trong Simulator ở Mục 3.2.

---

## 2. Cấu trúc Thư mục & Vai trò từng Module

Toàn bộ mã nguồn được đặt trực tiếp trong thư mục `Dataset/`, ngang cấp với hai kho dữ liệu gốc đã tải là `WfInstances/` và `BurstGPT/`:

```text
Dataset/
├── BurstGPT/
│   └── BurstGPT_3.csv                 # Dữ liệu gốc (5,344,021 dòng, chỉ đọc)
├── WfInstances/                       # Kho DAG WfFormat 1.6 gốc (chỉ đọc)
│   ├── pegasus/{montage, soykb, 1000genome, cycles}/
│   └── makeflow/{blast, bwa}/
├── data_venv/                         # Môi trường ảo Python riêng cho Mục 3.1 (tạo thủ công)
├── requirements.txt                   # Danh sách thư viện phụ thuộc (numpy, pandas)
├── build_dataset.py                   # Điểm vào dòng lệnh (CLI) để người dùng chạy thủ công
├── dataset_builder/
│   ├── __init__.py
│   ├── config.py                      # Hằng số bất biến (B1-B6, S1-S7, R1-R6)
│   ├── schema.py                      # Định nghĩa NodeIR, EdgeIR, WorkflowIR & hàm kiểm tra DAG
│   ├── proxy_calibrator.py            # Khớp hàm chi phí bậc 2 O(1) từ bảng đo Vidur A100/Llama-3-8B
│   ├── burstgpt_loader.py             # Đọc luồng BurstGPT_3.csv, lọc <=4096 & tách ngày 50/50
│   ├── wfinstances_loader.py          # Nạp 6 họ WfInstances, tách file 50/50 & trích xuất subgraph <=64
│   ├── tier1_parametric.py            # Tầng 1: Bộ sinh DAG tham số HEFT (Core Grid + OFAT)
│   ├── tier2_real_lifted.py           # Tầng 2: Real-Lifted (WfInstances x BurstGPT x Continuum)
│   ├── tier3_dynamic_agentic.py       # Tầng 3: 5 mẫu Helium + ReAct (eta>0 / eta<-0.05) + LATS
│   └── manifest.py                    # Xuất JSONL, tính sanity stats, H_age và dataset_manifest.json
└── processed/                         # Thư mục đầu ra (được tạo khi người dùng chạy thủ công)
    ├── simulator_params.json          # Hệ số Proxy (c0,c1,c2,c3), H_age, hằng số Scheduler
    ├── dataset_manifest.json          # Nhật ký kiểm định, tỷ lệ lọc, xác minh 0% trùng file
    ├── calibration/
    │   ├── tier1_parametric/*.jsonl
    │   ├── tier2_real_lifted/*.jsonl
    │   └── tier3_dynamic_agentic/*.jsonl
    └── test/
        ├── tier1_parametric/*.jsonl
        ├── tier2_real_lifted/*.jsonl
        └── tier3_dynamic_agentic/*.jsonl
```

---

## 3. Chi tiết Toán học & Thuật toán từng Thành phần

### 3.1. Hiệu chuẩn Hàm Proxy Chi phí Bậc 2 $O(1)$ ([proxy_calibrator.py](file:///extend/Project_Specialized/Dataset/dataset_builder/proxy_calibrator.py))
- **Nguồn cơ sở:** Kế thừa phương pháp khớp đường cong bậc 2 từ **Continuum (§5.2)** và [Simulator_Resolution.md (§3.1)](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Simulator_Resolution.md#L72-L76).
- **Mục đích:** Tách sạch ước lượng chi phí nhẹ $O(1)$ của tầng Scheduler khỏi bộ dự đoán *Random Forest* nặng nề (`ExecutionTimePredictor`) của lõi `Vidur`.
- **Công thức:**
  $$\hat{w}_v(L_{\text{in}}, \hat{L}_{\text{out}}) = c_0 + c_1 L_{\text{in}} + c_2 L_{\text{in}}^2 + c_3 \hat{L}_{\text{out}} \quad (\text{giây})$$
  trong đó $L_{\text{in}}$ là số token đầu vào (*prompt*), $\hat{L}_{\text{out}}$ là số token sinh ra (*decode*).
- **Cách tính dữ liệu khớp từ `Vidur`:** Đọc trực tiếp `mlp.csv` và `attention.csv` của `a100 / meta-llama/Meta-Llama-3-8B` (`num_tensor_parallel_workers = 1`, `num_layers = 32`), tái tạo đúng phép cộng thời gian theo từng tầng Transformer trong [execution_time.py](file:///extend/Project_Specialized/Simulator/vidur/vidur/entities/execution_time.py#L59-L190) (giữ đúng 1× `add_time` theo [base_execution_time_predictor.py#L60](file:///extend/Project_Specialized/Simulator/vidur/vidur/execution_time_predictor/base_execution_time_predictor.py#L60), lọc riêng `batch_size == 1` cho `kv_cache_save`, bỏ dòng `NaN` trước khi lấy `.median` thay vì `.fillna(0.0)`, rồi nhân $32 \times 10^{-3}$ ra giây) trên lưới các cặp $(L_{\text{in}}, L_{\text{out}})$ thỏa mãn $L_{\text{in}} + L_{\text{out}} \le 4096$. Sau đó giải hồi quy bình phương tối thiểu (*Ordinary Least Squares*, có kiểm định tính không âm $c_1 \ge 0, c_2 \ge 0, c_3 > 0$) và lưu 4 hệ số $(c_0, c_1, c_2, c_3)$ cùng $R^2$ và `MAPE (%)` vào `simulator_params.json`.

### 3.2. Nạp, Lọc & Tách tập `BurstGPT_3.csv` ([burstgpt_loader.py](file:///extend/Project_Specialized/Dataset/dataset_builder/burstgpt_loader.py))
- **Lọc giới hạn ngữ cảnh (`R5` / `L3`):** Vì cấu hình gốc `Llama3_8BModelConfig` trong [model_config.py](file:///extend/Project_Specialized/Simulator/vidur/vidur/config/model_config.py#L103) và [config.py](file:///extend/Project_Specialized/Simulator/vidur/vidur/config/config.py#L535) của `Vidur` khóa trần **`max_context_len = 4096`**, mọi dòng đọc từ `BurstGPT_3.csv` (đọc theo khối 250,000 dòng để tiết kiệm RAM) được lọc cứng:
  - `Request tokens >= 16` (`min_prompt_tokens`) và `Response tokens >= 8` (`min_output_tokens`),
  - `Request tokens + Response tokens <= 4096`.
  - Mọi số đếm dòng thô, dòng bị loại và tỷ lệ lọc đều ghi lại trong `dataset_manifest.json`.
- **Tách tập theo trục thời gian (0% rò rỉ dữ liệu):** Tính mốc trung điểm $t_{\text{mid}} = t_{\min} + 0.5(t_{\max} - t_{\min})$ trên chuỗi `Timestamp` (~110 ngày). Toàn bộ nửa đầu (~55 ngày) thuộc **Calibration**, nửa sau (~55 ngày) thuộc **Unseen Test**.
- **Sinh thời điểm đến (*Arrival Process*) theo mức tải mục tiêu $\rho \in \{0.4, 0.7, 0.9\}$:** Với tổng khối lượng GPU kỳ vọng trung bình của 1 workflow là $\bar{W}_{\text{gpu}}$ (giây, tính bằng `expected_proxy_gpu_work_s()` có nhân xác suất thực thi nhánh `AND`/`OR` và kỳ vọng số lần chạy do `retry` $\mathbb{E}[\text{runs}(v)] = \sum_{j=0}^{m_v} p_{\text{retry}}^j$), khoảng cách đến trung bình mục tiêu là $\Delta t_{\text{target}} = \bar{W}_{\text{gpu}} / \rho$. Chế độ `poisson` lấy mẫu hàm mũ có trung bình $\Delta t_{\text{target}}$; chế độ `bursty` cắt một đoạn liên tiếp các khoảng cách thời gian thật từ cột `Timestamp` của đúng phân vùng (có hỗ trợ lặp vòng nếu cửa sổ ngắn hơn số khoảng cách cần sinh và cắt trần *outage gap* dài bất thường tại phân vị `P99.5` trước khi co giãn) rồi chuẩn hóa tuyến tính về đúng trung bình $\Delta t_{\text{target}}$ (giữ nguyên độ dồn cụm *burstiness* của lưu lượng thực tế).

### 3.3. Nạp 6 họ `WfInstances` & Trích xuất Subgraph Bảo toàn Cấu trúc ([wfinstances_loader.py](file:///extend/Project_Specialized/Dataset/dataset_builder/wfinstances_loader.py))
- **Tách 50/50 không trùng lặp file:** Trong từng họ (`montage, soykb, blast, bwa, 1000genome, cycles`), sắp xếp tất cả file JSON theo cặp `(số_nút, tên_file)` rồi chia xen kẽ: chỉ số chẵn $\rightarrow$ `calibration`, chỉ số lẻ $\rightarrow$ `test` (đảm bảo cả hai tập có dải kích thước đồng đều và `overlap_count == 0`).
- **Trích xuất đồ thị con tất định khi $|V| > 64$:** Vì 3 họ (`soykb >= 96`, `bwa >= 104`, `cycles >= 67`) có kích thước vượt 64 nút, thuật toán trích xuất hoạt động theo 4 bước tường minh:
  1. Tìm và khóa trọn 1 **đường xương sống dài nhất** (*longest-depth backbone*, phá hòa bằng tổng `runtimeInSeconds`) từ nút nguồn tới nút đích $\rightarrow$ bảo toàn 100% chiều sâu DAG (nếu độ dài đường xương sống vượt trần `max_nodes = 64`, tự động lấy mẫu bước đều các nút giữa nhưng luôn khóa nút đầu & nút cuối để bảo chứng $|V| \le 64$).
  2. Giữ lại toàn bộ các **tầng nút thắt cổ chai** (*bottleneck/singleton stages* có $\le 4$ nút, ví dụ `split_fasta`, `cat_blast`, `mConcatFit`, `combine_variants`).
  3. Phân bổ ngân sách nút còn lại tỷ lệ theo độ rộng các tầng và lấy mẫu **phân vị đều theo `runtimeInSeconds`** (giữ đủ cả nút nặng lẫn nút nhẹ song song).
  4. Tính tập cạnh nhân quả cảm sinh bằng toán tử **rút gọn bắc cầu (*transitive reduction*) trên bitmask khả đạt** của đồ thị gốc $\rightarrow$ bảo chứng 100% không chu trình, không nút cô lập và mọi cạnh đều phản ánh đúng quan hệ tiền nhiệm thật.

### 3.4. Ba Tầng Benchmark (`tier1`, `tier2`, `tier3`)
1. **Tầng 1 — Parametric Agentic DAG ([tier1_parametric.py](file:///extend/Project_Specialized/Dataset/dataset_builder/tier1_parametric.py)):**
   - Sinh đồ thị phân tầng 1 nguồn – 1 đích theo **HEFT (§5.2.1)** qua 3 tham số $(v, \alpha, \text{out\_degree})$.
   - Độ trễ công cụ $T_{\text{tool}}$ lấy mẫu từ phân phối **Log-normal** khớp chính xác trung bình $\mu_{\text{tool}} = \text{CCR}_{\text{tool}} \cdot \bar{T}_{\text{LLM}}$ và hệ số biến thiên $\text{CV}$:
     $$\sigma_{\ln} = \sqrt{\ln(1 + \text{CV}^2)}, \qquad \mu_{\ln} = \ln(\mu_{\text{tool}}) - \frac{1}{2}\sigma_{\ln}^2$$
     và áp trần cứng `min(sample, 60.0)` (`tool_timeout = 60s` theo quyết định `R5` / `L3`).
   - Gồm **12 kịch bản Core Grid** ($\alpha \in \{0.5, 2.0\} \times \text{CV} \in \{0.5, 2.0\} \times \rho \in \{0.4, 0.7, 0.9\}$) trên cả Calibration & Test, cộng **~19 kịch bản OFAT Sweeps** (*One-Factor-At-A-Time* — thay đổi từng trục một quanh điểm neo) trên Test.
2. **Tầng 2 — Real-Lifted Workflows ([tier2_real_lifted.py](file:///extend/Project_Specialized/Dataset/dataset_builder/tier2_real_lifted.py)):**
   - 6 họ $\times$ 3 mức tải $\rho \in \{0.4, 0.7, 0.9\} = 18$ kịch bản mỗi tập.
   - Áp dụng **Deterministic Rank-Preserving Lifting (`B4`)**: xếp hạng $n$ nút gốc của `WfInstances` theo `runtimeInSeconds`, rút $n$ cặp `(L_in, L_out)` từ đúng phân vùng `BurstGPT` đã xếp hạng theo $\hat{w}_v$, rồi ghép 1–1 đúng thứ hạng để giữ nguyên đường găng tự nhiên.
   - Cạnh gán nhất quán theo **nút nguồn** (`(role_checksum + src_idx) % 2 == 0`) cho 2 hồ sơ thực đo **Continuum Table 2 (PVLDB '27)**: `swe_bench` (`mean = 0.925s, CV = 3.84`) và `bfcl_v4` (`mean = 1.923s, CV = 1.11`), cắt trần `60.0s` — giúp mọi cạnh ra cùng một nút chia sẻ chung loại tool và bảo toàn trọn vẹn độ tương phản bất định `U_time` giữa các nút trong cùng workflow (tránh triệt tiêu tương phản khi lấy $\max$ trên các cạnh ra xen kẽ).
3. **Tầng 3 — Dynamic Agentic Suite ([tier3_dynamic_agentic.py](file:///extend/Project_Specialized/Dataset/dataset_builder/tier3_dynamic_agentic.py)):**
   - **5 mẫu Helium nguyên thủy:** `helium_chain`, `helium_map_reduce`, `helium_debate`, `helium_reflection` (`retry_prob = 0.30`), `helium_parallel_chains`.
   - **2 chế độ ReAct động đối chứng hệ số nhớ $\eta = -\text{Corr}(k, N-k)$ (`Continuum §4.1`):**
     - `react_memoryful` ($\eta > 0$): số lượt $N \sim \text{TruncatedNormal}(\mu=10, \sigma=2, [5, 16])$.
     - `react_memoryless` ($\eta < -0.05$): hỗn hợp đuôi nặng 3 thang độ dài đã kiểm chứng đại số ($89\%$ ngắn $N \in [4,6]$, $6\%$ vừa $N \in [10,13]$, $5\%$ đuôi rất dài $N \in [54,60]$), đạt hệ số nhớ lý thuyết $\eta \approx -0.21$ (~10 workflow đuôi dài / 200 workflow), bảo chứng kích hoạt ổn định ngưỡng dead-zone $\hat{\eta}_{\text{emp}} < -0.05$ của quyết định `R4` ngay cả khi mới tích lũy 30–100 workflow trực tuyến.
   - **Cây tìm kiếm động `lats_tree` (HexAGenT):** Kết hợp rẽ nhánh song song `AND` ở tầng 1 và rẽ nhánh điều kiện loại trừ `OR` ở tầng 2 ($\sum P_{\text{OR}} = 1.0$, khớp đúng quy chuẩn `R1`), có `retry_prob = 0.15` và độ trễ tool nặng đuôi. Hàm `isolated_critical_path_s()` tính kỳ vọng có trọng số xác suất tại nút `OR-join` (nhân kỳ vọng `retry`) và lấy `max` chặt trên tập **nút đích (*sink nodes*)** để không bị lá `OR` chậm không chạy chi phối.

---

## 4. Lược đồ Đầu ra Chính

1. **Mỗi dòng trong `Dataset/processed/{split}/{tier}/{scenario_id}.jsonl`** là một đối tượng `WorkflowIR` đã qua kiểm tra tĩnh `validate()` (xác nhận DAG không chu trình bằng thuật toán Kahn, đối xứng 2 chiều `edges` $\leftrightarrow$ `parents`/`children`, không trùng lặp `parents`/`children`, không trộn lẫn cạnh ra `AND`/`OR`, mọi cạnh `AND` có `branch_prob == 1.0`, `L_in + L_out <= 4096`, `0 <= tool_delay_true_s <= 60.0`, tổng `branch_prob == 1.0` trên mọi nhóm cạnh `OR`).
2. **`Dataset/processed/simulator_params.json`**: Lưu 4 hệ số Proxy bậc 2 $(c_0, c_1, c_2, c_3)$, thông số phần cứng `Meta-Llama-3-8B / A100`, hằng số `H_age_s` (tính từ trung vị thời gian đường găng cô lập trên tập **Calibration** — không rò rỉ tập Test; tự động bảo toàn giá trị `H_age_s` hiện hữu khi chạy lệnh CLI từng phần không có Calibration), `kappa_ref = 4`, `epsilon_0 = 0.05`, `tool_timeout_s = 60.0`, ngưỡng dead-zone $\eta$ và ngưỡng khóa biên mẫu nhỏ cho $U_{\text{struct}}$.
3. **`Dataset/processed/dataset_manifest.json`**: Lưu thông tin truy xuất nguồn dữ liệu gốc (`source_provenance`), đầy đủ thống kê lọc `BurstGPT_3.csv`, kiểm định tách file `WfInstances` (`overlap_count == 0`), và bảng *sanity stats* kèm `scenario_seed` cho từng kịch bản (`num_workflows`, `nodes_min/median/max`, `max_total_tokens_observed`, `actual_ccr_tool`, `actual_tool_cv`, `empirical_eta`, `mean/median_isolated_wct_s`); tự động hợp nhất (*merge*) bản ghi theo `(split, scenario_id)` khi chạy cập nhật từng phần (`--splits` / `--tiers`).

---

## 5. Hướng dẫn Tạo Môi trường Ảo (`data_venv`) & Chạy Thủ công trên Ubuntu (Không hộp đen)

> [!IMPORTANT]
> Theo đúng quy định trong `CONTRACT.md` và `PLAN.md §3.1`, toàn bộ các lệnh thiết lập môi trường ảo (`Dataset/data_venv`) và chạy sinh dữ liệu dưới đây **do bạn chủ động chạy thủ công** trong terminal trên máy Ubuntu tại thư mục gốc dự án (`/extend/Project_Specialized`).
>
> **Kiểm tra độ ảnh hưởng tới mã nguồn:** Toàn bộ mã nguồn `Dataset/build_dataset.py` và `Dataset/dataset_builder/` **không cần chỉnh sửa logic gì** vì chỉ sử dụng thư viện chuẩn Python $\ge 3.10$ cùng đúng 2 gói độc lập trong [Dataset/requirements.txt](file:///extend/Project_Specialized/Dataset/requirements.txt) (`numpy` và `pandas`), hoàn toàn tách biệt với môi trường `vidur_venv` ở Mục 3.2.

### Bước 0 — Tạo môi trường ảo `data_venv` và cài đặt `requirements.txt` (Chỉ làm 1 lần)
```bash
# Tạo môi trường ảo riêng đặt tại Dataset/data_venv (nếu chưa có python3-venv: sudo apt install python3-venv)
python3 -m venv Dataset/data_venv

# Kích hoạt môi trường ảo
source Dataset/data_venv/bin/activate

# Cập nhật pip và cài thư viện từ Dataset/requirements.txt
pip install --upgrade pip
pip install -r Dataset/requirements.txt
```
*(Lưu ý Git: nên bổ sung `Dataset/data_venv/` — và tùy chọn `Dataset/processed/` nếu không muốn đẩy dữ liệu sinh lên remote — vào file `.gitignore` ở thư mục gốc dự án để tránh commit nhầm thư mục môi trường ảo).*

### Bước 1 — Kiểm tra nhanh Hiệu chuẩn Hàm Proxy $O(1)$ từ bảng `Vidur` (~1 giây)
*(Thực hiện khi đã kích hoạt `(data_venv)`)* — Lệnh này chỉ đọc `mlp.csv` và `attention.csv` trong `Simulator/vidur/.../Meta-Llama-3-8B/` và xuất `Dataset/processed/simulator_params.json`:
```bash
python Dataset/build_dataset.py --only-proxy
```
**Kiểm tra đầu ra mong đợi:** Terminal in ra 4 hệ số $(c_0, c_1, c_2, c_3)$, độ khớp $R^2$ cao (thường $> 0.99$) và `MAPE` nhỏ.

### Bước 2 — Sinh toàn bộ Dataset 3 Tầng (Calibration + Unseen Test) & Manifest (~15–30 giây)
*(Thực hiện khi đã kích hoạt `(data_venv)`)* — Lệnh này đọc `BurstGPT_3.csv`, nạp 6 họ `WfInstances`, sinh đủ 3 tầng Benchmark (`200 workflows / kịch bản`), kiểm tra hợp lệ từng DAG và xuất `simulator_params.json` (đã cập nhật `H_age_s` từ Calibration) cùng `dataset_manifest.json`:
```bash
python Dataset/build_dataset.py --tiers all --splits all --workflows-per-scenario 200
```
*(Nếu muốn chạy thử từng tầng riêng lẻ trước để quan sát nhanh, có thể thay `--tiers all` bằng `--tiers 1`, `--tiers 2`, hoặc `--tiers 3`, và giảm tạm `--workflows-per-scenario 50`. Sau khi chạy xong, thoát môi trường ảo bằng lệnh `deactivate`.)*

### Bước 3 — Kiểm định nhanh trên `dataset_manifest.json` và `simulator_params.json`
Sau khi lệnh Bước 2 kết thúc, bạn mở kiểm tra 5 chỉ số cốt lõi trong `Dataset/processed/dataset_manifest.json`:
1. `raw_sources.wfinstances.overlap_count == 0` (chắc chắn 0% trùng file giữa Calibration và Test).
2. `raw_sources.burstgpt.filtered_out_ratio` (tỷ lệ bản ghi `BurstGPT_3.csv` bị loại do vượt `4096` tokens hoặc token không hợp lệ).
3. Mọi kịch bản đều có `max_total_tokens_observed <= 4096` và `max_tool_delay_observed_s <= 60.0`.
4. Trên Tầng 3: `react_memoryful` có `empirical_eta > 0` (khoảng `+0.5` đến `+0.8`) và `react_memoryless` có `empirical_eta < -0.05` (khoảng `-0.10` đến `-0.25`).
5. Mở `Dataset/processed/simulator_params.json` xem giá trị `scheduler_constants.H_age_s` đã được cập nhật từ trung vị Calibration.

---

## 6. Kết luận
Hoàn tất bước chạy thủ công trên sẽ tạo ra trọn vẹn đầu vào dữ liệu chuẩn hóa (`Dataset/processed/`) và bộ tham số vật lý nền (`simulator_params.json`) sẵn sàng kết nối trực tiếp vào **Mục 3.2** (tích hợp 3 điểm móc lên `microsoft/vidur`).
