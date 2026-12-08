# Phân tích Paper Nền tảng: HEFT (Topcuoglu, Hariri, & Wu, IEEE TPDS 2002)

- **Tên bài báo:** *Performance-Effective and Low-Complexity Task Scheduling for Heterogeneous Computing*
- **Tác giả:** Haluk Topcuoglu, Salim Hariri, Min-You Wu
- **Nơi công bố:** *IEEE Transactions on Parallel and Distributed Systems (TPDS)*, Vol. 13, No. 3, March 2002, tr. 260–274.
- **Nguồn gốc Local:** [ResearchGate_HEFT.pdf](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Paper/ResearchGate_HEFT.pdf) (15 trang)
- **Mục đích khảo sát:** Làm rõ tận gốc thuật toán **HEFT** (và **CPOP**), chỉ ra sự kế thừa và khác biệt so với **CPM (Kelley & Walker, 1959)**, giải thích lý do **FATE (2026)** trích dẫn HEFT làm mốc so sánh kinh điển, và rút ra bài học cho feature **Criticality (`C`)** và thiết kế thực nghiệm của Đồ án ([Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md)).

---

## 1. HEFT giải quyết bài toán gì?

HEFT giải quyết bài toán **Lập lịch DAG tĩnh trên hệ thống tính toán không đồng nhất (*Static Task Scheduling for Heterogeneous Computing*, §1–2, tr. 260–262)**:
- **Đầu vào:** Một đồ thị ứng dụng DAG $G = (V, E)$ biết trước toàn bộ gồm $v$ tác vụ (*tasks/nodes*) và $e$ cạnh phụ thuộc (*intertask data dependencies*), cùng một tập hữu hạn $q$ bộ xử lý không đồng nhất ($Q$).
- **Ma trận chi phí dị chủng (§2, tr. 262):**
  - Mỗi tác vụ $n_i$ có thời gian thực thi khác nhau trên từng bộ xử lý $p_j$, ký hiệu $w_{i, j}$. Thời gian thực thi trung bình (Eq. 1):
    $$\overline{w_i} = \frac{1}{q}\sum_{j=1}^{q} w_{i, j}$$
  - Chi phí truyền dữ liệu $\text{data}_{i, k}$ từ $n_i$ (trên máy $p_m$) sang $n_k$ (trên máy $p_n$) (Eq. 2):
    $$c_{i, k} = L_m + \frac{\text{data}_{i, k}}{B_{m, n}}$$
    *(trong đó $L_m$ là độ trễ khởi tạo truyền, $B_{m, n}$ là băng thông giữa hai máy; **nếu $n_i$ và $n_k$ chạy trên cùng 1 máy thì $c_{i, k} = 0$**).* Chi phí truyền trung bình (Eq. 3): $\overline{c_{i, k}} = \overline{L} + \frac{\text{data}_{i, k}}{\overline{B}}$.
- **Mục tiêu (Eq. 7, tr. 262):** Tối thiểu hóa **makespan** $= \max\{\text{AFT}(n_{\text{exit}})\}$ (*Actual Finish Time* của nút đích) với độ phức tạp tính toán thấp $O(e \times q)$ (hay $O(v^2 \times q)$ trên đồ thị dày).

Bài báo đề xuất hai thuật toán thuộc họ **List Scheduling** (lập lịch danh sách): **HEFT** (*Heterogeneous Earliest-Finish-Time*, thuật toán chủ lực thắng tới **86%** trong 56,250 đồ thị ngẫu nhiên — Table 2, tr. 269) và **CPOP** (*Critical-Path-on-a-Processor*, gom tất cả tác vụ trên đường găng lên cùng 1 máy nhanh nhất để xóa chi phí truyền thông dọc đường găng).

---

## 2. Cơ chế toán học của HEFT: `Upward Rank`, `Downward Rank` và `Insertion-Based EFT`

### 2.1. Hai thuộc tính đồ thị nền tảng (§4.1, tr. 264)
1. **Thứ hạng hướng lên (*Upward Rank* — $\text{rank}_u$, Eq. 8–9, tr. 264) — duyệt tô-pô NGƯỢC từ nút đích về nút nguồn:**
   $$\text{rank}_u(n_i) = \overline{w_i} + \max_{n_j \in \text{succ}(n_i)} \left(\overline{c_{i, j}} + \text{rank}_u(n_j)\right), \qquad \text{rank}_u(n_{\text{exit}}) = \overline{w_{\text{exit}}}$$
   - **Ý nghĩa:** Độ dài đường găng tính từ tác vụ $n_i$ đến tận nút đích (*exit*), bao gồm cả chi phí tính toán trung bình của chính $n_i$ và chi phí truyền thông trung bình trên các cạnh.
   - **Tính chất tô-pô tự động (tr. 264):** Vì mọi nút cha luôn có $\text{rank}_u$ lớn hơn hẳn mọi nút con của nó, nên **sắp xếp danh sách theo chiều GIẢM DẦN của $\text{rank}_u$ TỰ ĐỘNG LÀ MỘT THỨ TỰ TÔ-PÔ HỢP LỆ** bảo toàn toàn bộ quan hệ phụ thuộc!
2. **Thứ hạng hướng xuống (*Downward Rank* — $\text{rank}_d$, Eq. 10, tr. 264) — duyệt tô-pô THUẬN từ nút nguồn xuống nút đích:**
   $$\text{rank}_d(n_i) = \max_{n_j \in \text{pred}(n_i)} \left\{\text{rank}_d(n_j) + \overline{w_j} + \overline{c_{j, i}}\right\}, \qquad \text{rank}_d(n_{\text{entry}}) = 0$$
   - **Ý nghĩa:** Độ dài đường dài nhất từ nút đầu (*entry*) tới ngay trước nút $n_i$ (không gồm chi phí của $n_i$).

### 2.2. Hai pha thực thi của thuật toán HEFT (Fig. 2, §4.2, tr. 262 & 264)
1. **Pha 1 — Xếp hạng ưu tiên tác vụ (*Task Prioritizing Phase*):** Tính $\text{rank}_u$ cho mọi tác vụ và sắp xếp giảm dần theo $\text{rank}_u$.
2. **Pha 2 — Chọn bộ xử lý (*Processor Selection Phase*):** Lần lượt lấy tác vụ $n_i$ có $\text{rank}_u$ cao nhất; trên từng máy $p_j \in Q$, tính thời điểm bắt đầu sớm nhất (**EST**) và thời điểm kết thúc sớm nhất (**EFT**) (Eq. 4–6, tr. 262):
   $$\text{EST}(n_i, p_j) = \max\left\{\text{avail}[j], \; \max_{n_m \in \text{pred}(n_i)}\left(\text{AFT}(n_m) + c_{m, i}\right)\right\}, \qquad \text{EFT}(n_i, p_j) = w_{i, j} + \text{EST}(n_i, p_j)$$
   - **Kỹ thuật chèn khe rảnh (*Insertion-Based Policy*, tr. 264):** Thay vì chỉ nối đuôi vào cuối lịch của máy $p_j$, HEFT tìm **khe rảnh (*idle time-slot*) sớm nhất nằm giữa hai tác vụ đã xếp trước trên $p_j$** đủ lớn để chứa $w_{i,j}$ (từ thời điểm `ready_time` của $n_i$ trở đi). Sau đó chọn máy $p_j$ có **$\text{EFT}(n_i, p_j)$ nhỏ nhất**.
   - *Ví dụ trong bài gốc (Fig. 3–4 & Table 1, tr. 265–266):* Trên DAG 10 tác vụ, 3 máy (P1, P2, P3), thứ tự ưu tiên của HEFT là $\{n_1, n_3, n_4, n_2, n_5, n_6, n_9, n_7, n_8, n_{10}\}$, đạt makespan = **80** (vượt CPOP = 86, DLS = 91, MH = 91, LMT = 95).

---

## 3. So sánh trực diện: HEFT (2002) kế thừa và khác biệt gì so với Kelley & Walker (1959)?

Chính xác như bạn nhận định: **HEFT tổng quát hóa nền tảng đường găng của Kelley & Walker (1959) lên môi trường đa máy tính hữu hạn, không đồng nhất và có chi phí truyền thông!** Sự tương ứng toán học 1-1 giữa hai bài thể hiện cực rõ:
- $\text{rank}_d(n_i)$ (Eq. 10 của HEFT) $\equiv$ **Earliest Start (`ES`)** ở lượt duyệt thuận (Eq. 1 của CPM 1959).
- $\text{rank}_u(n_i)$ (Eq. 8 của HEFT) $\equiv$ **Bottom-level (`b-level` $= L_{\max} - \text{LS}$)** ở lượt duyệt ngược (Eq. 2 của CPM 1959).
- Trong thuật toán song sinh **CPOP** (Table 1, tr. 266): tổng $\text{rank}_u(n_i) + \text{rank}_d(n_i)$ đạt giá trị cực đại $|CP|$ đúng bằng độ dài đường găng cho mọi nút găng ($n_1, n_2, n_9, n_{10}$ đều bằng `108.000`), còn độ chênh $|CP| - (\text{rank}_u + \text{rank}_d)$ **chính là `Total Float (TF)`** của Kelley & Walker (1959)!

**4 điểm khác biệt căn bản của HEFT (2002) so với CPM (1959):**

| Tiêu chí | CPM — Kelley & Walker (1959) | HEFT — Topcuoglu et al. (2002) |
| :--- | :--- | :--- |
| **Biểu diễn đồ thị** | Activity-on-Arrow (AOA — việc trên cạnh). | Activity-on-Node (AON — việc trên nút, khớp trực tiếp DAG LLM). |
| **Tài nguyên thực thi** | Giả định **tài nguyên vô hạn**, mỗi việc có 1 thời lượng cố định $y_{ij}$ (san phẳng nhân lực làm thủ công). | **Hữu hạn $q$ máy không đồng nhất** (ma trận $w_{i, j}$), tự động ánh xạ việc vào máy bằng **EFT + chèn khe rảnh**. |
| **Chi phí truyền thông trên cạnh** | Không mô hình hóa chi phí truyền giữa các máy. | Có chi phí $c_{i, k} = L_m + \text{data}_{i,k}/B_{m,n}$, và **$c_{i,k} = 0$ khi cha–con cùng máy** (tiền thân của *locality/transfer* trong FATE & HexAGenT). |
| **Chỉ số ưu tiên Criticality** | Dùng `Total Float = 0` (hoặc CPOP dùng $\text{rank}_u + \text{rank}_d$). | **Chỉ dùng riêng $\text{rank}_u$** — và chứng minh thực nghiệm (§5.2.2 & §6, tr. 268, 272) **chỉ dùng $\text{rank}_u$ thắng cả CPOP (`rank_u + rank_d`) tới 6–7%!** |

---

## 4. Liên hệ với FATE (2026), các Paper LLM & Bài học cho Đồ án của ta

### 4.1. Vì sao FATE trích dẫn HEFT và kết quả giữa hai bên nói lên điều gì?
- FATE dùng HEFT làm **mốc đối chứng kinh điển của lập lịch DAG tĩnh** (Table 1, Table 7, Table 8).
- **Lý do FATE vượt HEFT trên DAG sâu đa mô hình (*Montage*, *SoyKB*):** HEFT giả định chi phí chạy $w_{i,j}$ là **tĩnh** (không phụ thuộc trạng thái GPU đang giữ model nào hay prefix KV-cache nào) và pha chọn máy `EFT` hơi **tham lam ngắn hạn** (chính Topcuoglu et al. ở **Section 6, Fig. 15, tr. 272–273** đã tự chỉ ra một ví dụ phản chứng khi HEFT chọn máy xong sớm cho cha nhưng làm kéo dài đường sang *critical child* — và đề xuất 3 chính sách nhìn trước con găng `B1, B2, B3`!).
- **Lý do HEFT vẫn ngang ngửa/thắng nhẹ FATE trên DAG rộng đối xứng (*BLAST*: HEFT `0.707` vs FATE `0.712`, FATE Table 8):** Khi DAG rộng và ít chuỗi phụ thuộc sâu, sự gọn nhẹ của `rank_u` + `EFT` cân bằng tải nhanh lại cực kỳ hiệu quả!

### 4.2. Ba "kho báu" ta có thể tham khảo trực tiếp cho Đồ án ([Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md))
1. **Chốt định nghĩa toán học tốt nhất cho `Criticality (C)` ở Phase B (Full DAG):**
   - Thí nghiệm đối chứng ở **Section 6 (tr. 272)** của HEFT là một bằng chứng thực nghiệm tuyệt đẹp cho triết lý **Minimal State**: so với 3 biến thể phức tạp hơn (cộng thêm `rank_d`, cộng thêm `max AFT(pred)`, cộng thêm `c`), **chỉ dùng một đại lượng duy nhất là `Upward Rank` ($\text{rank}_u$)** lại cho kết quả tốt nhất (hơn 6%) và độ phức tạp thấp nhất!
   - Áp dụng vào Đồ án ta: `rank_u(v)` với trọng số cạnh chính là **độ trễ công cụ $T_{\text{tool}}(v, u)$** (cộng thời gian truyền KV nếu có):
     $$\text{rank}_u(v) = \hat{T}_{\text{LLM}}(v) + \max_{u \in \text{succ}(v)}\left(T_{\text{tool}}(v, u) + \text{rank}_u(u)\right)$$
     vừa mang đầy đủ thông tin đường găng còn lại, vừa giải quyết được lỗi *unweighted depth* của Helium!
2. **Tham khảo Bộ sinh DAG có tham số (*Parametric Random Graph Generator*, §5.2.1, tr. 267) cho Simulator Tầng 1:**
   - Khi cần sinh các kịch bản DAG tổng hợp để quét *Experimental Matrix* (Mục 9 của `Plan110.md`), 4 tham số kinh điển của HEFT cực kỳ chuẩn mực và có trích dẫn học thuật:
     - $v$: số lượng nút trong DAG.
     - $\alpha$ (*shape parameter*): điều khiển hình dáng **sâu vs. rộng** ($\alpha = 0.5$ → sâu; $\alpha = 2.0$ → rất rộng).
     - `out_degree`: bậc phân nhánh (*fan-out*).
     - **CCR (*Communication-to-Computation Ratio*):** tỷ lệ độ trễ cạnh / thời gian tính toán (ánh xạ hoàn hảo sang tỷ lệ **$T_{\text{tool}} / T_{\text{LLM}}$** trong Agentic Workflow!).
3. **Metric `SLR` (*Schedule Length Ratio*, Eq. 11, §5.1, tr. 267):**
   $$\text{SLR} = \frac{\text{makespan}}{\sum_{n_i \in CP_{\text{MIN}}} \min_{p_j \in Q}\{w_{i, j}\}} \ge 1.0$$
   Đây chính là tiền thân học thuật của chỉ số **Scaled-SLO ($C_w / H_w$)** trong HexAGenT (2026) — giúp so sánh công bằng các DAG có kích thước và thời lượng rất khác nhau.

### 4.3. Phản biện tích hợp (3 giới hạn của HEFT khi đưa sang Đồ án ta)
1. **Static Single-DAG vs. Online Multi-Workflow:** HEFT lập lịch **offline cho 1 DAG đơn lẻ**, không có nhiều workflow đến liên tục theo thời gian và không có vấn đề bỏ đói (*starvation*).
2. **Xung đột mục tiêu Mean WCT vs. P99 WCT khi chạy nhiều workflow:** Trong hệ thống nhiều workflow ngắn–dài cùng tranh GPU, ưu tiên `rank_u` **cao nhất** (như HEFT) bảo vệ workflow dài (giảm P99 WCT), nhưng có thể làm nhiều workflow ngắn phải xếp sau workflow dài (tăng **Mean WCT** so với SRPT) → càng củng cố lý do cần **Adaptive Scheduling** kết hợp `rank_u` với `Remaining Work (R)` và `Aging (W)`.
3. **Phụ thuộc thông tin toàn DAG:** Giống CPM (1959), `rank_u` phải duyệt ngược từ nút đích nên **không tính trực tiếp được ở chế độ *Frontier-only*** (Phase C) khi nhánh tương lai chưa lộ diện.
