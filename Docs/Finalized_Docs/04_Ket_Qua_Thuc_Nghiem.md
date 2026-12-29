# Phần 4: Kết Quả Thực Nghiệm (Giai đoạn 0 đến Bước 4.1) và 11 Giới Hạn Nghiên Cứu

## Nhắc lại từ các phần trước

Ở **[Phần 2](./02_Xay_Dung_Cong_Thuc.md)** và **[Phần 3](./03_Quy_Trinh_Thi_Nghiem_Va_He_Thong.md)**, ta đã khóa chặt toàn bộ khung phương pháp và hạ tầng đánh giá:
- **Hàm mục tiêu tối ưu $\mathcal{L}(S)$**: $\mathcal{L}(S) = \text{NormMeanWCT}(S) + \text{NormP95WCT}(S)$, lấy trung bình hình học tỷ số so với FIFO qua các kịch bản, nên **FIFO luôn bằng $2.0000$** và giá trị nhỏ hơn $2.0$ là tốt hơn FIFO. Tập tối thiểu đủ dùng $S_{\min}$ là tập con nhỏ nhất đạt $\text{GainRetention}(S) \ge 95\%$ trên tập hiệu chuẩn.
- **Ba chế độ quan sát $\mathcal{I}_t$**: `Full` (biết toàn bộ đồ thị trừ nhánh `OR` đã cắt), `Partial-H` ($H \in \{1, 2\}$, nhìn trước tối đa $H$ cạnh), và `Frontier-only` (chỉ thấy các nút đã xong và đang sẵn sàng).
- **Môi trường và Dữ liệu**: Bộ mô phỏng `Simulator/vidur_agentic/` chạy `1× NVIDIA A100 80GB`, `Meta-Llama-3-8B`, ghép mẻ Sarathi-Serve (`batch_size_cap = 16`, `chunk_size = 512`, hệ số nhân tải $M = 14.0\times$), đánh giá trên **72 kịch bản kiểm thử chưa từng thấy** (14,400 workflow thuộc 3 tầng) sau khi tối ưu bằng giao thức RART (Optuna TPE) trên 18 kịch bản đại diện thuộc 44 kịch bản hiệu chuẩn.
- **Các chỉ số phụ trợ và kiểm định**: `SLR` và `Req95` đo mức chậm so với khi workflow chạy một mình, chỉ số Jain $\mathcal{J}$ đo độ công bằng, khoảng tin cậy Bootstrap 5,000 lần, kiểm định Wilcoxon theo cặp hai phía qua 72 kịch bản, và tỷ số Thắng/Hòa/Thua (`W/T/L` với ngưỡng hòa $\pm 0.5\%$).
- **Năm Giả thuyết nghiên cứu từ [Phần 1](./01_Khao_Sat_Va_Tiep_Can.md)**: **H1** dự đoán chính sách mức workflow thắng chính sách mức yêu cầu trên tải có phụ thuộc, **H2** dự đoán tồn tại tập con nhỏ giữ $\ge 95\%$ mức cải thiện của tập đủ so với FIFO, **H3** dự đoán cơ chế thích nghi $(U, \rho_t)$ thắng bản tĩnh khi thiếu thông tin, **H4** dự đoán lợi thế đó rõ nhất ở tải cao, đồ thị động và công cụ biến thiên mạnh, và **H5** dự đoán dưới quan sát một phần có nhiễu thì bỏ bớt đặc trưng dự phóng tương lai có thể cải thiện hiệu năng.

Phần 4 này trình bày đầy đủ diễn biến thực nghiệm trong phạm vi Đồ án Chuyên ngành (từ Giai đoạn 0 đến Bước 4.1, khớp với `Docs/Latex/chapters/c6b_ket_qua.tex` và 13 bảng kết quả từ `Results/analysis_outputs/tables/tab0_dataset_and_equiv_audit.csv` đến `Results/analysis_outputs/tables/tab6_step4_1_factorial_wilcoxon.csv`).

---

## 1. Giai đoạn 0: Cổng kiểm định, Hiệu chuẩn tải và Chi phí ra quyết định (RQ6)

Trước khi đánh giá thuật toán nào hay dở, hệ thống phải vượt qua 3 bài kiểm tra nền tảng để bảo đảm kết quả đo không phải do lỗi phần mềm hay cấu hình lệch (`Docs/Latex/chapters/c6b_ket_qua.tex:3-83`, `Results/analysis_outputs/tables/tab0_dataset_and_equiv_audit.csv`, `tab0_load_calibration_probe.csv`, `tab0_rq6_uncached_overhead.csv`).

### 1.1. Cổng kiểm định tương đương (*Equivalence Gate*) và Không rò rỉ dữ liệu
- **Kết quả (`tab0_dataset_and_equiv_audit.csv:13-17`)**: Khi chạy 100 yêu cầu độc lập (workflow 1 nút, không có công cụ) theo chính sách FIFO trên cả Vidur gốc và `AgenticSimulator`, sai khác tuyệt đối lớn nhất giữa hai bên đúng bằng **`0.0`** trên cả 5 chỉ số kiểm định (`completed_at`, `e2e_time`, `scheduling_delay`, `preempted_time`, `num_restarts`), và kiểm tra tường lửa quan sát đạt `zero_oracle_leakage_passed = True`. Thời gian chạy trọn một kịch bản 200 workflow chỉ mất `2.621 s`, với chi phí lập lịch trung bình có bộ đệm là `28.53 µs/yêu cầu`.
- **Ý nghĩa thận trọng (Giới hạn L9)**: Kết quả chứng minh 3 điểm can thiệp hoàn toàn không làm biến dạng cơ chế ghép mẻ hay bộ nhớ của Vidur gốc với yêu cầu đơn lẻ. Tuy nhiên, phần điều phối nhiều nút và mở khóa theo cạnh được kiểm tra bằng rà soát mã nguồn thủ công chứ chưa có đối chứng tự động độc lập.

### 1.2. Đầu dò hiệu chuẩn tải ($M = 14.0\times$) và Phát hiện quan trọng về Bộ nhớ KV-Cache

Tại mức tải danh nghĩa cao nhất $\rho = 0.9$ (với `batch_size_cap = 16`), nhóm quét hệ số nhân tốc độ đến $M \in \{1, 8, 12, 14, 16\}$ trên 3 kịch bản đại diện của tập hiệu chuẩn (50 workflow mỗi kịch bản cho Tầng 1 / Tầng 2 / Tầng 3) (`tab0_load_calibration_probe.csv`, `Docs/Latex/chapters/c6b_ket_qua.tex:12-45`):

| Hệ số $M$ | GPU bận (%) (T1 / T2 / T3) | Mẻ TB (yêu cầu) | Chờ hàng đợi TB (s) | Chờ hàng đợi P95 (s) | Mean WCT (s) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| $1$ | `47.9 / 31.8 / 43.2` | `1.74 / 2.94 / 2.26` | `0.006 / 0.437 / 0.020` | `0.011 / 2.344 / 0.082` | `19.50 / 38.23 / 11.99` |
| $8$ | `100.0 / 98.0 / 59.8` | `6.99 / 8.50 / 7.65` | `0.026 / 0.629 / 0.677` | `0.123 / 2.873 / 1.937` | `22.40 / 43.45 / 16.67` |
| $12$ | `99.6 / 93.4 / 59.5` | `10.16 / 13.62 / 9.22` | `0.097 / 2.441 / 1.199` | `0.473 / 5.920 / 2.460` | `24.96 / 60.62 / 19.58` |
| **$14$ (chọn)** | **`98.8 / 90.5 / 61.1`** | **`11.09 / 14.25 / 9.41`** | **`0.389 / 8.537 / 1.566`** | **`1.383 / 15.680 / 3.018`** | **`28.16 / 106.23 / 21.59`** |
| $16$ | `98.9 / 89.8 / 61.9` | `11.48 / 14.53 / 9.42` | `0.912 / 13.090 / 1.866` | `2.505 / 24.900 / 3.334` | `33.06 / 135.95 / 23.35` |

- **Vì sao chọn $M = 14$?** Tại $M = 1$, GPU còn nhàn rỗi và hầu như không có hàng đợi (chờ TB chỉ `0.006` đến `0.437 s`). Tại $M = 14$, hàng đợi đã hình thành rõ rệt trên cả 3 tầng với kích thước mẻ trung bình đạt `9.41` đến `14.25`, trong khi đến $M = 16$ thì hàng đợi Tầng 2 bắt đầu bùng nổ vọt lên `13.090 s` (P95 `24.900 s`).
- **Phát hiện then chốt về KV-Cache (Giới hạn L8)**: Ở mọi mức thăm dò của đầu dò tải, mức chiếm bộ nhớ đệm KV-cache tối đa chỉ đạt **`4.5%`** (cụ thể `4.27% / 4.33% / 3.38%` ở $M=14$), và trên toàn bộ mọi lần chạy từ Bước 1 đến Bước 4.1, **mức chiếm KV-cache cao nhất chỉ đạt `9.5%` với tổng số lần thu hồi bộ nhớ (`total_preemptions`) bằng `0`**. Điều này có hệ quả cực kỳ quan trọng: với trần kích thước mẻ `16` trên GPU A100 80GB phục vụ `Llama-3-8B`, bộ nhớ VRAM rất dư dả, nên thành phần áp lực bộ nhớ $\rho_t^{\text{KV}}$ gần như không được kích hoạt và $\rho_t$ chủ yếu phản ánh áp lực token chờ $\rho_t^{\text{tok}}$.

### 1.3. Chi phí tính lại không đệm (Trả lời RQ6)

Để đo chi phí ra quyết định trong trường hợp xấu nhất, nhóm tắt hoàn toàn bộ đệm sự kiện (`use_event_cache = False`), cố định độ dài hàng đợi $|\mathcal{R}_t| = 16$ yêu cầu và quét số nút $v \in \{4, 8, 16, 32, 64\}$ qua 150 lần lặp (`tab0_rq6_uncached_overhead.csv`, `Docs/Latex/chapters/c6b_ket_qua.tex:47-83`):
- Dưới chế độ **`Full`**: Chi phí của **Họ 2 thích nghi** (`{C,P,R,W}+U+rho_t`) tăng gần như **tuyến tính theo $v$**, từ **`9.71 µs/req`** ở $v=4$ lên tới **`71.93 µs/req`** ở $v=64$ (tức mất `1,150.92 µs` $\approx 1.15\text{ ms}$ để sắp xếp trọn hàng đợi 16 yêu cầu), bởi thuật toán phải duyệt lại toàn bộ đồ thị con còn lại để tính $C$ và $R$.
- Dưới chế độ **`Partial-H1`**: Chi phí chỉ nằm phẳng trong khoảng **`9.16 µs/req`** ($v=4$) đến **`12.07 µs/req`** ($v=64$, tức tổng cộng chỉ `193.03 µs` cho 16 yêu cầu), **gần như bất biến trước kích thước đồ thị** vì chỉ cần duyệt các nút lân cận cách 1 bước. (Để so sánh, `SJF` luôn tốn khoảng `2.11` đến `2.19 µs/req` ở mọi kích thước).

---

## 2. Bước 1: So sánh với 5 Phương pháp Đối chứng dưới Đồ thị Đầy đủ (RQ2, H1)

Bước 1 đánh giá xem hàm ưu tiên Họ 2 dùng đủ 5 đặc trưng tối ưu bằng RART (**Full-State RART**) có đánh bại 5 phương pháp đối chứng trên 72 kịch bản kiểm thử ở chế độ `Full` hay không (`Results/analysis_outputs/tables/tab1_baselines_stratified.csv`, `tab1_wilcoxon_tests.csv`, `Docs/Latex/chapters/c6b_ket_qua.tex:89-176`):

| Chính sách | NormMean | NormP95 | $\mathcal{L}$ [95% CI] | Mean / P95 / P99 WCT (s) | Req95 | Jain ($\mathcal{J}$) | W/T/L (Full-State thắng) | Wilcoxon $p$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| FIFO | `1.0000` | `1.0000` | `2.0000` `[2.000, 2.000]` | `73.93 / 126.15 / 146.38` | `5.86` | `0.8720` | `59 / 12 / 1` | $3.52 \times 10^{-13}$ |
| SJF (mức yêu cầu) | `0.9232` | `1.2085` | `2.1318` `[2.055, 2.226]` | `73.08 / 195.09 / 253.46` | `6.04` | `0.8511` | `59 / 12 / 1` | $4.20 \times 10^{-12}$ |
| Req-Priority (mức yêu cầu) | `0.9293` | `1.1616` | `2.0909` `[2.023, 2.176]` | `72.86 / 179.60 / 226.35` | `5.30` | `0.8942` | `59 / 12 / 1` | $3.05 \times 10^{-12}$ |
| Autellix (PLAS) | `1.0992` | `1.3131` | `2.4123` `[2.290, 2.543]` | `77.66 / 159.97 / 201.27` | `5.80` | `0.8558` | `64 / 8 / 0` | $2.23 \times 10^{-13}$ |
| HEFT (chỉ pha xếp hạng) | `1.6110` | `1.8647` | `3.4757` `[3.133, 3.842]` | `160.94 / 306.93 / 332.70` | `17.39` | `0.7041` | `62 / 8 / 2` | $1.11 \times 10^{-12}$ |
| **Full-State RART** | **`0.8396`** | **`0.8643`** | **`1.7040`** `[1.633, 1.775]` | **`51.77 / 97.06 / 122.16`** | **`4.32`** | `0.8829` | — | — |

Những phát hiện cốt lõi từ Bước 1:

1. **Full-State RART vượt trội toàn diện (Ủng hộ H1)**: Đạt $\mathcal{L} = 1.7040$, tức giảm **`16.0%` WCT trung bình** và **`13.6%` WCT ở phân vị P95** so với FIFO theo trung bình hình học (tính theo trung bình cộng thì Mean WCT giảm từ `73.93 s` xuống `51.77 s`, P95 giảm từ `126.15 s` xuống `97.06 s`, P99 giảm từ `146.38 s` xuống `122.16 s`). `Req95` giảm từ `5.86` xuống `4.32` và độ công bằng Jain đạt `0.8829` (cao hơn FIFO). Nó đánh bại tất cả 5 đối chứng trên `59` đến `64` kịch bản trong tổng số `72` kịch bản với ý nghĩa thống kê rất cao ($p \le 4.20 \times 10^{-12}$).
2. **Thất bại của hai chính sách mức yêu cầu (SJF và Req-Priority)**: Dù giảm nhẹ thời gian trung bình (`NormMean` `0.9232` và `0.9293`), cả hai đều làm **phần đuôi phình to thảm hại** (`NormP95` vọt lên `1.2085` và `1.1616`, P99 WCT nhảy từ `146.38 s` của FIFO lên tới `253.46 s` và `226.35 s`) vì liên tục đẩy lùi các bước dài của những workflow lớn.
3. **Thất bại của hai đối chứng mức workflow cũ (HEFT và Autellix)**:
   - **HEFT** đạt $\mathcal{L} = 3.4757$ (Jain tụt xuống `0.7041`), tệ nhất bảng! Lý do là vì `rank_u` lớn ở các workflow khổng lồ có đường găng dài, nên khi ghép chung hàng đợi đa workflow, HEFT luôn ưu tiên workflow khổng lồ trước và bỏ đói toàn bộ các workflow nhỏ (ngược hoàn toàn với SRPT, gây hiệu ứng đoàn tàu).
   - **Autellix (PLAS)** đạt $\mathcal{L} = 2.4123$ tổng thể (tốt hơn FIFO ở duy nhất lát cắt Tầng 2 tải cao $\rho = 0.9$ với $\mathcal{L} = 1.7489$), vì chiến lược ưu tiên workflow ít sử dụng tài nguyên nhất (**LAS**, viết tắt của *Least Attained Service*, ưu tiên công việc đã nhận ít thời gian phục vụ GPU nhất) đi ngược với tính chất có nhớ ($\eta > 0$) của đa số workflow trong tập dữ liệu và thiếu thông tin khối lượng còn lại.

### Tách lát cắt theo Tải và Loại đồ thị: Khi nào lập lịch mức yêu cầu bộc lộ hạn chế? (Mục tiêu 3)

Phân tích tách lớp theo mức tải và tầng dữ liệu (`tab1_baselines_stratified.csv`, `Docs/Latex/chapters/c6b_ket_qua.tex:124-175`, tổng kết tại `Docs/Latex/chapters/c8_ket_luan.tex:46-58`) cho thấy rõ **3 điều kiện** khiến lập lịch mức yêu cầu sụp đổ:

| Lát cắt dữ liệu | SJF (`NormMean / NormP95`) | Req-Priority (`NormMean / NormP95`) | Full-State RART (`NormMean / NormP95`, $\mathcal{L}$) |
| :--- | :---: | :---: | :---: |
| $\rho = 0.4$ (18 kịch bản, mẻ TB `7.25`) | `0.992 / 1.008` | `0.992 / 1.004` | `0.960 / 0.972` ($\mathcal{L} = 1.9319$) |
| $\rho = 0.7$ (36 kịch bản, mẻ TB `12.60`) | `0.947 / 1.146` | `0.950 / 1.123` | `0.875 / 0.884` ($\mathcal{L} = 1.7594$) |
| $\rho = 0.9$ (18 kịch bản, mẻ TB `14.29`) | `0.816 / 1.611` ($\mathcal{L}=2.4271$) | `0.832 / 1.438` | `0.677 / 0.734` ($\mathcal{L} = 1.4104$) |
| Tầng 1 (Tham số hóa, 30 kịch bản) | `0.909 / 1.201` | `0.917 / 1.167` | `0.869 / 0.882` ($\mathcal{L} = 1.7515$) |
| Tầng 2 (Đồ thị thực tới 64 nút, 18 kịch bản) | `1.034 / 1.390` | `1.031 / 1.307` | `0.706 / 0.765` ($\mathcal{L} = 1.4706$) |
| Tầng 3 (Tác nhân động, 24 kịch bản) | `0.864 / 1.096` | `0.874 / 1.057` | `0.916 / 0.923` ($\mathcal{L} = 1.8393$) |
| **Tầng 2, $\rho = 0.9$ (6 kịch bản)** | **`1.154 / 2.096`** ($\mathcal{L}=3.2509$) | **`1.151 / 1.853`** ($\mathcal{L}=3.0042$) | **`0.543 / 0.643`** ($\mathcal{L} = 1.1865$) |

- **Điều kiện 1 (Hàng đợi bắt đầu hình thành)**: Ở tải thấp $\rho = 0.4$, thứ tự hàng đợi gần như vô nghĩa (SJF lệch chưa tới $1\%$ so với FIFO). Khoảng cách chỉ bùng phát từ $\rho = 0.7$ và lớn nhất ở $\rho = 0.9$ ($\mathcal{L} = 1.4104$ so với `2.4271` của SJF).
- **Điều kiện 2 (Quan tâm đến độ trễ đuôi)**: Khi tải tăng lên $\rho = 0.9$, SJF làm giảm `NormMean` (`0.816`) nhưng đẩy `NormP95` vọt lên `1.611`. Nếu chỉ nhìn giá trị trung bình, nhược điểm của lập lịch mức yêu cầu sẽ bị che lấp.
- **Điều kiện 3 (Đồ thị nhiều nút có đường găng dài)**: Trên Tầng 2 (đồ thị khoa học thực tế lên tới 64 nút) ở tải cao $\rho = 0.9$, SJF thua FIFO cả ở trung bình lẫn đuôi (`NormP95 = 2.096`), trong khi Full-State RART đạt $\mathcal{L} = 1.1865$ (kéo Mean WCT từ `359.61 s` xuống `190.01 s`, giảm `47.2%`, và kéo P95 từ `555.87 s` xuống `349.33 s`, giảm `37.2%`). Ngược lại trên Tầng 3 (nhiều workflow ngắn), SJF lại đạt trung bình tốt hơn (`0.864` so với `0.916`) và chỉ lộ nhược điểm ở phần đuôi (`1.096` so với `0.923`).

---

## 3. Bước 1.5: Tương quan đặc trưng, Nghịch lý Simpson trên $P$ và Giả tượng liên tầng trên $D$ (RQ1)

Để hiểu đặc trưng nào mang tín hiệu mạnh gắn với WCT trước khi lược bỏ, nhóm trích xuất vết chạy FIFO trên toàn bộ `14,400` workflow kiểm thử, tính giá trị trung bình của mỗi đặc trưng suốt thời gian tồn tại của workflow và đo hệ số tương quan hạng **Spearman ($r_s$)** và **Kendall ($\tau_k$)** (`Results/analysis_outputs/tables/tab2_correlations_full.csv`, `Docs/Latex/chapters/c6b_ket_qua.tex:177-217`). Thay vì dùng tương quan tuyến tính Pearson vốn nhạy cảm với giá trị ngoại lai và đòi hỏi quan hệ đường thẳng, nhóm chọn hai thước đo tương quan hạng phi tham số này để kiểm tra quan hệ đơn điệu theo thứ tự xếp hạng trên các biến có phân phối lệch nặng đuôi. Cả $r_s$ và $\tau_k$ đều nằm trong đoạn $[-1, +1]$: giá trị gần $+1$ báo hiệu đặc trưng càng lớn thì WCT có xu hướng càng dài, gần $-1$ là nghịch biến theo thứ tự, và gần $0$ là không có liên hệ đơn điệu rõ rệt:

| Đặc trưng | Toàn tập ($r_s / \tau_k$) | Tầng 1 ($r_s / \tau_k$) | Tầng 2 ($r_s / \tau_k$) | Tầng 3 ($r_s / \tau_k$) |
| :---: | :---: | :---: | :---: | :---: |
| $W$ | `+0.8056 / +0.6377` | `+0.9001 / +0.7298` | `+0.8117 / +0.6199` | `+0.9248 / +0.7698` |
| $R$ | `+0.6240 / +0.4443` | `+0.3784 / +0.2633` | `+0.0569 / +0.0383` | `+0.4510 / +0.3139` |
| $C$ | `+0.4655 / +0.3282` | `+0.5267 / +0.3790` | `+0.3023 / +0.2055` | `+0.5094 / +0.3698` |
| $U$ | `+0.2323 / +0.1620` | `+0.1914 / +0.1313` | `-0.1362 / -0.0908` | `+0.0564 / +0.0415` |
| **$P$** | **`-0.1734 / -0.1159`** | **`+0.1490 / +0.1010`** | **`+0.1499 / +0.1014`** | **`+0.0357 / +0.0225`** |
| **$D$** | **`-0.2988 / -0.2012`** | **`-0.0741 / -0.0493`** | **`-0.0203 / -0.0148`** | **`+0.1412 / +0.0998`** |

Hai phát hiện chẩn đoán cực kỳ sắc bén (cần phân biệt chuẩn xác để tránh nhầm lẫn từ tài liệu phụ `How_to_Read_Results.md:108`):
1. **$W$, $R$, $C$ tương quan dương mạnh nhất với WCT**: Trong đó $W$ cao nhất (`+0.8056`) một phần mang tính tất định theo định nghĩa vì workflow sống càng lâu thì thời gian chờ tích lũy $W$ càng lớn. Đáng chú ý ở Tầng 2 (đồ thị nhiều nút), $C$ (`+0.3023`) gắn với WCT chặt hơn nhiều so với $R$ (`+0.0569`).
2. **Nghịch lý Simpson kinh điển xảy ra ở $P$, KHÔNG phải ở $D$** (`Docs/Latex/chapters/c6b_ket_qua.tex:206-208`):
   - **Trên $P$ (Nghịch lý Simpson thật sự)**: Khi gộp chung cả 3 tầng, $P$ có tương quan **âm** ($r_s = -0.1734$), nhưng khi tách vào bên trong **từng tầng riêng lẻ**, $P$ lại có tương quan **dương trong cả 3 tầng** ($+0.1490$ ở Tầng 1, $+0.1499$ ở Tầng 2, $+0.0357$ ở Tầng 3). Vì sao có sự đảo dấu kỳ lạ này? Trong nội bộ một tầng, các workflow lớn mất nhiều thời gian để hoàn thành hơn nên trải qua nhiều bước ở trạng thái tiến độ cao làm $P$ trung bình cao hơn. Nhưng khi gộp các tầng lại, Tầng 2 là các đồ thị khoa học khổng lồ mất rất nhiều thời gian có tiến độ trung bình khi đang chờ thấp hơn so với các chuỗi ngắn ở Tầng 3, tạo ra một độ dốc âm giả trên toàn tập.
   - **Trên $D$ (Giả tượng liên tầng, không đảo dấu toàn bộ)**: Dù trên toàn tập $D$ có $r_s = -0.2988$ ($p = 1.05 \times 10^{-294}$), khi soi vào từng tầng thì $D$ gần như bằng $0$ và **vẫn mang dấu âm** ở cả Tầng 1 (`-0.0741`) lẫn Tầng 2 (`-0.0203`), chỉ dương ở Tầng 3 (`+0.1412`). Tương quan âm mạnh của $D$ ở toàn tập chủ yếu là giả tượng sinh ra từ sự khác biệt giữa các tầng chứ không phải nghịch lý Simpson đảo chiều đồng loạt.

---

## 4. Bước 2: Lược bỏ $k=1\dots 5$ dưới Đồ thị Đầy đủ và Đường biên Pareto (RQ2, RQ3, H2)

Nhóm chạy RART cho toàn bộ 20 tập con trải từ $k = 1$ đến $k = 5$ dưới chế độ `Full` kèm 4 phép thử hoán đổi định nghĩa (`Results/analysis_outputs/tables/tab3_step2_ablation_full.csv`, `Docs/Latex/chapters/c6b_ket_qua.tex:219-302`):

| Nhóm | Tập đặc trưng $S$ | $k$ | $\mathcal{L}_{\text{calib}}$ | GainRet. | $\mathcal{L}_{\text{test}}$ | NormMean / NormP95 | Chi phí ($\mu$s) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Tham chiếu | `{C, D, P, R, W}` (Full-5) | `5` | `1.5928` | `100.0%` | `1.7040` | `0.8396 / 0.8643` | `24.45` |
| Tập đơn | **`{P}`** ($S_{\min}^{\text{Full}}$) | `1` | `1.5888` | **`101.0%`** | `1.7045` | `0.8443 / 0.8602` | `12.56` |
| Tập đơn | **`{W}`** (Biên Pareto) | `1` | `1.5958` | **`99.3%`** | `1.7099` | `0.8563 / 0.8536` | **`8.97`** |
| Tập đơn | `{R}` | `1` | `1.7618` | `58.5%` | `1.8226` | `0.7695 / 1.0531` | `10.30` |
| Tập đơn | `{D}` | `1` | `2.3396` | `-83.4%` | `2.1723` | `1.0908 / 1.0815` | `10.03` |
| Tập đơn | `{C}` ($=$ HEFT) | `1` | `3.7121` | `-420.5%` | `3.4755` | `1.6109 / 1.8646` | `14.58` |
| Cặp ($k=2$) | **`{R, W}`** (Biên Pareto) | `2` | `1.5855` | `101.8%` | **`1.7024`** | `0.8400 / 0.8624` | **`9.96`** |
| Cặp ($k=2$) | `{P, W}` | `2` | `1.5854` | `101.8%` | `1.7043` | `0.8449 / 0.8594` | `11.19` |
| Cặp ($k=2$) | `{P, R}` (thiếu $W$) | `2` | `1.7106` | `71.1%` | `1.8025` | `0.7887 / 1.0138` | `12.81` |
| Cặp ($k=2$) | `{D, P}` (thiếu $W$) | `2` | `1.7468` | `62.2%` | `1.8124` | `0.8471 / 0.9654` | `12.40` |
| Cặp ($k=2$) | `{C, P}` (thiếu $W$) | `2` | `1.9780` | `5.4%` | `2.0168` | `0.9122 / 1.1046` | `20.21` |
| Ba ($k=3$) | **`{C, P, W}`** (Biên Pareto) | `3` | `1.5871` | `101.4%` | **`1.7004`** | `0.8454 / 0.8550` | `20.44` |
| Ba ($k=3$) | **`{C, R, W}`** (Biên Pareto) | `3` | `1.5933` | `99.9%` | `1.7007` | `0.8189 / 0.8818` | `19.16` |
| Ba ($k=3$) | `{P, R, W}` / `{D, P, W}` | `3` | `1.5826 / 1.5855` | `102.5% / 101.8%` | `1.7047 / 1.7056` | — | `10.66 / 13.06` |
| Bỏ một ($k=4$) | `{C, P, R, W}` (bỏ $D$) | `4` | `1.5915` | `100.3%` | `1.7024` | `0.8294 / 0.8730` | `21.24` |
| Bỏ một ($k=4$) | Bỏ $R$ / Bỏ $P$ / Bỏ $C$ | `4` | `1.5938 / 1.5993 / 1.6022` | `99.8% / 98.4% / 97.7%` | `1.7057 / 1.7114 / 1.7131` | — | `24.92 / 21.82 / 12.89` |
| Bỏ một ($k=4$) | `{C, D, P, R}` (**bỏ $W$**) | `4` | `1.7035` | **`72.8%`** | **`1.7943`** | `0.7819 / 1.0124` | `26.35` |
| Hoán đổi ($k=5$) | `C=depth` / `C=float` | `5` | `1.5859 / 1.5675` | `101.7% / 106.2%` | `1.7103 / 1.6970` | — | `17.98 / 29.28` |
| Hoán đổi ($k=5$) | `W=call_wait` / `W=linear_add` | `5` | `1.6206 / 1.5670` | `93.2% / 106.3%` | `1.7238 / 1.6855` | `0.8169/0.9069` / `0.8375/0.8480` | `23.79 / 22.96` |

Bốn kết luận sắc nét từ Bước 2:
1. **Chỉ cần 1 đặc trưng là đạt ngưỡng 95% (Ủng hộ H2)**: Quy tắc dừng sớm chọn **$S_{\min}^{\text{Full}} = \{P\}$** (`101.0%` trên tập hiệu chuẩn, $\mathcal{L}_{\text{test}} = 1.7045$, chi phí giảm một nửa xuống `12.56 µs`). Ngoài ra `{W}` cũng đạt `99.3%` (`1.7099`, `8.97 µs`), chứng tỏ tập tối thiểu ở ngưỡng quy ước `95%` là **không duy nhất**.
2. **$W$ là chốt chặn không thể thiếu cho phần đuôi**: Mọi tập $k=2$ hoặc $k=4$ thiếu $W$ đều sụp đổ ở `NormP95` (từ `0.9654` lên tới `1.1046`, tệ hơn FIFO), trong khi hễ ghép $W$ cùng $R$ hay $P$ thì hiệu năng lập tức ngang ngửa hoặc vượt cả Full-5.
3. **$D$ dư thừa và gây hại nhẹ**: Dùng riêng $D$ tệ hơn FIFO (`2.1723`), và bỏ $D$ khỏi Full-5 giúp $\mathcal{L}_{\text{test}}$ cải thiện từ `1.7040` xuống `1.7024`.
4. **Đường biên Pareto và Tính ổn định trước hoán đổi định nghĩa**: Bốn cấu hình nằm trên đường biên Pareto đánh đổi chất lượng và chi phí gồm **`{W}`** (`8.97 µs, 1.7099`), **`{R, W}`** (`9.96 µs, 1.7024`, điểm cân bằng thực dụng nhất khi chi phí chỉ bằng **41%** Full-5 mà điểm tốt hơn), **`{C, R, W}`** (`19.16 µs, 1.7007`), và **`{C, P, W}`** (`20.44 µs, 1.7004`). Tập đủ 5 đặc trưng (`24.45 µs, 1.7040`) hoàn toàn **bị trội (*Pareto-dominated*)**. Đồng thời, cả 4 phép hoán đổi định nghĩa $C$ và $W$ chỉ dao động trong phạm vi $\le 1.2\%$ quanh mốc `1.7040` (với `W = call_wait` cho phần đuôi tệ nhất `0.9069`, củng cố lựa chọn $W$ cấp workflow), chứng tỏ kết luận về H2 không phụ thuộc nhạy cảm vào cách viết công thức.

---

## 5. Bước 3: Sáu chế độ quan sát và nhiễu, và Vì sao Full-5 Adaptive vấp ngã? (RQ4, H3)

Ở Bước 3, chính sách **`Adaptive (Full-5)`** (bật đầy đủ 5 đặc trưng kèm $U$ và $\rho_t$, tổng cộng **12 tham số**) được tối ưu 40 lượt trên `Partial-H1` nhiễu $\pm 30\%$, sau đó mang đi thử sức qua **6 chế độ quan sát và nhiễu** đối chiếu với hai bản tĩnh (`Static Full-tuned` và `Static Partial-tuned`, mỗi bản chỉ có 5 tham số) (`tab4_step3_regimes_summary.csv`, `tab4_step3_wilcoxon.csv`, `Docs/Latex/chapters/c6b_ket_qua.tex:310-383`):

| Chính sách | `Full` (0%) | `Partial-H2` ($\pm 10\%$) | `Partial-H1` ($\pm 30\%$) | `Frontier` ($\pm 30\%$) | `H1` ($\times 0.5$) | `H1` ($\times 2.0$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| FIFO / SJF | `2.0000 / 2.1318` | `2.0000 / 2.1263` | `2.0000 / 2.1287` | `2.0000 / 2.1287` | `2.0000 / 2.1348` | `2.0000 / 2.1514` |
| Req-Priority / Autellix | `2.0909 / 2.4123` | `2.0864 / 2.4123` | `2.0846 / 2.4123` | `2.0846 / 2.4123` | `2.0865 / 2.4123` | `2.0781 / 2.4123` |
| HEFT | `3.4757` | `3.4333` | `3.3691` | `2.7068` | `3.3838` | `3.3292` |
| `Static (Full-tuned)` | `1.7040` | `1.7074` | `1.7124` | `1.7240` | `1.7131` | `1.7134` |
| `Static (Partial-tuned)` | `1.7087` | `1.7107` | **`1.7077`** | **`1.7137`** | `1.7120` | `1.7104` |
| **`Adaptive (Full-5)`** | **`1.7027`** | **`1.7048`** | `1.7131` | `1.7277` | **`1.7093`** | **`1.7077`** |

- **Vững vàng trước đối chứng (RQ4)**: Qua cả 6 chế độ, các chính sách Họ 2 giữ $\mathcal{L}_{\text{test}}$ ổn định trong dải hẹp `1.70` đến `1.73`, đánh bại FIFO, Req-Priority, Autellix và HEFT với $p \le 1.85 \times 10^{-11}$, trong khi HEFT biến động rất mạnh (`3.4757` xuống `2.7068`).
- **Thất bại của `Full-5 Adaptive` trước bản Tĩnh (Không ủng hộ H3 trên tập 5 đặc trưng)**:
  - So với `Static (Full-tuned)`, `Adaptive` không khác biệt ở 5/6 chế độ ($p \ge 0.219$) và **thua** ở `Frontier` (`15/32/25`, $p = 0.041$).
  - So với `Static (Partial-tuned)`, `Adaptive` chỉ nhỉnh hơn rất ít ở `Full` (`+0.16%`, $p = 0.0091$) và `Partial-H2` (`+0.295%`, $p = 0.0100$), hòa ở 3 chế độ, và **thua rõ rệt ở `Frontier`** (`11/27/34`, tệ hơn `-0.445%`, $p = 0.000366$). *(Dù trên một vài lát cắt nhỏ như P99 ở `H1` `118.77s` vs `122.44s`/`125.60s` hay cây LATS `1.8126`, đó chỉ là lát cắt mô tả).*
- **Giải mã nguyên nhân thất bại từ bộ trọng số học được (`c6b_ket_qua.tex:367-369`)**: Kiểm tra bộ tham số của `Adaptive` cho thấy với không gian **12 tham số chỉ tối ưu trong 40 lượt** trên `Partial-H1`, Optuna đã khớp quá sát vào chế độ có $D$ này: nó giữ trọng số tải thấp rất lớn cho $D$ ($w_D^{\text{low}} = 1.88$) và $C$ ($w_C^{\text{low}} = 1.24$) bên cạnh $\lambda_R = 1.49, \lambda_D = 0.98, \lambda_C = 0.34$. Khi chuyển sang `Frontier`, đặc trưng $D$ sụp xuống `0` và $C$ co lại còn $\hat{w}_v$, làm bộ trọng số 12 tham số này bị lệch pha nặng nề. Trái lại, `Static (Partial-tuned)` chỉ có 5 tham số đã tự động dìm $w_C = 0.08, w_D = 0.06$ xuống gần $0$ và dồn trọng số vào $w_P = 2.98$.

---

## 6. Bước 4: Lược bỏ $k=1\dots 5$ dưới Quan sát một phần (RQ3, H2, H5)

Bước 4 chạy lại toàn bộ 20 tập con $k = 1 \dots 5$ khi bật đồng thời $U$ và $\rho_t$, tối ưu trên `Partial-H1` ($\pm 30\%$) và kiểm tra trên cả `Partial-H1` lẫn `Frontier` (`tab5_step4_ablation.csv`, `Docs/Latex/chapters/c6b_ket_qua.tex:385-459`):

| Nhóm | Tập đặc trưng $S$ | $k$ | Lượt | $\mathcal{L}_{\text{calib}}$ | $\mathcal{L}_{\text{test}}$ (`H1`) | NormMean/P95 (`H1`) | $\mathcal{L}_{\text{test}}$ (`Frontier`) | Chi phí ($\mu$s) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Tham chiếu | `{C,D,P,R,W}` thích nghi | `5` | `40` | `1.5993` | `1.7131` | `0.8472 / 0.8659` | `1.7277` | `21.35` |
| Tập đơn | **`{P}`** ($S_{\min}^{\text{Partial}}$) | `1` | `1` | `1.5885` | `1.7072` | `0.8487 / 0.8585` | `1.7072` | `13.24` |
| Tập đơn | **`{W}`** (Biên Pareto) | `1` | `1` | `1.5958` | `1.7099` | `0.8563 / 0.8536` | `1.7099` | **`12.91`** |
| Tập đơn | `{R}+U` / `{D}+U` / `{C}+U` | `1` | `15` | `1.847 / 2.367 / 3.453` | `1.8532 / 2.1391 / 3.3543` | — | `1.8825 / 1.8863 / 2.6245` | `13.96 / 13.50 / 14.76` |
| Cặp ($k=2$) | **`{R, W}`** (Tốt nhất `Frontier`) | `2` | `40` | `1.5868` | `1.7039` | `0.8443 / 0.8597` | **`1.6988`** | `17.08` |
| Cặp ($k=2$) | **`{P, W}`** (Tốt nhất `calib`) | `2` | `40` | **`1.5838`** | `1.7052` | `0.8490 / 0.8562` | `1.7052` | **`13.77`** |
| Cặp ($k=2$) | `{P, R}` (thiếu $W$) | `2` | `40` | `1.7678` | `1.8174` | `0.8032 / 1.0142` | `1.8686` | `15.96` |
| Cặp ($k=2$) | **`{D, P}`** (Minh họa nhiễu $D$) | `2` | `40` | `1.7788` | **`1.8230`** | `0.8511 / 0.9719` | **`1.7060`** | `17.14` |
| Cặp ($k=2$) | `{C, P}` (thiếu $W$) | `2` | `40` | `1.9290` | `1.9680` | `0.8856 / 1.0824` | `1.9056` | `19.36` |
| Ba ($k=3$) | `{P, R, W}` / `{D, P, W}` | `3` | `40` | `1.5917 / 1.5865` | `1.7045 / 1.7049` | — | `1.7080 / 1.7090` | `16.75 / 18.29` |
| Ba ($k=3$) | `{C, R, W}` / `{C, P, W}` | `3` | `40` | `1.5986 / 1.5926` | `1.7072 / 1.7109` | — | `1.7079 / 1.7186` | `19.09 / 19.53` |
| Bỏ một ($k=4$) | **`{C, P, R, W}` (bỏ $D$)** | `4` | `40` | `1.5869` | **`1.7025`** | `0.8459 / 0.8566` | `1.7138` | `18.36` |
| Bỏ một ($k=4$) | Bỏ $C$ / Bỏ $R$ | `4` | `40` | `1.5949 / 1.5891` | `1.7076 / 1.7091` | — | `1.7058 / 1.7190` | `18.48 / 22.12` |
| Bỏ một ($k=4$) | Bỏ $P$ / **Bỏ $W$** | `4` | `40` | `1.6164 / 1.7316` | `1.7110 / 1.8134` | `0.8291/0.8819` / `0.8061/1.0073` | **`1.7322 / 1.8580`** | `20.69 / 21.67` |

Những kết quả mang tính thuyết phục cao ở Bước 4:
1. **$S_{\min}^{\text{Partial}} = \{P\}$ không đổi và Bất biến hoàn toàn với việc che mờ**: Vì $P = S_w(t)$ và $W = (t - a_w)/H_{\text{age}}$ đều là **dữ kiện lịch sử đã xảy ra**, ba cấu hình `{P}` (`1.7072`), `{W}` (`1.7099`) và cặp **`{P, W}`** (`1.7052`, điểm hiệu chuẩn thấp nhất Bước 4 là `1.5838`, chi phí `13.77 µs`) cho kết quả **bất biến hoàn toàn** giữa `Partial-H1` và `Frontier`.
2. **Bằng chứng khẳng định Giả thuyết H5 (Bỏ đặc trưng tương lai nhiễu làm tốt hơn)**:
   - Tại `Frontier`, cặp 2 đặc trưng **`{R, W}` đạt điểm thấp nhất toàn bảng `1.6988`** (`0.8451 / 0.8537`), tốt hơn gần **`1.7%`** so với tập đủ 5 đặc trưng (`1.7277`).
   - Ví dụ kinh điển nhất về tác hại của $D$ nằm ở cặp **`{D, P}`**: khi nhìn trước 1 bước (`H1`), $D$ nhìn thấy các nhánh con bị sai lệch và kéo điểm của `{D, P}` lên tận `1.8230`, nhưng hễ chuyển sang `Frontier` (nơi $D \equiv 0$ tự động bị tắt), `{D, P}` lập tức thu gọn về gần `{P}` và điểm rơi thẳng xuống **`1.7060`**!
   - Tại `Partial-H1`, tập 4 đặc trưng bỏ $D$ (**`{C, P, R, W}`**) đạt điểm tốt nhất **`1.7025`** (`18.36 µs`). Ngược lại, vai trò của $P$ tăng vọt so với Bước 2 vì $P$ không chịu sai số dự đoán $\hat{L}_{\text{out}}$ (bỏ $P$ làm điểm ở `Frontier` vọt lên `1.7322`).
   - Đường biên Pareto trên `Partial-H1` gồm `{W}`, `{P}`, `{P, W}`, `{P, R, W}`, `{R, W}`, `{C, P, R, W}`, còn Full-5 (`21.35 µs, 1.7131`) tiếp tục bị trội. *(Lưu ý thận trọng: chênh lệch giữa `{R,W}`, `{P,W}` và `{C,P,R,W}` chỉ khoảng $0.08\%$–$0.16\%$, nằm trong tầm dao động có thể có của tối ưu một seed nên chỉ khẳng định xu hướng bỏ $D$ theo H5 chứ không xếp hạng cứng các cặp sát nhau).*

---

## 7. Bước 4.1: Thí nghiệm nhân tố $2\times 2$ tách riêng $U$ và $\rho_t$ trên nền sạch $\{C, P, R, W\}$ (RQ5, H3, H4)

Ở Bước 3, việc bật chung $U$ và $\rho_t$ trên nền 5 đặc trưng bị nhiễu của $D$ làm mờ tác dụng thực sự. Để tách bạch hoàn toàn từng cơ chế, Bước 4.1 giữ cố định **nền sạch 4 đặc trưng `{C, P, R, W}`** (đã loại $D$) và thiết kế **thí nghiệm 4 ô $2 \times 2$ đối xứng**: `Tĩnh` (tắt $U, \rho_t$), `Chỉ bật U`, `Chỉ bật ρ_t`, và `Bật cả U và ρ_t` (tối ưu 40 lượt trên `Partial-H1` $\pm 30\%$, đánh giá qua 3 chế độ trên 72 kịch bản kiểm thử) (`tab6_step4_1_factorial_summary.csv`, `tab6_step4_1_factorial_wilcoxon.csv`, `Docs/Latex/chapters/c6b_ket_qua.tex:461-521`):

| Chế độ quan sát | Cấu hình ($S = \{C, P, R, W\}$) | $\mathcal{L}_{\text{test}}$ [95% CI] | NormMean / NormP95 | Giảm vs Tĩnh | W/T/L vs Tĩnh | Wilcoxon $p$ | Chi phí ($\mu$s) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `Full` (0%) | Tĩnh (tắt $U$, $\rho_t$) | `1.7042` `[1.630, 1.777]` | `0.8381 / 0.8662` | `0.00%` | — | — | `21.21` |
| `Full` (0%) | Chỉ bật $U$ | `1.7032` `[1.630, 1.775]` | `0.8393 / 0.8639` | `+0.06%` | `18 / 35 / 19` | `0.862` | `24.79` |
| `Full` (0%) | **Chỉ bật $\rho_t$** | **`1.7007`** `[1.627, 1.773]` | `0.8414 / 0.8592` | `+0.21%` | `22 / 36 / 14` | `0.131` | `20.80` |
| `Full` (0%) | Bật cả $U$ và $\rho_t$ | `1.7013` `[1.628, 1.775]` | `0.8390 / 0.8624` | `+0.17%` | `20 / 35 / 17` | `0.286` | `24.75` |
| `Partial-H1` ($\pm 30\%$) | Tĩnh (tắt $U$, $\rho_t$) | `1.7085` `[1.637, 1.779]` | `0.8457 / 0.8627` | `0.00%` | — | — | `16.39` |
| `Partial-H1` ($\pm 30\%$) | Chỉ bật $U$ | `1.7053` `[1.633, 1.776]` | `0.8458 / 0.8595` | `+0.19%` | `23 / 31 / 18` | `0.354` | `20.53` |
| `Partial-H1` ($\pm 30\%$) | Chỉ bật $\rho_t$ | `1.7049` `[1.632, 1.777]` | `0.8484 / 0.8565` | `+0.21%` | `22 / 32 / 18` | `0.470` | `16.81` |
| `Partial-H1` ($\pm 30\%$) | **Bật cả $U$ và $\rho_t$** | **`1.7025`** `[1.629, 1.774]` | `0.8459 / 0.8566` | **`+0.35%`** | **`31 / 26 / 15`** | **`0.015`** | `20.74` |
| `Frontier` ($\pm 30\%$) | Tĩnh (tắt $U$, $\rho_t$) | `1.7174` `[1.646, 1.787]` | `0.8513 / 0.8661` | `0.00%` | — | — | `9.92` |
| `Frontier` ($\pm 30\%$) | **Chỉ bật $U$** | **`1.7103`** `[1.638, 1.782]` | `0.8487 / 0.8616` | **`+0.42%`** | `21 / 38 / 13` | `0.055` | `23.04` |
| `Frontier` ($\pm 30\%$) | Chỉ bật $\rho_t$ | `1.7174` `[1.646, 1.788]` | `0.8528 / 0.8646` | `+0.00%` | `21 / 33 / 18` | `0.922` | `10.11` |
| `Frontier` ($\pm 30\%$) | Bật cả $U$ và $\rho_t$ | `1.7138` `[1.640, 1.785]` | `0.8516 / 0.8622` | `+0.21%` | `18 / 43 / 11` | `0.647` | `15.43` |

Giải mã bức tranh rõ nét của Bước 4.1 (`Docs/Latex/chapters/c6b_ket_qua.tex:513-520`):
1. **Không còn thua bản Tĩnh sau khi bỏ $D$**: Khác hẳn Bước 3, cả 3 ô thích nghi đều bằng hoặc tốt hơn bản Tĩnh trên cả 3 chế độ quan sát.
2. **Hiệu lực của $U$ tăng đơn điệu khi đồ thị càng bị che khuất**: Mức giảm $\mathcal{L}$ tăng đều từ **`+0.06%`** (`Full`) $\to$ **`+0.19%`** (`Partial-H1`) $\to$ **`+0.42%`** (`Frontier`, $p = 0.055$ sát ngưỡng $5\%$). Khi càng ít thấy tương lai, cơ chế chiết khấu $U$ bảo vệ chính xác như lý thuyết kỳ vọng.
3. **Hiệu lực của $\rho_t$ phụ thuộc vào cấu trúc còn thấy được và bị kìm bởi bộ nhớ rảnh**: $\rho_t$ giúp giảm `+0.21%` ở `Full` và `Partial-H1`, nhưng về `0.00%` ở `Frontier` (vì khi $D \equiv 0$ và $C = \hat{w}_v$, không còn nhiều cấu trúc tương lai để đổi trọng số theo tải), đồng thời thành phần $\rho_t^{\text{KV}}$ chưa hoạt động do KV-cache chiếm tối đa `9.5%`.
4. **Cộng hưởng có ý nghĩa thống kê ở `Partial-H1` và bứt phá trên Tầng 2 tải cao (H3 yếu, H4 một phần)**: Bật cả $U$ và $\rho_t$ đạt `+0.35%` (thắng `31/26/15`, $p = 0.015 < 0.05$) tại `Partial-H1`. Khi tách lát cắt theo tầng và tải (`fig6_2_factorial_2x2_stratified_heatmap.png`, `c6b_ket_qua.tex:517`), điểm sáng nổi bật nhất nằm ở **Tầng 2, $\rho = 0.9$**: tại `Partial-H1`, `+U` giảm `1.54%`, `+ρ_t` giảm `1.40%`, và `+U+ρ_t` giảm **`2.21%`**, còn tại `Frontier`, `+U` đạt đỉnh **`+2.37%`** (Tầng 1 $\rho = 0.9$ đạt `+1.09%`). Tuy nhiên ở tải thấp $\rho = 0.4$, chênh lệch gần bằng `0`, và ở vài lát cắt Tầng 3 tải cao (`-0.58%` đến `-0.75%`) hoặc Tầng 1 `Frontier` (`-0.32%` đến `-0.89%`) bản thích nghi hơi kém bản tĩnh.
5. **Kết luận trung thực nhất cho RQ5**: Phần lớn lợi ích lập lịch (giảm gần `15%` so với FIFO) đến từ việc **chọn đúng các đặc trưng cốt lõi ở mức workflow**, còn lợi ích biên của cơ chế điều chỉnh $U, \rho_t$ trên tổng 72 kịch bản vẫn khá nhỏ (dưới `0.45%`) trong điều kiện một GPU ít áp lực bộ nhớ.

---

## 8. Tổng kết trạng thái các Giả thuyết và 11 Giới hạn Nghiên cứu (L1–L11)

Tổng hợp từ `Docs/Latex/chapters/c8_ket_luan.tex:12-82`:
- **Trạng thái 5 Giả thuyết**: **H1** được ủng hộ rõ rệt (Bước 1), **H2** được ủng hộ (Bước 2 & 4 tại ngưỡng quy ước 95%), **H5** được ủng hộ (bỏ $D$ cải thiện rõ rệt dưới quan sát một phần), **H3** *không* được ủng hộ ở Bước 3 (có $D$) và *được ủng hộ yếu* ở Bước 4.1 sau khi bỏ $D$, **H4** được ủng hộ một phần (rõ ở Tầng 2 tải cao `+1.54%` đến `+2.37%`, không đều ở Tầng 3).

Mọi kết luận trên bắt buộc phải được đọc song hành với **11 Giới hạn nghiên cứu (L1–L11)** đã được nhóm kiểm toán minh bạch (`Docs/Latex/chapters/c8_ket_luan.tex:63-82`, `Docs/Methodology/Resolution/Limitation.md`):

1. **L1 (Chiết khấu không chuẩn hóa lại)**: Trọng số của $C, D, R$ nhân với $\exp(-\lambda_k U)$ mà không chia cho tổng trọng số, khiến yêu cầu bất định cao luôn bị hạ điểm tuyệt đối so với yêu cầu tương đương ổn định hơn (chỉ được bảo vệ khỏi chết đói nhờ $g_W \ge 1$ và $\Phi_+ \ge \epsilon_0$).
2. **L2 (Không mô phỏng tái sử dụng KV-cache tiền tố)**: Vidur mô phỏng cấp phát khối, ghép mẻ và thu hồi bộ nhớ, nhưng không mô phỏng việc dùng lại KV-cache giữa các lời gọi (như KVFlow, TOPAS, Continuum), nên kết quả chỉ phản ánh tác động thuần túy của thứ tự hàng đợi.
3. **L3 (Thời gian công cụ tổng hợp và lọc BurstGPT)**: Thời gian công cụ $T_{\text{tool}}$ được sinh từ phân phối log-chuẩn khớp thống kê Continuum và cắt trần tại $60\text{ s}$, còn BurstGPT bị lọc bỏ $36.08\%$ các dòng dưới ngưỡng $(16, 8)$ hoặc quá $4096$ token.
4. **L4 (Chỉ đánh giá trên mô phỏng một GPU)**: Toàn bộ số liệu ĐACN chạy trên mô phỏng `1× A100 80GB` trong Vidur (sai số công bố dưới $9\%$ so với phần cứng thật), chưa đánh giá nhiều GPU hay tách pha P-D.
5. **L5 (Ước lượng độ dài đầu ra giả lập)**: $\hat{L}_{\text{out}}$ được giả lập bằng nhiễu nhân ($\pm 10\%, \pm 30\%$) và độ lệch ($\times 0.5, \times 2.0$), chưa phản ánh các sai số đột biến của mô hình dự đoán độ dài thật từ nội dung văn bản.
6. **L6 (Mỗi cấu hình chỉ tối ưu một lần với 1 seed)**: RART chỉ dùng 1 seed cho bộ tối ưu Optuna TPE, nên các chênh lệch nhỏ dưới $\approx 1\%$ trên đường biên Pareto có thể nằm trong dao động ngẫu nhiên của bộ tối ưu.
7. **L7 (Vòng tối ưu dùng 18 trên 44 kịch bản hiệu chuẩn)**: Để kiểm soát thời gian chạy, RART tối ưu trên tập con 18 kịch bản cân bằng chứ chưa chạy trọn 44 kịch bản hiệu chuẩn.
8. **L8 (Nhãn tải danh nghĩa và bộ nhớ không chịu áp lực)**: Cả ba mức tải $\rho \in \{0.4, 0.7, 0.9\}$ đều có GPU bận $0.93$–$0.99$ và bộ nhớ đệm chỉ bị chiếm tối đa **`9.5%` với `0` lần thu hồi**, nên lập luận bảo vệ KV-cache khi thiếu bộ nhớ của $U$ chưa từng được thử thách.
9. **L9 (Phạm vi Cổng kiểm định và kiểm tra rò rỉ)**: Kiểm tra tương đương chỉ thực hiện trên 100 yêu cầu đơn lẻ FIFO, còn kiểm tra rò rỉ mới dừng ở việc rà soát danh sách trường dữ liệu đầu vào.
10. **L10 (Gợi ý cấu trúc nhìn trước giả lập)**: Chế độ `Partial-H` giả lập gợi ý từ khung tác nhân bằng cửa sổ nhìn trước hoàn hảo trong bộ mô phỏng, chưa đối mặt với gợi ý thật có thể thiếu, sai hoặc đến trễ (như SAGA ghi nhận hiệu năng giảm $15.6\%$–$95.8\%$ khi mất gợi ý).
11. **L11 (Có thể bỏ sót đặc trưng ngoài 8 đặc trưng khảo sát)**: Tập tối thiểu chỉ là tối thiểu trong không gian 8 đặc trưng rút ra từ các công trình đã khảo sát, chưa xét các đặc trưng khác như vai trò ngữ nghĩa của tác nhân hay mức độ chia sẻ ngữ cảnh thực tế.

---

## Chuyển tiếp sang phần tiếp theo

Khép lại Phần 4, bức tranh ĐACN đã hiện lên vừa thuyết phục vừa cực kỳ trung thực: chúng ta đã biết chính xác điều gì đã được chứng minh vững chắc (`H1`, `H2`, `H5`, loại bỏ $D$, giữ `{P, W}` hoặc `{R, W}` gọn nhẹ hay `{C, P, R, W}+U+ρ_t`), và đồng thời biết chính xác 11 điểm giới hạn còn bỏ ngỏ, đặc biệt là nút thắt bộ nhớ KV-cache `9.5%` (L8), đơn GPU (L4), một seed tối ưu (L6) và khoảng cách tới động cơ phục vụ thật vLLM/SGLang (L2, L3, L5, L10).

**[Phần 5: Định Hướng Future Work cho Đồ Án Tốt Nghiệp (ĐATN)](./05_Future_Work_DATN.md)** sẽ nối tiếp trực tiếp từ những giới hạn này để trình bày lộ trình 5 cột mốc, 5 nhóm hướng phát triển và 5 rủi ro cùng phương án dự phòng cho giai đoạn tiếp theo.
