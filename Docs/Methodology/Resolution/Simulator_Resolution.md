# Quyết định Kiến trúc Simulator, Hạ tầng HPC & Quy trình Mô phỏng (`Simulator_Resolution`)

- **Vị trí trong lộ trình:** [PLAN.md — Mục 2.2.c](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/.agent/rules/PLAN.md#L24) *(Hoàn thiện nền tảng Giai đoạn 1 theo Thesis)*.
- **Tài liệu liên kết:** [Methodology_Resolution.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Methodology_Resolution.md) (quyết định `D1–D9`), [Dataset_Benchmark_Resolution.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md) (quyết định `B1–B6`), và [Other_Methods.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Other_Methods.md).
- **Trạng thái:** Đã khảo sát trực tiếp 4 công cụ/simulator LLM Serving mở trên GitHub & arXiv, đối chiếu 5 tiêu chí kỹ thuật–học thuật, thống nhất chọn **`microsoft/vidur` (MLSys '24)** chạy trên máy chủ thực nghiệm **Ubuntu (AMD Ryzen 7 9800X3D, 64GB DDR5, 100GB SSD)** và khóa 2 cơ chế gắn chặt tính **HPC**.

---

## 1. Khảo sát & Đối chiếu 5 Phương án Simulator (Đường dẫn gốc & 5 Tiêu chí)

Qua kiểm chứng trực tiếp mã nguồn trên `github.com` và bài báo gốc trên `arxiv.org` (đồng thời xác nhận hai bài báo mới **HexAGenT** `arXiv:2605.16637` và **FATE** `arXiv:2605.07238` chưa công khai kho mã nguồn simulator), dưới đây là đối chiếu đầy đủ 4 công cụ mở cùng phương án tự viết DES theo đúng **5 tiêu chí đã đặt ra**:

| Phương án & Đường dẫn gốc hợp lệ | 1. Độ sát thực tế (Latency, Batching, KV-Cache) | 2. Tốc độ chạy (đáp ứng RART nhiều lượt) | 3. Công sức code / chỉnh sửa | 4. Tính phản biện khoa học trước Hội đồng | 5. Độ khó sửa & khả năng giám sát |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. `LLMServingSim`** *(KAIST, IISWC '24 & v2.0 ISPASS '26)*<br>GitHub: https://github.com/casys-kaist/llmservingsim<br>arXiv: https://arxiv.org/abs/2408.05499, https://arxiv.org/abs/2602.23036 | **Rất cao** (<1.2% sai số trên RTX 4090 / RTXPRO6000; full continuous batching, chunked prefill, KV pool, prefix, P/D, PIM/CXL). | **Chậm cho RART** (~21.5s cho 300 request do hàng trăm nghìn lượt IPC pipe Python $\leftrightarrow$ C++ ASTRA-Sim). | **Rất lớn** (phụ thuộc biên dịch C++ ASTRA-Sim + Chakra + Docker; không hỗ trợ DAG). | Cao về kiến trúc phần cứng NPU/PIM, nhưng dư thừa so với bài toán lập lịch DAG. | **Khó** (lai Python/C++, đang chuyển dần sang Rust, khó khoanh vùng lỗi). |
| **2. `Vidur` (ĐÃ CHỐT — Phương án A)** *(Microsoft Research / Georgia Tech, MLSys '24)*<br>GitHub: https://github.com/microsoft/vidur<br>arXiv: https://arxiv.org/abs/2405.05465 | **Cao** (<9% sai số; đóng gói sẵn bảng đo thật **A100 80GB, H100, A40** cho `Llama-3-8B/70B`, `Qwen-72B`; full continuous batching, chunked prefill Sarathi, block-based KV-cache `MemoryPlanner`, preemption). | **Tốt trên CPU Ubuntu** (Pure Python `heapq`, song song hóa 8–12 luồng trên Ryzen 7 9800X3D + 64GB RAM). | **Vừa phải** (~500–800 dòng Python viết plugin 3 điểm móc, giữ nguyên 100% lõi GPU). | **Rất cao (10/10):** Lõi GPU & KV-cache nguyên bản MLSys '24; nếu có sai sót chỉ khoanh vùng ở tầng scheduler của ta. | **Vừa phải, dễ kiểm soát** (100% Pure Python, mô-đun hướng đối tượng sạch sẽ). |
| **3. `Splitwise-sim`** *(Microsoft / Azure, ISCA '24)*<br>GitHub: https://github.com/mutinifni/splitwise-sim *(lưu ý: `Azure/Splitwise-sim` 404)*<br>arXiv: https://arxiv.org/abs/2311.18677 | **Trung bình–thấp** (nội suy 1D đơn giản, **không có chunked prefill**, batch trộn nhân thô `1.1×`, chỉ `Llama-2-70B` & `BLOOM-176B`). | Tốt (Hydra + joblib/ray). | Vừa phải (có sẵn `networkx.DiGraph` cho P/D nội bộ 1 request). | Trung bình (ngừng bảo trì từ 04/2024, mô hình batching kém sát thực tế hiện đại). | Dễ. |
| **4. `GenZ / ECHELON`** *(Georgia Tech, arXiv '24 / ICCAD '26)*<br>GitHub: https://github.com/astra-sim/GenZ-LLM-Analyzer<br>arXiv: https://arxiv.org/abs/2406.01698 | Cao cho 1 bước batch (Roofline sai số <3% NVIDIA), **không có hàng đợi / scheduler / KV pool**. | Không phù hợp gọi trực tiếp từng step (~30 ms/truy vấn). | Lớn (phải tự viết toàn bộ vòng lặp DES + batching + KV). | Tốt nếu chỉ dùng làm bảng tra cứu độ trễ phụ trợ. | Dễ. |
| **5. Python DES tự viết + Bảng Vidur** *(Phương án B — Chỉ dự phòng hiếm gặp)* | Cao nếu mô hình hóa lại đúng continuous batching & KV-cache từ bảng Vidur. | **Cực nhanh** (vài chục–vài trăm ms/lượt). | Vừa phải (~800–1,000 dòng tự chủ). | Thấp hơn Phương án A (rủi ro bị Hội đồng chất vấn lỗi mô hình hóa lại tầng GPU). | Rất dễ đọc nhưng tự chịu trách nhiệm hoàn toàn độ đúng lõi mô phỏng. |

### 1.1. Lý do Phản biện Loại `LLMServingSim` & Chốt Phương án A (`microsoft/vidur`)
1. **Loại `LLMServingSim`:** Quá nặng về kiến trúc phần cứng (C++ ASTRA-Sim, Chakra, PIM/CXL), chậm (~21.5s/300 req) gây nghẽn cổ chai nghiêm trọng cho hàng trăm lượt tối ưu **RART**, và hoàn toàn không có hỗ trợ DAG (`docs/docs/validation.md` chỉ nhận flat requests).
2. **Chốt Phương án A (`microsoft/vidur`):**
   - **An toàn học thuật tối đa trước Hội đồng:** Giữ nguyên 100% lõi mô phỏng GPU thực đo (`data/profiling/compute/`), *Continuous Batching*, *Chunked Prefill* (`SarathiReplicaScheduler`), *Block-based KV-Cache* (`MemoryPlanner`) và *Preemption* của Microsoft Research (MLSys '24). Nhờ đó **triệt tiêu rủi ro tự viết sai tầng phần cứng**, đồng thời khoanh vùng rõ ràng mọi sai khác hoàn toàn nằm ở tầng giải thuật lập lịch workflow do ta phát triển.
   - **Tương thích hoàn hảo với phần cứng thực nghiệm:** Máy **Ubuntu + AMD Ryzen 7 9800X3D (8C/16T) + 64GB DDR5 RAM + 100GB SSD** chạy native `Vidur` cực mượt và dễ dàng song song hóa các thử nghiệm RART bằng đa tiến trình (`multiprocessing` / `Optuna` parallel workers).
   - **Dự phòng bất khả kháng (`A → B`, xác suất rất thấp):** Chỉ xem xét phương án rút gọn sang DES hiệu chuẩn từ bảng profiling Vidur nếu trong thực tế đo tốc độ `Vidur` trên 9800X3D vượt ngưỡng chịu đựng ngay cả khi song song hóa tối đa.

---

## 2. Thiết kế Phần cứng Mô phỏng & 2 Cơ chế Củng cố Yếu tố HPC

Để giải thuật lập lịch không nhìn GPU như một "hộp đen" thuần tầng ứng dụng và bảo đảm trọn vẹn tinh thần tên đề tài gốc (*"Nghiên cứu và phát triển giải thuật lập lịch dựa trên đặc điểm thực thi của workflow AI agent trên hạ tầng tính toán hiệu năng cao"*), ta chốt **2 cơ chế HPC trực tiếp trên lõi Vidur** (giữ nguyên toàn bộ độ chi tiết mô phỏng GPU & KV-cache, **không** cần mở rộng sang P/D disaggregation ngoài phạm vi [Plan110.md §12](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md#L268-L275)):

### 2.1. Cơ chế HPC 1 — Phản hồi Áp lực VRAM / KV-Cache Thật vào Biến $\rho_t$
Gắn biến tải hệ thống $\rho_t \in [0, 1]$ trong công thức Họ 2 ([Methodology_Resolution.md §4.2](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Methodology_Resolution.md#L89-L111)) trực tiếp vào **2 chỉ số phần cứng thực tế từ `MemoryPlanner` và `ReplicaScheduler` của Vidur**:
$$\rho_t = \max\Big(\text{KV\_Block\_Util}(t),\; \text{Normalized\_Batch\_Pressure}(t)\Big) \in [0, 1]$$
- Trong đó:
  - $\text{KV\_Block\_Util}(t) = \frac{\text{num\_allocated\_blocks}(t)}{\text{num\_total\_blocks}}$ đo tỷ lệ chiếm dụng khối bộ nhớ KV-cache thực tế trên VRAM GPU (vốn quyết định trực tiếp nguy cơ xảy ra *preemption* đuổi request khỏi batch).
  - $\text{Normalized\_Batch\_Pressure}(t) = \min\left(1,\; \frac{\text{pending\_tokens}(t)}{\text{chunk\_size} \cdot \kappa_{\text{ref}}}\right)$ đo áp lực tính toán hàng đợi so với ngân sách *chunked prefill*, chốt cứng hằng số tham chiếu **$\kappa_{\text{ref}} = 4$** (4 chu kỳ *chunked prefill* đầy hàng đợi tương ứng áp lực `1.0`).
- **Giá trị HPC:** Khi VRAM KV-cache căng ($\rho_t \to 1$), bộ lập lịch nhận biết trực tiếp áp lực bộ nhớ GPU để tự động chuyển trọng số (ưu tiên giải phóng sớm workflow sắp xong để thu hồi khối KV-cache đang bị giam trên VRAM, giảm *preemption* dây chuyền).

### 2.2. Cơ chế HPC 2 — Cấu hình GPU, Model Chuẩn & Mở rộng Cụm Đa GPU (*Bước 4.5*)
- **Phần cứng & Model chuẩn cho Trục chính (Bước 1 → Bước 4):**
  - **GPU:** **`1× A100 80GB`** (`a100` sẵn có trong `Vidur/data/profiling/compute/a100/` — chuẩn phổ biến nhất trong 9 bài báo survey).
  - **Model chính:** **`Meta-Llama-3-8B`** (`TP=1`) — khớp trực tiếp bảng đo sẵn của Vidur, mô phỏng đầy đủ KV-cache block & continuous batching giống vLLM/Sarathi, đồng thời tốc độ mô phỏng nhanh và dễ đối chứng nếu triển khai Phase E thật.
  - **Lý do chạy Trục chính (RART Ablation) trên `1× A100 80GB`:** Giống chuẩn thực nghiệm của **TOPAS** (`1× A100 80GB`) và **KVFlow** (`1 GPU`), ngay trên 1 GPU chạy *Continuous Batching* thì các nhánh song song của DAG Fork-Join **đã thực thi đồng thời trong cùng batch**, tạo sự cạnh tranh tài nguyên KV-cache & compute sắc nét nhất mà không bị nhiễu bởi thuật toán chọn replica khi đang đánh giá *Information Sufficiency*.
- **Mở rộng Cụm Đa GPU HPC (*Bước 4.5 — Multi-GPU Scalability Sweep*, chạy tách biệt từng đợt ngay sau Bước 4):**
  - **Không chạy lại toàn bộ RART cho mọi số lượng GPU.** Giữ nguyên giải thuật & tập lõi $S_{\min}^{\text{Partial}}$ đã chốt ở Bước 4, nhân tỷ lệ lưu lượng đầu vào tương ứng $1\times, 2\times, 4\times$ để giữ cùng mức tải $\rho$, và chạy **3 đợt tách biệt** theo kiến trúc **Push `LOR` nguyên bản của Vidur + Sắp xếp ưu tiên cục bộ tại từng Replica** (phương án `a` trong quyết định `R5`: giữ nguyên 100% `LORGlobalScheduler` đẩy ngay request mới đến sang replica ít việc nhất, còn `WorkflowPriorityReplicaScheduler` sắp xếp hàng đợi `_request_queue` cục bộ bằng tín hiệu VRAM $\rho_t$ của chính replica đó):
    1. **`1× A100 80GB`** (1 replica `Meta-Llama-3-8B`, mốc đối chứng).
    2. **`2× A100 80GB`** (2 replicas Data-Parallel `Meta-Llama-3-8B` + Push `LOR`).
    3. **`4× A100 80GB`** (4 replicas Data-Parallel `Meta-Llama-3-8B` + Push `LOR`).
  - *(Ghi chú minh bạch về KV-Cache trên Vidur — xem thêm [Limitation.md — L2](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Limitation.md)):* Nhánh `main` của `Vidur` mô phỏng chính xác **phân bổ khối bộ nhớ VRAM KV-cache và preemption**, nhưng **không mô phỏng tái sử dụng tiền tố (*prefix reuse*)** — hoàn toàn nhất quán với quyết định cô lập `D3`.
  - *(Mở rộng tùy chọn khi dư thời gian):* Chạy thêm 1 đợt **`4× A100 80GB` (`TP=4`)** với model lớn **`Meta-Llama-3-70B`** (hoặc **`Qwen-72B`** có sẵn trong Vidur) và/hoặc 1 đợt kiểm chứng trên **`H100`** để khẳng định tính tổng quát theo quy mô mô hình & thế hệ phần cứng.

---

## 3. Kiến trúc 3 Điểm móc Tích hợp lên `microsoft/vidur` (Sạch, Tách biệt, Dễ Giám sát)

Toàn bộ mã nguồn mới của Đồ án được gom gọn trong một gói mở rộng riêng biệt (dự kiến `vidur_agentic/` hoặc `vidur/workflow/`) và chỉ móc vào lõi nguyên bản `microsoft/vidur` qua đúng **3 điểm giao tiếp tối thiểu**:

1. **Điểm móc 1 (`WorkflowDAGManager` + `ObservationWrapper`):** Nạp tập `WorkflowIR` (`Dataset_Benchmark_Resolution.md`), chỉ đẩy các nút khởi đầu vào `RequestArrivalEvent` của Vidur; cô lập dữ liệu thật (`output_tokens_true`, `tool_delay_true_s`, nhánh chưa lộ) và tính trực tuyến 8 Features + *Empirical CDF* cho `U`.
2. **Điểm móc 2 (`ToolCallCompleteEvent` trong vòng lặp `heapq` của `vidur/simulator.py`):** Lắng nghe `RequestEndEvent` khi 1 lời gọi LLM chạy xong trên GPU; cập nhật tập $\mathcal{C}_t$, kiểm tra điều kiện *retry* / rẽ nhánh động / hội tụ `AND/OR`, rồi đặt lịch sự kiện `ToolCallCompleteEvent(t_ready = t_now + T_tool_true)` trước khi nhả nút con sang `RequestArrivalEvent`.
3. **Điểm móc 3 (`WorkflowPriorityReplicaScheduler` kế thừa `SarathiReplicaScheduler` / `BaseReplicaScheduler`):** Giữ nguyên **100% logic phần cứng** (*Continuous Batching*, *Chunked Prefill*, *KV-Cache Block Allocation*, *Preemption*) và giữ nguyên **100% `LORGlobalScheduler` push-based** ở đa GPU, chỉ ghi đè duy nhất **luật sắp xếp hàng đợi ứng viên cục bộ `_request_queue`** bằng công thức Họ 2 (hoặc 6 Baseline: `FIFO`, `SJF`, `Req-Priority`, `Autellix ATLAS/PLAS`, `HEFT Rank`, `Full-State`).

### 3.1. Tách biệt Hàm Ước lượng Độ trễ Bậc 2 $O(1)$ của Scheduler khỏi `ExecutionTimePredictor` của Lõi Vidur
Đây là điểm kiến trúc cực kỳ quan trọng để đảm bảo **tính đúng đắn khi đo `Scheduler Decision Overhead` (RQ6/H5)** và sát thực tế triển khai:

1. **Tại sao gọi trực tiếp `ExecutionTimePredictor` của lõi Vidur bên trong Scheduler sẽ gây méo mó nghiêm trọng?**
   - *Méo mó tốc độ & `Decision Overhead`:* `ExecutionTimePredictor` của Vidur dùng mô hình **Random Forest** (`scikit-learn`) dự đoán thời gian chạy của từng *batch stage* (vốn chỉ được lõi Vidur gọi **1 lần/iteration** khi thực sự thực thi batch trên GPU). Nếu tầng Scheduler gọi nó để ước lượng $\hat{w}_v$ cho mọi nút còn lại ($v \le 32$) của mọi workflow đang chờ ($|\mathcal{W}_t| \approx 20\text{–}100$) tại mỗi lần sắp xếp hàng đợi, số lời gọi Random Forest sẽ vọt lên hàng nghìn lần/tick $\rightarrow$ vừa làm chậm quá trình chạy RART đi **10–50×**, vừa **thổi phồng giả tạo** `Scheduler Decision Overhead` từ vài chục $\mu\text{s}$ lên hàng chục ms (làm sai lệch hoàn toàn kết quả đo **RQ6**!).
   - *Méo mó tính thực tế hệ thống (*Unrealistic Oracle Coupling*):* Trong hệ thống LLM Serving thực tế (vLLM/SGLang), tầng *queue scheduler* không bao giờ chạy bộ mô phỏng nội bộ nặng nề của GPU engine cho từng nút tương lai, mà luôn dùng một **hàm ước lượng độ trễ giải tích siêu nhẹ**.
2. **Tách bạch tên gọi và vai trò của 2 khâu ước lượng (Tránh nhầm lẫn thuật ngữ trong Báo cáo):**
   - **Khâu 1 — Mô hình dự đoán độ dài đầu ra (*Sequence-Length Proxy Model*, như HexAGenT §5.4, kế thừa SSJF — Qiu et al. ASPLOS AIOps '24):** Chỉ giữ thuật ngữ *Proxy Model* cho riêng khâu đọc văn bản prompt thô bằng mạng ngôn ngữ nhỏ (BERT/OPT nhỏ) để dự đoán **số token đầu ra $\hat{L}_{\text{out}}$** (sau đó vẫn cần một hàm độ trễ vật lý để đổi $(L_{\text{in}}, \hat{L}_{\text{out}})$ sang giây). Trong Simulator của ta, do trace ẩn danh không chứa chữ viết prompt, đầu ra của khâu này được giả lập sạch sẽ bởi `ObservationWrapper` ($\hat{L}_{\text{out}} = L_{\text{out,true}}(1 + \delta_{\text{err}})$ với $\delta_{\text{err}} \in \pm 10\%\text{–}30\%$ theo HexAGenT Table 5, kèm lệch `×0.5 / ×2.0` theo FATE Table 11 — xem `Limitation.md — L5`).
   - **Khâu 2 — Hàm ước lượng độ trễ bậc 2 (*Analytical Quadratic Latency Estimator* / *Offline-Calibrated Quadratic Latency Model*, kế thừa Continuum §5.2 — ĐANG DÙNG TRỰC TIẾP):**
     $$\hat{w}_v(L_{\text{in}}, \hat{L}_{\text{out}}) = c_0 + c_1 L_{\text{in}} + c_2 L_{\text{in}}^2 + c_3 \hat{L}_{\text{out}}$$
     với bộ 4 hệ số $(c_0, c_1, c_2, c_3)$ được khớp duy nhất **1 lần offline** bằng hồi quy bình phương tối thiểu (*least-squares*) trực tiếp trên chính bảng đo thực tế `data/profiling/compute/a100/Meta-Llama-3-8B` của `Vidur`.
   - **Lý do vượt trội:** *(i)* Phản ánh chính xác bản chất vật lý Transformer (*Self-Attention Prefill* bậc hai theo $L_{\text{in}}$, *Memory-bound Decode* tuyến tính theo $\hat{L}_{\text{out}}$); *(ii)* Chi phí tính toán **$O(1)$ (< 1 µs/nút)** giúp số đo `Scheduler Decision Overhead` (RQ6) trung thực 100%; *(iii)* Tách bạch rành mạch: **Scheduler** dùng hàm bậc 2 nhẹ để ước lượng $\hat{w}_v$ (phục vụ `C`, `R`), còn **Lõi Vidur** vẫn giữ nguyên 100% `ExecutionTimePredictor` gốc để mô phỏng thời gian chạy GPU thật!

### Biểu đồ 1: Luồng Tương tác 3 Điểm móc giữa Lớp Workflow của Ta & Lõi Vidur Nguyên bản

```mermaid
flowchart LR
    subgraph InputLayer["Đầu vào Chuẩn hóa (Mục 2.2.b)"]
        IR["WorkflowIR JSON (Tầng 1, 2, 3) + dataset_manifest.json"]
    end

    subgraph PluginLayer["Gói Mở rộng của Đồ án (3 Điểm móc Sạch)"]
        M1["Điểm móc 1: WorkflowDAGManager + ObservationWrapper (Lọc I_t, Nhiễu L_out, Empirical CDF -> 8 Features)"]
        M3["Điểm móc 3: WorkflowPriorityScheduler (Công thức Họ 2: g_W x Phi_+(U, rho_t) hoặc Baselines)"]
        M2["Điểm móc 2: ToolCallCompleteEvent (Mô phỏng T_tool thật, Retry, Mở khóa AND/OR)"]
    end

    subgraph VidurCore["Lõi microsoft/vidur Nguyên bản 100% (MLSys '24)"]
        VQ["Hàng đợi Sự kiện heapq + Global Router LOR (1x/2x/4x A100)"]
        VS["SarathiReplicaScheduler (Continuous Batching + Chunked Prefill + Preemption)"]
        VM["MemoryPlanner (Block-based KV-Cache VRAM) + ExecutionTimePredictor (A100/H100 thật)"]
    end

    IR --> M1
    M1 -->|"Nút sẵn sàng R_t + Vector State"| M3
    M3 -->|"Thứ tự ưu tiên hàng đợi"| VQ
    VQ --> VS
    VS <--> VM
    VM -.->|"Phản hồi phần cứng HPC: KV_Block_Util -> rho_t"| M3
    VS -->|"RequestEndEvent (LLM xong)"| M2
    M2 -->|"t_now + T_tool_true (Nút con / Retry mới lộ)"| M1
```

---

## 4. Quy trình Vận hành Thực nghiệm 3 Chặng trên Máy Ubuntu (Ryzen 7 9800X3D)

Để bảo đảm tính đúng đắn tuyệt đối trước khi chạy hàng loạt thí nghiệm RART, quá trình vận hành trên máy Ubuntu được tổ chức theo **3 cột mốc thực thi khép kín**:

```mermaid
flowchart TD
    subgraph StageA["Chặng 1: Cài đặt & Cổng Kiểm định Tương đương (Validation Gate)"]
        A1["Clone microsoft/vidur + Cài môi trường Python trên Ubuntu (9800X3D, 64GB RAM)"]
        A2["Gắn 3 Điểm móc Plugin (vidur_agentic) không sửa logic lõi GPU/KV"]
        A3["Unit Test Vàng: Chạy FIFO trên DAG 1 nút (T_tool = 0) -> So khớp 100.00% với Vidur gốc"]
        A4["Benchmark tốc độ 1 lượt chạy trên 9800X3D -> Chốt số worker song song (8-12 luồng)"]
    end

    subgraph StageB["Chặng 2: Trục Thực nghiệm Chính trên 1x A100 80GB (Meta-Llama-3-8B)"]
        B1["Bước 1 và 1.5: Chạy 6 Baselines (gồm Req-Priority) + Phase A Characterization (Spearman và eta)"]
        B2["Bước 2: Chạy Song song RART (Optuna/CMA-ES trên Calibration Set, mục tiêu Mean + P95) -> Chốt S_min^Full"]
        B3["Lớp phản biện 1: Swap Test cục bộ cho C và W (4-5 lượt RART) + Đo 3 chiều Overhead (RQ6/H5)"]
        B4["Bước 3 và 4: Partial Info + DAG Động -> Chốt S_min^Partial và Kiểm chứng 2x2 tách riêng +U, +rho_t, +U+rho_t"]
    end

    subgraph StageC["Chặng 3: Mở rộng Cụm HPC & Phân tích Chuyên sâu"]
        C1["Bước 4.5 (HPC Scalability): Chạy tách biệt 1x, 2x, 4x A100 (Push LOR + Local Priority Queue), giữ chính sách từ Bước 4.1"]
        C2["Mở rộng tùy chọn (khi trục chính xong): 4x A100 TP=4 Llama-3-70B, Lớp 2 Tiny MLP, Mục tiêu (c) Pareto"]
        C3["Xuất toàn bộ bảng/biểu đồ tự động từ manifest (kiểu FATE Exporter)"]
    end

    A1 --> A2 --> A3 --> A4
    A4 --> B1 --> B2
    A4 --> B3 --> B4 --> C1 --> C2 --> C3
```

### Quy tắc Kiểm định & Giám sát Code (*Verification & Auditability*)
1. **Cổng Kiểm định Tương đương (*Equivalence Unit Test* — Chặng 1):** Chạy cùng 1 tập request phẳng (DAG 1 nút, $T_{\text{tool}}=0$, chính sách `FIFO`) trên cả `Vidur` nguyên bản và `Vidur + 3 Điểm móc`. Mọi chỉ số độ trễ và thống kê KV-cache/preemption phải **khớp 100.00%** mới được phép sang Chặng 2 — bảo chứng tuyệt đối không làm hỏng lõi Vidur.
2. **Kiểm tra Chống rò rỉ (*Zero Oracle Leakage Test*):** Kiểm thử đơn vị xác nhận `ObservationWrapper` chỉ trả về các nút trong $\mathcal{I}_t$ và giá trị ước lượng có nhiễu $\hat{L}_{\text{out}}$ (không truyền bất kỳ trường `*_true` nào vào Scheduler).
3. **Giao thức bổ sung đa máy đồng nhất RQ6 (`--supplement-k23` & `--reeval-supplement-test`):** Khi tận dụng máy phụ chạy song song các tập bổ sung `k = 2, 3` (tách ra tệp riêng `supplement_k23.{json,csv}` rồi hợp nhất an toàn bằng `--merge-supplement`), mọi chỉ số mô phỏng (`WCT`, `P95`, `SLR`, `Loss`) khớp tuyệt đối 100% theo đồng hồ ảo; riêng chỉ số thời gian chạy CPU `mean_decision_overhead_us` (RQ6) được chạy lại 1 lượt Test duy nhất (`--reeval-supplement-test`, 0 trials RART) trên đúng máy chủ chính **9800X3D** trước khi hợp nhất để mọi điểm đo RQ6 đồng nhất phần cứng.
4. **Kỷ luật chạy mã (theo [CONTRACT.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/.agent/rules/CONTRACT.md#L12)):** Mọi script cài đặt, benchmark tốc độ và chạy thực nghiệm trên máy Ubuntu đều được giải thích rõ chức năng trước, có hướng dẫn chạy thủ công minh bạch để người dùng kiểm duyệt từng bước.

---

## 5. Danh mục Tải về cho Mục 2.2.c (Gọn nhẹ — 1 Repo Duy nhất)

| Thành phần cần tải | Đường dẫn nguyên gốc hợp lệ | Ghi chú chuẩn bị trên máy Ubuntu |
| :--- | :--- | :--- |
| **Microsoft `Vidur` Simulator** *(bao gồm sẵn `data/profiling/compute/` cho A100/H100 & `Llama-3-8B/70B`)* | https://github.com/microsoft/vidur | Clone trực tiếp về thư mục làm việc trên phân vùng 100GB SSD Ubuntu (sau khi hoàn tất thảo luận Mục 2.2); tạo môi trường Python $\ge 3.10$ riêng biệt (`venv`/`conda`). |

---

## 6. Bảng Chốt Quyết định Mục 2.2.c (`S1–S7`)

| Mã | Hạng mục | Quyết định đã chốt |
| :-: | :--- | :--- |
| **S1** | **Simulator chính** | Chọn **Phương án A: mở rộng trực tiếp trên `microsoft/vidur` (MLSys '24)**; loại `LLMServingSim` (quá chậm/nặng C++), `Splitwise-sim` (thiếu chunked prefill), `GenZ` đơn lẻ (không có hàng đợi). Giữ Phương án B chỉ như dự phòng rất hiếm gặp. |
| **S2** | **Hạ tầng chạy mô phỏng** | Máy PC **Ubuntu + AMD Ryzen 7 9800X3D + 64GB DDR5 + 100GB SSD**; song song hóa RART trên 8–12 CPU workers. Phạm vi Đồ án Chuyên ngành (ĐACN) tập trung trọn vẹn trên Simulator `Vidur`; triển khai thực tế trên GPU rời (`RTX 5080 16GB` / cụm GPU với vLLM/SGLang — Phase E) định vị cho giai đoạn **Đồ án Tốt nghiệp (ĐATN)**. |
| **S3** | **Độ chi tiết GPU & KV-Cache** | **Giữ nguyên 100% lõi Vidur** (*Continuous Batching*, *Chunked Prefill* kiểu Sarathi, *Block-based KV-Cache `MemoryPlanner`*, *Preemption*); ghi minh bạch Vidur `main` không mô phỏng *prefix reuse* (khớp `D3` & `Limitation.md — L2`). |
| **S4** | **Tích hợp Tín hiệu HPC ($\rho_t$)** | Nối trực tiếp áp lực phần cứng GPU thật $\rho_t = \max(\text{KV\_Block\_Util}(t), \text{Normalized\_Batch\_Pressure}(t))$ với $\kappa_{\text{ref}} = 4$ từ Vidur vào nội suy lồi $w_{k,0}(\rho_t)$ (chấm dứt coi GPU là hộp đen). |
| **S5** | **Cấu hình GPU & Model** | Trục chính (Bước 1–4): **`1× A100 80GB` (`Meta-Llama-3-8B`, `TP=1`)**. Cụm mở rộng HPC (**Bước 4.5**): chạy tách biệt **`1× / 2× / 4× A100 80GB`** theo mô hình **Push `LOR` nguyên bản Vidur + Local Priority Queue** (giữ nguyên $S_{\min}^{\text{Partial}}$); tùy chọn `4× A100 TP=4` với `Meta-Llama-3-70B` / `Qwen-72B` khi có thời gian. |
| **S6** | **Kiến trúc tích hợp & Kiểm định** | Cô lập mã mới trong 1 gói plugin với đúng **3 điểm móc** (`WorkflowDAGManager`, `ToolCallCompleteEvent`, `WorkflowPriorityReplicaScheduler`), bắt buộc vượt qua **Unit Test tương đương 100.00% với Vidur gốc** trước khi chạy Ablation. |
| **S7** | **Tách Hàm Ước lượng Độ trễ Bậc 2 $O(1)$ & Đo Overhead** | Scheduler dùng **Hàm ước lượng độ trễ bậc 2 (*Analytical Quadratic Latency Estimator*) $O(1)$** (Continuum §5.2, khớp offline trên bảng profiling `Vidur`) để ước lượng $\hat{w}_v$ (< 1 µs/nút), tách sạch khỏi Random Forest `ExecutionTimePredictor` của lõi Vidur để không gây méo mó tốc độ và kết quả đo **RQ6 / H5** *(chỉ giữ tên gọi `Sequence-Length Proxy Model` cho riêng khâu dự đoán $\hat{L}_{\text{out}}$)*. |

---

## 7. Kết luận
Tài liệu này khép lại bộ **3 cột mốc nền tảng của Giai đoạn 1 (`Methodology_Resolution.md`, `Dataset_Benchmark_Resolution.md`, `Simulator_Resolution.md`)**. Với lõi phần cứng được bảo chứng bởi **Microsoft Vidur (MLSys '24)**, Hàm ước lượng độ trễ bậc 2 (*Analytical Quadratic Latency Estimator*) $O(1)$ tách sạch cho Scheduler, phản hồi áp lực VRAM $\rho_t$ thật, kiến trúc 3 điểm móc dễ giám sát và bước mở rộng đa GPU (`1× / 2× / 4× A100`), toàn bộ hạ tầng mô phỏng đã hoàn thiện khép kín và được kiểm định đối chiếu tại [Self_Review.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Self_Review.md).
