# Báo cáo Rà soát Chuyên sâu & Lỗ hổng Phương pháp luận (`Self_Review_2`)

- **Vị trí trong lộ trình:** Hậu kiểm chuyên sâu cho **Mục 2.2** ([PLAN.md — Mục 2.2.d](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L25)), trước khi tải các nguồn thô (`WfInstances`, `BurstGPT`, `microsoft/vidur`) và bước sang giai đoạn hiện thực mã nguồn.
- **Tài liệu được đối chiếu:**
  - [Methodology_Resolution.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Methodology_Resolution.md)
  - [Dataset_Benchmark_Resolution.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md)
  - [Simulator_Resolution.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Simulator_Resolution.md)
  - [Self_Review.md](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Self_Review.md)
- **Trạng thái:** Đang chờ người dùng xem xét và chốt phương án xử lý cho từng hạng mục.

---

## 1. Đánh giá Tổng quan

Khung phương pháp luận sau vòng `Self_Review` đầu tiên đã giải quyết tốt phần lớn các cạm bẫy kinh điển của nghiên cứu hệ thống: thay công thức cộng tuyến tính bằng **Họ 2** (`g_W × Φ_+(U, ρ_t)`) có khóa dương $\Phi_+ > 0$, áp dụng giao thức **RART** (*Remove And Re-tune* — tối ưu lại tham số cho từng tập con đặc trưng) tách tập *Calibration / Unseen Test*, tách dữ liệu đầu vào vật lý (`WorkflowIR`) khỏi trạng thái suy xuất trực tuyến (`State Extractor`), và tách hàm proxy giải tích bậc 2 $O(1)$ khỏi `ExecutionTimePredictor` (Random Forest) của lõi `microsoft/vidur`.

Tuy nhiên, khi kiểm định chặt chẽ tính nhất quán toán học, logic vận hành giữa các bước và ràng buộc triển khai thực tế trên `Vidur`, phát hiện **3 lỗ hổng logic/toán học cốt lõi (Mục A)** và **3 điểm kỹ thuật cần khóa tường minh trước khi viết code (Mục B)**.

---

## 2. Mục A — 3 Lỗ hổng Logic / Toán học Cốt lõi (Cần chốt để tránh bị Hội đồng bắt bẻ)

### A1. Mâu thuẫn *Zero Oracle Leakage* và lỗi miền xác định trong công thức $U_{\text{struct}}(r, t)$
- **Vị trí:** [Methodology_Resolution.md (§3.2.1)](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Methodology_Resolution.md#L75-L77) và [Self_Review.md (§2.1)](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Self_Review.md#L36-L37).
- **Phân tích lỗ hổng:**
  1. **Vi phạm nguyên tắc *Zero Oracle Leakage* (*không rò rỉ thông tin tương lai*):** Ở chế độ `Frontier-only` (*chỉ thấy biên các nút hiện đang sẵn sàng*), công thức hiện tại định nghĩa:
     $$U_{\text{struct}}(r, t) = 1 - \text{revealed\_ratio}(w, t)$$
     Để tính tỷ lệ nút đã lộ `revealed_ratio`, bộ lập lịch bắt buộc phải biết **tổng số nút thật của toàn bộ DAG chưa lộ diện**. Điều này mâu thuẫn trực tiếp với cam kết *Zero Oracle Leakage* tại [Dataset_Benchmark_Resolution.md (§2.3)](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md#L125-L131).
  2. **Lỗi miền xác định của Entropy Shannon $H_{\text{branch}}(v)$:** Công thức $H_{\text{branch}}(v) = -\sum_u P(v \to u)\log_2 P(v \to u)$ chỉ hợp lệ toán học cho tập nhánh loại trừ nhau có tổng xác suất bằng $1$ (nhánh chọn **OR**). Với nút **Fork (AND)** có nhiều nút con cùng chạy song song (`branch_prob = 1.0` cho mỗi con) hoặc nút chỉ có 1 con nhưng có xác suất lặp `retry_prob = p` (một phép thử nhị phân Bernoulli), công thức tổng trên tập nút con $u$ không còn đúng về mặt xác suất.
- **Đề xuất xử lý:**
  - **Chế độ có phân phối nhánh/retry (`Partial / Dynamic`):** Tách rõ entropy của nhánh chọn **OR** (tổng xác suất $= 1$) và entropy nhị phân của vòng lặp $H_2(p_{\text{retry}}) = -p\log_2 p - (1-p)\log_2(1-p) \in [0, 1]$ (lấy $\max$ nếu nút vừa có nhánh OR vừa có retry; nút Fork song song tất định không có retry có $U_{\text{struct}} = 0$).
  - **Chế độ `Frontier-only`:** Thay `1 - revealed_ratio` bằng **xác suất sống sót thực nghiệm** (*empirical survival probability*) ước lượng hoàn toàn trực tuyến từ lịch sử các workflow đã hoàn tất:
    $$U_{\text{struct}}(w, t) = \hat{\mathbb{P}}(N > k \mid N \ge k)$$
    trong đó $k$ là số nút đã quan sát/hoàn thành của workflow $w$, và $N$ là kích thước phân phối thực nghiệm của các workflow đã xong (giai đoạn *cold-start* đặt mặc định $U_{\text{struct}} = 1.0$). Cách này đảm bảo **0% rò rỉ tương lai** và đồng bộ hoàn toàn với cách dùng *Empirical CDF* của Continuum.

---

### A2. Đứt gãy logic giữa Bước 2 (chốt $S_{\min}$ dưới *Full DAG*) và Bước 4 (Adaptive `U`-Gating dồn quyền về `P`)
- **Vị trí:** [Methodology_Resolution.md (§4.2, dòng 126)](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Methodology_Resolution.md#L126) và bảng luồng thực nghiệm Bước 2–4 ([dòng 224–226](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Methodology_Resolution.md#L224-L226)).
- **Phân tích lỗ hổng:**
  - Ở **Bước 2** (chạy RART dưới *Full DAG*), phương pháp luận kỳ vọng chứng minh **`P` (*Workflow Progress*) dư thừa với `R` (*Remaining Work*)** vì $P = S_w / (S_w + R) = 1 - R/W_w$. Do đó, thuật toán chọn tập con tối thiểu ở Bước 2 rất có khả năng **loại bỏ `P`** khỏi $S_{\min}$ (ví dụ chỉ giữ $S_{\min} = \{C, R, W\}$).
  - Tuy nhiên, sang **Bước 4**, phương pháp luận lại ghi *"kích hoạt Adaptive `U`-Gating lên trên $S_{\min}$"* để *"giảm trọng số các ước lượng tương lai dễ sai (`C, D, R`) và **dồn quyền quyết định sang `P`** ($w_P(\rho_t)$ không bị suy giảm bởi $U$) và `W`"*.
  - Nếu `P` đã bị loại ở Bước 2 thì sang Bước 4 sẽ **không còn `P` trong $S_{\min}$** để nhận quyền quyết định; khi đó cổng $\exp(-\lambda_k U)$ sẽ thu nhỏ toàn bộ hàm lõi $\Phi$ về hằng số nền $\epsilon_0$.
- **Đề xuất xử lý:**
  - Không khóa cứng duy nhất 1 tập $S_{\min}$ từ Bước 2 sang Bước 4, mà tách tường minh hai khái niệm:
    - **$S_{\min}^{\text{Full}}$ (Bước 2):** Tập trạng thái tối thiểu đủ dùng dưới *Full DAG* (nơi `P` có thể dư thừa với `R`).
    - **$S_{\min}^{\text{Partial}}$ (Bước 3–4):** Đánh giá lại vai trò của `P` dưới *Partial Information* + nhiễu `R` để kiểm chứng giả thuyết `P` trở nên thiết yếu khi `R` bị nhiễu.
  - Cách trình bày này không chỉ vá đứt gãy logic mà còn tạo ra một phát hiện khoa học giá trị: **tập trạng thái tối thiểu phụ thuộc vào chế độ quan sát (*regime-dependent minimal state*)**, và `P` đóng vai trò "mỏ neo chắc chắn" khi độ bất định $U$ tăng cao.

---

### A3. Tác dụng phụ ẩn của cổng $\exp(-\lambda_k U)$ khi chưa chuẩn hóa tổng trọng số
- **Vị trí:** [Methodology_Resolution.md (§2 dòng 43 & §4.2 dòng 121–126)](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Methodology_Resolution.md#L121-L126).
- **Phân tích lỗ hổng:**
  - Văn bản §2 lập luận không cộng thẳng $+\zeta U$ vì *"việc càng bất định không tự nhiên phải chạy trước hay chạy sau"*, mà `U` chỉ nên điều tiết độ tin cậy giữa nhóm biến nhìn xa (`C, D, R`) và nhóm biến chắc chắn tại chỗ (`P`).
  - Tuy nhiên, trong công thức hiện tại:
    $$\Phi(r, t; U, \rho_t) = \sum_{k \in \{C, D, R\}} w_{k,0}(\rho_t) e^{-\lambda_k U(r, t)} \widetilde{X}_k(r, t) + w_P(\rho_t)\widetilde{P}(r, t)$$
    vì tổng trọng số **không được chuẩn hóa về $1$ theo từng request $r$**, nên nếu hai request $r_1, r_2$ trong cùng hàng đợi có điểm các đặc trưng bằng nhau nhưng $U(r_2) > U(r_1)$, thì request bất định hơn $r_2$ sẽ luôn bị **giảm tổng điểm tuyệt đối $\Phi(r_2) < \Phi(r_1)$** — tức là thực chất vẫn đang tạo hiệu ứng phạt trực tiếp workflow bất định (tương đương một số hạng âm $-\zeta U$).
- **Đề xuất chọn rõ 1 trong 2 hướng:**
  - **Phương án 1 (Tái chuẩn hóa tổng trọng số — đúng 100% nghĩa "chuyển độ tin cậy sang `P`"):**
    $$\hat{w}_j(r, t) = \frac{w_j(U, \rho_t)}{\sum_{m \in S} w_m(U, \rho_t)}$$
    (áp dụng khi tập đặc trưng chứa cả biến bị gate lẫn biến không bị gate như `P`).
  - **Phương án 2 (Giữ nguyên công thức không chuẩn hóa nhưng phát biểu đúng bản chất):** Nêu tường minh cơ sở khoa học là **chiết khấu tránh rủi ro (*Risk-Averse Discounting*)** — chủ động hạ điểm ưu tiên kỳ vọng của các ước lượng bất định so với các ứng viên có dự đoán chắc chắn hơn, trong khi hệ số già hóa $g_W$ bảo đảm workflow bất định không bao giờ bị bỏ đói.

---

## 3. Mục B — 3 Điểm Kỹ thuật Cần Khóa Tường minh trước khi Hiện thực trên `Vidur`

### B1. Tường minh hóa cách đảo chiều `P` theo hệ số nhớ $\eta$ và tránh trọng số âm ở $w_{k,0}(\rho_t)$
- **Đảo chiều `P` theo $\eta$:** [Dataset_Benchmark_Resolution.md (§3.3)](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md#L185-L187) thiết kế 2 chế độ ReAct đối lập ($\eta > 0$ *memoryful* và $\eta \le 0$ *memoryless/heavy-tailed*), nhưng công thức §4.2 của `Methodology_Resolution.md` mới viết $+w_P(\rho_t)\widetilde{P}(r,t)$ mà chưa chỉ rõ quy tắc đổi dấu khi $\hat{\eta}_{\text{emp}} < 0$.
  - *Đề xuất khóa:* Định nghĩa tường minh $\widetilde{P}_{\eta}(r, t) = \widetilde{P}(r, t)$ nếu $\hat{\eta}_{\text{emp}} \ge 0$, và $1 - \widetilde{P}(r, t)$ nếu $\hat{\eta}_{\text{emp}} < 0$. Đồng thời lưu ý ước lượng $\hat{\eta}_{\text{emp}}$ tách theo từng nhóm/chế độ workflow (tránh gộp chung DAG 4 nút và 32 nút làm méo tương quan).
- **Tránh trọng số âm trong $w_{k,0}(\rho_t)$:** Dạng $w_{k,0}(\rho_t) = a_k + b_k \rho_t$ có thể sinh giá trị âm khi $b_k < 0$ và $\rho_t \to 1$.
  - *Đề xuất khóa:* Chuyển sang dạng **nội suy lồi** với hai đầu mút không âm $w_k^{\text{low}}, w_k^{\text{high}} \ge 0$:
    $$w_{k,0}(\rho_t) = (1 - \rho_t)\, w_k^{\text{low}} + \rho_t\, w_k^{\text{high}}$$
    Cách viết này tự động bảo toàn tính không âm trên toàn đoạn $\rho_t \in [0, 1]$ và rất dễ diễn giải trước Hội đồng ($w_k^{\text{low}}$ là trọng số lúc tải thấp, $w_k^{\text{high}}$ là trọng số lúc VRAM/batch bão hòa).

---

### B2. Kiến trúc hàng đợi đa GPU (`LOR` trong Vidur ở Bước 4.5) & giới hạn ngữ cảnh `BurstGPT` vs. `Meta-Llama-3-8B`
- **Kiến trúc `LOR` (*Least Outstanding Requests*) ở Bước 4.5 ([Simulator_Resolution.md §2.2 & §3](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Simulator_Resolution.md#L48-L62)):**
  - Trong `Vidur` mặc định, `LOR` là cơ chế **đẩy ngay (*push-based*)** request vừa đến vào hàng đợi `_request_queue` cục bộ của replica ít việc nhất (không giữ hàng đợi chờ ở tầng Global).
  - *Cần chốt rõ 1 trong 2 mô hình:*
    - **(a) Push `LOR` + Sắp xếp cục bộ tại từng Replica** (đọc $\rho_t$ cục bộ của chính replica đó — giữ nguyên kiến trúc `Vidur` tối đa, ít phải sửa hook).
    - **(b) Hàng đợi ưu tiên tập trung ở Global + Pull khi replica rảnh** (cần móc thêm sự kiện giải phóng replica trong `GlobalScheduler`).
  - *Ghi chú minh bạch cho báo cáo:* Nêu rõ `Vidur` mô phỏng chính xác **phân bổ khối VRAM KV-cache & preemption**, nhưng **không mô phỏng tái sử dụng tiền tố (*prefix reuse*)** — điều này khớp 100% với quyết định `D3` (KV prefix trực giao), tránh để Hội đồng hiểu nhầm.
- **Giới hạn độ dài ngữ cảnh của `BurstGPT` và ngoại lai đuôi nặng `CV = 3.84`:**
  - `BurstGPT` có các bản ghi dài tới `14,000` tokens (`5000 + 9000`, [Dataset_Benchmark_Resolution.md §1.2](file:///extend/Project_Specialized/Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md#L51)), vượt quá cửa sổ ngữ cảnh `8,192` tokens của `Meta-Llama-3-8B` (và giới hạn bảng profiling của `Vidur`). Cần chốt cứng quy tắc lọc/cắt trần (`L_in + L_out <= max_context_len` của bảng `Vidur`) và ghi vào `dataset_manifest.json`.
  - Với phân phối Log-normal có $\text{CV} = 3.84$, mẫu ngoại lai cực đoan ở phân vị 99.9% có thể lên tới hàng trăm giây làm nhiễu phương sai hàm mục tiêu RART; nên quy định một ngưỡng **tool timeout** thực tế (ví dụ `60s` hoặc `120s` giống các framework agent ngoài đời) và ghi rõ trong manifest.

---

### B3. Khóa 4 quy ước nhỏ còn để ngỏ khi cài đặt
1. **Định nghĩa $\tau_w$ trong $W(w, t)$:** Chốt cứng $\tau_w = a_w$ (*thời điểm workflow đến hệ thống*, khớp chuẩn **TOPAS Eq. 12** và **HexAGenT Eq. 2**), thay vì để mở *"thời điểm bắt đầu chờ hoặc thời điểm đến"*.
2. **Quy tắc tổng hợp $\text{CV}_{\text{emp}}(r, t)$ cho $U_{\text{time}}$:** Khi nút $v$ có nhiều cạnh ra với `tool_type` khác nhau thì lấy $\max$ theo cùng nguyên tắc nút thắt; khi là nút đích hoặc ở chế độ `Frontier-only` chưa lộ cạnh ra thì dùng $\text{CV}_{\text{emp}}$ toàn cục tích lũy online.
3. **Hằng số $\kappa_{\text{ref}}$ trong `Normalized_Batch_Pressure(t)`:** Chốt một giá trị cố định tường minh (ví dụ $\kappa_{\text{ref}} = 4$ hoặc $8$ iterations) để công thức $\rho_t$ hoàn toàn xác định.
4. **Tính công bằng cho Baseline 3 (`Req-Priority`):** Cho phép Baseline 3 cũng được RART tối ưu 1 tham số aging cấp request trên *Calibration Set* (không gán tay một hằng số bất lợi), bảo đảm so sánh **Claim A** (Workflow-level vs. Request-level) công bằng tuyệt đối.

---

## 4. Checklist Quyết định Cần Người dùng Chốt

| Mã | Hạng mục | Phương án cần bạn chọn / xác nhận |
| :-: | :--- | :--- |
| **R1** | `U_struct` ở `Frontier-only` & nhánh Fork/Retry | Chốt dùng xác suất sống sót thực nghiệm $\hat{\mathbb{P}}(N > k \mid N \ge k)$ (0% oracle leakage) + tách rõ entropy nhánh OR và $H_2(p_{\text{retry}})$? |
| **R2** | Quan hệ $S_{\min}$ giữa Bước 2 và Bước 4 | Chốt tách rõ $S_{\min}^{\text{Full}}$ (Bước 2) và $S_{\min}^{\text{Partial}}$ (Bước 3–4, giữ `P` làm mỏ neo cho `U`-Gating)? |
| **R3** | Chuẩn hóa tổng trọng số ở cổng $\exp(-\lambda_k U)$ | Chọn **Phương án 1** (tái chuẩn hóa tổng trọng số $= 1$ để thuần túy chuyển độ tin cậy sang `P`) hay **Phương án 2** (giữ nguyên và gọi đúng là *Risk-Averse Discounting*)? |
| **R4** | Đảo chiều `P` theo $\eta$ & nội suy lồi $w_{k,0}(\rho_t)$ | Xác nhận dùng $\widetilde{P}_\eta$ đổi chiều khi $\hat{\eta}_{\text{emp}} < 0$ và dạng nội suy lồi $(1-\rho_t)w_k^{\text{low}} + \rho_t w_k^{\text{high}}$? |
| **R5** | Hàng đợi Bước 4.5 (`2×/4× A100`) & lọc `BurstGPT` | Chọn **(a) Push `LOR` + Sắp xếp cục bộ tại Replica** hay **(b) Global Priority Queue (Pull)**? Xác nhận lọc `L_in + L_out <= max_context_len` của Vidur và đặt ngưỡng *tool timeout*? |
| **R6** | 4 quy ước nhỏ (`τ_w`, `CV_emp`, `κ_ref`, Baseline 3) | Xác nhận chốt $\tau_w = a_w$, quy tắc $\max$ / fallback cho `CV_emp`, $\kappa_{\text{ref}}$ cố định, và RART-tune 1 tham số aging cho Baseline 3? |
