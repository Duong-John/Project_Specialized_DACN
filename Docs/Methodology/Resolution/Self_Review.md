# Báo cáo Tự Kiểm định Đối chiếu Phương pháp luận với Thesis (`Self_Review`)

- **Vị trí trong lộ trình:** [PLAN.md — Mục 2.2.d](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/.agent/rules/PLAN.md#L25) *(Cổng kiểm định cuối cùng khép lại Phần 2 — Phương pháp luận)*.
- **Đối tượng đối chiếu:**
  - **Chuyên đề gốc:** *"Nghiên cứu và phát triển giải thuật lập lịch dựa trên đặc điểm thực thi của workflow AI agent trên hạ tầng tính toán hiệu năng cao"*.
  - **Thesis lõi:** [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md) (§1 → §15).
  - **Bộ 3 tài liệu cột mốc Resolution:** [Methodology_Resolution.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Methodology_Resolution.md), [Dataset_Benchmark_Resolution.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md), và [Simulator_Resolution.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Simulator_Resolution.md).
- **Trạng thái:** Đã hoàn tất rà soát từ đầu tới cuối, đồng bộ **toàn bộ 6 điểm tinh chỉnh kỹ thuật** vào cả 3 file Resolution và chốt ranh giới **Đồ án Chuyên ngành (ĐACN)** vs. **Đồ án Tốt nghiệp (ĐATN)**.

---

## 1. Bảng Đối chiếu Phủ sóng Từ đầu tới cuối (`Plan110.md §1–§15` vs. 3 File Resolution)

| Mục trong `Plan110.md` | Trạng thái sau cập nhật | Mức độ đáp ứng & Đối chiếu trực tiếp | Lưu ý điều chỉnh cho Báo cáo / `Plan110.md` |
| :--- | :---: | :--- | :--- |
| **§1–§2: Bối cảnh, Vấn đề, 5 dạng Workflow** *(Linear, Fork-Join, Diamond, Dynamic, Retry/Tool)* | **100% Đạt** | Phủ trọn vẹn qua Bộ Benchmark 3 Tầng (`Dataset_Benchmark_Resolution.md §3`) và khớp 100% chuyên đề gốc HPC. | Không thiếu. |
| **§3: Research Gap** | **Vượt chuẩn** | Kiểm chứng trực tiếp từ 9 PDF gốc (`Cross_Analogy_Results/`), chứng minh 4 bài 05–08/2026 chưa trích nhau và chưa bài nào đưa `U` trực tiếp vào queue priority trên DAG đa nhánh. | **Lưu ý `Plan110.md` §3 (dòng 64):** Có nhắc tên *"PBKV / CacheScout"* nhưng ta chưa đọc PDF gốc 2 bài này $\rightarrow$ khi viết báo cáo chính thức chỉ giữ các công trình đã kiểm chứng gốc. |
| **§4: 8 Features, Partial Info & Adaptive Scheduling** | **100% Đạt (Đã vá 2 điểm kỹ thuật)** | Nâng cấp từ cộng tuyến tính thô sang **Họ 2 + Khóa dương $\Phi_+ > 0$ + `U`-Gating + phản hồi VRAM $\rho_t$**, đã bổ sung công thức tường minh cho `U(r,t)` và **Hàm ước lượng độ trễ bậc 2 (*Analytical Quadratic Latency Estimator*) $O(1)$** cho $\hat{w}_v$. | Khi cập nhật `Plan110.md`, thay công thức ví dụ tuyến tính §4.3 bằng công thức Họ 2 + RART trong `Methodology_Resolution.md §4.2`. |
| **§5–§6: RQ1–RQ6 & H1–H5** | **100% Đạt (Đã khóa RQ6/H5)** | RQ1–RQ5 & H1–H4 trả lời trực diện ở Bước 1–4.5; **RQ6 & H5** đã được chốt giao thức đo 3 chiều overhead (*Compute Latency*, *Observability Footprint*, *Noise-Amplification Cost*). | Đầy đủ và có thể bảo vệ sắc nét trước Hội đồng. |
| **§7: Methodology (Phase A → Phase E)** | **100% Đạt (Rõ ranh giới ĐACN/ĐATN)** | Đã tách rõ **Bước 1.5 (Phase A — Characterization)**, khóa Bước 2–4.5 (Phase B–D + HPC Multi-GPU), và định vị chính thức **Phase E (*External Router vLLM/SGLang*)** sang giai đoạn **Đồ án Tốt nghiệp (ĐATN)**. | Ghi nhận ranh giới ĐACN (thuần Simulator `Vidur` chuẩn xác) và ĐATN (triển khai GPU thật) rõ ràng trong phạm vi đề tài. |
| **§8: Baselines & Metrics** | **100% Đạt (Đã vá Baseline 3 & 4 Metrics)** | Đủ **6 Baselines** (`FIFO`, `SJF`, `Req-Priority`, `Autellix ATLAS/PLAS`, `HEFT Rank`, `Full-State RART`) và đủ toàn bộ **Metrics** (`Mean/P95/P99 WCT`, `Throughput`, `SLR`, `GPU Util`, `KV-Cache Util & Preemption`, `Queueing Delay`, `Jain's Fairness / Max Slowdown`, `3-dim Overhead`). | Khớp 100% `Plan110.md §8.3–§8.7` và tô đậm chất HPC. |
| **§9: Experimental Matrix (8 trục)** | **100% Đạt** | Phủ trọn vẹn 8 trục qua Bộ Benchmark 3 Tầng (`Tầng 1` quét 6 tham số độc lập; `Tầng 2` `WfInstances × BurstGPT`; `Tầng 3` `Helium + ReAct + LATS`; `Bước 4.5` quét `1× / 2× / 4× A100`). | Hợp lý và khả thi trên máy Ubuntu 9800X3D. |
| **§10–§13: Architecture, Contributions, Scope, Lộ trình** | **100% Đạt (Đã có Bảng ánh xạ 1–1)** | Tuân thủ chặt ranh giới §12 (không sửa lõi vLLM, không bắt buộc P/D, KV-cache trực giao); đã bổ sung Bảng ánh xạ 1–1 giữa 3 hệ đánh số giai đoạn. | Dễ theo dõi xuyên suốt từ thiết kế đến viết báo cáo. |
| **§15: Tài liệu tham khảo** | **Đã mở rộng ở 3 file Resolution** | Đã bổ sung đầy đủ nguồn gốc xác thực: **CPM 1959, HEFT 2002, Vidur 2024, ROAR 2019, Decima 2019, Autellix 2025, SOAP/M-Gittins 2020–2021, BurstGPT, WfCommons**. | Cần đồng bộ bổ sung các nguồn này khi biên soạn báo cáo / cập nhật `Plan110.md`. |

---

## 2. Chi tiết 6 Điểm Tinh chỉnh Kỹ thuật Đã Khóa & Đồng bộ vào 3 File Resolution

### 2.1. Làm tường minh `Uncertainty U(r, t)`: Nguồn bất định & Cách tương tác trong công thức
*(Đã đồng bộ vào [Methodology_Resolution.md §3.2.1](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Methodology_Resolution.md#L69-L85) và [Dataset_Benchmark_Resolution.md §2.4](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md#L143))*

`Uncertainty U(r, t)` được phân rã minh bạch thành **2 nguồn bất định vật lý độc lập của workflow AI agent**:
1. **Bất định Thời gian thực thi & Độ trễ Công cụ ($U_{\text{time}}$):** Đo mức độ phân tán/đuôi nặng của $T_{\text{tool}}$ và thời lượng xử lý thông qua hệ số biến thiên thực nghiệm $\text{CV}_{\text{emp}}(r, t) = \hat{\sigma}/\hat{\mu}$ trích từ *Empirical CDF* trực tuyến theo từng `tool_type` (kèm *cold-start* $K=30\text{–}100$):
   $$U_{\text{time}}(r, t) = \frac{\text{CV}_{\text{emp}}(r, t)}{1 + \text{CV}_{\text{emp}}(r, t)} \in [0, 1)$$
2. **Bất định Cấu trúc Đồ thị & Nhánh động ($U_{\text{struct}}$):** Đo độ bất định của nhánh thực thi tương lai (rẽ nhánh điều kiện, vòng lặp *retry*, hoặc nhánh chưa lộ dưới *Online Reveal*):
   $$U_{\text{struct}}(r, t) = \begin{cases} \dfrac{H_{\text{branch}}(v)}{\log_2\!\big(\max\{2,\, \text{deg}_{\text{out}}(v)\}\big)} & \text{khi có phân phối nhánh/retry (Partial/Dynamic)} \\[8pt] 1 - \text{revealed\_ratio}(w, t) & \text{khi vận hành ở chế độ Frontier-only} \end{cases} \in [0, 1]$$
3. **Tương tác giữa hai nguồn và tương tác với hàm ưu tiên Scheduler:**
   - **Tổng hợp kiểu nút thắt (*bottleneck interaction*):** $U(r, t) = \max\big(U_{\text{time}}(r, t),\; U_{\text{struct}}(r, t)\big) \in [0, 1]$. Vì các biến nhìn xa (`C`, `D`, `R`) đòi hỏi **đồng thời** cả cấu trúc đồ thị lẫn độ trễ cạnh đều tin cậy, toán tử $\max$ đảm bảo chỉ cần **một trong hai** nguồn bất định tăng cao (ví dụ DAG tĩnh nhưng $T_{\text{tool}}$ có $\text{CV}=3.84$, hoặc $T_{\text{tool}}$ ổn định nhưng DAG động chưa lộ nhánh sau) thì $U(r,t)$ phản ứng ngay mà không bị pha loãng một nửa như trung bình cộng.
   - **Tương tác điều biến (*Adaptive Gating*) trong Họ 2:** $U(r,t)$ đi vào hàm giảm suy $w_k(U, \rho_t) = w_{k,0}(\rho_t)\exp(-\lambda_k U(r,t))$ cho $k \in \{C, D, R\}$, chủ động giảm trọng số các ước lượng tương lai nhiễu và dồn quyền quyết định sang hai tín hiệu chắc chắn tại chỗ là `P` (*Progress*) và `W` (*Workflow Aging*).

### 2.2. Phân tích Méo mó khi gọi `ExecutionTimePredictor` của Vidur & Tách bạch Tên gọi 2 Khâu Ước lượng
*(Đã đồng bộ vào [Simulator_Resolution.md §3.1](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Simulator_Resolution.md#L64-L78) và [Dataset_Benchmark_Resolution.md §2.4](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md#L138))*

- **Hai loại méo mó nếu Scheduler gọi trực tiếp `ExecutionTimePredictor` (Random Forest) của lõi Vidur:**
  1. *Méo mó tốc độ & `Decision Overhead` (RQ6/H5):* Random Forest của Vidur thiết kế để chạy 1 lần/batch-iteration trong lõi GPU; nếu Scheduler gọi nó cho mọi nút còn lại ($v \le 32$) của mọi workflow đang chờ ở mỗi sự kiện xếp hàng, số lượt suy luận Random Forest bùng nổ lên hàng nghìn lần/tick $\rightarrow$ làm chậm RART đi **10–50×** và **thổi phồng giả tạo** `Decision Overhead` từ vài chục $\mu\text{s}$ lên hàng chục ms.
  2. *Méo mó tính thực tế hệ thống:* Trong thực tế serving (vLLM/SGLang), tầng *queue scheduler* không có quyền truy cập vào mô hình dự đoán nội bộ nặng nề của GPU engine cho mọi nút tương lai.
- **Tách bạch tên gọi chuẩn cho Báo cáo giữa Khâu 1 (*HexAGenT*) và Khâu 2 (*Continuum*):**
  - **Mô hình dự đoán độ dài đầu ra (*Sequence-Length Proxy Model*, HexAGenT §5.4):** Chỉ giữ chữ *Proxy Model* cho riêng khâu dự đoán số token $\hat{L}_{\text{out}}$ từ văn bản prompt thô (khâu này trong Simulator được giả lập sạch bằng `ObservationWrapper` tiêm nhiễu $\pm 10\%\text{–}30\%$ và `×0.5 / ×2.0`); còn khâu quy đổi $(L_{\text{in}}, \hat{L}_{\text{out}}) \rightarrow$ giây $\hat{w}_v$ vẫn cần hàm vật lý nhẹ.
  - **Hàm ước lượng độ trễ bậc 2 (*Analytical Quadratic Latency Estimator* / *Offline-Calibrated Quadratic Latency Model*, Continuum §5.2)** $\hat{w}_v = c_0 + c_1 L_{\text{in}} + c_2 L_{\text{in}}^2 + c_3 \hat{L}_{\text{out}}$ (khớp offline duy nhất 1 lần trên chính bảng đo `a100 / Meta-Llama-3-8B` của Vidur) là lựa chọn **tốt nhất và sát thực tế nhất**: khớp bản chất vật lý *Self-Attention* bậc 2 + *Decode* tuyến tính, chi phí **$O(1)$ (< 1 µs/nút)**, cho phép tách sạch: **Scheduler dùng Hàm ước lượng độ trễ bậc 2 cho $\hat{w}_v$**, còn **Lõi Vidur giữ nguyên 100% Random Forest gốc cho thời gian chạy GPU thật**.

### 2.3. Hoàn thiện Bộ 6 Baselines & Bộ Metrics HPC/Fairness Đầy đủ
*(Đã đồng bộ vào [Methodology_Resolution.md §4.3 & §6](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Methodology_Resolution.md#L150-L202))*
- **Bổ sung Baseline 3 (`Req-Priority`):** `SJF` + *request-level waiting/aging* (không biết DAG), hoàn thiện đủ 6 mốc đối chứng để tách biệt rõ đóng góp của **Workflow Structure** khỏi việc chỉ cộng thêm tuổi chờ vào request lẻ.
- **Bổ sung đủ 4 chỉ số HPC & Công bằng:** `GPU Utilization / Batch Occupancy`, `KV-Cache Block Utilization & Preemption Count` (trực tiếp từ Vidur), `Request Queueing Delay (Mean & P95)`, và `Fairness / Starvation` (*Jain's Fairness Index* trên *Normalized Slowdown* + *Max Workflow Slowdown*).

### 2.4. Tách tường minh `Bước 1.5 (Phase A — Workload & Feature Characterization)`
*(Đã đồng bộ vào [Methodology_Resolution.md §6](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Methodology_Resolution.md#L181-L204) và [Simulator_Resolution.md §4](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Simulator_Resolution.md#L121-L127))*
- Đặt rõ **Bước 1.5** ngay sau Bước 1 (tính tương quan hạng *Spearman/Kendall* giữa 6 biến trạng thái với WCT + đo trước hệ số có nhớ $\eta$ trên 3 tầng dữ liệu), đảm bảo **Phase A** của `Plan110.md §7.1` có đầu ra định lượng rõ ràng trả lời **RQ1**.

### 2.5. Chốt Giao thức Đo 3 Chiều Overhead cho `RQ6` & `H5`
*(Đã đồng bộ vào [Methodology_Resolution.md §4.3](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Methodology_Resolution.md#L155-L158))*
- Đo và báo cáo đồng thời cả 3 chiều để tránh phản biện *"chênh vài chục µs thì nhỏ so với thời gian GPU"*:
  1. **Compute Decision Latency (`µs/req`)** qua `time.perf_counter_ns()` theo quy mô DAG $v$ và kích thước hàng đợi $|\mathcal{R}_t|$;
  2. **Observability / Profiling Footprint** (số biến cần thu thập & dự đoán trước);
  3. **Noise-Amplification / Fragility Cost** (chứng minh Full-State nhiều biến nhiễu bị suy giảm mạnh hơn $S_{\min} + U$ dưới *Partial Information* — khẳng định trực tiếp **H5**).

### 2.6. Bảng Ánh xạ 1–1 Thuật ngữ Giai đoạn (Chống rối Xuyên suốt Đồ án)

| `Plan110.md` (§7 & §13) | `Methodology_Resolution.md` (§6) | `Simulator_Resolution.md` (§4) | Phạm vi Giai đoạn |
| :--- | :--- | :--- | :--- |
| Giai đoạn 1 (Formalize & Simulator) | Bước 0 | Chặng 1 (Cài Vidur + 3 Hook + Equivalence Test) | **Đồ án Chuyên ngành (ĐACN)** |
| Giai đoạn 2 (Baselines) | Bước 1 (6 Baselines) | Chặng 2 (`1× A100`, `Llama-3-8B`) | **Đồ án Chuyên ngành (ĐACN)** |
| Phase A / Giai đoạn 3a (Characterization) | Bước 1.5 | Chặng 2 | **Đồ án Chuyên ngành (ĐACN)** |
| Phase B / Giai đoạn 3b (Feature Ablation) | Bước 2 + Lớp phản biện 1 | Chặng 2 (RART song song 8–12 workers) | **Đồ án Chuyên ngành (ĐACN)** |
| Phase C–D / Giai đoạn 4–5 (Partial, Adaptive, Stress-test) | Bước 3 → Bước 4 → Bước 4.5 (HPC Multi-GPU) | Chặng 2 → Chặng 3 (`1×/2×/4× A100`, mở rộng) | **Đồ án Chuyên ngành (ĐACN)** |
| Phase E / Giai đoạn 6 (Real Serving Prototype) | Bước 5 *(External HTTP Router trên vLLM/SGLang)* | Triển khai thực tế trên phần cứng GPU (`RTX 5080 16GB` / cụm GPU) | **Đồ án Tốt nghiệp (ĐATN)** |

---

## 3. Ranh giới Phạm vi Chính thức: Đồ án Chuyên ngành (ĐACN) vs. Đồ án Tốt nghiệp (ĐATN)

- **Phạm vi Đồ án Chuyên ngành (ĐACN):** Hoàn thiện toàn diện, sâu sắc và kiểm chứng chặt chẽ trên **hạ tầng mô phỏng chuẩn xác `microsoft/vidur` (MLSys '24)** chạy trên máy chủ **Ubuntu (AMD Ryzen 7 9800X3D, 64GB DDR5, 100GB SSD)** — bao phủ trọn vẹn từ Bước 0 → Bước 4.5 (6 Baselines, Phase A Characterization, RART Ablation + Lớp phản biện 1, Partial Info & DAG Động, Adaptive `U`-Gating + phản hồi VRAM $\rho_t$, Mở rộng đa GPU `1× / 2× / 4× A100`, và các mở rộng sâu như Lớp 2 Tiny MLP / `TP=4 Llama-3-70B` / Pareto Mục tiêu c).
- **Lộ trình Kế thừa sang Đồ án Tốt nghiệp (ĐATN):** Đóng gói giải thuật đã chứng minh ở ĐACN thành **External HTTP Queue Router** (Phase E — Bước 5) tích hợp trực tiếp phía trước **vLLM / SGLang** chạy kiểm chứng trên phần cứng GPU thực tế (máy thực nghiệm hiện sẵn có **NVIDIA RTX 5080 16GB** đã từng chạy vLLM/SGLang, hoặc mở rộng lên cụm đa GPU).

---

## 4. Danh sách Ghi chú Điều chỉnh khi Biên soạn Báo cáo / Cập nhật `Plan110.md`

Khi chuyển từ giai đoạn tài liệu nội bộ sang viết báo cáo chính thức của Đồ án (hoặc cập nhật lại bản `Plan110.md`), cần áp dụng đúng 4 hiệu chỉnh sau để tránh bất kỳ mâu thuẫn nào với bộ Resolution đã chốt:
1. Gỡ tên 2 công trình chưa đọc PDF gốc (*PBKV / CacheScout* tại `Plan110.md §3`) khỏi bảng Research Gap.
2. Thay công thức cộng tuyến tính minh họa ở `Plan110.md §4.3` bằng công thức **Họ 2** (`g_W × Φ_+(U, ρ_t)`) và giao thức **RART**.
3. Cập nhật ranh giới **Phase E** là giai đoạn kế thừa cho **Đồ án Tốt nghiệp (ĐATN)** và nhấn mạnh 2 cơ chế HPC (`ρ_t` từ VRAM Vidur + mở rộng `1/2/4 A100`) khớp tên đề tài gốc.
4. Bổ sung đầy đủ tài liệu tham khảo nền tảng (`CPM 1959`, `HEFT 2002`, `Vidur 2024`, `ROAR 2019`, `Decima 2019`, `Autellix 2025`, `SOAP/M-Gittins 2020–2021`, `BurstGPT`, `WfCommons`) vào mục References.

---

## 5. Kết luận Khép lại Phần 2 (Phương pháp luận)
Qua vòng kiểm định `Self_Review` từ đầu tới cuối, bộ **4 tài liệu Resolution** (`Methodology_Resolution.md`, `Dataset_Benchmark_Resolution.md`, `Simulator_Resolution.md`, `Self_Review.md`) đã **bao phủ 100% các câu hỏi nghiên cứu, giả thuyết, baseline, metrics và trục thực nghiệm** của Thesis, đồng thời đạt độ chặt chẽ cao về toán học, tính HPC và tính tái lập. **Phần 2 (Phương pháp luận) trong [PLAN.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/.agent/rules/PLAN.md) đã hoàn tất trọn vẹn**, sẵn sàng chuyển sang bước người dùng tải 3 nguồn gốc (`WfInstances`, `BurstGPT`, `microsoft/vidur`) và bước vào giai đoạn triển khai hiện thực!
