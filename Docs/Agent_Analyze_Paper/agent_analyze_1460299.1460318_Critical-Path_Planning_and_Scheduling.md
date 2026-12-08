# Phân tích Paper Nền tảng: Critical-Path Planning and Scheduling (Kelley & Walker, 1959)

- **Tên bài báo:** *Critical-Path Planning and Scheduling*
- **Tác giả:** James E. Kelley, Jr. & Morgan R. Walker (Mauchly Associates, Inc.; hợp tác giữa Remington Rand UNIVAC & E. I. duPont de Nemours & Co.)
- **Nơi công bố:** *1959 Proceedings of the Eastern Joint Computer Conference* (IRE–AIEE–ACM '59), tr. 160–173. DOI: `10.1145/1460299.1460318`
- **Nguồn gốc Local:** [1460299.1460318_Critical-Path_Planning_and_Scheduling.pdf](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Paper/1460299.1460318_Critical-Path_Planning_and_Scheduling.pdf) (14 trang)
- **Mục đích khảo sát:** Làm rõ tận gốc bản chất toán học, cơ chế tính theo thứ tự tô-pô và các giới hạn tích hợp của feature **Criticality (`C`)** trong [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md) (sau khi thấy Helium trích dẫn trực tiếp công trình kinh điển này).

---

## 1. Cấu trúc Tô-pô của Đồ thị trong Kelley & Walker (1959)

Tại **Part I, Section 1 (Project Structure, tr. 161–162)**, Kelley & Walker tách rạch ròi hai giai đoạn: **Planning** (mô tả quan hệ thứ tự công nghệ giữa các công việc) và **Scheduling** (gán thời gian biểu dựa trên kế hoạch và chi phí).

- **Biểu diễn đồ thị gốc (AOA — *Activity-on-Arrow*, Fig. 1, tr. 161):**
  - Mỗi **mũi tên có hướng $(i, j)$** biểu diễn một **công việc (job / activity)** có thời lượng thực thi $y_{ij}$.
  - Mỗi **nút tròn $i$** biểu diễn một **sự kiện (event)** — mốc thời điểm mà tất cả công việc đi vào $i$ đã xong để các công việc đi ra từ $i$ được bắt đầu.
  - Có hai sự kiện đặc biệt: **Origin (`0`)** đi trước mọi sự kiện và **Terminus (`n`)** đi sau mọi sự kiện (tổng cộng $n + 1$ sự kiện).
- **Điều kiện đánh nhãn theo Thứ tự Tô-pô (*Topological Ordering*, tr. 161):**
  - Mọi sự kiện đều có thể được đánh nhãn số nguyên không âm sao cho **sự kiện ở đầu mũi tên luôn có nhãn lớn hơn sự kiện ở đuôi mũi tên**:
    $$\forall (i, j) \in P: \quad i < j$$
  - **Ý nghĩa thuật toán:** Nhờ tính chất tô-pô $i < j$ (chỉ tồn tại trên đồ thị không chu trình — DAG), mọi đại lượng thời gian có thể tính bằng **quy nạp tuyến tính** theo hai chiều: **duyệt thuận ($0 \to n$)** và **duyệt ngược ($n \to 0$)** với độ phức tạp chỉ $O(|V| + |E|)$.

> **Lưu ý chuyển đổi sang LLM Workflow:** Trong các hệ thống AI Agent hiện đại (Helium, TOPAS, HexAGenT và Đồ án của ta), đồ thị dùng biểu diễn **AON (*Activity-on-Node*)**: mỗi **nút $v \in V$** là một bước LLM call có thời lượng $y_v$, còn mỗi **cạnh có hướng $(u, v) \in E$** biểu diễn quan hệ phụ thuộc (và có thể gắn thêm độ trễ công cụ $T_{\text{tool}}(u, v)$). Toàn bộ toán học duyệt thuận–ngược của Kelley & Walker chuyển đổi tương đương 1-1 sang AON (xem Mục 4).

---

## 2. Công thức Toán học tường minh của Criticality `C` & Các đại lượng Float

Tại **Part I, Section 2 (*The Deterministic Case*, tr. 162–163)**, giả sử dự án bắt đầu ở mốc $0$ và mục tiêu hoàn thành toàn dự án là $\lambda \ge t_n^{(0)}$.

### Bước 1 — Duyệt Tô-pô THUẬN (*Forward Pass*, Eq. (1), tr. 163)
Tính **thời điểm xảy ra sớm nhất** $t_j^{(0)}$ (*earliest time occurrence*) của từng sự kiện $j$ theo thứ tự tăng dần $j = 1, 2, \dots, n$:
$$t_0^{(0)} = 0, \qquad t_j^{(0)} = \max\left\{y_{ij} + t_i^{(0)} \;\middle|\; i < j, \; (i, j) \in P\right\}, \quad 1 \le j \le n$$
- Giá trị $t_n^{(0)}$ thu được ở nút đích chính là **thời gian hoàn thành sớm nhất có thể của toàn dự án** (*makespan* / độ dài đường găng).

### Bước 2 — Duyệt Tô-pô NGƯỢC (*Backward Pass*, Eq. (2), tr. 163)
Tính **thời điểm xảy ra muộn nhất** $t_i^{(1)}$ (*latest time occurrence*) của từng sự kiện $i$ sao cho toàn dự án vẫn kịp xong trước $\lambda$, theo thứ tự giảm dần $i = n-1, n-2, \dots, 0$:
$$t_n^{(1)} = \lambda, \qquad t_i^{(1)} = \min\left\{t_j^{(1)} - y_{ij} \;\middle|\; i < j, \; (i, j) \in P\right\}, \quad 0 \le i \le n - 1$$

### Bước 3 — Các mốc thời gian & Định nghĩa tường minh về Đường Găng (tr. 163)
Từ $t_i^{(0)}$ và $t_j^{(1)}$, với mỗi công việc $(i, j)$ ta có 5 đại lượng *(lưu ý: bản in gốc năm 1959 ở tr. 163 có 2 lỗi in typo ở bảng tóm tắt — in nhầm dấu `-` ở Earliest completion và chỉ số `(0)` ở Latest completion — nhưng trong 4 công thức Float ngay phía dưới lại dùng đúng)*:
- **Thời điểm bắt đầu sớm nhất (*Earliest Start* — ES):** $t_i^{(0)}$
- **Thời điểm hoàn thành sớm nhất (*Earliest Completion* — EC):** $t_i^{(0)} + y_{ij}$
- **Thời điểm bắt đầu muộn nhất (*Latest Start* — LS):** $t_j^{(1)} - y_{ij}$
- **Thời điểm hoàn thành muộn nhất (*Latest Completion* — LC):** $t_j^{(1)}$
- **Khung thời gian tối đa cho phép (*Maximum Time Available*):** $t_j^{(1)} - t_i^{(0)}$

**Định nghĩa cốt lõi (tr. 163):**
- **Công việc Găng (*Critical job*):** Là công việc mà khung thời gian tối đa cho phép bằng đúng thời lượng thực thi của nó:
  $$t_j^{(1)} - t_i^{(0)} = y_{ij}$$
  Bất kỳ sự chậm trễ $\Delta$ nào ở công việc găng sẽ **trực tiếp kéo dài thời gian hoàn thành toàn dự án (WCT) thêm đúng $\Delta$**. Khi $\lambda = t_n^{(0)}$, luôn tồn tại ít nhất một chuỗi liên tiếp các công việc găng đi từ `0` đến `n`, gọi là **Đường Găng (*Critical Path*)**.
- **Công việc Trôi nổi (*Floater*):** Là công việc có $t_j^{(1)} - t_i^{(0)} > y_{ij}$, tức có "độ rỗi" (*Float / Slack*) để có thể trì hoãn mà chưa làm trễ toàn dự án.

### Bước 4 — 4 thước đo Độ rỗi (*Float Measures*, tr. 163)
Kelley & Walker định nghĩa 4 chỉ số Float để định lượng **mức độ gần găng** của từng công việc:

| Thước đo Float | Công thức gốc (tr. 163) | Ý nghĩa trực quan |
| :--- | :--- | :--- |
| **Total Float (TF)** *(Độ rỗi toàn phần)* | $\text{TF}(i,j) = t_j^{(1)} - t_i^{(0)} - y_{ij}$ | Thời gian tối đa công việc $(i,j)$ có thể bị trễ mà **không làm trễ hạn cuối toàn dự án** ($\text{TF}=0 \iff$ công việc găng). |
| **Free Float (FF)** *(Độ rỗi tự do)* | $\text{FF}(i,j) = t_j^{(0)} - t_i^{(0)} - y_{ij}$ | Thời gian tối đa $(i,j)$ có thể trễ mà **không làm ảnh hưởng đến thời điểm bắt đầu sớm nhất của bất kỳ việc downstream nào**. |
| **Independent Float (IF)** *(Độ rỗi độc lập)* | $\text{IF}(i,j) = \max\left(0, \; t_j^{(0)} - t_i^{(1)} - y_{ij}\right)$ | Độ rỗi chắc chắn có sẵn ngay cả khi mọi việc trước đó đều xong muộn nhất và mọi việc sau phải bắt đầu sớm nhất. |
| **Interfering Float (IntF)** *(Độ rỗi gây nhiễu)* | $\text{IntF}(i,j) = t_j^{(1)} - t_j^{(0)} = \text{TF} - \text{FF}$ | Phần trễ tuy chưa làm trễ hạn cuối dự án nhưng sẽ **tạo phản ứng dây chuyền đẩy lùi các việc phía sau**. |

---

## 3. Ba phát hiện học thuật đắt giá từ bản gốc 1959 kết nối thẳng tới Đồ án của ta

1. **Giới hạn của CPM khi thời lượng bất định (*Non-Deterministic Schedules*, Part I §2 tr. 163–164 & Part II §9 tr. 171):**
   - Kelley & Walker mở rộng Forward Pass sang trường hợp ngẫu nhiên (Eq. 3–4, tr. 163) bằng tích chập hàm mật độ $S_{ij}(x) = \int H_i(u)G_{ij}(x-u)\,du$ và phân phối cực đại $H_j(t)$ của $\max x_{ij}$.
   - Họ **phê phán thẳng phương pháp PERT** (tr. 171) vì chỉ thay phân phối ngẫu nhiên bằng giá trị trung bình làm **chệch hệ thống toàn bộ thời điểm sự kiện** — đây chính là nền tảng lịch sử giải thích vì sao TOPAS (2026) phải đặt kỳ vọng $\mathbb{E}$ ra bên ngoài hàm `LP`!
   - Đặc biệt (tr. 164), họ thừa nhận **không thể chạy Backward Pass ngược đơn giản trong môi trường ngẫu nhiên**, mà *"must introduce the notion of 'risk' in defining the criticalness of a job"* — kết nối trực tiếp với trụ cột **Uncertainty** và **Projected Risk** của HexAGenT & Đồ án ta.
2. **Bài toán Đa dự án chia sẻ tài nguyên hữu hạn (*Manpower Leveling & Inter-Project Scheduling*, Part I §4 tr. 166 & Part II §10 tr. 171–172):**
   - CPM gốc giả định **tài nguyên vô hạn** (*adequate resources*). Khi tài nguyên có hạn và nhiều dự án chạy đồng thời tranh chấp chung tài nguyên (*inter-project scheduling*, tr. 172 — tương ứng chính xác bài toán **nhiều Agent Workflow dùng chung cụm GPU** của ta), tác giả chỉ ra hai nguyên tắc vàng:
     - *Không nhét ràng buộc tranh chấp tài nguyên vào đồ thị phụ thuộc tĩnh* (tr. 166), vì sẽ làm bùng nổ tổ hợp.
     - Khi phải trì hoãn công việc do thiếu tài nguyên, **ưu tiên bảo vệ đường găng (`TF = 0`) và đẩy các công việc theo nguyên tắc độ rỗi tăng dần (*least float first*, tr. 166)**.
3. **Bằng chứng thực nghiệm "Quy luật ~10% Critical" (Part II §4 & §6, tr. 169–170):**
   - Trên dự án thật tại duPont (Project A gồm 393 jobs; bảo trì nhà máy Louisville), **chỉ khoảng 10% công việc là thực sự nằm trên đường găng**. Tập trung nguồn lực vào đúng 10% này đã cắt thời gian dừng máy từ 125 giờ xuống 78 giờ mà chi phí tăng thêm cực nhỏ. Đây là luận cứ lịch sử tuyệt đẹp để giải thích với Hội đồng *vì sao nhận biết Criticality trên DAG mang lại lợi ích lớn đến vậy*.

---

## 4. Ví dụ minh họa cụ thể trên DAG AON (áp dụng trực tiếp cho LLM Workflow)

Chuyển công thức Kelley & Walker (1959) sang mô hình **AON (Activity-on-Node)** cho một Agent Workflow có 4 bước LLM (kèm thời lượng $y_v$):
- `A` ($y_A = 2\text{s}$) mở khóa song song `B` ($y_B = 8\text{s}$) và `C` ($y_C = 3\text{s}$), sau đó cả hai gộp vào `D` ($y_D = 4\text{s}$). Giả sử cạnh `C → D` có gọi tool tốn thêm $T_{\text{tool}}(C, D) = 1\text{s}$.

1. **Forward Pass (Thứ tự tô-pô thuận: `A → B, C → D`):**
   - `A`: $\text{ES}(A) = 0$, $\text{EC}(A) = 0 + 2 = 2\text{s}$
   - `B`: $\text{ES}(B) = 2$, $\text{EC}(B) = 2 + 8 = 10\text{s}$
   - `C`: $\text{ES}(C) = 2$, $\text{EC}(C) = 2 + 3 = 5\text{s}$
   - `D`: $\text{ES}(D) = \max(\text{EC}(B), \text{EC}(C) + T_{\text{tool}}) = \max(10, 5 + 1) = 10\text{s}$, $\text{EC}(D) = 10 + 4 = \mathbf{14\text{s}} = L_{\max}$
2. **Backward Pass (Thứ tự tô-pô ngược: `D → B, C → A`, đặt $\lambda = L_{\max} = 14\text{s}$):**
   - `D`: $\text{LC}(D) = 14$, $\text{LS}(D) = 14 - 4 = 10\text{s}$
   - `B`: $\text{LC}(B) = \text{LS}(D) = 10$, $\text{LS}(B) = 10 - 8 = 2\text{s}$
   - `C`: $\text{LC}(C) = \text{LS}(D) - T_{\text{tool}} = 10 - 1 = 9$, $\text{LS}(C) = 9 - 3 = 6\text{s}$
   - `A`: $\text{LC}(A) = \min(\text{LS}(B), \text{LS}(C)) = \min(2, 6) = 2$, $\text{LS}(A) = 2 - 2 = 0\text{s}$
3. **Tính `Total Float` ($\text{TF} = \text{LS} - \text{ES}$) và `b-level` (Đường dài nhất còn lại tính từ nút $v$ tới đích $= L_{\max} - \text{LS}(v)$):**

| Nút | Thời lượng $y_v$ | ES / EC | LS / LC | Total Float (TF) | b-level ($L_{\max} - \text{LS}$) | Kết luận Criticality |
| :-: | :-: | :-: | :-: | :-: | :-: | :--- |
| **A** | 2s | 0 / 2 | 0 / 2 | **0s** | **14s** | **Critical** (trên đường găng) |
| **B** | 8s | 2 / 10 | 2 / 10 | **0s** | **12s** | **Critical** (trên đường găng) |
| **C** | 3s | 2 / 5 | 6 / 9 | **4s** | **8s** | *Floater* (được phép trễ 4s) |
| **D** | 4s | 10 / 14 | 10 / 14 | **0s** | **4s** | **Critical** (trên đường găng) |

→ Đường găng là `A → B → D` ($L_{\max} = 14\text{s}$). Khi `B` và `C` cùng sẵn sàng trong hàng đợi GPU, scheduler nhìn thấy ngay `B` có $\text{TF}=0$ (`b-level = 12s`) nên **phải ưu tiên chạy `B` trước `C`** ($\text{TF}=4\text{s}$, `b-level = 8s`).

---

## 5. So sánh 3 biến thể của `Criticality (C)` & Phản biện tích hợp vào Đồ án ta

### 5.1. Tiến hóa từ Kelley & Walker (1959) → Helium (2026) → TOPAS (2026)
- **Kelley & Walker (1959 — Gốc):** Duyệt tô-pô thuận–ngược **có trọng số thời gian ($y_v$)**, cho ra `Total Float` ($\text{TF}$) và độ dài đường dài nhất còn lại (`b-level`). Chi phí chỉ $O(|V| + |E|)$.
- **Helium (2026 — Đơn giản hóa):** Bỏ trọng số thời gian khi tính độ sâu phụ thuộc trong pha khởi tạo (chỉ dùng sắp xếp tô-pô đếm **số tầng phụ thuộc — unweighted dependency depth** rồi cộng dồn theo cây con). **Nhược điểm:** Nếu một nhánh có 2 bước LLM cực nặng (20s) và một nhánh khác có 3 bước cực nhẹ (3s), đếm *unweighted depth* sẽ nhận diện sai đường găng!
- **TOPAS (2026 — Nâng cấp xác suất):** Thay $y_v$ cố định bằng phân phối phần dư $Z_{i,v}(t)$, tính `b-level` theo thứ tự tô-pô ngược và lấy kỳ vọng $\mathbb{E}[\text{LP}]$ ra bên ngoài để đường găng đổi nhánh động, đo mức giảm $\Delta_{\text{task}}(r)$ theo đơn vị giây.

### 5.2. Hai lưu ý toán học & side-effect BẮT BUỘC phải xử lý khi đưa `C` vào Đồ án ta
1. **Side-effect khi so sánh giữa NHIỀU Workflow đồng thời (*Inter-Workflow Tie-Breaking*):**
   - Nếu Workflow 1 dài $100\text{s}$ và Workflow 2 dài $10\text{s}$, thì nút găng của cả hai **đều có $\text{TF} = 0$** (nếu chuẩn hóa $C_{\text{float}}(v) = 1 - \text{TF}(v)/L_{\max}$ thì cả hai đều bằng $1.0$!).
   - **Hệ quả logic:** `Total Float` (hoặc `Binary Criticality`) rất giỏi xếp hạng các nhánh **bên trong cùng một workflow** (*intra-workflow*), nhưng **không đủ để phân định thứ tự giữa 2 workflow khác nhau** (*inter-workflow*). Do đó trong thiết kế của ta:
     - Có thể định nghĩa `C(r, t)` bằng **độ dài đường găng còn lại `b-level(r)`** (chuẩn hóa trên toàn hệ thống hoặc theo thời gian còn lại) hoặc kết hợp $C_{\text{float}}(r, t)$ với **`Remaining Work (R)`** và **`Waiting/Aging (W)`** để xử lý cả hai chiều *intra-workflow* và *inter-workflow*.
2. **Side-effect khi chuyển sang *Partial Information* (Phase C):**
   - **Forward Pass** ($\text{ES}, \text{EC}$) chỉ dựa trên quá khứ → **luôn tính chính xác được** ngay cả khi đồ thị mới lộ một phần (chính là $H_w(t)$ của HexAGenT).
   - **Backward Pass** ($\text{LS}, \text{LC}, \text{TF}, \text{b-level}$) bắt buộc phải biết cấu trúc đồ thị phía sau đến nút đích $n$ → **không tính trực tiếp được ở chế độ *Frontier-only***. Khi chỉ thấy một phần đồ thị (*Partial DAG* $G_w(t)$), `C(r, t)` chỉ có thể tính xấp xỉ trên phần đã lộ hoặc dựa vào ước lượng xác suất nhánh (như SAGA/TOPAS) — đây chính là nơi **Phase C (đánh giá suy giảm hiệu năng)** và **Phase D (Adaptive Scheduling)** của Đồ án phát huy giá trị!
