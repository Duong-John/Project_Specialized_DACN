# Quyết định Phương pháp luận Cốt lõi: Chuẩn hóa State, Kiến trúc Scheduler & Giao thức Thực nghiệm (`Methodology_Resolution`)

- **Vị trí trong lộ trình:** [PLAN.md — Mục 2.2.a](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/.agent/rules/PLAN.md#L22) *(Cột mốc nền tảng — Fundamental Milestone)*.
- **Tài liệu đầu vào:** [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md) và bộ 5 tài liệu tổng hợp khảo sát chéo trong `Docs/Methodology/Cross_Analogy_Results/` ([Discrete_Analogy.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Discrete_Analogy.md), [Cross_Analogy.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Cross_Analogy.md), [Data_Benchmark.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Data_Benchmark.md), [Cross_Cited.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Cross_Cited.md), [Other_Methods.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Other_Methods.md)).
- **Trạng thái:** Đã thảo luận phản biện và thống nhất hoàn chỉnh làm **cột mốc chuẩn** cho các bước 2.2.b (`Dataset_Benchmark_Resolution.md`), 2.2.c (`Simulator_Resolution.md`) và toàn bộ các giai đoạn thực nghiệm sau.

---

## 1. Tuyên ngôn Định vị Nghiên cứu & Điều chỉnh Trình tự Kỹ thuật

### 1.1. Bối cảnh và Nhận định Thẳng thắn về Tên Đề tài gốc vs. `Plan110.md`
Tên đề tài chính thức của Đồ án chuyên ngành là:
> **"Nghiên cứu và phát triển giải thuật lập lịch dựa trên đặc điểm thực thi của workflow AI agent trên hạ tầng tính toán hiệu năng cao"**

Trong khi đó, tài liệu định hướng [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md) chốt hướng **Minimal Sufficient Workflow State + Adaptive Scheduling under Partial Information**. Sau khi hoàn tất khảo sát sâu 9 công trình trong Mục 1 & Mục 2.1, ta nhận thấy hai sự thật khoa học quan trọng:
1. **Khoảng trống thuật toán lớn nhất nằm ở lập lịch thích nghi cho DAG động / quan sát một phần:** Trong 7 bài LLM Agent Serving gần đây, đa số (5/7 bài) vẫn giả định DAG tĩnh hoặc chuỗi ReAct tuần tự. Chỉ duy nhất **HexAGenT** xử lý *online-revealed DAG* thực sự, nhưng lại bỏ qua độ trễ công cụ $T_{\text{tool}}$ và chưa có cơ chế thích nghi theo độ bất định `U`. **Chưa có công trình nào trong cả 9 bài** đưa trực tiếp tín hiệu bất định `U` vào hàm ưu tiên hàng đợi thích nghi trên DAG đa nhánh.
2. **Vị trí hợp lý của *Minimal Sufficient State* trong kỹ thuật hệ thống:** Nếu đặt việc "lọc tập State tối giản" tách rời như một bài toán đứng trước cả thiết kế kiến trúc thuật toán, đề tài dễ tạo cảm giác chỉ là thực nghiệm chọn đặc trưng trên một công thức cộng tuyến tính đơn giản. Trong các công trình hệ thống uy tín (như HEFT §6, FATE Tables 3 & 10, TOPAS Fig. 5), phân tích tối giản đặc trưng là **cơ sở thiết kế và bước tối ưu hóa công thức** nhằm chứng minh giải thuật đề xuất đạt hiệu năng sát mốc giàu thông tin nhưng gọn nhẹ và có *overhead* thấp.

### 1.2. Tuyên bố Trình tự Kỹ thuật Thống nhất (Không thay đổi Thesis)
Đồ án **giữ nguyên toàn bộ 6 câu hỏi nghiên cứu (RQ1–RQ6) và 5 giả thuyết (H1–H5)** của [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md#L118-L136), nhưng tổ chức lại **góc nhìn và trình tự kỹ thuật** sao cho ăn khớp 100% với tên Đồ án gốc:
- **Trái tim thuật toán (*Algorithmic Core*):** Thiết kế và phát triển **Giải thuật Lập lịch Thích nghi theo Độ bất định cho Workflow AI Agent động trên môi trường Quan sát Một phần** (*Uncertainty-Aware Adaptive Workflow Scheduler*).
- **Chân đế khoa học & Tối ưu công thức (*Empirical Justification*):** Sử dụng khung chuẩn hóa State và giao thức *Ablation* công bằng (**RART**) để: *(i)* tối ưu gọn không gian trạng thái của giải thuật về tập **Minimal Sufficient State** ($S_{\min}$), và *(ii)* chứng minh định lượng lợi thế của cơ chế thích nghi theo `U` khi chuyển từ DAG tĩnh sang DAG động có nhiễu và $T_{\text{tool}}$ biến thiên.

### 1.3. Nguyên tắc Một Kiến trúc Duy nhất cho cả Full và Partial (*Unified Scheduler with Graceful Degradation*)
Đồ án **KHÔNG** xây dựng hai bộ lập lịch tách biệt cho chế độ *Full DAG* và *Partial Information*. Toàn hệ thống chỉ sử dụng **một kiến trúc giải thuật duy nhất**, nhận đầu vào là góc nhìn đồ thị quan sát được tại thời điểm $t$, ký hiệu $\mathcal{I}_t$:
- **Vai trò vận hành (*Graceful Degradation*):** Nếu hệ thống AI agent khai báo trước toàn bộ DAG ($\mathcal{I}_t = G_{\text{full}}$), giải thuật tự động khai thác đầy đủ cấu trúc đường găng. Nếu agent chạy động (ReAct / LATS / nhánh điều kiện) chỉ lộ dần biên sẵn sàng ($\mathcal{I}_t = G_{\text{revealed}}(t)$), **chính công thức đó** tự co về phần đã lộ, đồng thời độ bất định $U(r,t)$ tăng lên làm bộ lập lịch tự động giảm phụ thuộc vào ước lượng xa và chuyển trọng tâm sang các tín hiệu quan sát chắc chắn.
- **Vai trò thực nghiệm của chế độ `Full DAG`:** Chế độ `Full DAG` đóng vai trò **Mốc trần thông tin (*Information Upper Bound*)** giúp: *(1)* phát hiện các State dư thừa ngay ở điều kiện lý tưởng (ví dụ quan hệ trùng lặp giữa `P` và `R`), và *(2)* làm chuẩn đo mức suy giảm hiệu năng (*Degradation Benchmark*) khi bịt dần thông tin từ `Full → Partial H-hop → Frontier-only`.

---

## 2. Ba Cạm bẫy Phương pháp luận cần Khóa chặt trước Hội đồng

Dựa trên phân tích xung đột trong [Cross_Analogy.md (§2)](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Cross_Analogy.md#L26-L64), nếu giữ nguyên cách làm ngây thơ bằng công thức cộng tuyến tính cố định trong [Plan110.md (§4.3)](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md#L110-L114), thực nghiệm *Ablation Study* sẽ gặp **3 lỗ hổng chí mạng**:

1. **Cạm bẫy 1 — Thiên lệch do định nghĩa yếu (*Operationalization Bias*):**
   - Nếu mô hình hóa một State bằng công thức có khuyết điểm cố hữu (ví dụ dùng `Total Float` $\text{TF}=0$ của CPM 1959 khiến nút găng của workflow dài 10s và workflow ngắn 2s có điểm bằng nhau; hoặc dùng *unweighted depth* của Helium bỏ qua trọng số thời gian; hoặc nhầm `W` với $C_{\text{wait}}$ chờ GPU rảnh của FATE), State đó sẽ bị đánh giá thấp một cách oan uổng trong *Ablation Study*.
2. **Cạm bẫy 2 — Lỗi "bỏ State nhưng giữ nguyên trọng số" (*Weight-Coupling Confounding*):**
   - Nếu tìm một bộ trọng số cố định $(\alpha, \beta, \gamma, \delta, \varepsilon, \zeta)$ cho Full-State rồi đơn giản gán $\delta = 0$ để đánh giá tập thiếu `R`, sự sụt giảm hiệu năng bị trộn lẫn giữa *giá trị thông tin thực sự của `R`* và *việc các trọng số còn lại không còn tối ưu*.
   - **Tiền lệ học thuật chứng minh:** Công trình **ROAR — RemOve And Retrain** (Hooker, Erhan, Kindermans, & Kim, *NeurIPS 2019*, [arXiv:1806.10758](https://arxiv.org/abs/1806.10758)) chứng minh việc loại bỏ đặc trưng mà đóng băng trọng số tạo ra nhiễu lệch phân phối; để đo đúng giá trị thông tin của từng tập con đặc trưng, bắt buộc phải **tối ưu/huấn luyện lại mô hình** cho mỗi tập con bị lược bỏ rồi mới kiểm thử trên tập độc lập.
3. **Cạm bẫy 3 — Ép các quan hệ phi tuyến & xung đột dấu vào phép cộng tuyến tính (*Structural Mismatch*):**
   - **Xung đột dấu của `R` và `P`:** Tối ưu Mean WCT (nguyên lý **SRPT** và hệ số có nhớ $\eta > 0$ của **Continuum**) cần ưu tiên việc còn ít (`R` nhỏ / `P` lớn); trong khi tối ưu P99/SLO (**SAGA AFS**, **HexAGenT LLF**) lại đặt `R` hoặc thời gian đã trôi ở tử số theo dạng tỷ số. Ngoài ra, ở *Full DAG*, $P = 1 - R/W_w$ dư thừa toán học, nhưng ở *Partial Info* thì `P` (đã quan sát chắc chắn) tách biệt hoàn toàn với `R` (ước lượng có nhiễu).
   - **Bản chất NHÂN của cơ chế chống bỏ đói (`W`):** **TOPAS (Eq. 12)** chứng minh hàm già hóa logarit dạng nhân bảo vệ đuôi P95/P99 tốt hơn phép cộng tuyến tính thô (vốn dễ bị quá yếu không cứu được đuôi, hoặc quá mạnh biến thành FIFO).
   - **Bản chất ĐIỀU BIẾN (*Meta-state*) của `Uncertainty (U)`:** Không có cơ sở logic để cộng thẳng $+\zeta U$ (việc càng bất định không tự nhiên phải chạy trước hay chạy sau). Vai trò đúng bản chất của `U` là **cổng điều chỉnh độ tin cậy (*confidence modulator*)** lên trọng số của các biến ước lượng tương lai (`C`, `D`, `R`).

---

## 3. Chuẩn hóa Định nghĩa 8 Features (Phương án Canonical Grounded + Information-Projection)

### 3.1. Lý do chọn Phương án Lai (*Canonical Grounded + Information-Projection*)
Thay vì *(1) Mượn chắp vá nguyên bản* (gây lệch thứ nguyên giây vs. số nút và gãy khi chuyển sang Partial Info) hoặc *(2) Tự định nghĩa tùy ý* (khó chứng minh tính đại diện cho literature), Đồ án áp dụng **Phương án 3**:
1. Chọn **1 định nghĩa chuẩn tắc (Canonical)** có cơ sở mạnh nhất từ 9 bài báo cho từng State (nêu rõ lý do loại các biến thể có nhược điểm).
2. Định nghĩa tường minh **phép chiếu theo mức thông tin quan sát** $\mathcal{I}_t \in \{\text{Full}, \text{Partial-}H, \text{Frontier-only}\}$ để cùng 1 công thức vận hành mượt ở mọi chế độ.
3. Chuẩn hóa thứ nguyên đồng nhất trong hàng đợi sẵn sàng $\mathcal{R}_t$ về `[0, 1]`.
4. Khóa tính khách quan bằng **Kiểm thử nhạy cảm định nghĩa (Lớp phản biện 1)** ở Mục 5.

### 3.2. Phân tách 4 Vai trò Chức năng của 8 Features

| Nhóm vai trò | Feature (từ `Plan110.md`) | Định nghĩa chuẩn tắc (*Canonical Operationalization*) & Giải thích ký hiệu | Cơ sở trích dẫn chính | Phép chiếu theo mức thông tin $\mathcal{I}_t$ |
| :--- | :--- | :--- | :--- | :--- |
| **Nhóm 1: Ràng buộc khả thi** *(Feasibility Gate — luôn bật)* | **1. Dependency / Readiness** | Tập nút sẵn sàng tại thời điểm $t$: $\mathcal{R}_t = \{v \notin \mathcal{C}_t : \text{Pa}(v) \subseteq \mathcal{C}_t\}$, trong đó $\mathcal{C}_t$ là tập nút đã hoàn tất, $\text{Pa}(v)$ là tập nút cha (hỗ trợ ngữ nghĩa hội tụ AND và rẽ nhánh OR). | **HexAGenT (§4.1)**, **FATE (§2)**, **KVFlow (§3.1)**, **CPM/HEFT**. | Luôn quan sát chính xác tại biên chạy (*runnable frontier*) ở mọi chế độ; mọi scheduler kể cả FIFO đều chỉ chọn nút từ $\mathcal{R}_t$. |
| **Nhóm 2: 5 Biến Trạng thái Ưu tiên** *(Core States — đối tượng chính của RART Ablation)* | **2. Criticality (`C`)** | **Đường găng có trọng số còn lại (*Weighted Remaining Critical Path*):** $C(v, t \mid \mathcal{I}_t) = \hat{w}_v + \max_{u \in \text{Succ}_{\mathcal{I}_t}(v)} \big(\hat{d}_{\text{tool}}(v, u) + C(u, t \mid \mathcal{I}_t)\big)$, với $\hat{w}_v$ là thời lượng LLM ước lượng của nút $v$ (giây), $\hat{d}_{\text{tool}}(v, u)$ là độ trễ công cụ/cạnh giữa $v$ và $u$ (giây), $\text{Succ}_{\mathcal{I}_t}(v)$ là tập nút con nhìn thấy được. | **HEFT (Eq. 8 — `rank_u`)**, **CPM (1959 — `b-level`)**, **TOPAS (Eq. 5–6)**. *(Loại `TF=0` vì không phân biệt được workflow dài–ngắn; loại unweighted depth vì bỏ trọng số).* | • *Full:* Đường găng tới nút đích.<br>• *Partial-$H$:* Cắt cụt tại độ sâu $H$ tầng ($H=1,2$ theo FATE Table 10).<br>• *Frontier-only:* Co về $\hat{w}_v$ (hoặc kết hợp đường găng phần đã lộ $H_w(t)$ kiểu HexAGenT). |
| | **3. Downstream Impact (`D`)** | **Số nút kế tiếp được mở khóa ngay (*Immediate Unlockable Fan-out*):** $D(v, t \mid \mathcal{I}_t) = \sum_{u \in \text{Succ}_{\mathcal{I}_t}(v)} \mathbb{I}\big[\text{Pa}(u) \setminus \{v\} \subseteq \mathcal{C}_t\big]$, trong đó hàm chỉ thị $\mathbb{I}[\cdot] = 1$ nếu hoàn thành $v$ làm nút con $u$ lập tức sẵn sàng (tách đúng ngữ nghĩa *fork* và *join*). | **TOPAS (Eq. 11 — $n_a(t)$)**, **FATE (Table 10: $H=1,2$ đủ thu lợi ích)**. | • *Full & Partial-$H$ ($H \ge 1$):* Tính chính xác trên tầng kề kế tiếp.<br>• *Frontier-only:* Bằng $0$ (chưa lộ nút con). |
| | **4. Workflow Progress (`P`)** | Tiến độ đã hoàn thành của workflow $w$ chứa nút $v$: $P(w, t \mid \mathcal{I}_t) = \frac{S_w(t)}{S_w(t) + \hat{R}(w, t \mid \mathcal{I}_t)}$ dưới *Full DAG*; hoặc dùng chính dịch vụ/số bước đã tích lũy $S_w(t)$ kết hợp dấu hệ số có nhớ $\eta = -\text{Corr}(k, N-k)$ dưới *Partial / Frontier-only*. | **Continuum (§4.1 — hệ số $\eta$)**, **TOPAS (Eq. 4–6)**, **Autellix ([arXiv:2502.13965](https://arxiv.org/abs/2502.13965) — PLAS/ATLAS)**. | **Giữ song song với `R`:** Ở *Full DAG* chứng minh $P \approx 1 - R/W_w$ (dư thừa); ở *Partial / Frontier* chứng minh $S_w(t)$ là tín hiệu chắc chắn không bị nhiễu ước lượng. |
| | **5. Remaining Work (`R`)** | **Tổng khối lượng ước lượng còn lại của workflow $w$:** $R(w, t \mid \mathcal{I}_t) = \sum_{u \in \text{Pending}_{\mathcal{I}_t}(w)} \hat{w}_u$ (tính bằng giây GPU; khi có phân phối phần dư dùng kỳ vọng có điều kiện $\mathbb{E}[Z_{w,u}(t)]$). | **SAGA (Eq. 9 — `work_remain`)**, **TOPAS (Eq. 4 — $Z_{i,v}$)**, **HexAGenT (§4.2)**. | • *Full:* Tổng phần còn lại của cả DAG.<br>• *Partial-$H$:* Tổng nút đang chờ trong cửa sổ $H$ tầng.<br>• *Frontier-only:* Tổng các nút sẵn sàng hiện tại của $w$ (hoặc $\hat{w}_v$). |
| | **6. Waiting Time (`W`)** | **Tuổi chờ cấp Workflow (*Workflow-level Waiting / Elapsed*):** $W(w, t) = \frac{t - \tau_w}{H_{\text{age}}}$, trong đó $\tau_w$ là thời điểm workflow $w$ bắt đầu chờ (hoặc thời điểm đến $a_w$ của workflow) và $H_{\text{age}} > 0$ là hằng số chuẩn hóa thang thời gian già hóa (giây). | **TOPAS (Eq. 12 & Fig. 5)**, **HexAGenT (Eq. 2)**, **Continuum (§4.3)**. *(Loại $C_{\text{wait}}$ của FATE vì khác nghĩa).* | **Bất biến theo $\mathcal{I}_t$:** Luôn quan sát chính xác 100% ở mọi chế độ Full, Partial hay Frontier-only. |
| **Nhóm 3: Biến điều biến thích nghi** *(Adaptive Meta-State)* | **7. Uncertainty (`U`)** | Đại lượng không thứ nguyên chuẩn hóa $U(r, t) \in [0, 1]$ phản ánh mức độ thiếu chắc chắn của các ước lượng tương lai cho request $r$ thuộc workflow $w$: kết hợp *(i)* độ biến thiên thực nghiệm của thời lượng/độ trễ công cụ (từ **Empirical CDF** không tham số / hệ số biến thiên $\text{CV} = \sigma/\mu$ với cơ chế cold-start), và *(ii)* độ bất định cấu trúc (entropy rẽ nhánh $H_{\text{branch}}(v) = -\sum_u P(v\to u)\log P(v\to u)$ hoặc tỷ lệ phần đồ thị chưa lộ). | **Continuum (§4.2 — Empirical CDF)**, **SAGA (§3.2, Table 10 — $P(v\to u)$ & CV)**, **CPM (1959 — §I.2)**. *(Khoảng trống mới: lần đầu đưa trực tiếp vào queue scheduling).* | • *Full tĩnh & nhiễu thấp:* $U \to 0$.<br>• *Partial / DAG động / CV cao:* $U \to 1$, kích hoạt cơ chế giảm tin vào ước lượng xa. |
| **Nhóm 4: Tầng trực giao** *(Orthogonal Scope — cố định nền)* | **8. Cache / KV State** | Giữ cố định cấu hình KV-cache nền giống nhau cho mọi scheduler trong *Ablation* chính (không trộn thành biến điểm hàng đợi), chỉ mở rộng nếu khảo sát *confounder* ở bước phụ. | **KVFlow (§4–5: trực giao & giới hạn khi decode dài/tải cao)**, **Helium (Table 7)**, **FATE (Table 3: +1.41%)**. | Cố định nhất quán qua mọi mức thông tin để cô lập hiệu ứng thuần túy của lập lịch hàng đợi. |

### 3.3. Quy tắc Chuẩn hóa Thứ nguyên trong Hàng đợi (*Intra-Queue Scale Normalization*)
Tại mỗi thời điểm lập lịch $t$ với tập ứng viên sẵn sàng $\mathcal{R}_t$ (nếu $|\mathcal{R}_t| \le 1$ thì không cần xếp hạng), từng đại lượng thô $X \in \{C, D, P, R\}$ được chuẩn hóa không thứ nguyên về $[0, 1]$ trên $\mathcal{R}_t$:
- **Chuẩn hóa tương đối có chặn (ưu tiên chống ngoại lai *outlier*):** Dùng *min-max* có cắt ngưỡng (*clipped min-max*, theo tinh thần **SAGA Eq. 2–3**) hoặc *percentile rank* trong $\mathcal{R}_t$:
  $$\widetilde{X}(r, t) = \frac{X(r, t) - \min_{r' \in \mathcal{R}_t} X(r', t)}{\max_{r' \in \mathcal{R}_t} X(r', t) - \min_{r' \in \mathcal{R}_t} X(r', t) + \epsilon}$$
  *(trong đó $\epsilon = 10^{-9}$ tránh chia cho $0$; nếu mọi request có giá trị $X$ bằng nhau thì đặt $\widetilde{X}(r,t) = 0.5$).*
- **Định hướng tính ngắn gọn cho `R`:** Định nghĩa thêm phiên bản đồng chiều ưu tiên kiểu SRPT là $\widetilde{R}_{\text{short}}(r, t) = 1 - \widetilde{R}(r, t) \in [0, 1]$ (giá trị càng gần $1$ nghĩa là workflow còn càng **ít** việc).

---

## 4. Kiến trúc Bộ lập lịch Đề xuất & Giao thức Ablation Công bằng (Họ 2 + RART)

### 4.1. Đối chiếu 4 Họ Kiến trúc Scheduler & Tiền lệ Học thuật

| Họ kiến trúc Scheduler | Tiền lệ học thuật xác thực | Đánh giá & Vai trò trong Đồ án |
| :--- | :--- | :--- |
| **Họ 1: Tuyến tính cộng cứng trọng số** (`Static Linear Sum`) | Ví dụ minh họa ban đầu trong `Plan110.md (§4.3)`. | **Không dùng làm thuật toán chính** vì dính đủ 3 cạm bẫy ở Mục 2 (đặc biệt lỗi đóng băng trọng số). |
| **Họ 2 (ĐÃ CHỐT LÀM TRỤC CHÍNH): Khung Nhân–Cộng Có cấu trúc + RART** (`Structured Parametric Policy + Remove And Re-tune`) | • **ROAR** (Hooker et al., *NeurIPS 2019*, [arXiv:1806.10758](https://arxiv.org/abs/1806.10758)) — bắt buộc tối ưu lại tham số cho mỗi tập con.<br>• **SOAP / M-Gittins** (Scully, Grosof, & Harchol-Balter, *SIGMETRICS 2020 / Perf. Eval. 2021*, [arXiv:2003.13232](https://arxiv.org/abs/2003.13232); Scully & Harchol-Balter, *WiOpt 2021*, [arXiv:2111.10703](https://arxiv.org/abs/2111.10703)) — nền tảng hàm xếp hạng vô hướng khi kích thước việc bất định.<br>• **TOPAS (Eq. 12)** — hệ số già hóa logarit nhân. | **Kiến trúc chính của Đồ án:** Minh bạch 100%, diễn giải được từng trọng số, chi phí tính toán $O(1)$ mỗi request (phù hợp triển khai External Router ở Phase E), tách bạch giá trị thông tin khỏi lỗi chỉnh trọng số tay. |
| **Họ 3: Bộ lập lịch Học Phi tuyến** (`Learned Black-box Policy`) | **Decima** (Mao et al., *ACM SIGCOMM 2019*, [arXiv:1810.01963](https://arxiv.org/abs/1810.01963)) — GNN + RL cho DAG cluster scheduling. | Không làm scheduler chính (quá nặng & khó diễn giải), nhưng giữ **phiên bản gọn nhẹ (tiny MLP + CMA-ES)** làm **Lớp phản biện 2** ở giai đoạn mở rộng sau khi trục chính hoàn tất. |
| **Họ 4: Hàng đợi Đa mức theo Dịch vụ đã nhận** (`MLFQ / Attained-Service`) | **Autellix** (Luo et al., *2025*, [arXiv:2502.13965](https://arxiv.org/abs/2502.13965)) — bảng tiến trình toàn cục, luật ưu tiên **PLAS / ATLAS** & chống bỏ đói $\text{wait}/\text{service} \ge \beta$. | Đưa trực tiếp làm **Baseline đối chứng mạnh** cho nhánh *non-clairvoyant program-aware* (chỉ nhìn quá khứ, không cần biết DAG tương lai). |

### 4.2. Công thức Chính thức của Giải thuật (Thay thế ví dụ tuyến tính trong `Plan110.md`)

Với mỗi request sẵn sàng $r \in \mathcal{R}_t$ (thuộc nút $v$ của workflow $w$) tại thời điểm $t$, dưới tín hiệu áp lực phần cứng GPU thực tế $\rho_t \in [0, 1]$ và độ bất định $U(r, t) \in [0, 1]$:

$$\text{Score}(r, t) = g_W\big(W(w, t)\big) \times \Phi_+\big(r, t;\; U, \rho_t\big)$$

Trong đó **tín hiệu phản hồi phần cứng HPC ($\rho_t$)** được đọc trực tiếp từ tầng mô phỏng GPU/VRAM của `Vidur` (`MemoryPlanner` & `ReplicaScheduler`, xem chi tiết tại [Simulator_Resolution.md §2.1](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Simulator_Resolution.md#L33-L40)):
$$\rho_t = \max\Big(\text{KV\_Block\_Util}(t),\; \text{Normalized\_Batch\_Pressure}(t)\Big) \in [0, 1]$$
*(với $\text{KV\_Block\_Util}(t) = \text{num\_allocated\_blocks}(t)/\text{num\_total\_blocks}$ đo mức đầy VRAM KV-cache thật trên GPU và $\text{Normalized\_Batch\_Pressure}(t)$ đo áp lực tính toán hàng đợi so với ngân sách chunked prefill; nhờ đó giải thuật **không coi GPU là hộp đen**, mà chủ động điều chỉnh ưu tiên khi VRAM cận ngưỡng preemption).*

Trong đó hai thành phần được định nghĩa tường minh như sau:

1. **Hệ số nhân chống bỏ đói (*Multiplicative Workflow-Level Log-Aging*, kế thừa TOPAS Eq. 12):**
   $$g_W\big(W(w, t)\big) = 1 + \theta_W \cdot \log\big(1 + W(w, t)\big), \qquad \theta_W \ge 0$$
   - Khi feature `W` bị tắt trong Ablation: đặt $\theta_W = 0 \Rightarrow g_W \equiv 1$ (phần tử đơn vị trung tính của phép nhân).
   - Vì $W(w,t) \ge 0$ và $\theta_W \ge 0$, ta luôn có $g_W \ge 1$.

2. **Hàm lõi thực thi có Cổng Điều biến Bất định (*Uncertainty-Gated Execution Core*):**
   $$\Phi\big(r, t;\; U, \rho_t\big) = w_C(U, \rho_t)\,\widetilde{C}(r, t) + w_D(U, \rho_t)\,\widetilde{D}(r, t) + w_P(\rho_t)\,\widetilde{P}(r, t) + w_R(U, \rho_t)\,\widetilde{R}_{\text{short}}(r, t)$$
   với **cơ chế điều biến thích nghi theo `U`** (*Adaptive Uncertainty Gating*) áp dụng lên các biến nhìn xa dễ bị nhiễu ước lượng $k \in \{C, D, R\}$:
   $$w_k(U, \rho_t) = w_{k,0}(\rho_t) \cdot \exp\big(-\lambda_k \, U(r, t)\big), \qquad \lambda_k \ge 0$$
   - **Giải thích ý nghĩa cơ chế thích nghi:**
     - Khi $U(r,t) \to 0$ (đồ thị tĩnh rõ ràng, $T_{\text{tool}}$ ít biến thiên): $\exp(-\lambda_k U) \to 1$, scheduler tin trọn vẹn vào đường găng `C`, sức mở khóa `D` và việc còn lại `R`.
     - Khi $U(r,t)$ tăng cao (DAG động chưa lộ nhánh sau, hoặc $T_{\text{tool}}$ đuôi nặng có `CV` lớn): $\exp(-\lambda_k U)$ suy giảm có kiểm soát, khiến bộ lập lịch **tự động giảm trọng số các ước lượng tương lai dễ sai** và dồn quyền quyết định sang các tín hiệu quan sát chắc chắn tại hiện tại là tiến độ đã hoàn thành `P` ($w_P(\rho_t)$ không bị suy giảm bởi $U$) và tuổi chờ `W` ($g_W$).
     - Sự thích nghi theo tải $\rho_t$ có thể mô hình gọn bằng chế độ ngưỡng tải (*low/medium/high load*) hoặc điều biến tuyến tính nhẹ $w_{k,0}(\rho_t) = a_k + b_k \rho_t$ để giữ số tham số nhỏ, dễ tối ưu và không *overfit*.
     - Khi tắt feature `U` (chế độ *Static-Weight*): đặt $\lambda_k = 0 \Rightarrow \exp(0) = 1$.

3. **Kiểm định Toán học & Khóa Side-Effect dấu âm (*Positivity Guard* — theo `CONTRACT.md`):**
   > [!IMPORTANT]
   > **Cảnh báo toán học đã được xử lý triệt để:** Nếu hàm lõi $\Phi(r,t)$ nhận giá trị **âm** ($\Phi < 0$), thì khi nhân với hệ số già hóa $g_W \ge 1$, một request chờ càng lâu ($g_W$ càng lớn) sẽ có $\text{Score} = g_W \cdot \Phi$ càng **âm hơn** (tức là bị đẩy tụt xuống cuối hàng đợi — **đảo ngược hoàn toàn mục đích chống bỏ đói**!).
   >
   > **Giải pháp khóa toán học tuyệt đối:**
   > - **Dạng mặc định (trọng số không âm $w_{k,0} \ge 0$ trên các biến đã định hướng $[0,1]$):** Cộng thêm một hằng số nền dương nhỏ $\epsilon_0 > 0$ (ví dụ $\epsilon_0 = 0.05$):
   >   $$\Phi_+(r, t) = \epsilon_0 + \Phi(r, t) > 0 \quad \forall r \in \mathcal{R}_t$$
   >   Khi đó $\frac{\partial\,\text{Score}(r,t)}{\partial W(w,t)} > 0$ luôn đúng cho mọi request.
   > - **Dạng mở rộng (nếu cho phép RART dò cả trọng số âm $w_{k,0} \in \mathbb{R}$, ví dụ để kiểm tra hướng LAS của `P` hoặc hướng AFS của `R`):** Luôn thực hiện phép dịch dương theo hàng đợi hiện tại trước khi nhân $g_W$:
   >   $$\Phi_+(r, t) = \Phi(r, t) - \min_{r' \in \mathcal{R}_t} \Phi(r', t) + \epsilon_0 > 0$$
   >   Phép dịch dương này giữ nguyên 100% thứ tự tương đối của $\Phi$ trong $\mathcal{R}_t$, đồng thời **bảo chứng toán học** hệ số già hóa $g_W$ không bao giờ làm đảo ngược chiều chống bỏ đói!

### 4.3. Giao thức Ablation Công bằng (**RART** — *Remove And Re-tune*) & Hàm Mục tiêu Chuẩn

1. **Tách tập nghiêm ngặt (*Strict Train/Test Separation*):**
   - **Tập Calibration (*Tuning Workload*):** Dùng duy nhất để thuật toán tối ưu hộp đen (**Bayesian Optimization / Optuna TPE** hoặc **CMA-ES**) tìm bộ tham số tối ưu $\boldsymbol{\theta}^*(S)$ riêng cho **từng tập con State** $S \subseteq \{C, D, P, R, W\}$ (hoặc $S \cup \{U\}$).
   - **Tập Test độc lập (*Unseen Test Workload*):** Khác random seed, khác dòng arrival và mẫu DAG; khóa cứng $\boldsymbol{\theta}^*(S)$ rồi mới chạy đánh giá để báo cáo kết quả — loại bỏ hoàn toàn hiện tượng *overfitting*.

2. **Hàm Mục tiêu Chuẩn đã chốt — Mục tiêu (b) dùng đuôi P95:**
   Kế thừa công thức chuẩn hóa đa workload bằng **trung bình hình học (*Geometric Mean*)** của **FATE (Appendix C.2)** để tránh việc workload có thời lượng lớn lấn át workload ngắn:
   $$\mathcal{L}(S) = \text{NormMeanWCT}(S) + \lambda \cdot \text{NormP95WCT}(S)$$
   - Trong đó $\text{NormMeanWCT}(S) = \left(\prod_{m=1}^{M} \frac{\text{MeanWCT}_m(S)}{\text{MeanWCT}_m(\text{FIFO})}\right)^{1/M}$ và $\text{NormP95WCT}(S) = \left(\prod_{m=1}^{M} \frac{\text{P95WCT}_m(S)}{\text{P95WCT}_m(\text{FIFO})}\right)^{1/M}$ tính trên $M$ kịch bản workload chuẩn (mặc định chọn $\lambda = 1.0$ để cân bằng đồng đều giữa tốc độ trung bình và đuôi P95).
   - **Lý do chọn P95 trong hàm tối ưu RART:** P95 ít nhiễu thống kê hơn P99 khi cỡ mẫu mỗi vòng chạy tối ưu vừa phải, giúp Bayesian Optimization hội tụ mượt và nhất quán.
   - **Quy chuẩn báo cáo trên Tập Test:** Khi báo cáo kết quả cuối cùng trên Tập Test, luôn công bố đầy đủ bộ chỉ số: **Mean WCT**, **P95 WCT**, **P99 WCT**, **Workflow Throughput**, **SLR / NormWCT**, và **Scheduler Decision Overhead (µs/req)**.

3. **Phân tích mở rộng sau khi trục chính (b) hoàn tất — Mục tiêu (c) (*Pareto Regime Check*):**
   - Chỉ triển khai sau khi đã chốt xong và xác minh ổn định kết quả với mục tiêu **(b)**.
   - Chạy bổ sung hai cực đối lập: *Mean-oriented* ($\lambda = 0$) và *Tail-oriented* ($\lambda = 3.0$) để chứng minh trước Hội đồng xem tập lõi $S_{\min}$ có bền vững giữa hai chế độ mục tiêu hay dịch chuyển trọng số như thế nào (ví dụ `W` tăng vai trò mạnh ở *Tail-oriented*, `R/P` chi phối ở *Mean-oriented*).

---

## 5. Chiến lược Khóa Phản biện 2 Lớp (*Defense-in-Depth Validation*)

Để trả lời thuyết phục mọi câu hỏi phản biện khó nhất từ Hội đồng, phương pháp luận thiết kế sẵn **2 lớp kiểm chứng theo thứ tự ưu tiên**:

### Lớp khóa 1 (Ưu tiên triển khai ngay trong Giai đoạn Ablation) — *Operationalization Sensitivity Check*
Không nhân bản toàn bộ ma trận thực nghiệm; chỉ thực hiện **4–5 lượt chạy RART hoán đổi cục bộ (*targeted swap test*)** trên đúng 2 State có nhiều định nghĩa cạnh tranh nhất từ khảo sát [Cross_Analogy.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Cross_Analogy.md):
1. **Swap Test cho `Criticality (C)`:** Giữ nguyên các State còn lại và giao thức RART, lần lượt thay `C_canonical` (*Weighted Upward Rank* — HEFT) bằng:
   - `C_depth`: *Unweighted topological depth* (Helium).
   - `C_float`: *Total Float* (CPM 1959).
   - *Mục đích chứng minh:* (i) Khẳng định định lượng rằng *Weighted Upward Rank* vượt trội hai biến thể đơn giản hơn; (ii) Chứng minh kết luận về vai trò của `C` trong $S_{\min}$ là minh bạch, không phải do chọn công thức thiên vị.
2. **Swap Test cho `Waiting Time (W)`:** Lần lượt thay `W_wf_log` (*Workflow-level multiplicative log-aging* — TOPAS) bằng:
   - `W_call_wait`: Thời gian chờ riêng lẻ của 1 request trong hàng đợi ($t - t_v^{\text{ready}}$).
   - `W_linear_add`: Phép cộng tuyến tính cổ điển ($+\varepsilon W$).
   - *Mục đích chứng minh:* Khẳng định định lượng rằng cơ chế già hóa logarit nhân ở cấp workflow bảo vệ đuôi P95/P99 tốt hơn mà không phá vỡ trật tự ưu tiên ngắn hạn.

### Lớp khóa 2 (Triển khai sau khi trục chính & Lớp 1 hoàn tất) — *Model-Class Robustness Cross-Check*
- Thay thế công thức tham số Họ 2 bằng một **bộ chấm điểm phi tuyến gọn nhẹ** (ví dụ mạng nơ-ron 2 lớp *tiny MLP* tối ưu trực tiếp bằng **CMA-ES** trên cùng tập đặc trưng đầu vào $S$ và cùng mục tiêu $\mathcal{L}(S)$).
- *Mục đích chứng minh:* Nếu cả **Họ 2 (Structured Parametric + RART)** lẫn **Tiny MLP + RART** đều hội tụ về cùng một tập **Minimal Sufficient State** $S_{\min}$, ta loại trừ hoàn toàn nghi ngại rằng *"một đặc trưng bị loại chỉ vì công thức tay chưa đủ sức biểu diễn phi tuyến"*.

---

## 6. Luồng Thực nghiệm Tổng thể (*End-to-End Experimental Pipeline*)

Sơ đồ dưới đây mô tả trình tự thực nghiệm khép kín từ chuẩn bị dữ liệu tới kiểm chứng cuối cùng:

```mermaid
flowchart TD
    S0["Bước 0: Thiết lập Dataset, Simulator và Tách tập Calibration vs. Test (Mục 2.2.b-c)"]
    S1["Bước 1: Chạy Bộ Baselines trên Test Set (FIFO, SJF, Autellix ATLAS/PLAS, HEFT Rank, Full-State RART)"]
    S2["Bước 2: Feature Ablation bằng RART dưới Full DAG (Tối ưu L = NormMean + lambda*NormP95 -> Chốt tập lõi S_min)"]
    S2b["Lớp phản biện 1: Swap Test cục bộ cho C và W (Xác nhận không thiên lệch định nghĩa)"]
    S3["Bước 3: Stress-test Partial Info và DAG Động (Full -> Partial H-hop -> Frontier-only + Nhiễu + Quét CV tool)"]
    S4["Bước 4: Đánh giá Giải thuật Chính - Adaptive Scheduler (S_min + U-Gating + rho_t trên 1x A100 80GB)"]
    S45["Bước 4.5 (HPC Scalability): Mở rộng Cụm Đa GPU tách biệt 1x, 2x, 4x A100 (Data-Parallel + LOR, giữ nguyên S_min)"]
    S4b["Phân tích Mở rộng (sau Bước 4.5): Lớp phản biện 2 (Tiny MLP Cross-Check), TP=4 Llama-3-70B và Mục tiêu (c) Pareto"]
    S5["Bước 5 (Phase E - Nếu đủ nguồn lực): External HTTP Queue Router trên vLLM/SGLang (Đo WCT thật và Routing Overhead)"]

    S0 --> S1
    S1 --> S2
    S2 --> S2b
    S2b --> S3
    S3 --> S4
    S4 --> S45
    S45 --> S4b
    S45 --> S5
```

### Tóm tắt Nhiệm vụ, Đầu ra & Câu hỏi Kiểm chứng theo từng Bước

| Bước | Nhiệm vụ cốt lõi | Đối tượng so sánh chính | Câu hỏi / Giả thuyết (`Plan110.md`) được trả lời |
| :--- | :--- | :--- | :--- |
| **Bước 0** | Chuẩn bị Simulator, Dataset 3 tầng & tách riêng *Calibration Set* / *Test Set* (cố định seed & `manifest.json` kiểu FATE). | Thiết lập hạ tầng thực nghiệm. | Tiền đề Giai đoạn 1 (`Dataset_Benchmark_Resolution.md` & `Simulator_Resolution.md`). |
| **Bước 1** | Chạy các mốc đối chứng chuẩn trên *Test Set*. | `FIFO`, `SJF`, `Autellix (ATLAS/PLAS)`, `HEFT Upward Rank`, `Full-State RART`. | **Claim A (RQ1, H1):** Workflow-level information có thực sự vượt trội request-level không? |
| **Bước 2** | Chạy **RART Ablation** dưới *Full DAG* (từng feature đơn lẻ, *Leave-One-Out* từ Full, và *Forward Selection* chọn tập lõi $S_{\min}$); sau đó chạy **Lớp phản biện 1** (*Swap Test* cho `C` và `W`). | Các tập con $S \subseteq \{C,D,P,R,W\}$ vs. `Full-State` (kèm đồ thị hiệu năng vs. overhead). | **Claim B & C (RQ2, RQ3, RQ6, H2, H5):** Xác định $S_{\min}$ đạt $\ge 95\%$ lợi ích Full-State; kiểm chứng tính dư thừa của `P` vs. `R` ở Full DAG. |
| **Bước 3** | Giảm dần thông tin (`Full → Partial H-hop → Frontier-only`), chạy trên **DAG động** (*LATS, ReAct, nhánh động/retry*), tiêm sai số ước lượng (`10%–30%`, `×0.5/×2.0`) và quét `CV` độ trễ tool (`0.5–3.0`). | `Full-State` vs. `S_min (Static-Weight)` vs. `Autellix / HEFT / SJF / FIFO`. | **Claim D (RQ4, H3):** Phơi bày suy giảm của trọng số tĩnh dưới thông tin thiếu và chứng minh `P` tách vai trò khỏi `R` khi `R` bị nhiễu. |
| **Bước 4** | Kích hoạt **Adaptive `U`-Gating + Phản hồi áp lực phần cứng $\rho_t$ (KV-cache & batch pressure)** lên trên $S_{\min}$ trên cấu hình chuẩn `1× A100 80GB` (`Meta-Llama-3-8B`). | **Proposed Adaptive ($S_{\min} + U + \rho_t$)** vs. `S_min (Static-Weight)` vs. `Full-State` vs. toàn bộ Baselines. | **Claim E (RQ5, H3, H4):** Chứng minh giải thuật lập lịch thích nghi theo độ bất định và áp lực VRAM giữ vững hiệu năng trên DAG động & tải cao / `CV` cao. |
| **Bước 4.5** | **Mở rộng Cụm Đa GPU HPC (*Multi-GPU Scalability Sweep*):** Giữ nguyên giải thuật & $S_{\min}$ (không chạy lại RART), nhân tỷ lệ lưu lượng và chạy tách biệt trên `1×`, `2×`, `4× A100 80GB` (Data-Parallel Global Priority Queue + `LOR` của Vidur; tùy chọn `TP=4` với `Llama-3-70B`). *(Sau đó mới chạy mở rộng Lớp 2 MLP & Pareto Mục tiêu (c)).* | **Proposed Adaptive + LOR** vs. `Baselines + LOR` trên 3 quy mô cụm `1 / 2 / 4 GPU`. | Đáp ứng trục `GPU count` (`Plan110.md §9`) và củng cố trực diện yêu cầu **hạ tầng tính toán hiệu năng cao (HPC)** của tên đề tài gốc. |
| **Bước 5** | Đóng gói thuật toán Bước 4 thành **External HTTP Queue Router** (Client Tracking kiểu KVFlow) đặt trước vLLM/SGLang. | `Proposed External Router` vs. `vLLM/SGLang mặc định (FIFO)`. | Xác nhận tính khả thi thực tế (Phase E) và chứng minh *routing overhead* rất nhỏ (mục tiêu `< 1 ms/req` kiểu Helium §7.5). |

---

## 7. Bảng Chốt Quyết định Cột mốc (`D1–D9`)

Bảng dưới đây khóa lại toàn bộ **9 quyết định phương pháp luận** làm chuẩn tham chiếu bất biến cho các bước kế tiếp:

| Mã | Hạng mục | Quyết định đã chốt |
| :-: | :--- | :--- |
| **D1** | **Định vị nghiên cứu** | Giữ nguyên RQ1–RQ6 & H1–H5 của `Plan110.md`, nhưng đặt **Giải thuật lập lịch thích nghi cho DAG động dưới thông tin một phần** làm trái tim thuật toán (khớp tên Đồ án gốc) và **Minimal State Ablation** làm nền tảng tối ưu hóa & kiểm chứng. |
| **D2** | **Tính thống nhất kiến trúc** | **1 kiến trúc Scheduler duy nhất** cho cả *Full* và *Partial* (qua phép chiếu thông tin $\mathcal{I}_t$ và *Graceful Degradation*); `Full DAG` làm mốc trần thực nghiệm. |
| **D3** | **Phân vai 8 Features** | `Dependency/Readiness` = Feasibility Gate; `{C, D, P, R, W}` = 5 Core Priority States (giữ cả `P` và `R`); `U` = Adaptive Meta-state (gating); `KV` = Orthogonal Layer cố định nền. |
| **D4** | **Chuẩn hóa State** | Áp dụng **Canonical Grounded + Information-Projection** kết hợp chuẩn hóa trong hàng đợi $\mathcal{R}_t$ về `[0, 1]`. |
| **D5** | **Cấu trúc Scheduler** | Thay công thức cộng tuyến tính cố định bằng **Họ 2**: Nhân log-aging cấp workflow ($g_W$) $\times$ Lõi dương có cổng điều biến bất định $\exp(-\lambda_k U)$ (kèm khóa toán học $\Phi_+ > 0$ chống đảo chiều aging). |
| **D6** | **Giao thức Ablation** | Áp dụng **RART (Remove And Re-tune)** theo tinh thần **ROAR**: tối ưu lại tham số riêng cho từng tập con trên *Calibration Set*, đánh giá trên *Unseen Test Set*. |
| **D7** | **Hàm mục tiêu chuẩn** | Dùng **Mục tiêu (b) với đuôi P95**: $\mathcal{L}(S) = \text{NormMeanWCT}(S) + \lambda \cdot \text{NormP95WCT}(S)$ (trung bình hình học kiểu FATE; báo cáo Test in đủ Mean, P95, P99). Chỉ làm **Mục tiêu (c) Pareto** sau khi (b) hoàn tất ổn định. |
| **D8** | **Khóa phản biện** | Triển khai **Lớp khóa 1** (*Swap Test* cục bộ cho `C` và `W`) trước trong Bước 2; **Lớp khóa 2** (*Tiny MLP Cross-Check*) triển khai sau Bước 4.5 khi trục chính đã ổn định. |
| **D9** | **Củng cố Yếu tố HPC & Đa GPU** | Gắn trực tiếp áp lực VRAM KV-cache & batch pressure từ `Vidur` vào $\rho_t$ (không coi GPU là hộp đen); chạy trục chính trên `1× A100 80GB` (`Meta-Llama-3-8B`) và chạy tách biệt **Bước 4.5** mở rộng trên `1× / 2× / 4× A100` (Data-Parallel + `LOR`, tùy chọn `TP=4` với `Llama-3-70B`). |

---

## 8. Tài liệu Tham khảo chính của Mục 2.2.a

### 8.1. Nguồn Khảo sát Nội bộ (9 Công trình trong `Docs/Agent_Analyze_Paper/`)
1. **CPM (1959):** Kelley & Walker — [agent_analyze_1460299.1460318_Critical-Path_Planning_and_Scheduling.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_1460299.1460318_Critical-Path_Planning_and_Scheduling.md)
2. **HEFT (2002):** Topcuoglu, Hariri, & Wu — [agent_analyze_ResearchGate_HEFT.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_ResearchGate_HEFT.md)
3. **KVFlow (07/2025):** Pan et al. — [agent_analyze_2507.07400v1_kvflow.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2507.07400v1_kvflow.md)
4. **Helium (03/2026):** Wadlom, Shen, & Lu — [agent_analyze_2603.16104v1_helium.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2603.16104v1_helium.md)
5. **FATE (05/2026):** Huang et al. — [agent_analyze_2605.07238v1_fate.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2605.07238v1_fate.md)
6. **HexAGenT (05/2026):** Peng et al. — [agent_analyze_2605.16637v1_hexagent.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2605.16637v1_hexagent.md)
7. **SAGA (06/2026 v2):** Guo, Wu, & Yiu — [agent_analyze_2605.00528v2_saga.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2605.00528v2_saga.md)
8. **TOPAS (08/2026):** Ni et al. — [agent_analyze_2608.25523v1_topas.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2608.25523v1_topas.md)
9. **Continuum (09/2026 v7):** Li et al. — [agent_analyze_2511.02230v7_continuum.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2511.02230v7_continuum.md)

### 8.2. Tiền lệ Phương pháp luận Bổ sung (Đã xác minh trực tiếp trên `arXiv.org`)
10. **ROAR (NeurIPS 2019):** S. Hooker, D. Erhan, P.-J. Kindermans, & B. Kim, *"A Benchmark for Interpretability Methods in Deep Neural Networks"*, https://arxiv.org/abs/1806.10758
11. **Decima (ACM SIGCOMM 2019):** H. Mao, M. Schwarzkopf, S. B. Venkatakrishnan, Z. Meng, & M. Alizadeh, *"Learning Scheduling Algorithms for Data Processing Clusters"*, https://arxiv.org/abs/1810.01963
12. **Autellix (2025):** M. Luo et al., *"Autellix: An Efficient Serving Engine for LLM Agents as General Programs"*, https://arxiv.org/abs/2502.13965
13. **SOAP / M-Gittins (SIGMETRICS 2020 / Performance Evaluation 2021):** Z. Scully, I. Grosof, & M. Harchol-Balter, *"Optimal Multiserver Scheduling with Unknown Job Sizes in Heavy Traffic"*, https://arxiv.org/abs/2003.13232
14. **Gittins Policy in M/G/1 (WiOpt 2021):** Z. Scully & M. Harchol-Balter, *"The Gittins Policy in the M/G/1 Queue"*, https://arxiv.org/abs/2111.10703

---

## 9. Kết luận
Tài liệu này thiết lập cột mốc phương pháp luận hoàn chỉnh cho Mục 2.2.a: vừa thống nhất lại trình tự kỹ thuật theo đúng tên đề tài gốc, vừa chuẩn hóa chặt chẽ không gian 8 Features (kèm khóa toán học chống đảo chiều aging), vừa chốt kiến trúc 1 Scheduler duy nhất (Họ 2 + RART với mục tiêu chuẩn P95) và lộ trình thực nghiệm 6 bước có 2 lớp khóa phản biện. Đây là đầu vào trực tiếp để chuyển sang **Mục 2.2.b (`Dataset_Benchmark_Resolution.md`)**.
