# Phần 3: Quy Trình Thí Nghiệm Tối Ưu Công Thức, Dữ Liệu, Bộ Mô Phỏng và Các Chỉ Số Đo Đạc

## Nhắc lại từ các phần trước

Ở **[Phần 1](./01_Khao_Sat_Va_Tiep_Can.md)** và **[Phần 2](./02_Xay_Dung_Cong_Thuc.md)**, ta đã đi từ bối cảnh bài toán tới cấu trúc toán học của bộ lập lịch đề xuất:
- **Ba cạm bẫy phương pháp luận** khi đánh giá độ quan trọng đặc trưng (`Docs/Latex/chapters/c4_phan_tich_bai_toan.tex:83-100`): định nghĩa đại diện kém (*operationalization bias*), nhiễu do giữ nguyên trọng số cũ (*weight-coupling confounding* theo nguyên lý **ROAR**), và không khớp cấu trúc (*structural mismatch*).
- **Hàm ưu tiên Họ 2** (`Docs/Latex/chapters/c5_giai_phap.tex:189-254`): sử dụng công thức $\text{Score}(r, t) = g_W(W) \times \Phi_+(r, t, U, \rho_t)$, trong đó $g_W$ là hệ số chống bỏ đói dạng logarit theo tuổi workflow, $\Phi_+$ là tổng có trọng số sau khóa dương $\epsilon_0 = 0.05$, trọng số được nội suy lồi theo áp lực tải $\rho_t \in [0, 1]$ và chiết khấu theo hàm mũ $\exp(-\lambda_k U)$ cho ba đặc trưng tương lai $k \in \{C, D, R\}$.
- **Bộ ước lượng thời gian $O(1)$**: ước lượng độ dài đầu ra $\hat{L}_{\text{out}}$ kèm nhiễu và quy đổi thành thời gian GPU $\hat{w}_v$ qua hàm bậc hai ($R^2 = 0.999966$), tính thống nhất trên cả 3 **chế độ quan sát** $\mathcal{I}_t \in \{\texttt{Full}, \texttt{Partial-}H, \texttt{Frontier-only}\}$.

Phần 3 này trả lời bốn câu hỏi mang tính thực thi hệ thống: (1) làm sao tìm **tập trạng thái tối giản** mà không mắc 3 cạm bẫy trên, (2) bộ dữ liệu 3 tầng được sinh ra như thế nào (kèm dữ liệu mẫu nguyên văn từng trường), (3) bên trong bộ mô phỏng `Simulator/vidur_agentic/` vận hành ra sao mà không sửa lõi `Vidur`, và (4) các chỉ số đo lường cùng kiểm định thống kê có nguồn gốc và ý nghĩa vật lý gì.

---

## 1. Quy trình Thí nghiệm Tối ưu Công thức: Giao thức RART và Tìm kiếm Tập Trạng Thái Tối Thiểu

### 1.1. Vì sao tìm "Tập trạng thái tối giản đủ dùng" và tách riêng theo chế độ quan sát?

Tại sao ta không giữ cả 5 đặc trưng $\{C, D, P, R, W\}$ cho mọi hệ thống? Có hai lý do thực tế được nêu trong `Docs/Latex/chapters/c1_gioi_thieu.tex:33-35` và `Docs/Latex/chapters/c6b_ket_qua.tex:82,451-458`:
1. **Chi phí ra quyết định tăng tuyến tính theo kích thước đồ thị (RQ6)**: Khi biết toàn bộ đồ thị (`Full`), việc duyệt hết các nút con cháu để tính $C$ và $R$ khiến thời gian sắp xếp một hàng đợi tăng mạnh theo số nút $v$ của workflow (lên tới $71.93\,\mu\text{s}$ mỗi yêu cầu ở $v=64$ nếu không ghi nhớ, so với chỉ $9.16$ đến $12.07\,\mu\text{s}$ khi chỉ nhìn trước một bước `Partial-H1`).
2. **Khuếch đại nhiễu dưới quan sát một phần (RQ4, RQ5, H5)**: Các đặc trưng dự phóng tương lai ($C, D, R$) phụ thuộc vào $\hat{L}_{\text{out}}$ và thời gian công cụ ước lượng. Khi đồ thị bị che khuất, giữ các đặc trưng dư thừa hoặc sai lệch có thể kéo giảm hiệu năng chung.

Vì vậy, đồ án tìm kiếm **tập trạng thái tối giản đủ dùng (*Near-Minimal Sufficient State*)**: thay vì chứng minh tối thiểu tuyệt đối về mặt lý thuyết (Điều ngoài phạm vi ở `c1_gioi_thieu.tex:115`), nhóm định nghĩa $S_{\min}$ là tập con đặc trưng nhỏ nhất có thể giữ lại ít nhất **$95\%$ mức cải thiện so với FIFO** của tập đầy đủ 5 đặc trưng trên tập hiệu chuẩn ($\text{GainRetention}(S) \ge 0.95$). Ngưỡng $95\%$ này là một quy ước kinh nghiệm (*heuristic*) do nhóm chọn trước khi thí nghiệm. Ngoài ra, quá trình tìm kiếm được thực hiện **tách riêng** cho đồ thị đầy đủ ($S_{\min}^{\text{Full}}$ ở Bước 2) và đồ thị quan sát một phần ($S_{\min}^{\text{Partial}}$ ở Bước 4), bởi dưới `Full` thì $P$ và $R$ mang thông tin bổ sung trùng lặp nhau, còn dưới `Partial` thì $P = S_w(t)$ là dữ kiện quá khứ không nhiễu trong khi $R$ lại chứa sai số dự phóng (`Docs/Methodology/Resolution/Respone_Self_Review_2.md:24`).

### 1.2. Cơ chế hoạt động của Giao thức RART (*Remove And Re-Tune*)

Để tránh Cạm bẫy 2 (nhiễu do giữ nguyên trọng số cũ khi xóa đặc trưng), nhóm kế thừa nguyên lý **ROAR** (Hooker và cộng sự, NeurIPS 2019) để thiết kế **giao thức RART (*Remove And Re-Tune*, bỏ đi và tối ưu lại)** trong `Docs/Latex/chapters/c5_giai_phap.tex:281-319` và hiện thực tại `Simulator/vidur_agentic/rart_optimizer.py`. Giao thức gồm 4 bước chặt chẽ:

1. **Tách rời hoàn toàn Tập Hiệu chuẩn (*Calibration*) và Tập Kiểm thử (*Unseen Test*)**:
   - Toàn bộ 116 kịch bản dữ liệu (23,200 workflow) được chia đôi không giao nhau về tệp đồ thị gốc, nửa thời gian lưu lượng BurstGPT và hạt giống ngẫu nhiên (*random seed*): **44 kịch bản hiệu chuẩn** (8,800 workflow) và **72 kịch bản kiểm thử chưa từng thấy** (14,400 workflow).
   - Để kiểm soát thời gian chạy hàng nghìn lượt mô phỏng, bộ tối ưu Bayes **Optuna TPE (*Tree-structured Parzen Estimator*)** chỉ chạy tìm bộ tham số tốt nhất $\boldsymbol{\theta}^*(S) = \arg\min_{\boldsymbol{\theta}} \mathcal{L}_{\text{calib}}(S, \boldsymbol{\theta})$ trên **18 kịch bản hiệu chuẩn đại diện** được chọn cân bằng qua cả 3 tầng (6 kịch bản Tầng 1, 6 kịch bản Tầng 2 mỗi họ một mức tải, và 6 kịch bản Tầng 3, `Docs/Latex/chapters/c6a_danh_gia_thiet_lap.tex:244`).
   - Sau khi tìm xong $\boldsymbol{\theta}^*(S)$, bộ tham số này được **khóa cứng** và chạy đánh giá đúng một lần duy nhất trên toàn bộ **72 kịch bản kiểm thử**. Điều này bảo đảm mô hình không bị "học vẹt" dữ liệu đánh giá.

2. **Hàm mục tiêu chuẩn hóa theo hình học $\mathcal{L}(S)$** (`Docs/Latex/chapters/c4_phan_tich_bai_toan.tex:64-81`, `eq:aux_norm_mean_wct`, `eq:aux_norm_p95_wct`, `eq:rart_objective`):
   $$\text{NormMeanWCT}(S) = \left(\prod_{m=1}^{M} \frac{\text{MeanWCT}_m(S)}{\text{MeanWCT}_m(\text{FIFO})}\right)^{1/M}, \qquad \text{NormP95WCT}(S) = \left(\prod_{m=1}^{M} \frac{\text{P95WCT}_m(S)}{\text{P95WCT}_m(\text{FIFO})}\right)^{1/M}$$
   $$\mathcal{L}(S) = \text{NormMeanWCT}(S) + \lambda \cdot \text{NormP95WCT}(S), \qquad \lambda = 1.0$$
   - Trong đó $m$ là chỉ số từng kịch bản, $M$ là tổng số kịch bản trong tập đánh giá ($M = 18$ khi tối ưu hiệu chuẩn và $M = 72$ khi đánh giá kiểm thử, lưu ý ký hiệu $M$ này khác hoàn toàn với hệ số nhân tải $M_{\text{batch}} = 14.0$ ở Mục 3), còn $\lambda = 1.0$ là trọng số cân bằng đồng đều giữa độ trễ trung bình và độ trễ đuôi P95 (khác với các hệ số chiết khấu $\lambda_k$ theo độ bất định $U$ ở Phần 2). Với $\lambda = 1.0$, mốc đối chứng **FIFO luôn có $\mathcal{L}(\text{FIFO}) = 1.0 + 1.0 = 2.0000$**, chính sách nào có $\mathcal{L}(S) < 2.0$ là tốt hơn FIFO.
   - **Vì sao lại chia cho FIFO và lấy trung bình hình học thay vì cộng thẳng số giây?** (`c4_phan_tich_bai_toan.tex:81`): Hãy tưởng tượng có một kịch bản nhỏ chỉ mất 3 giây và một kịch bản lớn mất 300 giây. Nếu cộng trực tiếp số giây, chỉ cần kịch bản lớn thay đổi $2\%$ (6 giây) sẽ đè bẹp hoàn toàn việc kịch bản nhỏ giảm hẳn một nửa (1.5 giây). Việc chia cho FIFO đưa mọi kịch bản về tỷ số không đơn vị cùng thang đo (mọi kịch bản đều có tiếng nói ngang nhau), đồng thời trung bình hình học đối xử công bằng với tỷ số (giảm đi $2\times$ tương ứng nhân $0.5$, tăng lên $2\times$ tương ứng nhân $2.0$, tích của chúng bằng $1.0$). Ngoài ra, phân vị P95 được chọn vào hàm tối ưu thay cho P99 vì P95 ít dao động cực đoan hơn khi mỗi kịch bản có 200 workflow, còn khi báo cáo kết quả cuối thì công bố cả Mean, P95 và P99.

3. **Tỷ lệ thu hồi lợi ích (*Gain Retention*)** (`Docs/Latex/chapters/c5_giai_phap.tex:295-298`, `eq:gain_retention`):
   $$\text{GainRetention}(S) = \frac{\mathcal{L}(\text{FIFO}) - \mathcal{L}(S)}{\mathcal{L}(\text{FIFO}) - \mathcal{L}(\text{Full-5})}$$
   (Tính trên tập hiệu chuẩn). Nếu $\text{GainRetention} = 1.0$ ($100\%$), tập con $S$ giữ trọn lợi ích của tập đủ 5 đặc trưng, nếu $> 100\%$, tập con thậm chí còn vượt qua tập đầy đủ trên tập hiệu chuẩn.

4. **Tìm kiếm hai chiều đầy đủ $k = 1 \dots 5$, ngân sách tối ưu và Phép thử Hoán đổi Định nghĩa**:
   - Nhóm chạy đầy đủ phổ kích thước tập con từ $k = 1$ đến $k = 5$ gồm **5 tập đơn ($k=1$)**, **5 tập cặp ($k=2$)** (`{R,W}, {P,W}, {P,R}, {D,P}, {C,P}`), **4 tập ba ($k=3$)** (`{C,P,W}, {C,R,W}, {P,R,W}, {D,P,W}`), **5 tập bỏ một ($k=4$)** (*Leave-One-Out*) và **tập đủ ($k=5$)** để vẽ trọn vẹn **đường biên Pareto (*Pareto frontier*)** giữa chất lượng $\mathcal{L}$ và chi phí ra quyết định (`Docs/Latex/chapters/c6b_ket_qua.tex:223,389`). Ở các mức trung gian $k=2$ và $k=3$, thay vì quét vét cạn toàn bộ $\binom{5}{2} = 10$ cặp và $\binom{5}{3} = 10$ bộ ba, nhóm chọn lọc các tổ hợp xoay quanh những đặc trưng cốt lõi $W, P, R$ nhằm kiểm soát tổng chi phí mô phỏng mà vẫn phủ trọn các cấu hình ứng viên trên đường biên Pareto.
   - Ngân sách số lượt thử Optuna TPE (`c6a_danh_gia_thiet_lap.tex:244`): **1 lượt** cho các tập đơn không có chiết khấu $U$ (toàn bộ 5 tập đơn ở Bước 2 chế độ tĩnh, cùng `{P}` và `{W}` ở Bước 4 vì khi chỉ có 1 trọng số không âm thì thứ tự sắp xếp không phụ thuộc độ lớn trọng số), **15 lượt** cho `{C}`, `{D}`, `{R}` có tham số $\lambda_k$ ở Bước 4, **25 lượt** cho đối chứng `Req-Priority`, và **40 lượt** cho toàn bộ các cấu hình nhiều đặc trưng ($k=2..5$ và các ô ở Bước 4.1). Mỗi cấu hình chạy tối ưu 1 lần với 1 seed (được ghi nhận rõ là Giới hạn L6).
   - **Phép thử hoán đổi định nghĩa Lớp 1 (*Layer-1 Swap Tests*)** (`c5_giai_phap.tex:308`): Tại Bước 2 trên tập đủ 5 đặc trưng, nhóm thay thế định nghĩa chuẩn của $C$ lần lượt bằng độ sâu không trọng số của Helium (`C_depth`) và thời gian dự trữ của CPM (`C_float`), và thay $W$ lần lượt bằng thời gian chờ của riêng yêu cầu (`W_call_wait`) và dạng cộng tuyến tính (`W_linear_add`), nhằm kiểm tra Cạm bẫy 1 xem kết luận tối giản có bị lệ thuộc vào công thức chọn hay không.

---

## 2. Cấu trúc Bộ Dữ Liệu 3 Tầng (`Dataset/`) và Giải thích Sample Thực Tế

### 2.1. Hiện trạng kho dữ liệu mở và Nguyên tắc thiết kế `WorkflowIR`

Khi bắt tay vào thực nghiệm, nhóm đã kiểm tra 4 kho dữ liệu công khai liên quan nhưng không có kho nào đủ cả 4 yếu tố cần thiết (đồ thị nhiều nhánh, lưu lượng đến thực, số token LLM, thời gian công cụ $T_{\text{tool}}$ kèm rẽ nhánh/chạy lại) (`Docs/Latex/chapters/c6a_danh_gia_thiet_lap.tex:89-108`, Bảng 6.2):
- `WfInstances` (WfCommons): Có đồ thị nhiều nhánh thực tế, nhưng thời lượng là của tác vụ CPU chứ không có số token LLM hay lưu lượng đến.
- `BurstGPT v2.0`: Có dấu thời gian đến thực và độ dài token thật, nhưng là các lời gọi rời rạc không có cấu trúc đồ thị hay $T_{\text{tool}}$.
- Kho mẫu `Helium`: Có 5 mẫu đồ thị tác nhân, nhưng không có lưu lượng thực hay $T_{\text{tool}}$.
- Kho `Continuum`: Công bố thống kê tổng hợp của $T_{\text{tool}}$ trong bài báo (Bảng 2), nhưng không công bố vết thô từng lời gọi.

Do đó, nhóm xây dựng đường ống tạo dữ liệu riêng tại `Dataset/build_dataset.py` và `Dataset/dataset_builder/` (`Docs/Techincal_Docs/Dataset/Dataset_Implementation.md`), tuân thủ **Nguyên tắc B1**: tuyệt đối **không** tính sẵn và lưu cứng 8 đặc trưng $(C, D, P, R, W, U, \dots)$ vào tệp dữ liệu, vì $W$ và $P$ biến động theo quyết định lập lịch, còn $C, D, R, U$ thay đổi theo góc nhìn $\mathcal{I}_t$. Dữ liệu chỉ lưu **Biểu diễn trung gian độc lập bộ lập lịch (*WorkflowIR*)**.

### 2.2. Tiền xử lý dữ liệu thô và Tổng quan 3 Tầng (116 kịch bản = 23,200 DAGs)

Theo nhật ký kiểm toán `Dataset/processed/dataset_manifest.json` (`Docs/Latex/chapters/c6a_danh_gia_thiet_lap.tex:119-148`):

- **Tiền xử lý `Dataset/BurstGPT/BurstGPT_3.csv`**: Tệp thô có `5,344,021` dòng dữ liệu. Nhóm lọc bỏ `1,878,391` dòng lỗi hoặc quá ngắn ($L_{\text{in}} < 16$ hoặc $L_{\text{out}} < 8$) và `49,544` dòng vượt quá cửa sổ ngữ cảnh $L_{\text{in}} + L_{\text{out}} > 4096$ của `Meta-Llama-3-8B` (tổng cộng loại `36.08%`), giữ lại **`3,416,086` dòng hợp lệ**. Sau đó trục thời gian được cắt đôi chính xác tại `timestamp_mid = 24192046.5`: nửa đầu (`1,878,157` dòng) chỉ cấp cho tập hiệu chuẩn, nửa sau (`1,537,929` dòng) chỉ cấp cho tập kiểm thử.
- **Chuẩn hóa khoảng cách đến theo tải danh nghĩa $\rho$**: Với mỗi kịch bản có mục tiêu tải $\rho \in \{0.4, 0.7, 0.9\}$, nhóm tính khối lượng GPU kỳ vọng $\bar{W}_{\text{gpu}}$ của một workflow (có tính xác suất nhánh `OR` và số lần chạy kỳ vọng $\mathbb{E}[\text{runs}(v)] = \sum_{j=0}^{m_v} p_{\text{retry}}(v)^j$, `eq:aux_expected_runs`), rồi đặt khoảng cách đến trung bình giữa các workflow liên tiếp là $\Delta t_{\text{target}} = \bar{W}_{\text{gpu}} / \rho$ (`eq:aux_arrival_gap`).
- **Ba tầng dữ liệu (`116` tệp `.jsonl` $\times$ `200` workflow/tệp = `23,200` DAGs, gồm `44` hiệu chuẩn và `72` kiểm thử)**:
  1. **Tầng 1: Đồ thị tham số hóa (`tier1_parametric`: 12 hiệu chuẩn, 30 kiểm thử)**: Dùng bộ sinh đồ thị của HEFT mở rộng thêm các trục của tác nhân AI: số nút $v \in \{4, 8, 16, 32\}$, hệ số hình dạng $\alpha \in \{0.5, 1.0, 2.0\}$ (sâu, cân bằng, rộng), bậc ra trung bình $\{1, 2, 3, 5\}$, tỷ số thời gian công cụ trên thời gian LLM $\text{CCR}_{\text{tool}} \in \{0.1, 0.5, 1.0, 3.0\}$, hệ số biến thiên công cụ $\text{CV} \in \{0.5, 1.0, 2.0, 3.0\}$, xác suất chạy lại $p_{\text{retry}} \in \{0, 0.15, 0.30\}$, chế độ đến (Poisson hoặc dồn cụm theo BurstGPT), và $\rho \in \{0.4, 0.7, 0.9\}$. Thời gian công cụ được lấy mẫu từ phân phối log-chuẩn có độ lệch chuẩn logarit $\sigma_{\ln} = \sqrt{\ln(1 + \text{CV}^2)}$ và kỳ vọng logarit $\mu_{\ln} = \ln(\mu_{\text{tool}}) - \frac{1}{2}\sigma_{\ln}^2$ (`eq:lognormal_params`, trong đó $\mu_{\text{tool}}$ là thời gian gọi công cụ trung bình mong muốn, và số hạng dịch chuyển $-\frac{1}{2}\sigma_{\ln}^2$ bảo đảm giá trị trung bình cộng thực tế $\exp(\mu_{\ln} + \sigma_{\ln}^2/2)$ khớp đúng bằng $\mu_{\text{tool}}$ thay vì bị kéo lệch lên bởi phần đuôi), cắt trần tại `60.0 s`. Tập kiểm thử gồm 12 kịch bản lưới lõi và 18 kịch bản thay đổi từng yếu tố một (OFAT, *One-Factor-at-a-Time*).
  2. **Tầng 2: Đồ thị thực nâng cấp (`tier2_real_lifted`: 18 hiệu chuẩn, 18 kiểm thử)**: Lấy từ 6 họ đồ thị khoa học thực tế trong `Dataset/WfInstances/` (`c6a_danh_gia_thiet_lap.tex:142`, `Dataset/dataset_builder/config.py:72-80`): nhóm sâu (**`montage`**, **`soykb`**), nhóm rộng (**`blast`**, **`bwa`**) và nhóm hỗn hợp (**`1000genome`**, **`cycles`**), chạy ở 3 mức tải. Các tệp trên 2000 tác vụ bị bỏ qua (10 tệp), các tệp còn lại chia xen kẽ chẵn/lẻ vào hiệu chuẩn và kiểm thử (`overlap_count = 0`). Mọi đồ thị lớn hơn `64` nút được rút gọn tất định mà vẫn giữ nguyên đường găng dài nhất và các tầng thắt nút ($\le 4$ nút), nối lại bằng phép rút gọn bắc cầu (*transitive reduction*). Độ dài token được gán bảo toàn thứ hạng (*rank-preserving*) từ BurstGPT (tác vụ CPU nặng nhất nhận cặp token nặng nhất), còn thời gian công cụ nhận trực tiếp 2 hồ sơ thực nghiệm từ Continuum Bảng 2: **SWE-bench** ($\mu = 0.925\text{ s}, \text{CV} = 3.84$) và **BFCL v4** (*Berkeley Function Calling Leaderboard phiên bản 4*, bộ chuẩn gọi hàm và công cụ của LLM, $\mu = 1.923\text{ s}, \text{CV} = 1.11$). *(Đính chính kỹ thuật: tài liệu phụ `Docs/Techincal_Docs/Results/How_to_Read_Results.md:85` có ghi nhầm một vài tên họ như cybershake, epigenomics, seismology, bộ dữ liệu và báo cáo LaTeX thực tế dùng đúng 6 họ `montage, soykb, blast, bwa, 1000genome, cycles`).*
  3. **Tầng 3: Mẫu tác nhân động (`tier3_dynamic_agentic`: 14 hiệu chuẩn, 24 kiểm thử)**: Gồm 8 họ tác nhân AI thực thụ ở 3 mức tải: (a) **5 mẫu của Helium** (chuỗi, Map-Reduce, tranh luận, tự phản chiếu *reflection* có $p_{\text{retry}} = 0.30$, chuỗi song song), (b) **2 họ chuỗi ReAct** được thiết kế chủ đích để kiểm tra cơ chế đảo chiều $\eta$ (họ `react_memoryful` có số lượt $N \in [5, 16]$ nên đo được $\hat{\eta}_{\text{emp}} \in [0.773, 0.803]$ trên tập kiểm thử, còn họ `react_memoryless` trộn $89\%$ chuỗi $4$–$6$ bước, $6\%$ chuỗi $10$–$13$ bước và $5\%$ chuỗi $54$–$60$ bước nên đo được $\hat{\eta}_{\text{emp}} \in [-0.153, -0.138] < -0.05$), và (c) **cây tìm kiếm LATS** có rẽ nhánh loại trừ `OR` ($\sum P_{\text{OR}} = 1$), $p_{\text{retry}} = 0.15$ và công cụ Continuum đuôi dài.

### 2.3. Giải phẫu hai Sample Thực Tế Nguyên Văn từ `Dataset/processed/`

Để nhìn tận mắt dữ liệu đi vào bộ mô phỏng trông như thế nào, dưới đây là dòng đầu tiên nguyên văn trích từ một tệp Tầng 1 gọn nhẹ (4 nút) và một tệp Tầng 3 cây LATS đầy đủ các trường rẽ nhánh `OR` và `retry` (`Dataset/dataset_builder/schema.py:16-80`):

**Mẫu A: Đồ thị tham số hóa 4 nút** (`Dataset/processed/test/tier1_parametric/t1_ofat_num_nodes_4.jsonl`, dòng 1):
```json
{"workflow_id": "t1_ofat_num_nodes_4_tes_0000", "split": "test", "tier": "tier1_parametric", "scenario_id": "t1_ofat_num_nodes_4", "source_family": "parametric_a1.0_d2", "arrival_time_s": 0.0, "dag_mode": "dynamic_revealed", "nodes": [{"node_id": "n0", "role": "planner", "parents": [], "children": ["n1", "n2"], "join_semantics": "AND", "prompt_tokens": 185, "output_tokens_true": 29, "retry_prob": 0.0, "max_retries": 0, "proxy_llm_time_s": 0.284419}, {"node_id": "n1", "role": "worker_l1", "parents": ["n0"], "children": ["n3"], "join_semantics": "AND", "prompt_tokens": 338, "output_tokens_true": 14, "retry_prob": 0.15, "max_retries": 2, "proxy_llm_time_s": 0.143891}, {"node_id": "n2", "role": "worker_l1", "parents": ["n0"], "children": ["n3"], "join_semantics": "AND", "prompt_tokens": 756, "output_tokens_true": 84, "retry_prob": 0.15, "max_retries": 2, "proxy_llm_time_s": 0.928376}, {"node_id": "n3", "role": "synthesizer", "parents": ["n1", "n2"], "children": [], "join_semantics": "AND", "prompt_tokens": 141, "output_tokens_true": 47, "retry_prob": 0.0, "max_retries": 0, "proxy_llm_time_s": 0.468922}], "edges": [{"src": "n0", "dst": "n1", "branch_prob": 1.0, "branch_semantics": "AND", "tool_type": "web_api", "tool_delay_true_s": 0.185533}, {"src": "n0", "dst": "n2", "branch_prob": 1.0, "branch_semantics": "AND", "tool_type": "file_io", "tool_delay_true_s": 0.320181}, {"src": "n1", "dst": "n3", "branch_prob": 1.0, "branch_semantics": "AND", "tool_type": "code_exec", "tool_delay_true_s": 0.457363}, {"src": "n2", "dst": "n3", "branch_prob": 1.0, "branch_semantics": "AND", "tool_type": "web_api", "tool_delay_true_s": 0.478388}], "metadata": {"group": "ofat_num_nodes", "scenario_seed": 2112, "num_nodes_target": 4, "alpha": 1.0, "out_degree": 2, "ccr_tool_target": 1.0, "cv_target": 1.0, "retry_prob_target": 0.15, "load_rho_target": 0.7, "arrival_mode": "poisson"}}
```

**Mẫu B: Trích đoạn các nút và cạnh đặc trưng của cây LATS Tầng 3** (`Dataset/processed/test/tier3_dynamic_agentic/t3_lats_tree_rho0p7.jsonl`, dòng 1, trong đó nút gốc `n0` tách 3 nhánh `AND` tới `n1, n6, n11`, mỗi nút mở rộng lại rẽ nhánh `OR` với xác suất cộng lại bằng `1.0` và dùng công cụ thực tế `bfcl_v4`, `swe_bench`):
```json
{"workflow_id": "t3_lats_tree_rho0p7_tes_0000", "split": "test", "tier": "tier3_dynamic_agentic", "scenario_id": "t3_lats_tree_rho0p7", "source_family": "lats_tree", "arrival_time_s": 0.0, "dag_mode": "dynamic_revealed",
 "nodes_excerpt": [
   {"node_id": "n0", "role": "lats_root", "parents": [], "children": ["n1", "n6", "n11"], "join_semantics": "AND", "prompt_tokens": 2853, "output_tokens_true": 531, "retry_prob": 0.0, "max_retries": 0, "proxy_llm_time_s": 5.872819},
   {"node_id": "n1", "role": "lats_expand_b0", "parents": ["n0"], "children": ["n2", "n3", "n4"], "join_semantics": "AND", "prompt_tokens": 156, "output_tokens_true": 63, "retry_prob": 0.15, "max_retries": 2, "proxy_llm_time_s": 0.639076},
   {"node_id": "n5", "role": "lats_eval_b0", "parents": ["n2", "n3", "n4"], "children": ["n16"], "join_semantics": "OR", "prompt_tokens": 166, "output_tokens_true": 69, "retry_prob": 0.0, "max_retries": 0, "proxy_llm_time_s": 0.703381}
 ],
 "edges_excerpt": [
   {"src": "n0", "dst": "n1", "branch_prob": 1.0, "branch_semantics": "AND", "tool_type": "bfcl_v4", "tool_delay_true_s": 6.461806},
   {"src": "n1", "dst": "n2", "branch_prob": 0.19535, "branch_semantics": "OR", "tool_type": "swe_bench", "tool_delay_true_s": 0.09436},
   {"src": "n1", "dst": "n3", "branch_prob": 0.41783, "branch_semantics": "OR", "tool_type": "bfcl_v4", "tool_delay_true_s": 0.339726},
   {"src": "n1", "dst": "n4", "branch_prob": 0.38682, "branch_semantics": "OR", "tool_type": "swe_bench", "tool_delay_true_s": 0.887014}
 ],
 "metadata": {"suite_group": "dynamic_lats", "load_rho_target": 0.7, "arrival_mode": "bursty", "scenario_seed": 2522}}
```

Giải thích ý nghĩa từng trường dữ liệu theo `Dataset/dataset_builder/schema.py:16-80`:

- **Cấp `WorkflowIR` (toàn bộ một dòng JSON)**:
  - `workflow_id`: Mã định danh duy nhất theo quy tắc `<scenario_id>_<split[:3]>_<idx:04d>`.
  - `split` và `tier`: Phân vùng (`"calibration"` hoặc `"test"`) và tầng dữ liệu (`"tier1_parametric"`, `"tier2_real_lifted"`, `"tier3_dynamic_agentic"`).
  - `scenario_id` và `source_family`: Tên kịch bản khớp với tên tệp và họ nguồn (ví dụ `"parametric_a1.0_d2"`, `"wfcommons_montage_deep"`, `"lats_tree"`), đây chính là khóa để bộ lập lịch theo dõi thống kê $\hat{\eta}_{\text{emp}}$ và xác suất sống sót theo từng họ nguồn.
  - `arrival_time_s`: Thời điểm workflow đến hệ thống (giây, $\ge 0.0$) được chuẩn hóa cho GPU đơn lẻ, sau này sẽ được chia cho hệ số nhân tải $M_{\text{batch}} = 14.0$ bên trong `WorkflowDAGManager`.
  - `dag_mode`: Nhãn gốc `"static"` (Tầng 2) hoặc `"dynamic_revealed"` (Tầng 1, Tầng 3).
  - `nodes`, `edges`, `metadata`: Danh sách các nút, danh sách các cạnh và siêu dữ liệu truy vết nguồn gốc sinh dữ liệu (`scenario_seed`, `load_rho_target`, `arrival_mode`).

- **Cấp `NodeIR` (từng phần tử trong mảng `nodes`)**:
  - `node_id` và `role`: Mã nút (`"n0"`, `"n1"`, ...) và vai trò ngữ nghĩa của tác nhân (`"planner"`, `"worker_l1"`, `"synthesizer"`, `"lats_eval_b0"`, ...).
  - `parents` và `children`: Danh sách nút cha và nút con đối xứng hai chiều với `edges`.
  - `join_semantics`: Quy tắc hội tụ `"AND"` (như nút `n3` ở Mẫu A phải chờ cả `n1` và `n2`) hoặc `"OR"` (như nút `n5` ở Mẫu B chỉ cần 1 trong 3 nhánh `n2, n3, n4` được chọn chạy xong).
  - `prompt_tokens`: Độ dài đầu vào $L_{\text{in}} \ge 16$ token lấy từ BurstGPT.
  - `output_tokens_true`: Độ dài đầu ra thật $L_{\text{out,true}} \ge 8$ token. **Trường này thuộc quyền kiểm soát tuyệt đối của động cơ mô phỏng và bị cấm hoàn toàn không cho bộ lập lịch đọc**.
  - `retry_prob` và `max_retries`: Xác suất phải chạy lại (ví dụ `0.15` trên nút `n1`, `n2`) và số lần thử lại tối đa (ví dụ `2`, nghĩa là nút có thể chạy tối đa $1 + 2 = 3$ lần).
  - `proxy_llm_time_s`: Thời gian ước lượng tính sẵn bởi hàm bậc hai dùng riêng cho việc thống kê ngoại tuyến trong `dataset_manifest.json`, không bao giờ truyền cho bộ lập lịch.

- **Cấp `EdgeIR` (từng phần tử trong mảng `edges`)**:
  - `src`, `dst`: Nút nguồn và nút đích của cạnh phụ thuộc.
  - `branch_semantics` và `branch_prob`: Kiểu phân nhánh `"AND"` (mọi cạnh đều có xác suất `1.0`) hoặc `"OR"` (như các cạnh từ `n1` sang `n2, n3, n4` ở Mẫu B có tổng xác suất $0.19535 + 0.41783 + 0.38682 = 1.00000$).
  - `tool_type` và `tool_delay_true_s`: Loại công cụ (`"web_api"`, `"file_io"`, `"code_exec"`, `"swe_bench"`, `"bfcl_v4"`, hoặc `"none"`) và độ trễ công cụ thực tế (giây, tối đa $60.0\text{ s}$). Tương tự `output_tokens_true`, **`tool_delay_true_s` được giữ bí mật hoàn toàn** và chỉ được `OnlineToolStats` ghi nhận *sau khi* sự kiện gọi công cụ đã hoàn thành.

---

## 3. Bản Chất Hoạt Động Bên Trong của Bộ Mô Phỏng (`Simulator/vidur_agentic/`)

### 3.1. Vì sao chọn Microsoft Vidur và giữ nguyên 100% mã lõi?

Để chạy giao thức RART qua hàng nghìn lượt mô phỏng, bộ mô phỏng vừa phải mô phỏng chính xác ghép mẻ liên tục, chia khúc tiền nạp, cấp phát khối KV-cache của GPU A100, vừa phải chạy đủ nhanh (`Docs/Latex/chapters/c6a_danh_gia_thiet_lap.tex:160-183`). So với `LLMServingSim 2.0` (quá chậm, khoảng 10 phút cho một cấu hình phức tạp), `Splitwise` (chuyên tách pha P-D), `GenZ` (chỉ phân tích tĩnh theo mô hình **Roofline**, tức mô hình phân tích trần hiệu năng tính toán và băng thông bộ nhớ, không có hàng đợi theo thời gian), hay tự viết từ đầu (khó bảo đảm độ tin cậy GPU), **Microsoft Vidur** (MLSys 2024, sai số dưới $9\%$ so với phần cứng A100/H100 thật) là lựa chọn tối ưu.

Điểm xuất sắc trong thiết kế kỹ thuật tại `Simulator/vidur_agentic/` (`Docs/Techincal_Docs/Simulator/vidur/Vidur_Implementation.md`) là toàn bộ phần mở rộng workflow tác nhân hoạt động bên trên thư mục `Simulator/vidur/` **mà không sửa một dòng mã nào trong lõi Vidur gốc**.

### 3.2. Kiến trúc lõi Vidur gốc và 3 Điểm can thiệp sạch (*3 Clean Hooks*)

Trong lõi `Simulator/vidur/` gốc, bộ mô phỏng vận hành theo một vòng lặp sự kiện rời rạc dựa trên hàng đợi ưu tiên `heapq` (`Simulator/vidur/vidur/simulator.py:64-78`):
1. `RequestArrivalEvent` đưa yêu cầu đơn lẻ vào hàng đợi cụm và sinh `GlobalScheduleEvent` (`LORGlobalScheduler` chọn bản sao GPU ít yêu cầu chờ nhất).
2. `ReplicaScheduleEvent` gọi `SarathiReplicaScheduler._get_next_batch()` để nhặt các yêu cầu từ hàng đợi vào mẻ (giữ các yêu cầu giải mã đang chạy, nhồi thêm các khúc tiền nạp $512$ token tới giới hạn `batch_size_cap = 16`, kiểm tra khối KV-cache qua `MemoryPlanner` với `block_size = 16` và thu hồi qua `request.restart()` nếu tràn bộ nhớ).
3. `BatchStageArrivalEvent` / `BatchStageEndEvent` dự đoán thời gian chạy của từng mẻ bằng mô hình Rừng Ngẫu Nhiên `RandomForrestExecutionTimePredictor` đã huấn luyện trên dữ liệu đo thật của GPU `A100` với `Meta-Llama-3-8B`.
4. `BatchEndEvent` hoàn tất những yêu cầu đã sinh đủ token đầu ra.

Trên nền đó, `Simulator/vidur_agentic/` gắn thêm đúng **3 điểm can thiệp** (`Docs/Latex/chapters/c6a_danh_gia_thiet_lap.tex:185-199`, `Docs/Techincal_Docs/Simulator/vidur/Vidur_Implementation.md`):

- **Điểm can thiệp 1 (Quản lý đồ thị và Lớp quan sát không rò rỉ trong `workflow_manager.py`, `observation_wrapper.py`)**:
  - `WorkflowDAGManager` tách biệt tuyệt đối hai luồng ngẫu nhiên: `rng_struct(seed)` chỉ quyết định nhánh `OR` nào được chọn và nút nào phải chạy lại mấy lần, còn `rng_noise(seed + 1_000_003)` chỉ sinh nhiễu $\hat{L}_{\text{out}}$. Nhờ đó, cùng một workflow ở các mức nhiễu khác nhau vẫn có diễn biến cấu trúc giống hệt nhau, bảo đảm công bằng tuyệt đối. Nó cũng chia `arrival_time_s` cho hệ số nhân tải $M_{\text{batch}} = 14.0$.
  - `ObservationWrapper` đứng làm bức tường lửa giữa dữ liệu thật và bộ lập lịch, chặn cứng 4 trường bí mật `FORBIDDEN_ORACLE_FIELDS = {"output_tokens_true", "tool_delay_true_s", "retry_targets", "chosen_or_child"}`, lọc các nút nhìn thấy theo chế độ $\mathcal{I}_t$ (loại bỏ các nút nhánh `OR` đã bị cắt tỉa `wf.pruned_nodes`), tính $\hat{w}_v$ bằng bộ ước lượng $O(1)$, và chỉ cập nhật `OnlineToolStats` (Welford) cùng `OnlineWorkflowHistory` ($\hat{\eta}_{\text{emp}}$ và xác suất sống sót) **sau khi** sự kiện thực tế đã kết thúc.

- **Điểm can thiệp 2 (Vòng lặp sự kiện đa bước và Độ trễ công cụ theo cạnh trong `events.py`, `simulator_engine.py`)**:
  - `AgenticSimulator.run()` thay vì nạp mọi nút ngay lúc $t=0$, chỉ nạp các **nút nguồn** (`parents == []`) vào hàng đợi `heapq`. Khi một mẻ kết thúc (`BatchEndEvent`), bộ điều phối đọc danh sách yêu cầu hoàn thành, kiểm tra xem nút có phải chạy lại theo `retry_targets` hay không. Nếu nút đã thực sự xong, nó cắt tỉa các nhánh `OR` không được chọn (`_propagate_or_pruning`) và với mỗi cạnh đi ra được kích hoạt, nó đặt một sự kiện `ToolCallCompleteEvent` vào tương lai đúng tại thời điểm `current_time + tool_delay_true_s`.
  - Khi `ToolCallCompleteEvent.handle_event()` nổ ra tại thời điểm công cụ xong, nó mới nạp mẫu thời gian công cụ vào `OnlineToolStats`, đánh dấu cạnh đã đến `arrived_edges[dst]`, và chỉ phát hành `RequestArrivalEvent` cho nút con `dst` khi điều kiện `OR` (cạnh được chọn đã đến) hoặc `AND` (toàn bộ các cạnh cha chưa bị cắt tỉa đều đã đến) thỏa mãn. Điều này thực thi chính xác công thức thời điểm sẵn sàng (`Docs/Latex/chapters/c6a_danh_gia_thiet_lap.tex:193`, `eq:aux_and_join_ready`):
    $$t_{\text{ready}}(v) = \max_{u \in \text{Pa}(v)}\big(t_{\text{finish}}(u) + T_{\text{tool}}(u, v)\big)$$

- **Điểm can thiệp 3 (Sắp xếp lại hàng đợi và Đọc áp lực phần cứng trong `replica_scheduler.py`, `policies.py`, `rart_optimizer.py`)**:
  - `WorkflowPriorityReplicaScheduler` kế thừa `SarathiReplicaScheduler` và chỉ ghi đè duy nhất phương thức `_get_next_batch()`. Trước khi gọi `super()._get_next_batch()`, nó tính $\rho_t$, gọi `policies.py` sắp xếp lại `self._request_queue` theo thuật toán được chọn (6 đối chứng hoặc `Family2Policy`), đo thời gian tính toán bằng `time.perf_counter_ns()`, rồi giao trả toàn bộ việc chia khúc tiền nạp và cấp phát khối bộ nhớ lại cho Sarathi gốc.

### 3.3. Hiệu chuẩn tải ($M = 14.0\times$), Cổng kiểm định và Tối ưu tốc độ chính xác từng bit

Có ba chi tiết kỹ thuật làm nên độ tin cậy của `Simulator/vidur_agentic/` (`Docs/Techincal_Docs/Simulator/vidur/Vidur_Implementation.md:§3.4-3.5`, `Docs/Latex/chapters/c6a_danh_gia_thiet_lap.tex:200-217`):

1. **Hệ số nhân tải $M_{\text{batch}} = 14.0\times$**: Vì khoảng cách đến $\Delta t_{\text{target}}$ trong bộ dữ liệu được tính theo công suất GPU xử lý 1 yêu cầu một lúc, trong khi Sarathi-Serve ghép tới trần kích thước mẻ `batch_size_cap` ($B = 16$ yêu cầu cùng lúc), nếu giữ nguyên tốc độ đến thì GPU sẽ rảnh tới $50\%$–$70\%$ và hàng đợi không bao giờ hình thành. Do đó, tốc độ đến được nhân với $M_{\text{batch}} \approx B / \gamma(B) = 14.0$ (với $B = 16$ và hệ số làm chậm mẻ $\gamma(B) \approx 1.14$, `eq:aux_batch_throughput_gain`), chọn thông qua đầu dò trên tập hiệu chuẩn. Hệ quả thực tế là cả ba nhãn tải danh nghĩa $\rho \in \{0.4, 0.7, 0.9\}$ đều khiến GPU khá bận ($0.93, 0.99, 0.99$ dưới FIFO) và chủ yếu phân hóa nhau ở độ đầy của mẻ và chiều dài hàng đợi ($7.25, 12.60, 14.29$ yêu cầu mỗi mẻ).
2. **Tối ưu tốc độ không làm thay đổi quyết định**: Để chạy hàng nghìn lượt RART nhanh hơn mà không sai lệch một bit nào:
   - *Bộ đệm ảnh chụp DAG theo sự kiện (`_wf_snapshot_cache`)*: Các đặc trưng cấu trúc $(C, D, R, U_{\text{struct}})$ của một workflow được lưu đệm theo chữ ký `sig(w)` (chỉ đổi khi có nút hoàn thành, lộ diện hoặc bị cắt tỉa), trong khi các đại lượng trôi theo thời gian thực như $W$, $P$ và $U_{\text{time}}$ luôn được tính mới lại tại mỗi lần xếp hạng.
   - *Ngắt mạch trước khi sắp xếp (`_can_possibly_admit_from_queue()`)*: Nếu mẻ hiện tại đã chạm trần 16 yêu cầu hoặc hết bộ nhớ và không có nguy cơ thu hồi chèn chỗ, việc sắp xếp lại hàng đợi ở bước lặp đó sẽ vô nghĩa nên được bỏ qua an toàn.
   - *Đo kép chi phí RQ6*: Ngoài chi phí phân bổ trực tuyến có bộ đệm, hệ thống còn chạy một bài kiểm tra riêng (`run_uncached_overhead_microbenchmark`) tắt hoàn toàn bộ đệm để đo chi phí xấu nhất khi tính lại từ đầu với $v \in \{4..64\}$ và $|\mathcal{R}_t| \in \{4, 16, 32\}$.
3. **Cổng kiểm định tương đương (`run_equivalence_validation_gate`)**: Trước mọi thí nghiệm, 100 yêu cầu đơn lẻ FIFO được chạy song song qua Vidur gốc và `AgenticSimulator` để chứng minh sai khác tuyệt đối lớn nhất trên 5 chỉ số (`completed_at`, `e2e_time`, `scheduling_delay`, `preempted_time`, `num_restarts`) đúng bằng `0.0` ($\le 10^{-12}$) và `zero_oracle_leakage_passed == True`.

---

## 4. Nguồn gốc, Công thức và Ý nghĩa toàn bộ các Chỉ số Đo Đạc (Metrics)

Mọi chỉ số đo lường được thu thập tự động qua `Simulator/vidur_agentic/metrics_collector.py:23-175` (tổng hợp trên các chỉ số gốc của Vidur tại `Simulator/vidur/docs/metrics.md`) và kiểm định thống kê tại `Results/analysis_pkg/stats_utils.py`. Ta chia toàn bộ các chỉ số thành 5 nhóm rõ ràng:

### 4.1. Nhóm 1: Thời gian hoàn thành Workflow (Chỉ số chính)

1. **`mean_wct_s`, `p50_wct_s`, `p95_wct_s`, `p99_wct_s` (giây)**: Với mỗi workflow $w$, $\text{WCT}_w = \text{completed\_at}_w - \text{arrival\_time}_w$ tính từ lúc workflow gửi yêu cầu đầu tiên vào hệ thống đến lúc nút cuối cùng kết thúc. `mean_wct_s` phản ánh trải nghiệm trung bình của mọi người dùng, `p50` là trung vị, còn `p95` và `p99` phản ánh nhóm $5\%$ và $1\%$ workflow chịu thiệt thòi chờ đợi lâu nhất (độ trễ đuôi).
2. **`workflow_throughput_per_s` (workflows/giây)**: Thông lượng hoàn thành hệ thống $= K / (\text{makespan\_s} - \min_w a_w)$, trong đó $K$ là tổng số workflow hoàn tất trong kịch bản (thường $K = 200$), `makespan_s` là thời điểm hoàn thành của workflow cuối cùng, và $\min_w a_w$ là thời điểm đến sớm nhất, cho biết trung bình mỗi giây hệ thống giải quyết xong bao nhiêu workflow hoàn chỉnh.
3. **`NormMeanWCT`, `NormP95WCT` và Điểm tổn thất tổng hợp $\mathcal{L}(S)$** (nguồn từ Phụ lục C.2 của FATE): Như đã định nghĩa ở Mục 1.2, là trung bình hình học tỷ số Mean WCT và P95 WCT so với FIFO qua các kịch bản, và tổng $\mathcal{L}(S) = \text{NormMeanWCT} + \text{NormP95WCT}$.
4. **`mean_slr` (*Schedule Length Ratio*, nguồn từ HEFT Eq. 11)**:
   $$\text{SLR}_w = \frac{\text{WCT}_w}{\text{WCT}_w^{\text{isolated}}} \ge 1.0$$
   Trong đó $\text{WCT}_w^{\text{isolated}}$ là thời gian hoàn thành khi workflow $w$ chạy **một mình trên một GPU vắng vẻ** (được bộ thu thập chỉ số tính riêng trên đúng diễn biến rẽ nhánh/chạy lại thực tế của $w$). Nếu $\text{SLR} = 1.0$, workflow không hề phải chờ xếp hàng chút nào, còn $\text{SLR} = 3.0$ nghĩa là workflow bị chậm gấp 3 lần do cạnh tranh hàng đợi. Chỉ số này loại bỏ sự thiên lệch kích thước giữa workflow khổng lồ và workflow tí hon.
5. **`scaled_slo_req95` (`Req95`) và `scaled_slo_req99` (`Req99`)** (nguồn từ HexAGenT Eq. 1):
   $$\text{Req95} = \text{P95}_w\!\left(\frac{\text{WCT}_w}{\text{WCT}_w^{\text{isolated}}}\right)$$
   Đo phân vị 95 (và 99) của hệ số chậm $\text{SLR}_w$. Nó trả lời câu hỏi: *"Trong $5\%$ trường hợp tệ nhất, một workflow bị kéo dài gấp bao nhiêu lần thời gian chạy riêng lý tưởng của chính nó?"*

### 4.2. Nhóm 2: Chỉ số Hạ tầng GPU (HPC Metrics)

1. **`gpu_utilization` (tỷ lệ $[0, 1]$)**: Tổng thời gian các bước mẻ thực sự chạy trên GPU chia cho tổng thời gian hoạt động của mô phỏng nhân số GPU. Chỉ số này đo độ bận tính toán của GPU.
2. **`mean_batch_size` (yêu cầu/mẻ) và `mean_batch_occupancy` (tỷ lệ $[0, 1]$)**: Số chuỗi giải mã/tiền nạp trung bình được ghép trong một bước lặp của GPU và tỷ lệ lấp đầy so với trần cho phép (`min(mem_max_bs, batch_size_cap)` với `batch_size_cap = 16`).
3. **`mean_kv_block_util` và `max_kv_block_util` (tỷ lệ $[0, 1]$)**: Tỷ lệ trung bình và đỉnh cao nhất của số khối bộ nhớ KV-cache đang bị cấp phát trên tổng số khối VRAM của GPU. Đây là thước đo trực tiếp áp lực bộ nhớ $\rho_t^{\text{KV}}$.
4. **`total_preemptions` (số lần)**: Tổng số lần `req.num_restarts` các yêu cầu bị thu hồi KV-cache do cạn bộ nhớ và phải khởi động lại.
5. **`mean_queue_delay_s` và `p95_queue_delay_s` (giây)**: Thời gian chờ trung bình và phân vị 95 của từng yêu cầu đơn lẻ (`req.scheduling_delay` $= s_r - a_r$), trong đó $a_r$ là thời điểm yêu cầu $r$ sẵn sàng bước vào hàng đợi và $s_r$ là thời điểm yêu cầu $r$ được đưa vào mẻ GPU lần đầu tiên. *(Ngoài ra, nếu gọi $f_r$ là thời điểm yêu cầu $r$ sinh ra token đầu tiên, Vidur gốc còn định nghĩa **TTFT** [*Time To First Token*, thời gian tới token đầu tiên $= f_r - a_r$], **TBT/ITL** [*Time Between Tokens / Inter-Token Latency*, độ trễ giữa hai token liên tiếp], và **TPOT** [*Time Per Output Token*, thời gian giải mã trung bình mỗi token đầu ra], được giữ ẩn bên trong cấu hình chạy nhanh của RART).*

### 4.3. Nhóm 3: Độ công bằng (*Fairness*)

1. **`max_workflow_slowdown` (tỷ lệ $\ge 1.0$)**: Giá trị lớn nhất của hệ số chậm $s_w = \text{WCT}_w / \text{WCT}_w^{\text{isolated}}$ trong kịch bản, dùng để phát hiện xem có workflow cá biệt nào bị bỏ đói quá mức hay không.
2. **`jains_fairness_index` ($\mathcal{J} \in (0, 1]$)**:
   $$\mathcal{J} = \frac{\big(\sum_{w=1}^K s_w\big)^2}{K \sum_{w=1}^K s_w^2}$$
   Chỉ số công bằng kinh điển của Jain tính trên tập hệ số chậm $\{s_w\}$ của $K$ workflow trong một kịch bản rồi lấy trung bình. Nếu mọi workflow đều chịu mức chậm đồng đều như nhau thì $\mathcal{J} = 1.0$, nếu một vài workflow bị bỏ đói nặng để nhường cho số đông thì $\mathcal{J}$ sụt giảm mạnh.

### 4.4. Nhóm 4: Chi phí ra quyết định và Dấu chân quan sát

1. **`mean_decision_overhead_us` và `p95_decision_overhead_us` ($\mu\text{s/yêu cầu}$)**: Tổng thời gian CPU (`time.perf_counter_ns()`) dùng để tính đặc trưng và sắp xếp hàng đợi chia cho độ dài hàng đợi $|\mathcal{R}_t|$ tại thời điểm đó. Được đo ở cả chế độ có bộ đệm sự kiện (trực tuyến) và chế độ tắt bộ đệm (RQ6 trường hợp xấu nhất).
2. **`observability_footprint` (số tín hiệu)**: Số lượng tín hiệu trạng thái rời rạc mà chính sách truy vấn (`0` cho FIFO, `1` cho SJF/HEFT, `2` cho Req-Priority/Autellix, và $|S| + \mathbb{I}[U] + \mathbb{I}[\rho_t]$ cho Họ 2).
3. **`makespan_s` và `wall_clock_s` (giây)**: Thời điểm mô phỏng kết thúc khi hàng đợi sự kiện rỗng và thời gian đồng hồ thực của CPU máy chủ chạy xong kịch bản đó.

### 4.5. Nhóm 5: Phương pháp Kiểm định Thống kê (`Results/analysis_pkg/stats_utils.py`)

Vì sự khác biệt giữa hai chính sách trên 72 kịch bản kiểm thử có thể đến từ may rủi ngẫu nhiên của tập kịch bản, báo cáo luôn đi kèm bộ ba kiểm chứng (`Docs/Latex/chapters/c6a_danh_gia_thiet_lap.tex:308`):
- **Khoảng tin cậy 95% (*Bootstrap 95% CI*)**: Lấy mẫu lại có hoàn lại 5,000 lần ở cấp độ 72 kịch bản để xác định khoảng dao động đáng tin cậy cho điểm $\mathcal{L}$.
- **Kiểm định Wilcoxon theo cặp hai phía (*Two-sided Paired Wilcoxon Signed-Rank Test*)**: Thực hiện trên hiệu tuyến tính $\mathcal{L}_m(A) - \mathcal{L}_m(B)$ qua $n = 72$ cặp kịch bản kiểm thử. Đây là kiểm định phi tham số không cần giả định phân phối chuẩn, giá trị $p < 0.05$ cho biết sự chênh lệch khó xảy ra do ngẫu nhiên trên tập kịch bản.
- **Tỷ số Thắng / Hòa / Thua (`W/T/L`)**: Đếm trong 72 kịch bản có bao nhiêu kịch bản chính sách A thắng, hòa hoặc thua chính sách B, với **ngưỡng hòa $\pm 0.5\%$** (chênh lệch nhỏ hơn $0.5\%$ được tính là hòa để tránh thổi phồng các khác biệt vụn vặt).

---

## Chuyển tiếp sang phần tiếp theo

Mọi mảnh ghép kỹ thuật đã sẵn sàng trên bệ phóng: công thức Họ 2, giao thức RART, 116 kịch bản 3 tầng không rò rỉ dữ liệu, bộ mô phỏng Vidur mở rộng đã qua Cổng kiểm định và hệ thống chỉ số chuẩn hóa. Vậy khi bấm nút chạy toàn bộ chuỗi thực nghiệm từ Giai đoạn 0 cho tới Bước 4.1 trên một GPU `A100 80GB` phục vụ `Meta-Llama-3-8B`, điều gì đã thực sự xảy ra? Vì sao đặc trưng $P$ lại gây ra **nghịch lý Simpson**, vì sao đặc trưng $D$ trở thành kẻ phá bĩnh, tập tối giản nào đứng trên đường biên Pareto, và chuyện gì xảy ra khi bật tách riêng $U$ với $\rho_t$ ở Bước 4.1?

Tất cả sẽ được giải mã chi tiết với số liệu kiểm toán chính xác trong **[Phần 4: Kết Quả Thực Nghiệm (Bước 1 đến Bước 4.1) và 11 Giới Hạn Nghiên Cứu](./04_Ket_Qua_Thuc_Nghiem.md)**.
