# Hướng dẫn Đọc hiểu Toàn bộ Biểu đồ & Bảng Kết quả Thực nghiệm (`How_to_Read_Results`)

> **Mục đích tài liệu:** Giúp bạn đọc hiểu ngay lập tức từng biểu đồ trong thư mục [Results/analysis_outputs/figures/](file:///extend/Project_Specialized/Results/analysis_outputs/figures) và bảng số liệu trong [Results/analysis_outputs/tables/](file:///extend/Project_Specialized/Results/analysis_outputs/tables) sau khi chạy `python Results/analyze_results.py` — biết rõ **biểu đồ đang vẽ cái gì**, **nhìn thế nào là TỐT / XẤU**, và **kết quả thực tế hiện tại của đồ án đang nói lên điều gì**.

---

## Phần 1 — 6 Quy tắc Vàng & Thuật ngữ Cốt lõi (Đọc 2 phút trước khi xem hình)

Mọi thuật ngữ chuyên ngành trong hệ thống biểu đồ đều tuân theo quy ước thống nhất sau:

| Thuật ngữ trên hình | Giải thích dễ hiểu bằng tiếng Việt | Chiều TỐT vs. XẤU |
| :--- | :--- | :--- |
| **RART Loss $\mathcal{L}$** *(Composite Loss)* | Hàm mất mát tổng hợp theo chuẩn bài báo FATE: $\mathcal{L} = \text{NormMeanWCT} + \text{NormP95WCT}$ (tính theo trung bình hình học trên các kịch bản). **FIFO luôn bằng đúng `2.000`** (`1.0 + 1.0`). | **CÀNG THẤP CÀNG TỐT.**<br>• `< 2.0` (đường nét đứt đỏ): **Thắng FIFO**.<br>• `> 2.0`: **Tệ hơn FIFO**. |
| **`NormMeanWCT` & `NormP95WCT`** | Tỷ số thời gian hoàn thành workflow trung bình (**Mean WCT**) và đuôi chậm nhất 95% (**P95 WCT**) chia cho FIFO. Ví dụ `0.84` nghĩa là **nhanh hơn FIFO 16%**. | **CÀNG THẤP CÀNG TỐT.**<br>• `< 1.0`: Tốt hơn FIFO.<br>• `> 1.0`: Chậm hơn FIFO (thường do *starvation* — bỏ đói workflow dài). |
| **Thanh sai số `95% Bootstrap CI`** *(Error bars)* | Khoảng tin cậy 95% (lặp lấy mẫu lại 5.000 lần). Cho biết độ chắc chắn của giá trị trung bình. | Thanh **càng ngắn** → kết quả **càng ổn định**. Nếu thanh CI của hai chính sách **không giao nhau** → chắc chắn hơn thua rõ rệt. |
| **Kiểm định `Wilcoxon p-value`** (`***`, `**`, `*`, `ns`) | Phép kiểm định thống kê ghép cặp trên từng kịch bản trong 72 kịch bản Test để chứng minh kết quả thắng **không phải do ăn may**. | • `***` ($p < 10^{-4}$): Chắc chắn tuyệt đối.<br>• `**` ($p < 0.01$): Rất có ý nghĩa.<br>• `*` ($p < 0.05$): Có ý nghĩa.<br>• `ns`: Hai bên **hòa nhau về mặt thống kê**. |
| **Màu Heatmap** *(Bản đồ nhiệt)* | Dùng để so sánh nhiều kịch bản/mức tải cùng lúc. | • **Heatmap Loss $\mathcal{L}$ (Step 1, 2, 4.1):** **Xanh lá đậm (`< 2.0`) = Rất tốt**; Trắng (`= 2.0`) = Ngang FIFO; **Đỏ (`> 2.0`) = Tệ**.<br>• **Heatmap Tương quan (Step 1.5):** **Đỏ đậm (`+1`) = Đồng biến mạnh**; **Xanh dương đậm (`-1`) = Nghịch biến mạnh**; **Trắng (`0`) = Không liên quan / Dư thừa**. |
| **Chỉ số HPC & Công bằng** | • **Queue Delay (s):** Thời gian chờ xếp hàng trước khi được GPU xử lý.<br>• **Scaled-SLO Req95:** Tỷ lệ vượt ngưỡng trễ mục tiêu ở phân vị 95%.<br>• **Jain's Fairness (`0..1`):** Độ công bằng giữa các workflow.<br>• **Overhead (µs/req):** Chi phí CPU để lập lịch cho mỗi request LLM. | • Queue Delay & Scaled-SLO: **Càng thấp càng tốt**.<br>• Jain's Fairness: **Càng gần `1.0` càng công bằng**.<br>• Overhead: **Càng thấp càng nhẹ** (dưới `100 µs/req` là siêu nhẹ so với thời gian chạy GPU hàng trăm mili-giây). |

---

## Phần 2 — Hướng dẫn Đọc Chi tiết Từng Biểu đồ (`fig0_1` → `fig5_2`)

### Nhóm 0 — Kiểm chuẩn Hạ tầng, Mức tải & Chi phí Không Cache (`Module 0`)

#### 1. `fig0_1_load_calibration_probe.png` — Đầu dò Hiệu chuẩn Mức tải GPU (`M_batch`)
- **Đang vẽ cái gì:** Gồm 3 ô nhỏ theo trục ngang là **hệ số nhân tải `M_batch` (`1×, 8×, 12×, 14×, 16×`)** trên 3 kịch bản đại diện của 3 Tầng (`Tier 1`, `Tier 2`, `Tier 3`), với giới hạn kích thước batch của Vidur là `batch_size_cap = 16`.
  - Ô trái: **Kích thước batch trung bình** (đường đứt ngang là trần `cap = 16`).
  - Ô giữa: **Độ trễ xếp hàng trung bình** (*Mean Queue Delay*, thang log).
  - Ô phải: **Độ tận dụng GPU** (*GPU Utilization*, đường đứt ngang là ngưỡng `90%`).
- **Thế nào là TỐT / XẤU:**
  - Nếu `M_batch` quá nhỏ (`1×`, `8×`): GPU còn rảnh, hàng đợi gần như trống (`< 0.7s`) → bộ lập lịch nào chạy cũng giống FIFO, không phân biệt được thuật toán giỏi hay dở (**XẤU cho đánh giá**).
  - Nếu `M_batch` quá lớn (`16×+`): hàng đợi nổ vô hạn.
  - **TỐT nhất** là vùng ngay sát ngưỡng bão hòa (`M_batch = 14.0×`, vạch đứng đỏ): batch đạt `9.4–14.2 / 16`, GPU đạt `> 90%` ở Tier 1–2, hàng đợi có áp lực thật (`0.39s – 8.54s`) mà chưa bị sập nổ.
- **Kết quả thực tế nói gì:** Chứng minh lựa chọn **`M_batch = 14.0×`** và **`batch_size_cap = 16`** hoàn toàn có cơ sở thực nghiệm khách quan (không phải chọn bừa).

#### 2. `fig0_2_rq6_uncached_overhead.png` — Chi phí Tính lại Đồ thị Không Cache (`RQ6`)
- **Đang vẽ cái gì:** Gồm 2 ô (trái: chế độ nhìn toàn phần `full`, phải: chế độ nhìn gần 1 bước `partial_h1`) tại kích thước hàng đợi `|R_t| = 16`. Trục ngang là **số nút trong đồ thị DAG (`v = 4..64`)**, trục dọc là **thời gian tính điểm lập lịch cho mỗi request (`µs/req`)**. Đường liền là trung bình (*Mean*), dải mờ là khoảng từ *Mean* đến *P95*.
- **Thế nào là TỐT / XẤU:**
  - Đường **càng thấp và càng phẳng (ít dốc)** khi số nút `v` tăng lên là **TỐT**.
  - **XẤU** nếu độ trễ vọt lên hàng chục mili-giây (`> 10,000 µs`) làm nghẽn CPU trước khi GPU kịp nhận batch.
- **Kết quả thực tế nói gì:**
  - Ở `full` (trái): Chi phí tăng tuyến tính theo kích thước DAG `v` (lên tới `~71 µs/req` ở `v = 64`).
  - Ở `partial_h1` (phải): Vì chỉ nhìn 1 bước kế tiếp, đồ thị thu gọn nên đường cong **phẳng lì ở mức `~11–12 µs/req` ngay cả khi DAG to 64 nút** (nhanh gấp **6 lần** so với `full`!).
  - Quan trọng nhất: ngay cả lúc xấu nhất không dùng cache (`71 µs`), chi phí này vẫn chỉ bằng **< 0.05%** thời gian chạy một bước GPU (~150 ms) → trả lời dứt điểm câu hỏi **RQ6**.

---

### Nhóm 1 — Bước 1: So sánh 6 Chính sách Nền trên `Full DAG` (`Module 1`)

#### 3. `fig1_1_baselines_overall_ci.png` — Xếp hạng Tổng thể 6 Baselines (Biểu đồ quan trọng nhất của Bước 1)
- **Đang vẽ cái gì:** Gồm 2 ô tổng hợp trên toàn bộ **72 kịch bản Test**:
  - **Ô trái:** Cột ngang biểu diễn **RART Loss $\mathcal{L}$** kèm thanh sai số **95% Bootstrap CI**. Đường đứt đỏ dọc tại `2.0` là vạch chuẩn FIFO.
  - **Ô phải:** Cột đôi tách riêng **`NormMeanWCT`** (cột đậm) và **`NormP95WCT`** (cột nhạt) so với đường ngang `1.0` của FIFO.
- **Thế nào là TỐT / XẤU:**
  - Ô trái: Thanh **càng ngắn và nằm hẳn bên trái vạch `2.0`** là **TỐT**. Thanh vượt qua `2.0` là **thua FIFO**.
  - Ô phải: **Lý tưởng nhất là CẢ HAI cột đều thấp hơn vạch `1.0`** (vừa nhanh trung bình, vừa không bỏ đói đuôi P95). Nếu cột Mean `< 1.0` nhưng cột P95 vọt lên `> 1.15` → đó là bẫy **bỏ đói đuôi (*tail starvation*)** (**XẤU**).
- **Kết quả thực tế nói gì:**
  - **Thắng áp đảo:** **`Full-State RART`** đạt **`L = 1.7040` `[1.633, 1.775]`** — là **chính sách DUY NHẤT** có cả `NormMean = 0.840` (**giảm 16.0%**) và `NormP95 = 0.864` (**giảm 13.6%**) cùng nằm dưới `1.0`! Thắng tất cả 5 đối thủ còn lại trên `59–64 / 72` kịch bản ($p \le 4.2 \times 10^{-12}$ `***`).
  - **Phát hiện kinh điển trên `SJF` & `Req-Priority`:** Cột Mean giảm nhẹ (`0.923` và `0.929`), nhưng cột **P95 nổ vọt lên `1.209` và `1.162`** (chậm đuôi tới +21%!) vì mải ưu tiên request ngắn mà bỏ đói các workflow lớn → tổng `L > 2.0` (thua FIFO!).
  - **`Autellix (PLAS)` (`L = 2.412`):** Lỗi thời vì gom dịch vụ đã tiêu thụ mà thiếu thông tin cấu trúc/phần còn lại và thiếu cơ chế chống đói theo tuổi workflow.
  - **`HEFT (rank_u)` (`L = 3.476`):** Tệ nhất vì HEFT ưu tiên nút có `rank_u` lớn nhất (**Longest-Workflow-First**), tạo hiệu ứng **đoàn tàu chắn đường (*convoy effect*)** trên hệ thống đa người dùng trực tuyến (`Mean WCT` tăng gấp đôi từ `73.9s` lên `160.9s`!).

#### 4. `fig1_2_baselines_by_tier_and_load.png` — Bản đồ Nhiệt `Tầng × Mức tải` (Bước 1)
- **Đang vẽ cái gì:** Ma trận **9 ô con** (3 Tầng × 3 mức tải `ρ = 0.4, 0.7, 0.9`) theo từng chính sách (hàng). Mỗi ô ghi giá trị RART Loss $\mathcal{L}$.
- **Thế nào là TỐT / XẤU:** **Xanh lá đậm (`< 1.8`) = Tốt vượt trội**; Trắng (`~2.0`) = Ngang FIFO; **Cam/Đỏ (`> 2.2`) = Tệ**.
- **Kết quả thực tế nói gì:**
  - Ở tải nhẹ **`ρ = 0.4`**: Mọi ô đều gần trắng (`1.93–2.09`) — đúng lý thuyết hàng đợi vì GPU chưa nghẽn thì xếp hàng kiểu nào cũng gần như nhau.
  - Ở tải nặng **`ρ = 0.9`** và đặc biệt **`Tier 2 (Real-Lifted) | ρ = 0.9`**: Hàng **`Full-State RART`** chuyển sang **xanh đậm nhất toàn bảng (`L = 1.187` — giảm 45.7% Mean WCT và 35.7% P95 WCT so với FIFO!)**, trong khi `SJF` đỏ rực `3.251`, `Req-Priority` `3.004`, và `HEFT` đỏ cháy `5.649`!
  - Điểm thú vị khách quan cần ghi nhận: ở **`Tier 3 (Dynamic) | ρ = 0.9`**, `Req-Priority` đạt `1.840` (có thắng FIFO), nhưng `Full-State RART` vẫn thắng xa ở **`1.644`**.

#### 5. `fig1_3_baselines_hpc_fairness.png` — 4 Chỉ số HPC, Công bằng & Chi phí Lập lịch
- **Đang vẽ cái gì:** 4 biểu đồ cột cho 6 chính sách: (1) Độ trễ hàng đợi trung bình *Queue Delay (s)*, (2) *Scaled-SLO Req95*, (3) Độ công bằng *Jain's Fairness*, (4) Chi phí CPU *Amortized Overhead (µs/req)*.
- **Thế nào là TỐT / XẤU:**
  - Ô 1 & Ô 2: **Thấp = Tốt**.
  - Ô 3 (*Jain*): **Cao (gần `1.0`) = Tốt**.
  - Ô 4 (*Overhead*): **Thấp = Tốt**.
- **Kết quả thực tế nói gì:**
  - **Cẩn thận khi đọc Ô 1 (*Queue Delay*):** `SJF` (`2.44s`) và `Req-Priority` (`2.61s`) có Queue Delay trung bình *theo request* thấp nhất vì chúng đẩy các request nhỏ chạy trước — **NHƯNG** cái giá phải trả là workflow lớn bị bỏ đói, khiến `P95 WCT` nổ từ `126s` lên `195s` và `Scaled-SLO Req95` tệ hơn (`6.04` và `5.30` so với **`4.32`** của `Full-State RART`)! Đây là bằng chứng sống động nhất phân biệt **lập lịch cấp Request** vs. **lập lịch cấp Workflow**.
  - **Ô 2 (*Scaled-SLO Req95*):** **`Full-State RART` tốt nhất (`4.32`)**, đánh bại toàn bộ 5 đối thủ.
  - **Ô 3 (*Jain's Fairness*):** `Full-State RART` (`0.883`) ngang ngửa nhóm đầu (`Req-Priority 0.894`, `FIFO 0.872`) và vượt xa `HEFT` (`0.704`).
  - **Ô 4 (*Overhead*):** `Full-State RART` chỉ tốn **`22.67 µs/req`** — cực kỳ nhẹ.

#### 6. `fig1_4_baselines_families.png` — Hiệu năng trên Từng Họ Ứng dụng Thực tế (Tier 2 & Tier 3)
- **Đang vẽ cái gì:** 2 heatmap tách riêng 6 họ workflow thực tế ở **Tier 2** (`WfInstances`: `cybershake`, `epigenomics`, `montage`, `1000genome`, `seismology`, `soykb`) và 8 họ agent động ở **Tier 3** (`Helium`, `ReAct memoryful`, `ReAct memoryless`, `LATS`, v.v.).
- **Thế nào là TỐT / XẤU:** Tìm xem hàng **`Full-State RART`** có **đều màu xanh** trên mọi họ hay chỉ ăn may ở 1–2 họ.
- **Kết quả thực tế nói gì:** Hàng `Full-State RART` **xanh đều từ trái sang phải** trên gần như toàn bộ 14 họ ứng dụng (đặc biệt xanh đậm ở các họ DAG sâu/rộng phức tạp ở Tier 2 như `montage`, `epigenomics`, `1000genome` và các họ agent phức tạp ở Tier 3), chứng minh tính tổng quát hóa cao chứ không bị học tủ (*overfit*) theo một dạng đồ thị duy nhất.

#### 7. `fig1_5_baselines_tier1_ofat.png` — Phân tích Độ nhạy 6 Trục Tham số (`Tier-1 OFAT`)
- **Đang vẽ cái gì:** 6 biểu đồ đường tại tải chuẩn `ρ = 0.7`, mỗi ô quét 1 đặc tính cấu trúc của DAG: số nút `num_nodes`, độ song song `alpha`, bậc ra `out_degree`, tỷ lệ gọi tool `ccr_tool`, độ biến thiên kích thước `cv`, và xác suất thử lại `retry_prob`.
- **Thế nào là TỐT / XẤU:** Đường **`Full-State RART` nằm thấp nhất xuyên suốt các giá trị trục X** là **TỐT**; đường nào vọt lên trên vạch `2.0` là bị suy giảm mạnh theo tham số đó.
- **Kết quả thực tế nói gì:** `Full-State RART` duy trì vị trí **thấp nhất và ổn định nhất** trên cả 6 trục. Đặc biệt khi `cv` (độ chênh lệch kích thước giữa workflow ngắn và dài) hoặc `num_nodes` tăng, khoảng cách thắng của `Full-State RART` so với FIFO, SJF và HEFT càng nới rộng.

---

### Nhóm 2 — Bước 1.5: Chẩn đoán Đặc trưng Trạng thái (`Module 2 — Phase A`)

#### 8. `fig2_1_spearman_kendall_simpson.png` — Tương quan Đặc trưng & Nghịch lý Simpson (`N = 14,400` workflows)
- **Đang vẽ cái gì:** 2 heatmap cạnh nhau (**Spearman $r$** bên trái, **Kendall $\tau$** bên phải) đo độ liên hệ giữa 6 biến trạng thái (`C, D, P, R, W, U`) với thời gian hoàn thành **WCT**, tách theo **Tổng thể (*Overall*)** và **3 Tầng riêng lẻ**.
- **Thế nào là TỐT / XẤU (ý nghĩa phát hiện):**
  - Trị tuyệt đối **càng gần `1.0`** (đỏ đậm hoặc xanh dương đậm) → biến đó mang **nhiều tín hiệu dự báo WCT**.
  - Trị tuyệt đối **gần `0.0`** (trắng nhạt) → biến đó **yếu hoặc dư thừa**.
  - Nếu **Tổng thể đậm màu** nhưng **từng Tầng lại trắng nhạt hoặc đổi dấu** → đó là **Nghịch lý Simpson (*Simpson's Paradox*)**: biến chỉ phản ánh sự khác nhau giữa các tầng chứ không phân biệt được workflow nhanh/chậm trong cùng một hệ thống!
- **Kết quả thực tế nói gì (Điểm nhấn học thuật rất đắt giá!):**
  - **`W` (Tuổi/thời gian chờ workflow):** Đỏ rực **`+0.806`** tổng thể và **`+0.81` → `+0.92`** trong từng tầng → **tín hiệu mạnh nhất và ổn định nhất**.
  - **`R` (Khối lượng còn lại):** Đỏ mạnh **`+0.624`** tổng thể (`+0.38` Tier 1, `+0.45` Tier 3), là tín hiệu cốt lõi cho Mean WCT.
  - **`C` (Đường găng):** **`+0.466`** tổng thể (`+0.30` → `+0.53` theo tầng).
  - **PHÁT HIỆN NGHỊCH LÝ SIMPSON TRÊN `D` (Số nút chờ mở khóa):** Nhìn tổng thể có vẻ đậm xanh **`-0.299`**, nhưng khi bóc vào từng tầng thì biến mất gần về 0 và đổi dấu: **`-0.074`** (Tier 1), **`-0.020`** (Tier 2), **`+0.141`** (Tier 3)! Điều này **tiên đoán chính xác** kết quả thực nghiệm Bước 2 và Bước 4 sau này: bỏ `D` không những không hại mà còn làm chính sách tốt hơn!
  - **`P` (Tiến độ hoàn thành):** Tương quan tuyến tính đơn lẻ nhỏ (`-0.173` tổng thể, `+0.04` đến `+0.15` trong tầng) vì `P` tăng dần theo vòng đời workflow, nhưng trong lập lịch động `P` lại hành xử giống *SRPT/tuổi tiến độ* (ưu tiên workflow đã đi gần đích để giải phóng hoàn toàn tài nguyên nhanh).

#### 9. `fig2_2_feature_vs_wct_profiles.png` — Đường cong Quan hệ từng Đặc trưng vs. WCT theo 3 Tầng
- **Đang vẽ cái gì:** 6 ô tương ứng `C, D, P, R, W, U`. Trục ngang là giá trị đặc trưng đã chia nhóm (*decile bins*), trục dọc là **WCT trung vị (đường liền)** và **khoảng tứ phân vị 25%–75% (*IQR*, vùng tô mờ)** cho 3 tầng.
- **Thế nào là TỐT / XẤU:** Đường cong **đơn điệu rõ ràng** (dốc đều lên hoặc xuống, dải IQR gọn) = biến dự báo tốt; đường **nằm ngang hoặc ngoằn ngoèo** = biến nhiễu/kém thông tin.
- **Kết quả thực tế nói gì:** Trực quan hóa rõ ràng đường `W` và `R` tăng dốc rất mượt, trong khi đường `D` gần như đi ngang trong từng tầng (khẳng định trực quan Nghịch lý Simpson ở `fig2_1`).

---

### Nhóm 3 — Bước 2: Cắt tỉa Đặc trưng trên `Full DAG` & Kiểm chứng Phản biện Lớp 1 (`Module 3`)

#### 10. `fig3_1_full_ablation_single_loo.png` — Đánh giá Từng Đặc trưng Đơn lẻ (*Single*) & Loại bỏ từng Biến (*Leave-One-Out — LOO*)
- **Đang vẽ cái gì:** Gồm 2 ô:
  - **Ô trái (`Single-Feature Trade-off`):** Biểu đồ phân tán 5 biến đơn (`single_C, D, P, R, W`) + `full_5` với trục X là **`NormMeanWCT`** và trục Y là **`NormP95WCT`**.
  - **Ô phải (`LOO Δ Test Loss`):** Khi bỏ 1 biến ra khỏi tập đầy đủ `{C,D,P,R,W}`, Loss thay đổi bao nhiêu ($\Delta \mathcal{L} = \mathcal{L}_{\text{bỏ } x} - \mathcal{L}_{\text{full\_5}}$).
- **Thế nào là TỐT / XẤU:**
  - **Ô trái:** Điểm nằm càng sát **góc dưới bên trái** (`NormMean` nhỏ VÀ `NormP95` nhỏ) là **CÀNG TỐT**.
  - **Ô phải:**
    - Thanh **dài sang phải (màu đỏ, $\Delta > 0$):** Bỏ biến đó làm Loss **tăng mạnh** → **biến CỰC KỲ QUAN TRỌNG, không thể bỏ!**
    - Thanh **ngắn sát 0 hoặc lệch sang trái (màu xanh, $\Delta \le 0$):** Bỏ biến đó không sao hoặc **thậm chí còn tốt hơn** → **biến DƯ THỪA!**
- **Kết quả thực tế nói gì:**
  - **Ô trái:** Lộ rõ đánh đổi kinh điển giữa `R` và `W`:
    - `single_R` có **Mean WCT tốt nhất toàn cục (`0.770`)**, nhưng **P95 WCT vọt lên `1.053` (thua FIFO!)** vì bỏ đói workflow dài.
    - `single_W` có **P95 WCT tốt nhất (`0.854`)** vì chống đói triệt để.
    - `single_P` đạt cân bằng bất ngờ cực tốt (`NormMean = 0.844, NormP95 = 0.860, L = 1.7045`), gần như ngang `full_5` (`1.7040`).
    - `single_C` tệ nhất (`3.476`, giống HEFT) và `single_D` cũng thua FIFO (`2.172`).
  - **Ô phải (LOO):**
    - **Bỏ `W` (`loo_no_W`):** Loss tăng vọt **`+0.0903`** (`P95` nổ lên `1.012`) → **`W` là lá chắn P95 bắt buộc không thể thiếu** khi kết hợp các đặc trưng!
    - **Bỏ `D` (`loo_no_D`):** $\Delta = \mathbf{-0.0016}$ (`1.7024 < 1.7040`) → **bỏ `D` còn tốt hơn giữ `D`** (khớp 100% dự đoán Simpson's Paradox ở Bước 1.5!).

#### 11. `fig3_2_full_pareto_k_curve.png` — Đường cong Suy giảm theo Số biến `k` & Biên Pareto Chi phí–Hiệu năng
- **Đang vẽ cái gì:**
  - **Ô trái:** Trục X là số lượng đặc trưng `k = 1..5`, trục Y là **Test Loss $\mathcal{L}$** tốt nhất tại mỗi mức `k`. Đường đứt ngang là ngưỡng bảo toàn 95% hiệu năng. *(Lưu ý: hiện có `k = [1, 4, 5]`; sau khi chạy bổ sung `--supplement-k23` trên laptop và gộp lại, đồ thị sẽ tự động điền đủ `k = 2, 3`).*
  - **Ô phải:** Trục X là chi phí lập lịch `Overhead (µs/req)`, trục Y là `Test Loss`. Đường đứt đen nối các điểm **tối ưu Pareto** (không bị điểm nào khác vừa nhanh hơn vừa chính xác hơn).
- **Thế nào là TỐT / XẤU:** Điểm nằm càng sát **góc dưới bên trái** (vừa ít biến/nhẹ CPU, vừa Loss thấp) là **TỐT nhất**.
- **Kết quả thực tế nói gì:** Nhóm gọn nhẹ (`single_W` chỉ `8.97 µs`, `single_P` chỉ `12.56 µs`) nằm ngay biên Pareto với Loss gần như tương đương `full_5` (`24.45 µs`), chứng minh **không cần kéo theo toàn bộ trạng thái nặng nề vẫn đạt hiệu năng gần đỉnh**.

#### 12. `fig3_3_swap_test_layer1.png` — Kiểm chứng Phản biện Lớp 1 (*Operationalization Swap Tests*)
- **Đang vẽ cái gì:** So sánh `Full-5 Canonical` (định nghĩa chuẩn) với **4 định nghĩa thay thế** của `C` (`C_depth`, `C_float`) và `W` (`W_call_wait`, `W_linear_add`).
- **Thế nào là TỐT / XẤU:**
  - Nếu đổi cách định nghĩa công thức một chút mà kết quả nhảy loạn xạ (ví dụ từ `1.70` lên `2.30`) → **XẤU** (kết luận bị phụ thuộc vào mẹo chọn công thức).
  - Nếu tất cả các thanh **nằm gọn trong một dải rất hẹp quanh `1.70`** → **TỐT** (chứng minh kết luận khoa học vững chắc, không phụ thuộc tiểu tiết công thức).
- **Kết quả thực tế nói gì:** Cả 5 biến thể nằm cực kỳ khít trong dải **`[1.6855, 1.7238]`** (chênh lệch chưa tới `±1.2%`), đồng thời hé lộ `swap_W_linear_add` (`1.6855`, `NormP95 = 0.848`) thậm chí còn nhỉnh hơn nhẹ so với `wf_log` chuẩn (`1.7040`) — một nhận xét thực nghiệm rất trung thực và có giá trị cho mục Thảo luận.

#### 13. `fig3_4_step2_stratified_heatmap.png` — Heatmap Phân tầng `Tier × Load` của Bước 2
- **Đang vẽ cái gì:** So sánh các ứng viên tiêu biểu của Bước 2 (`single_P`, `single_W`, `single_R`, `loo_no_D`, `loo_no_W`, `full_5`, `swap_W_linear_add`) trên 9 tổ hợp `Tier × Load`.
- **Thế nào là TỐT / XẤU:** Xanh đậm đều ở `ρ = 0.7` và `ρ = 0.9` là **TỐT**; ô nào chuyển đỏ/vàng nhạt so với `full_5` là điểm yếu của tập biến đó.
- **Kết quả thực tế nói gì:** Cho thấy rõ vì sao **`single_R` và `loo_no_W` bị gãy ở tải nặng (`ρ = 0.9`)** (mất màu xanh đậm vì P95 tăng vọt khi thiếu `W`), trong khi `single_P`, `loo_no_D`, `full_5` và `swap_W_linear_add` giữ màu xanh đậm ổn định trên toàn bảng.

---

### Nhóm 4 — Bước 3: Thử nghiệm Che mờ Thông tin & Chính sách Thích nghi (`Module 4`)

#### 14. `fig4_1_partial_degradation_curves.png` — Đường cong Suy giảm qua 6 Chế độ Che mờ & Sai số
- **Đang vẽ cái gì:** 2 ô cạnh nhau cho 8 chính sách:
  - **Ô trái (`Visibility Degradation`):** Độ quan sát bị bóp dần từ trái sang phải: `Full Clean` (thấy hết) → `H2 + 10% noise` (nhìn 2 bước) → `H1 + 30% noise` (nhìn 1 bước) → `Frontier + 30% noise` (chỉ thấy nút hiện tại).
  - **Ô phải (`Systematic Bias Stress`):** Ép sai số ước lượng hệ thống tại `H1`: ước lượng thiếu một nửa (`×0.5`), bình thường (`H1 + 30%`), và ước lượng gấp đôi (`×2.0`).
- **Thế nào là TỐT / XẤU:**
  - Đường **nằm càng thấp và càng phẳng (ít dốc lên khi bị che mờ)** là **TỐT** (*chống chịu nhiễu tốt*).
  - Chính sách thích nghi (`Proposed Full Adaptive`, đường màu cam đậm/đỏ nổi bật) ở vị trí **`Full Clean` không được thua `Static Full`** (tính chất *Graceful Degradation D2*).
- **Kết quả thực tế nói gì (Cần đọc kỹ cả điểm thắng lẫn điểm tế nhị!):**
  - Toàn bộ nhóm **Workflow-level RART** (3 đường nằm sát nhau dưới đáy quanh `1.70–1.73`) **đè bẹp hoàn toàn** 5 baseline truyền thống (`FIFO 2.00`, `Req-Priority 2.08`, `SJF 2.13`, `Autellix 2.41`, `HEFT 2.71–3.48`) trên **CẢ 6 CHẾ ĐỘ** ($p < 10^{-11}$)!
  - **Thắng ở 4/6 chế độ:** `Proposed Full Adaptive` đứng **Hạng #1 tuyệt đối** ở:
    - `full_clean`: **`1.7027`** (thắng cả `Static Full 1.7040` lẫn `Static Partial 1.7087`, $p = 0.0091$ `**` → chứng minh trọn vẹn tính chất **Graceful Degradation D2**!),
    - `partial_h2_n10`: **`1.7048`** (thắng `Static Full 1.7074` & `Static Partial 1.7107`, $p = 0.010$ `*`),
    - `partial_h1_half` (`×0.5` bias): **`1.7093`** (#1),
    - `partial_h1_double` (`×2.0` bias): **`1.7077`** (#1).
  - **Điểm yếu trung thực ở 2 chế độ cực đoan (`H1` & `Frontier`):** Tại `partial_h1_n30`, `Proposed Full Adaptive` (`1.7131`) hòa thống kê với `Static Partial` (`1.7077`, $p = 0.286$ `ns`); tại `frontier_n30`, `Proposed Full Adaptive` (`1.7277`) thua nhẹ `Static Partial` (`1.7137`, $p = 0.0004$ `**`). **Nguyên nhân thật sự đã được Bước 4 phơi bày ngay bên dưới (`fig5_1`)!**

#### 15. `fig4_2_step3_adaptive_vs_static_stratified.png` — Soi kính lúp 3 Chính sách RART theo Phân tầng (`H1` & `Frontier`)
- **Đang vẽ cái gì:** Zoom vào 3 đối thủ mạnh nhất (`Static Full`, `Static Partial`, `Proposed Full Adaptive`) trên **9 lát cắt**: `All 72`, 3 mức tải (`ρ = 0.4, 0.7, 0.9`), 3 Tầng (`T1, T2, T3`), `ReAct Memoryful`, `ReAct Memoryless`, và `LATS Tree (OR+Retry)`.
- **Thế nào là TỐT / XẤU:** Cột thấp hơn là tốt hơn trên từng phân khúc cụ thể.
- **Kết quả thực tế nói gì:**
  - Trên **`LATS Tree (OR+Retry)`** (cấu trúc rẽ nhánh + thử lại bất định nhất ở `H1`), **`Proposed Full Adaptive` thắng cả hai bản tĩnh** (`1.8126` vs. `1.8169` và `1.8325`).
  - **Chi tiết ẩn trong bảng CSV (`tab4_step3_stratified_subgroups.csv`) cực đáng chú ý:** Dù Loss tổng hợp (`Mean + P95`) ở `H1` hòa nhau, nhưng ở **đuôi siêu nặng `P99 WCT`**, `Proposed Full Adaptive` **đánh bại cả hai bản tĩnh trên toàn bộ 72 kịch bản (`118.77s` vs. `122.44s` và `125.60s`)** — và đặc biệt tại tải nặng **`ρ = 0.9`**, cắt giảm **P99 WCT tới `-9.8%` (`212.85s` vs. `236.10s` của `Static Partial`)**!

#### 16. `fig4_3_step3_learned_weights.png` — Giải mã "Bộ não" của Chính sách Thích nghi (Trọng số Học được)
- **Đang vẽ cái gì:** 2 ô giải thích công thức `Proposed Full Adaptive` đã học được gì sau RART tuning:
  - **Ô trái:** So sánh trọng số lúc **tải nhẹ (`w_low`, $\rho_t \to 0$)** và **tải nặng (`w_high`, $\rho_t \to 1$)** cho từng biến `{C, D, P, R}`, kèm ghi chú hệ số chống đói $\theta_W$.
  - **Ô phải:** Đường cong suy giảm độ tin cậy $e^{-\lambda_k U}$ theo độ bất định $U \in [0, 1]$. Đường **càng dốc xuống** nghĩa là khi thông tin càng mờ ($U$ tăng), bộ lập lịch **càng chủ động giảm tin cậy** vào biến đó.
- **Thế nào là TỐT / XẤU:**
  - **TỐT (đúng trực giác vật lý):** Đường cong $e^{-\lambda_k U}$ dốc xuống rõ cho các biến dễ nhiễu (`R`, `D`); và `w_high` đẩy mạnh biến ổn định (`P`, `W`) trong khi hạ biến nhiễu (`D`).
  - **Dấu hiệu cảnh báo (phản biện):** Hãy nhìn cột **`w_low['D'] = 1.88`** và **`w_low['C'] = 1.24`** trong Ô trái! Vì `Full-5 Adaptive` phải tối ưu tới **12 tham số** chỉ trong **40 lần thử (`rart-trials = 40`)**, bộ tối ưu chưa kịp triệt tiêu hẳn trọng số của biến nhiễu `D` lúc tải nhẹ (trong khi `Static Partial` chỉ có 5 tham số nên ép gọn `C = 0.08`, `D = 0.06` về sát 0!). Chính `w_low['D']` và `w_low['C']` lớn này là nguyên nhân khiến `Full-5 Adaptive` bị nhiễu nhẹ ở `Frontier`!
  - Ô phải lại rất đẹp: **`R` bị giảm tin cậy mạnh nhất ($\lambda_R = 1.49$)**, kế đến là **`D` ($\lambda_D = 0.98$)** và **`C` ($\lambda_C = 0.34$)** — hoàn toàn khớp với cơ chế lý thuyết của cổng $U$.

---

### Nhóm 5 — Bước 4: Cắt tỉa Thích nghi trên `Partial DAG` (`Module 5`)

#### 17. `fig5_1_partial_ablation_h1_vs_frontier.png` — Cắt tỉa Đặc trưng Thích nghi trên `H1` vs. `Frontier` (Biểu đồ "Bước ngoặt" của Đồ án!)
- **Đang vẽ cái gì:** Gồm 2 ô cột đôi so sánh **Test Loss trên `H1`** (cột đậm) và **Test Loss trên `Frontier`** (cột nhạt):
  - **Ô trái (`Single-Feature Adaptive`):** 5 biến chạy riêng lẻ (`single_C, D, P, R, W`) so với đường ngang `Full-5 Adaptive`.
  - **Ô phải (`Leave-One-Out Adaptive`):** Khi **loại bỏ từng biến một** ra khỏi `Full-5 Adaptive` (`loo_no_C`, `loo_no_D`, `loo_no_P`, `loo_no_R`, `loo_no_W`).
- **Thế nào là TỐT / XẤU:** Cột **càng thấp hơn đường đứt ngang `Full-5 Adaptive`** là **càng TỐT** (chứng tỏ cắt biến đó đi giúp chính sách mạnh hơn!). Cột **cao vọt lên** trên đường ngang → biến bị bỏ là biến **cốt tử không thể bỏ**.
- **Kết quả thực tế nói gì (PHÁT HIỆN BÙNG NỔ CHO BÁO CÁO!):**
  - **Bỏ `D` (`loo_no_D = {C, P, R, W}`):** Test Loss trên `H1` giảm ngay từ `1.7131` xuống **`1.7025` — ĐỨNG HẠNG #1 TOÀN BỘ THÍ NGHIỆM TRÊN `H1`** (đánh bại cả `Static Partial 1.7077`, `Static Full 1.7124`, `single_P 1.7072` và `Full-5 Adaptive 1.7131`!).
  - **Bỏ `C` (`loo_no_C = {D, P, R, W}`):** Test Loss trên `Frontier` giảm mạnh từ `1.7277` xuống **`1.7058` — ĐỨNG HẠNG #1 TOÀN BỘ THÍ NGHIỆM TRÊN `Frontier`** (đánh bại cả `Static Partial 1.7137` lẫn `single_P 1.7072`!).
  - **Bỏ `W` (`loo_no_W`):** Loss nổ vọt lên `1.8134` (`H1`) và `1.8580` (`Frontier`), với `NormP95` vượt trần FIFO (`1.007 / 1.024`) → **khẳng định `W` là biến bất khả xâm phạm ở cả Full DAG lẫn Partial DAG**.
  - **Bỏ `P` (`loo_no_P`):** Gây hại nặng thứ hai trên `Frontier` (`1.7322`).
  - **Ý nghĩa khoa học sâu sắc:** Khi bị che mờ thông tin, việc cố mang theo biến dư thừa/nhiễu (`D` ở `H1`, `C` ở `Frontier`) không chỉ tốn chi phí quan sát mà còn **phóng đại nhiễu và làm phình không gian tham số** (**chứng minh trực tiếp Giả thuyết H5 — *Fragility / Noise-Amplification Cost*!**). Chỉ cần cắt đúng 1 biến nhiễu là kiến trúc Thích nghi `(U, ρ_t)` lập tức **lật kèo đứng #1 trên cả `H1` lẫn `Frontier`**!

#### 18. `fig5_2_partial_k_curve_and_weights.png` — Đường cong `k` trên `Partial DAG` & Trọng số của $S_{\min}^{\mathrm{Partial}}$
- **Đang vẽ cái gì:**
  - **Ô trái:** Đường cong Test Loss tốt nhất theo số lượng đặc trưng `k` trên cả `H1` và `Frontier`. *(Hiện có `k = [1, 4, 5]`; sẽ đầy đủ `k = 1..5` ngay sau khi bạn chạy thêm `--supplement-k23` cho Step 4).*
  - **Ô phải:** Trọng số học được của tập $S_{\min}^{\mathrm{Partial}}$ được Greedy chọn dừng sớm.
- **Cách đọc lưu ý quan trọng ở Ô phải:** Hiện tại vì thuật toán Greedy dừng sớm ở `k = 1` (`S_min = ['P']`) nên Ô phải chỉ hiển thị 1 cột duy nhất `w(P) = 1.0` (đúng hành vi của chính sách 1 biến vì không có `C, D, R` để bật cổng $U$ hay đổi trọng số $\rho_t$). Khi phân tích học thuật, bạn cần đặt `fig5_2` cạnh `fig5_1` (`loo_no_D` và `loo_no_C`) để chỉ rõ: `['P']` đạt 99%+ điểm số ở mức siêu gọn (`k=1`), nhưng tổ hợp gọn kết hợp `(P, W)` với `R/C` có cổng `(U, ρ_t)` mới là cấu hình **phá đỉnh vượt cả `Static Partial` lẫn `single_P`**.

---

### Nhóm 6–8 — Hướng dẫn Đọc trước cho các Biểu đồ Sắp sinh (sau khi chạy `step4_1`, `step4_5`, `extensions`)

Khi bạn chạy xong các chặng còn lại và chạy lại `python Results/analyze_results.py --pdf`, 4 biểu đồ sau sẽ tự động xuất hiện:

- **`fig6_1_factorial_2x2_regimes.png` & `fig6_2_factorial_2x2_stratified_heatmap.png` (Bước 4.1 — Ma trận `2 × 2` tách riêng $U$ và $\rho_t$):**
  - **Đang vẽ cái gì:** So sánh 4 cấu hình trên cùng 1 tập đặc trưng đầu vào (`--features`): `(1) Static` (tắt cả hai), `(2) +U only` (chỉ bật cổng bất định $U$), `(3) +ρ_t only` (chỉ bật chuyển tải $\rho_t$), và `(4) +U+ρ_t` (bật cả hai).
  - **Thế nào là TỐT:** Đường `+U+ρ_t` nằm thấp nhất, và các ô heatmap ở `ρ = 0.9` & `Tier 2/3` xanh hơn bản `Static` (kèm dấu `*` / `**` / `***` trong bảng `tab6_step4_1_factorial_wilcoxon.csv`). Nếu chỉ một trong hai yếu tố (`+U` hoặc `+ρ_t`) đóng góp chính còn yếu tố kia trung tính, biểu đồ cũng phơi bày minh bạch để viết thảo luận trung thực.
- **`fig7_1_multigpu_scalability.png` (Bước 4.5 — Mở rộng Đa GPU HPC `1× / 2× / 4× A100`):**
  - **Đang vẽ cái gì:** 3 ô theo số replica GPU (`1, 2, 4` GPU A100): Thông lượng (*Throughput wf/s*), RART Loss $\mathcal{L}$, và Độ trễ hàng đợi (*Queue Delay*).
  - **Thế nào là TỐT:** Thông lượng tăng gần tuyến tính theo số GPU, trong khi đường chính sách của ta vẫn giữ **Loss thấp hơn rõ rệt so với FIFO và Autellix** ở cả 2× và 4× GPU.
- **`fig8_1_pareto_and_mlp_crosscheck.png` (Extensions — Đánh đổi Pareto mục tiêu $c$ & Kiểm chứng Lớp 2 Tiny MLP):**
  - **Đang vẽ cái gì:** Ô trái là đường cong đánh đổi `NormMean` vs. `NormP95` khi thay đổi trọng số $\lambda \in \{0.25, 0.5, 1.0, 2.0, 4.0\}$; Ô phải so sánh mô hình tuyến tính của ta (*Family-2 Linear*) với mạng nơ-ron phi tuyến (*Layer-2 Tiny MLP*).
  - **Thế nào là TỐT:** Ô trái cong lồi đều đẹp (cho phép vận hành chọn ưu tiên Mean hay P95); Ô phải hai cột gần bằng nhau (chứng minh **không mất đáng kể độ chính xác khi dùng mô hình tuyến tính dễ diễn giải thay vì mạng nơ-ron hộp đen**).

---

## Phần 3 — Cách Đọc nhanh `REPORT_SUMMARY.md` & Các Bảng CSV

- **Muốn xem tổng quan toàn bộ dự án trong 1 trang:** Mở [REPORT_SUMMARY.md](file:///extend/Project_Specialized/Results/analysis_outputs/REPORT_SUMMARY.md) — cuối tệp có **Mục 10: Ma trận Ánh xạ Bằng chứng theo `RQ1–RQ6` & `H1–H5`**, cho biết ngay mỗi câu hỏi nghiên cứu trong luận văn cần trích hình nào và bảng nào.
- **Muốn lấy số liệu chính xác đưa vào bảng LaTeX/Word:** Mở trực tiếp các tệp trong [Results/analysis_outputs/tables/](file:///extend/Project_Specialized/Results/analysis_outputs/tables):
  - `tab1_baselines_stratified.csv` & `tab1_wilcoxon_tests.csv` → Bảng chính của Bước 1 (`Overall`, `Tier`, `Load`, `Tier × Load`, `Wilcoxon p-value`).
  - `tab2_correlations_full.csv` → Bảng tương quan Spearman/Kendall chứng minh Nghịch lý Simpson ở Bước 1.5.
  - `tab3_step2_ablation_full.csv` → Bảng cắt tỉa `Full DAG` & Swap Tests Lớp 1 ở Bước 2.
  - `tab4_step3_regimes_summary.csv`, `tab4_step3_wilcoxon.csv`, `tab4_step3_stratified_subgroups.csv` → Toàn bộ bảng số liệu 6 chế độ che mờ, kiểm định thống kê và phân khúc `P99` / `LATS` / `ReAct` ở Bước 3.
  - `tab5_step4_ablation.csv` → Bảng cắt tỉa `Partial DAG` (`H1` & `Frontier`) ở Bước 4.
