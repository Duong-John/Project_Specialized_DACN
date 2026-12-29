# Phần 2: Cách Xây Dựng Công Thức Lập Lịch Họ 2

## Nhắc lại từ các phần trước

Ở **[Phần 1: Cách Tiếp Cận Vấn Đề và Khảo Sát Tài Liệu](./01_Khao_Sat_Va_Tiep_Can.md)**, ta đã xác lập bức tranh nền tảng của bài toán:
- Một tác nhân AI (*AI agent*) thực thi một yêu cầu của người dùng thông qua một **đồ thị có hướng (*Directed Graph*, DG)** $G_w = (V_w, E_w)$, trong đó mỗi nút là một lời gọi suy luận LLM (kèm xác suất chạy lại $p_{\text{retry}}$ và quy tắc hội tụ `AND` hoặc `OR`) và mỗi cạnh mang thời gian chờ công cụ $T_{\text{tool}}$.
- Động cơ phục vụ GPU dùng cơ chế **ghép mẻ liên tục (*continuous batching*)** và **chia khúc tiền nạp (*chunked prefill*)** thường xếp hàng ở mức từng yêu cầu đơn lẻ (*request-level*), khiến thời gian hoàn thành cả workflow (*Workflow Completion Time*, WCT) đặc biệt là ở phần đuôi P95 và P99 bị kéo dài khi tải cao.
- Bộ lập lịch hoạt động dưới 3 **chế độ quan sát** $\mathcal{I}_t$: `Full` (biết toàn bộ đồ thị), `Partial-H` (nhìn trước $H$ bước với $H \in \{1, 2\}$), và `Frontier-only` (chỉ thấy các bước đã xong $\mathcal{C}_t$ và các bước đang sẵn sàng trong hàng đợi $\mathcal{R}_t$).
- Khảo sát 11 công trình và 5 tiền lệ đã chỉ ra 8 đặc trưng ứng viên, nhưng đồng thời phơi bày **4 xung đột định nghĩa** (trên $C$, $P/R$, $W$, $U$) và **3 khoảng trống nghiên cứu**: thiếu mô hình thống nhất cho đồ thị lộ dần kèm $T_{\text{tool}}$ đuôi dài, chưa đưa độ bất định $U$ và áp lực tải $\rho_t$ vào xếp hạng hàng đợi, và chưa có nghiên cứu lược bỏ có kiểm soát để tìm tập trạng thái tối giản.

Phần 2 này giải thích tường tận cách nhóm thiết kế bộ công thức **Họ 2 (*Family 2*)** để lấp đầy các khoảng trống đó, từ việc bác bỏ mô hình cộng tuyến tính ngây thơ, chuẩn hóa 8 đặc trưng, cho tới từng bước tiến hóa toán học qua các vòng tự phản biện nội bộ.

---

## 1. Vì sao mô hình cộng tuyến tính ngây thơ (Họ 1) thất bại?

Khi đứng trước 6 đặc trưng xếp hạng và điều chỉnh ($C, D, P, R, W, U$), ý tưởng tự nhiên nhất xuất phát từ đề cương ban đầu (`Docs/Thesis/Plan110.md:112`) là đặt một tổng tuyến tính có trọng số cố định, gọi là **Họ 1 (*Family 1*)** (`Docs/Latex/chapters/c4_phan_tich_bai_toan.tex:87-90`, công thức `eq:aux_score_naive`):

$$\text{Score}_{\text{naive}}(r, t) = \alpha C + \beta D + \gamma P + \delta R + \varepsilon W + \zeta U$$

Trong đó $r$ là một yêu cầu đang nằm trong tập sẵn sàng $\mathcal{R}_t$ tại thời điểm quyết định $t$, còn $\alpha, \beta, \gamma, \delta, \varepsilon, \zeta$ là các hằng số trọng số cố định. Tuy nhiên, phân tích phương pháp luận tại `Docs/Methodology/Resolution/Methodology_Resolution.md:31-44` và `Docs/Latex/chapters/c4_phan_tich_bai_toan.tex:91-99` chứng minh rằng công thức Họ 1 vướng vào **ba cạm bẫy nghiêm trọng** làm sai lệch hoàn toàn kết luận khi ta thử bỏ bớt đặc trưng:

1. **Cạm bẫy 1: Định nghĩa đại diện kém (*Operationalization Bias*)**: Nếu ta chọn một công thức quá sơ sài cho một đặc trưng, kết quả thử nghiệm sẽ đánh lừa ta rằng đặc trưng đó vô dụng. Ví dụ, nếu định nghĩa Độ găng $C$ bằng điều kiện thời gian dự trữ bằng không ($\text{TF} = 0$) như CPM (1959) hoặc chỉ đếm số bước không tính thời lượng như Helium (2026), việc bỏ $C$ không làm giảm hiệu năng chỉ chứng tỏ *công thức đó* kém chứ chưa kết luận được thông tin đường găng là vô ích. Cách khắc phục là lấy định nghĩa chuẩn từ các công trình mạnh nhất và chạy thêm phép thử hoán đổi định nghĩa (*Layer-1 Swap Test*).
2. **Cạm bẫy 2: Nhiễu do giữ nguyên trọng số (*Weight-Coupling Confounding*)**: Giả sử bạn gán $\delta = 0$ để bỏ Khối lượng còn lại $R$, nhưng vẫn giữ nguyên các trọng số $\alpha, \beta, \gamma, \varepsilon$ vốn được chỉnh khớp cho mô hình có mặt $R$. Nếu hiệu năng tụt giảm, bạn không thể biết do thiếu thông tin về $R$ hay do bộ trọng số còn lại bị lệch pha vì mất bạn đồng hành. Tiền lệ **ROAR** (*RemOve And Retrain*, Hooker và cộng sự, NeurIPS 2019) đã chứng minh hiện tượng này trên mô hình học máy, và trực tiếp buộc đồ án phải xây dựng giao thức tái tối ưu tham số **RART** (*Remove And Re-Tune*, bỏ đi và tối ưu lại) cho mọi tập con.
3. **Cạm bẫy 3: Không khớp cấu trúc (*Structural Mismatch*)**: Phép cộng thuần túy đi ngược lại bản chất vật lý của 3 nhóm đặc trưng:
   - Theo nguyên tắc ưu tiên phần việc còn lại ít nhất (*Shortest Remaining Processing Time*, viết tắt là SRPT), workflow còn ít việc $R$ nhỏ phải được ưu tiên chạy trước để giải phóng nhanh khỏi hệ thống, nên điểm ưu tiên cần *tăng* khi $R$ *giảm*. Còn Tiến độ $P$ lại có chiều ưu tiên đảo ngược tùy dấu của hệ số có nhớ $\eta$ (theo Continuum), không thể gán cứng một dấu cộng hay trừ cố định.
   - Với Thời gian chờ $W$, công trình TOPAS nhân hệ số ưu tiên logarit vào toàn bộ điểm lõi để chống bỏ đói, thay vì cộng thêm một số hạng $+\varepsilon W$ rời rạc vốn phụ thuộc nhạy cảm vào thang đo.
   - Với Độ bất định $U$, cộng thẳng $+\zeta U$ có nghĩa là thưởng hoặc phạt cứng nhắc như nhau cho mọi yêu cầu bất định, bất kể đặc trưng nào đang bị ảnh hưởng. Trong thực tế, $U$ là *độ tin cậy* của những dự báo hướng tới tương lai ($C, D, R$), vì vậy vai trò đúng của $U$ phải là **giảm trọng số (*modulate/discount*)** của các đặc trưng tương lai khi dự báo trở nên mờ mịt.

### Vì sao chọn Họ 2 thay vì mạng nơ-ron (Họ 3) hay hàng đợi không cấu trúc (Họ 4)?

Tại `Docs/Latex/chapters/c5_giai_phap.tex:14`, nhóm cân nhắc 4 họ giải thuật: Họ 1 (tổng cố định), **Họ 2** (hàm chỉ số có cấu trúc nhân và điều chỉnh trọng số), Họ 3 (mạng nơ-ron học trực tiếp thứ tự ưu tiên như Decima), và Họ 4 (hàng đợi đa mức không cần biết cấu trúc như Autellix). Nhóm chọn **Họ 2** làm trung tâm cho ĐACN vì ba lý do then chốt: mỗi tham số đều có ý nghĩa vật lý tường minh phục vụ việc giải thích tầm quan trọng của từng đặc trưng khi lược bỏ (trái với hộp đen mạng nơ-ron ở Họ 3, vốn được chuyển sang hướng nghiên cứu ĐATN), chi phí tính điểm mỗi yêu cầu là hằng số nhỏ tương tự các hàm chỉ số kinh điển trong lý thuyết hàng đợi SOAP và M-Gittins, và hàm có thể tiếp nhận trực tiếp tín hiệu áp lực phần cứng $\rho_t$ từ GPU.

---

## 2. Phân nhóm 8 đặc trưng và Hai khâu ước lượng thời gian GPU

Nhóm chia 8 đặc trưng khảo sát từ Chương 3 thành **4 vai trò chức năng** rõ ràng (`Docs/Latex/chapters/c5_giai_phap.tex:19-24`, `Docs/Methodology/Resolution/Methodology_Resolution.md:56-96`):

1. **Điều kiện bắt buộc (*Feasibility Gate*): Tính sẵn sàng $\mathcal{R}_t$**: Không phải đặc trưng để xếp hạng, mà là cửa ải hợp lệ. Mọi bộ lập lịch (kể cả FIFO) chỉ được quyền chọn những yêu cầu nằm trong tập sẵn sàng $\mathcal{R}_t$, tức các nút mà toàn bộ nút cha cần thiết (theo `AND` hoặc `OR`) và lời gọi công cụ trên cạnh nối vào đều đã hoàn tất (`Docs/Latex/chapters/c4_phan_tich_bai_toan.tex:29-37`, `def:ready`).
2. **Năm đặc trưng xếp hạng cốt lõi ($S \subseteq \{C, D, P, R, W\}$)**: Đối tượng chính của thí nghiệm lược bỏ để tìm tập tối giản.
3. **Siêu trạng thái điều biến (*Adaptive Meta-State*): Độ bất định $U$**: Không cộng trực tiếp vào điểm mà dùng để điều chỉnh độ tin cậy của ba đặc trưng hướng tương lai là $C, D, R$.
4. **Tầng hạ tầng trực giao: Bộ nhớ đệm KV-Cache và Áp lực GPU $\rho_t$**: Chính sách quản lý bộ nhớ đệm của bộ mô phỏng được giữ cố định giống hệt nhau ở mọi thuật toán (dựa trên luận cứ bổ trợ của KVFlow và bằng chứng thay đổi chỉ $+1.41\%$ của FATE), còn trạng thái chiếm dụng bộ nhớ và token chờ được đọc vào tín hiệu $\rho_t$ để điều chỉnh trọng số theo tải.

### Hai khâu ước lượng thời gian chạy một nút LLM ($\hat{w}_v$)

Ba trong năm đặc trưng xếp hạng ($C$, $R$ và mẫu số của $P$ ở chế độ `Full`) cần biết mỗi nút LLM $v$ sẽ tiêu tốn bao nhiêu giây trên GPU. Thế nhưng khi nút $v$ chưa chạy xong, số token đầu ra thực $L_{\text{out,true}}(v)$ vẫn là ẩn số. Hệ thống giải quyết qua **2 khâu ước lượng** (`Docs/Latex/chapters/c5_giai_phap.tex:26-46`):

#### Khâu 1: Ước lượng độ dài đầu ra ($\hat{L}_{\text{out}}$)
Trong hệ thống thực tế, ta có thể dùng một mô hình ngôn ngữ nhỏ (*sequence-length proxy model*) đọc nội dung câu hỏi để dự đoán trước độ dài câu trả lời (như **SSJF**, viết tắt của *Speculative Shortest-Job-First*, tức ưu tiên công việc ngắn nhất theo độ dài dự đoán, hoặc HexAGenT). Vì các tập dữ liệu công khai BurstGPT và WfInstances không chứa văn bản câu hỏi thô, nhóm giả lập sai số của mô hình dự đoán bằng cách nhân độ dài thật với một hệ số nhiễu $\xi_v$ theo phương pháp của HexAGenT (Bảng 5) và FATE (Bảng 11) (`Docs/Latex/chapters/c5_giai_phap.tex:34-38`, `eq:l_out_perturbation`):

$$\hat{L}_{\text{out}}(v) = \min\!\Big(4096 - L_{\text{in}}(v),\, \max\!\big(1,\, \text{round}\big(L_{\text{out,true}}(v) \cdot \xi_v\big)\big)\Big)$$

- **Giải thích từng ký hiệu và miền giá trị**:
  - $L_{\text{in}}(v) \ge 16$ (token): số token đầu vào của nút $v$, đã biết chính xác khi nút sẵn sàng.
  - $L_{\text{out,true}}(v) \ge 8$ (token): số token đầu ra thực sự của nút $v$, được bảo vệ nghiêm ngặt trong động cơ mô phỏng và **tuyệt đối không** cho bộ lập lịch đọc trực tiếp.
  - $\xi_v = 1 + \delta_{\text{err}}$: hệ số nhiễu nhân. Trong nhiễu ngẫu nhiên đối xứng, $\delta_{\text{err}}$ phân phối đều trên $[-\epsilon_{\text{noise}}, +\epsilon_{\text{noise}}]$ với $\epsilon_{\text{noise}} \in \{0.10, 0.30\}$ (tức sai lệch $\pm 10\%$ hoặc $\pm 30\%$). Trong nhiễu lệch một chiều (*systematic bias*), $\xi_v \in \{0.5, 2.0\}$ (luôn đoán thiếu một nửa hoặc đoán dư gấp đôi).
  - $\hat{L}_{\text{out}}(v) \in [1, 4096 - L_{\text{in}}(v)] \cap \mathbb{Z}$ (token): số token đầu ra ước lượng sau khi làm tròn, chặn dưới tại $1$ token và chặn trên tại $4096 - L_{\text{in}}(v)$ để bảo đảm tổng độ dài không vượt quá cửa sổ ngữ cảnh tối đa $4096$ token của `Meta-Llama-3-8B`. Lưu ý rằng tại mỗi kịch bản nhiễu, mọi chính sách lập lịch đều dùng chung một giá trị $\hat{L}_{\text{out}}(v)$ nên sự khác biệt giữa các thuật toán là hoàn toàn công bằng.

#### Khâu 2: Bộ ước lượng thời gian GPU giải tích $O(1)$ ($\hat{w}_v$)
Một câu hỏi kỹ thuật rất tinh tế: bộ mô phỏng Vidur vốn có sẵn bộ dự đoán thời gian chạy bằng Rừng Ngẫu Nhiên (*Random Forest Execution Time Predictor*), tại sao bộ lập lịch không gọi thẳng bộ dự đoán đó cho các nút tương lai? Câu trả lời nằm ở `Docs/Methodology/Resolution/Simulator_Resolution.md:68-76` và `Docs/Latex/chapters/c5_giai_phap.tex:31`: bộ Rừng Ngẫu Nhiên của Vidur vốn chỉ dùng để mô phỏng thời gian chạy *thật* một lần cho mỗi mẻ GPU, nếu bộ lập lịch gọi nó lặp đi lặp lại cho hàng chục nút tương lai của mọi workflow đang chờ trong hàng đợi thì chi phí ra quyết định (RQ6) sẽ bị đội lên gấp $10$ đến $50$ lần và làm sai lệch bản chất của một bộ lập lịch thực tế.

Do đó, nhóm xây dựng **bộ ước lượng bậc hai giải tích $O(1)$** (`Docs/Latex/chapters/c5_giai_phap.tex:41-45`, `eq:quadratic_latency_estimator`, `Dataset/processed/simulator_params.json`):

$$\hat{w}_v(L_{\text{in}}, \hat{L}_{\text{out}}) = \max\!\Big(10^{-6},\, c_0 + c_1 L_{\text{in}} + c_2 L_{\text{in}}^2 + c_3 \hat{L}_{\text{out}}\Big) \quad (\text{giây})$$

- **Nguồn gốc và ý nghĩa từng thành phần**:
  - Ba số hạng đầu $c_0 + c_1 L_{\text{in}} + c_2 L_{\text{in}}^2$ lấy từ đường cong bậc hai hiệu chuẩn pha tiền nạp của **Continuum (§5.2)**, trong đó $L_{\text{in}}^2$ phản ánh độ phức tạp bậc hai của cơ chế tự chú ý (*self-attention*) theo độ dài câu hỏi.
  - Số hạng tuyến tính $c_3 \hat{L}_{\text{out}}$ là phần **nhóm tự bổ sung** cho pha giải mã (vì Continuum chỉ khớp cho pha tiền nạp, còn trong pha giải mã mỗi token sinh ra tốn một bước lặp gần như tuyến tính).
  - Bốn hệ số được khớp một lần duy nhất bằng phương pháp bình phương tối thiểu trên lưới 128 điểm đo của Vidur cho `1× A100 80GB` và `Meta-Llama-3-8B` (với ràng buộc vật lý $c_1, c_2 \ge 0$, $c_3 > 0$, hệ số chặn $c_0$ tự do):
    - $c_0 = -0.041927\text{ s}$ (giá trị đầy đủ trong `Dataset/processed/simulator_params.json` là `-0.041926953855409996`)
    - $c_1 = 1.137 \times 10^{-4}\text{ s/token}$ (`0.00011368406603436652`)
    - $c_2 = 0\text{ s/token}^2$ (`0.0`, chứng tỏ trên khoảng độ dài $\le 4096$ của A100 với Llama-3-8B thành phần tuyến tính áp đảo thành phần bậc hai của FlashAttention)
    - $c_3 = 0.010528\text{ s/token}$ (`0.010528070022664131`, nghĩa là sinh mỗi 100 token mất khoảng $1.05\text{ s}$ ở chế độ đơn lẻ)
  - Độ chính xác đạt hệ số xác định $R^2 = 0.999966$ (*coefficient of determination*, đo mức độ giải thích phương sai của mô hình trên dữ liệu đo, giá trị tối đa bằng $1.0$) với sai số phần trăm tuyệt đối trung bình $\text{MAPE} = 2.48\%$ (*Mean Absolute Percentage Error*), chỉ cần vài phép cộng nhân trong thời gian $O(1)$, còn phép kẹp $\max(10^{-6}, \dots)$ bảo đảm thời gian ước lượng luôn dương kể cả khi $L_{\text{in}}$ và $\hat{L}_{\text{out}}$ rất nhỏ làm phần tuyến tính chưa bù hết $c_0 < 0$.

---

## 3. Định nghĩa chuẩn của 5 đặc trưng xếp hạng dưới phép chiếu thông tin $\mathcal{I}_t$

Gọi $\hat{w}_u$ là thời gian GPU ước lượng của nút $u$ và $\hat{d}_{\text{tool}}(u, u')$ là thời gian chạy công cụ trung bình đo được từ các lời gọi đã kết thúc của loại công cụ trên cạnh $(u, u')$ (`0` nếu cạnh không có công cụ). Với yêu cầu $r$ ứng với nút $v$ thuộc workflow $w$, 5 đặc trưng xếp hạng được định nghĩa thống nhất như sau (`Docs/Latex/chapters/c5_giai_phap.tex:49-86`).

### 3.1. Độ găng $C$ (*Criticality*)

$$C(v, t \mid \mathcal{I}_t) = \hat{w}_v + \max_{u \in \text{Succ}_{\mathcal{I}_t}(v)} \Big(\hat{d}_{\text{tool}}(v, u) + C(u, t \mid \mathcal{I}_t)\Big)$$

- **Ký hiệu và đơn vị**: $C(v, t \mid \mathcal{I}_t) > 0$ (đơn vị: giây) là tổng thời lượng của chuỗi dài nhất tính từ nút $v$ đi qua các nút con $\text{Succ}_{\mathcal{I}_t}(v)$ mà bộ lập lịch hiện đang quan sát được (quy ước $\max$ trên tập rỗng bằng $0$).
- **Nguồn gốc và trực giác**: Tổng hợp từ **HEFT** (`rank_u`, Eq. 8), **CPM** (`b-level`) và **TOPAS** (Eq. 5–6). Hãy hình dung bạn đang điều phối nhiều đoàn leo núi, $C$ là quãng đường dài nhất từ vị trí hiện tại của người leo núi $v$ tới đỉnh núi (nếu thấy cả bản đồ `Full`), tới trạm nghỉ cách $H$ bước (nếu là `Partial-H`), hoặc chỉ đúng đoạn dốc ngay trước mặt $\hat{w}_v$ (nếu là `Frontier-only`). Người đứng trên tuyến dài nhất chưa xong có độ găng cao nhất.

### 3.2. Tác động mở khóa $D$ (*Downstream Impact*)

$$D(v, t \mid \mathcal{I}_t) = \sum_{u \in \text{Succ}_{\mathcal{I}_t}(v)} \mathbb{I}\Big[\text{join}(u) = \texttt{OR} \,\lor\, \text{Pa}(u) \setminus \{v\} \subseteq \mathcal{C}_t\Big]$$

- **Ký hiệu và đơn vị**: $D(v, t \mid \mathcal{I}_t) \in \mathbb{Z}_{\ge 0}$ (đơn vị: số lượng nút) là số nút con trực tiếp của $v$ sẽ lập tức trở nên sẵn sàng ngay sau khi $v$ hoàn thành (bỏ qua độ trễ công cụ tức thời để đếm nút mở khóa cấu trúc). Hàm chỉ thị $\mathbb{I}[\cdot]$ nhận giá trị $1$ nếu điều kiện trong ngoặc đúng và $0$ nếu sai. $\text{Pa}(u)$ là tập nút cha của $u$, và $\mathcal{C}_t$ là tập các nút đã hoàn thành hoàn toàn (không còn chạy lại). Dưới chế độ `Frontier-only`, bộ lập lịch không nhìn thấy nút con nào nên $D \equiv 0$.
- **Nguồn gốc và dấu vết tiến hóa**: Kế thừa từ bộ đếm mở khóa $n_a(t)$ của **TOPAS** (Eq. 11). Lưu ý một chi tiết tiến hóa quan trọng: tài liệu thiết kế ban đầu `Docs/Methodology/Resolution/Methodology_Resolution.md:62` chỉ viết điều kiện $\text{Pa}(u) \setminus \{v\} \subseteq \mathcal{C}_t$, tức chỉ đúng cho nút hội tụ `AND`. Đến phiên bản chuẩn hóa `Docs/Latex/chapters/c5_giai_phap.tex:58` (và `Simulator/vidur_agentic/observation_wrapper.py`), nhóm đã bổ sung thêm điều kiện $\text{join}(u) = \texttt{OR} \lor \dots$ để một nút hội tụ `OR` vẫn được tính là mở khóa ngay khi $v$ xong, không bị chờ oan các nhánh cha không được chọn.
- **Trực giác**: Giống như cảnh sát giao thông tại một ngã tư bị nghẽn, $D$ đếm xem nếu cho xe $v$ đi qua ngay bây giờ thì có bao nhiêu xe đang kẹt phía sau lập tức được thông đường (nếu phía sau cần 2 xe cha cùng qua nút `AND` mà xe cha kia chưa xong thì cho $v$ đi cũng chưa mở khóa được nút sau).

### 3.3. Tiến độ Workflow $P$ (*Workflow Progress*)

$$P(w, t \mid \mathcal{I}_t) = \begin{cases} \dfrac{S_w(t)}{S_w(t) + R(w, t \mid \texttt{Full})}, & \mathcal{I}_t = \texttt{Full}, \\[10pt] S_w(t), & \mathcal{I}_t \in \{\texttt{Partial-}H, \texttt{Frontier-only}\}. \end{cases}$$

- **Ký hiệu và đơn vị**: $S_w(t) \ge 0$ (đơn vị: GPU-giây) là tổng thời gian thực thi GPU thực tế mà workflow $w$ đã tiêu thụ tính từ lúc đến cho tới thời điểm $t$. Ở chế độ `Full`, $P \in [0, 1]$ (không đơn vị) là tỷ lệ phần trăm khối lượng đã hoàn thành trên tổng khối lượng dự kiến của workflow. Ở chế độ `Partial-H` và `Frontier-only`, vì không biết phần tương lai chưa lộ ra nên không thể tính mẫu số tổng khối lượng, do đó $P$ rút gọn chính bằng $S_w(t)$ (đơn vị: giây).
- **Nguồn gốc và điểm mạnh cốt lõi**: Kế thừa từ **TOPAS** (Eq. 4), **Autellix** và **Continuum**. Đặc biệt, $S_w(t)$ là **sự kiện lịch sử đã xảy ra**, nghĩa là $P$ hoàn toàn **không chứa sai số dự đoán** $\hat{L}_{\text{out}}$ ở chế độ quan sát một phần. Đây chính là lý do sâu xa giải thích vì sao $P$ cực kỳ vững vàng ở Bước 4 khi đồ thị bị che khuất.

### 3.4. Khối lượng còn lại $R$ (*Remaining Work*)

$$R(w, t \mid \mathcal{I}_t) = \sum_{u \in \text{Pending}_{\mathcal{I}_t}(w)} \hat{w}_u$$

- **Ký hiệu và đơn vị**: $R(w, t \mid \mathcal{I}_t) \ge 0$ (đơn vị: GPU-giây) là tổng thời gian GPU ước lượng của toàn bộ các nút chưa hoàn thành $\text{Pending}_{\mathcal{I}_t}(w)$ của workflow $w$ nằm trong tầm quan sát $\mathcal{I}_t$ (đã loại bỏ các nhánh `OR` bị cắt tỉa).
- **Nguồn gốc và trực giác**: Lấy từ `work_remain` trong **SAGA** (Eq. 9) và **TOPAS**. Khi ở chế độ `Frontier-only`, $\text{Pending}_{\mathcal{I}_t}(w)$ chỉ chứa các nút đang đứng trong hàng đợi sẵn sàng của $w$: nếu workflow có từ 2 nhánh song song đang cùng chờ thì $R > C$, còn nếu chỉ có 1 nút thì $R = C = \hat{w}_v$.

### 3.5. Thời gian chờ $W$ (*Waiting Time*)

$$W(w, t) = \frac{t - a_w}{H_{\text{age}}}, \qquad H_{\text{age}} > 0$$

- **Ký hiệu, đơn vị và hằng số**: $t$ (giây) là đồng hồ hiện tại của hệ thống, $a_w$ (giây) là thời điểm workflow $w$ mới đến hệ thống (lưu ý mốc thời gian $\tau_w = a_w$ được khóa chặt ở cấp *toàn bộ workflow* theo đúng **R6** trong `Respone_Self_Review_2.md:28`, chứ không phải thời gian chờ riêng lẻ của từng nút gọi), còn $H_{\text{age}} = 16.0269\text{ s}$ (`Dataset/processed/simulator_params.json`, `Docs/Latex/chapters/appendix.tex:36`) là **trung vị độ dài đường găng khi chạy riêng lẻ một mình của các workflow trên tập hiệu chuẩn**. $W(w, t) \ge 0$ không có đơn vị và hoàn toàn bất biến trước mọi chế độ quan sát $\mathcal{I}_t$.
- **Trực giác**: Thay vì đo "người này đứng chờ bao nhiêu giây" (vốn phụ thuộc đơn vị giây hay mili-giây), ta quy đổi xem workflow đó đã phải chờ đợi lâu gấp bao nhiêu lần độ dài điển hình của một workflow thông thường ($W = 1.0$ nghĩa là đã chờ bằng trọn thời gian sống điển hình của một workflow).

---

## 4. Đo lường Độ bất định $U(r, t)$ và Quá trình tiến hóa sửa lỗi toán học

Độ bất định $U(r, t) \in [0, 1]$ cho bộ lập lịch biết mức độ "bấp bênh" của các đặc trưng hướng tương lai ($C, D, R$) tại thời điểm $t$. Một yêu cầu có hai nguồn bất định độc lập: thời gian chờ công cụ bên ngoài dao động mạnh ($U_{\text{time}}$), và cấu trúc đồ thị phía trước còn ẩn số ($U_{\text{struct}}$) (`Docs/Latex/chapters/c5_giai_phap.tex:88-133`).

### 4.1. Độ bất định thời gian công cụ ($U_{\text{time}}$)

$$U_{\text{time}}(r, t) = \frac{\text{CV}_{\text{emp}}(r, t)}{1 + \text{CV}_{\text{emp}}(r, t)}$$

- **Cơ chế tính toán thực tế**: Khi mô phỏng chạy, mỗi khi một sự kiện gọi công cụ kết thúc, bộ thống kê trực tuyến (`OnlineToolStats` trong `Simulator/vidur_agentic/observation_wrapper.py`) cập nhật trung bình thực nghiệm $\hat{\mu}_{\text{tool}}$ và độ lệch chuẩn $\hat{\sigma}_{\text{tool}}$ cho từng `tool_type` bằng **thuật toán Welford** với chi phí $O(1)$ cho mỗi mẫu, rồi tính hệ số biến thiên $\text{CV}_{\text{emp}} = \hat{\sigma}_{\text{tool}} / \hat{\mu}_{\text{tool}} \ge 0$.
  - Theo ngưỡng khởi động lạnh (*cold-start*) $K = 30$ mẫu của **SAGA (§3.3)**, nếu một loại công cụ chưa tích lũy đủ 30 lần chạy, hệ thống tạm thời mượn $\text{CV}_{\text{emp}}$ gộp chung của toàn bộ các loại công cụ trên hệ thống (bằng $0$ nếu hệ thống chưa có bất kỳ mẫu nào).
  - Nếu nút $v$ có nhiều cạnh ra thấy được trong $\mathcal{I}_t$ có gọi công cụ, hệ thống lấy giá trị $\text{CV}_{\text{emp}}$ **lớn nhất** trên các cạnh đó (theo nguyên tắc nút thắt cổ chai: chỉ cần một nhánh gọi công cụ bất ổn là toàn bộ dự báo bị ảnh hưởng). Nếu nút $v$ là nút đích hoặc đang ở chế độ `Frontier-only` không thấy cạnh ra, hệ thống dùng $\text{CV}_{\text{emp}}$ gộp của toàn hệ thống (quy ước `R6` trong `Respone_Self_Review_2.md:28`).
- **Trực giác của phép biến đổi $\frac{\text{CV}}{1 + \text{CV}}$**: Đây là hàm nén đơn điệu không có tham số, đưa $\text{CV} \in [0, +\infty)$ về gọn trong nửa khoảng $[0, 1)$:
  - Khi thời gian công cụ cố định hoàn toàn ($\text{CV} = 0$), $U_{\text{time}} = 0$.
  - Khi độ lệch chuẩn bằng đúng trung bình ($\text{CV} = 1$), $U_{\text{time}} = 0.5$.
  - Với hồ sơ SWE-Bench ngoài thực tế ($\text{CV} = 3.84$ theo Continuum Bảng 2), $U_{\text{time}} = 3.84 / 4.84 \approx 0.793$, báo hiệu mức bất định thời gian công cụ rất cao.

### 4.2. Độ bất định cấu trúc ($U_{\text{struct}}$) và Hai bản vá lịch sử từ `Self_Review_2.md`

Cách tính $U_{\text{struct}}$ là một trong những điểm tiến hóa thú vị nhất của đồ án, được chỉnh sửa triệt để sau vòng tự phản biện `Docs/Methodology/Resolution/Self_Review_2.md:23-35` và khóa thành quy ước `R1` trong `Docs/Methodology/Resolution/Respone_Self_Review_2.md`:

#### Trường hợp 1: Dưới `Full` hoặc `Partial-H` ($U_{\text{struct}}^{\text{Partial}}$)
Ở bản thảo đầu tiên (`Methodology_Resolution.md`), công thức độ bất định cấu trúc gộp chung thành một tổng $-\sum_u P(v \to u)\log_2 P(v \to u)$ cho mọi cạnh ra. Vòng tự phản biện `Self_Review_2.md` (Lỗi `A1`) phát hiện ngay lỗ hổng toán học: trên một nút phân nhánh song song `AND-fork` có 3 nhánh con, mỗi nhánh đều có $P = 1.0$, nên biểu thức trên cho giá trị bằng $0$, nhưng nếu nút đó kết hợp vừa `AND-fork` vừa `retry` thì tổng xác suất không bằng $1$ khiến hàm entropy Shannon mất ý nghĩa toán học!

Bản sửa lỗi `R1` (`Docs/Latex/chapters/c5_giai_phap.tex:101-114`) tách rạch ròi hai nguồn bất định rời rạc độc lập rồi chuẩn hóa từng nguồn về đúng đoạn $[0, 1]$:
- **Bất định do rẽ nhánh loại trừ `OR`** (`eq:aux_u_or_entropy`), sử dụng entropy Shannon chia cho $\log_2$ của số nhánh để đưa về $[0, 1]$:
  $$U_{\text{OR}}(r, t) = \frac{-\sum_{u} P_{\text{OR}}(v \to u)\log_2 P_{\text{OR}}(v \to u)}{\log_2\!\big(\max\{2,\, m_{\text{OR}}(v)\}\big)}$$
  Trong đó $P_{\text{OR}}(v \to u)$ là xác suất chọn nhánh $u$ (tổng bằng $1$), và $m_{\text{OR}}(v)$ là số lượng nhánh `OR` đi ra từ $v$ (kẹp $\max\{2, \dots\}$ để tránh mẫu số $\log_2(1) = 0$ khi không có hoặc chỉ có 1 nhánh).
- **Bất định do phải chạy lại** (`eq:aux_u_retry_entropy`), sử dụng entropy nhị phân Bernoulli cho hai khả năng (chạy lại hoặc thành công):
  $$U_{\text{retry}}(r, t) = H_2\!\big(p_{\text{retry}}(v)\big), \qquad H_2(p) = -p\log_2 p - (1-p)\log_2(1-p)$$
  Khi $p_{\text{retry}} = 0$ (chắc chắn thành công) thì $H_2(0) = 0$, còn khi $p_{\text{retry}} = 0.5$ (đồng xu may rủi 50/50) thì $H_2(0.5) = 1.0$.
- **Tổng hợp $U_{\text{struct}}^{\text{Partial}}$** (`eq:u_struct_partial`):
  $$U_{\text{struct}}^{\text{Partial}}(r, t) = \max\!\Big(U_{\text{OR}}(r, t),\, U_{\text{retry}}(r, t)\Big) \in [0, 1]$$
  Nhờ công thức này, một nút chỉ rẽ nhánh song song `AND` chắc chắn với $p_{\text{retry}} = 0$ sẽ có $U_{\text{struct}} = 0$ hoàn hảo.

#### Trường hợp 2: Dưới `Frontier-only` ($U_{\text{struct}}^{\text{Frontier}}$)
Ở bản thảo sớm (`Self_Review.md:37`), $U_{\text{struct}}^{\text{Frontier}}$ từng được viết là $1 - \text{revealed\_ratio}(w, t) = 1 - |\text{revealed}_t(w)| / |V_w|$. Nhưng `Self_Review_2.md:26-34` đã bắt được một **vi phạm nghiêm trọng nguyên tắc Không Rò Rỉ Dữ Liệu Tương Lai (*Zero Oracle Leakage*)**: ở chế độ `Frontier-only`, bộ lập lịch tuyệt đối không được phép biết tổng số nút $|V_w|$ trong tương lai của workflow!

Để thay thế mà vẫn giữ nguyên bản chất thống kê nhân quả (*causal*), nhóm chuyển sang **xác suất sống sót thực nghiệm (*empirical survival probability*)** chỉ tính trên lịch sử các workflow *đã hoàn thành xong* (`Docs/Latex/chapters/c5_giai_phap.tex:118-126`, `eq:u_struct_frontier`):

$$U_{\text{struct}}^{\text{Frontier}}(w, t) = \begin{cases} \dfrac{\text{count}(N > k)}{\text{count}(N \ge k)}, & \text{khi } \text{count}(N \ge k) \ge 5, \\[8pt] 1, & \text{ngược lại}. \end{cases}$$

- **Giải thích và trực giác**: Gọi $k = \max(1, |\text{revealed}_t(w)|)$ là số bước của workflow $w$ đã lộ ra tính tới lúc $t$, và $N$ là tổng số nút thực tế đã chạy xong của mỗi workflow *trong quá khứ* (thống kê gộp trên các workflow đã hoàn tất trong kịch bản). Hãy tưởng tượng bạn đang đợi một chuyến tàu không có lịch trình: nếu trong quá khứ có 100 chuyến tàu đã đi qua được ít nhất $k=4$ ga, và trong đó có 80 chuyến còn đi tiếp qua ga thứ 5 ($N > 4$), thì xác suất workflow hiện tại vẫn còn chặng đường dài chưa lộ diện là $80 / 100 = 0.80$. Ngược lại, nếu trong quá khứ chưa có đủ $5$ workflow từng dài tới $k$ bước ($\text{count}(N \ge k) < 5$), dữ liệu quá mỏng nên hệ thống áp đặt mức cảnh giác tối đa $U_{\text{struct}} = 1.0$ (tránh phép chia `0/0` và nhiễu mẫu nhỏ).

### 4.3. Tổng hợp Độ bất định toàn phần ($U$)

$$U(r, t) = \max\Big(U_{\text{time}}(r, t),\, U_{\text{struct}}(r, t)\Big) \in [0, 1]$$

- **Vì sao lấy $\max$ thay vì trung bình cộng?** (`Docs/Latex/chapters/c5_giai_phap.tex:133`): Dự báo tương lai giống như một sợi dây xích gồm hai mắt xích là cấu trúc đồ thị và thời gian công cụ. Nếu cấu trúc đồ thị rõ ràng $100\%$ ($U_{\text{struct}} = 0$) nhưng lời gọi công cụ phía trước biến động điên cuồng ($U_{\text{time}} = 0.8$), phép trung bình cộng sẽ làm loãng con số xuống còn $0.4$ và tạo cảm giác an toàn giả tạo. Phép $\max$ bảo đảm chỉ một nguồn bất định lớn cũng đủ bật tín hiệu cảnh báo.

---

## 5. Chuẩn hóa nội hàng đợi, Đảo chiều SRPT và Hệ số có nhớ $\eta$

Năm đặc trưng xếp hạng mang các đơn vị hoàn toàn khác nhau: $C$ và $R$ tính bằng giây, $D$ tính bằng số nút, còn $P$ có lúc là tỷ lệ không đơn vị lúc lại là giây. Để ghép chúng thành một hàm điểm có ý nghĩa, tại mỗi lần lập lịch khi hàng đợi có từ 2 yêu cầu trở lên ($|\mathcal{R}_t| \ge 2$), mỗi đặc trưng $X \in \{C, D, P, R\}$ được **chuẩn hóa Min-Max có chặn nội hàng đợi** theo công thức của **SAGA** (Eq. 2–3) (`Docs/Latex/chapters/c5_giai_phap.tex:140-143`, `eq:minmax_norm`):

$$\widetilde{X}(r, t) = \frac{X(r, t) - \min_{r' \in \mathcal{R}_t} X(r', t)}{\max_{r' \in \mathcal{R}_t} X(r', t) - \min_{r' \in \mathcal{R}_t} X(r', t) + \epsilon}, \qquad \epsilon = 10^{-9}$$

- Nếu tất cả các yêu cầu trong $\mathcal{R}_t$ có cùng giá trị $X$ thì quy ước gán $\widetilde{X} = 0.5$. Giá trị $\epsilon = 10^{-9}$ tránh lỗi chia cho $0$, và phép chuẩn hóa đưa mọi đặc trưng về đoạn $[0, 1]$ với quy ước thống nhất rằng **càng gần $1$ thì càng được ưu tiên chạy trước**.

Sau khi chuẩn hóa, hai đặc trưng $R$ và $P$ được định hướng theo bản chất hàng đợi:

1. **Đảo chiều SRPT cho Khối lượng còn lại $R$** (`eq:aux_r_short`):
   $$\widetilde{R}_{\text{short}} = 1 - \widetilde{R}$$
   Workflow nào có tổng việc còn lại $R$ *càng nhỏ* thì $\widetilde{R}_{\text{short}}$ *càng gần $1$*, đúng tinh thần ưu tiên công việc gần hoàn tất nhất để nhanh chóng giải tỏa hàng đợi.
2. **Đảo chiều theo hệ số có nhớ $\eta$ kèm vùng chết $-0.05$ cho Tiến độ $P$** (`Docs/Latex/chapters/c3_nghien_cuu_lien_quan.tex:85-88`, `Docs/Latex/chapters/c5_giai_phap.tex:152-161`, `eq:rw_continuum_eta`, `eq:p_eta_deadzone`):
   $$\eta = -\text{Corr}(k,\, N - k)$$
   $$\widetilde{P}_{\eta}(r, t) = \begin{cases} 1 - \widetilde{P}(r, t), & \text{khi số mẫu của họ} \ge 30 \text{ và } \hat{\eta}_{\text{emp}} < -0.05, \\[4pt] \widetilde{P}(r, t), & \text{ngược lại}. \end{cases}$$
   - **Ý nghĩa trực giác của $\eta$ và vùng chết (*dead-zone*)**: Giả sử bạn đang theo dõi một quy trình gồm tổng cộng $N$ bước và đã đi được $k$ bước. Nếu phân phối độ dài có dạng tập trung quanh một giá trị trung bình (như phân phối chuẩn cắt cụt, $\eta > 0$), việc $k$ lớn đồng nghĩa phần còn lại $N - k$ nhỏ (càng đi xa càng sắp xong, nên ưu tiên workflow có $P$ lớn để dứt điểm nhanh, giữ nguyên $\widetilde{P}$). Ngược lại, nếu phân phối có đuôi cực dài (*memoryless* hoặc hỗn hợp nặng đuôi, $\eta < 0$), việc một workflow đã chạy rất lâu ($k$ lớn) lại báo hiệu nó thuộc nhóm ngoại lai khổng lồ còn rất lâu mới xong (lúc này nên đảo chiều thành $1 - \widetilde{P}$ giống chiến lược **LAS** của Autellix, viết tắt của *Least Attained Service*, tức ưu tiên công việc đã nhận ít thời gian phục vụ GPU nhất để không làm tắc những workflow ngắn mới vào).
   - Nhờ bài học từ `Self_Review_2.md` (lỗi `B2`, khóa bởi `R4`), hệ thống chỉ cho phép đảo chiều khi họ nguồn (*source family*) đã tích lũy đủ ít nhất **30 workflow hoàn tất** và $\hat{\eta}_{\text{emp}}$ nhỏ hơn hẳn **vùng chết $-0.05$**. Khoảng đệm từ $-0.05$ đến $0$ ngăn thuật toán bị lật hướng lung tung chỉ vì nhiễu thống kê ngẫu nhiên khi tương quan thực tế gần bằng $0$.

---

## 6. Tín hiệu áp lực GPU $\rho_t$ và Toàn bộ Hàm ưu tiên Họ 2

Đây là điểm đóng góp mới cốt lõi của đồ án: gắn trực tiếp hàm điểm hàng đợi với trạng thái phần cứng HPC tức thời và mức độ bất định của workflow (`Docs/Latex/chapters/c5_giai_phap.tex:168-279`).

### 6.1. Tín hiệu áp lực tải $\rho_t$

$$\rho^{\text{KV}}_t = \frac{N_{\text{alloc\_blocks}}(t)}{N_{\text{total\_blocks}}}, \qquad \rho^{\text{tok}}_t = \min\!\left(1,\, \frac{N_{\text{pending\_tokens}}(t)}{B_{\text{chunk}} \cdot \kappa_{\text{ref}}}\right)$$
$$\rho_t = \max\!\Big(\rho^{\text{KV}}_t,\, \rho^{\text{tok}}_t\Big) \in [0, 1]$$

- **Giải thích ký hiệu và hằng số**:
  - $N_{\text{alloc\_blocks}}(t)$ và $N_{\text{total\_blocks}}$: số khối KV-cache đang bị chiếm giữ trên VRAM tại thời điểm $t$ và tổng số khối KV-cache của GPU (đọc trực tiếp từ `MemoryPlanner` của Vidur). Tỷ số $\rho_t^{\text{KV}}$ đo áp lực bộ nhớ.
  - $N_{\text{pending\_tokens}}(t)$: tổng số token tiền nạp còn lại của các yêu cầu đang đợi trong hàng đợi cộng thêm $1$ token cho mỗi yêu cầu đang giải mã bị thu hồi chờ phục hồi.
  - $B_{\text{chunk}} = 512$ token: kích thước một khúc tiền nạp của bộ ghép mẻ Sarathi-Serve.
  - $\kappa_{\text{ref}} = 4$ (hằng số kinh nghiệm do nhóm chọn, `Docs/Latex/chapters/appendix.tex:29`): tương ứng ngưỡng tham chiếu 4 khúc tiền nạp đầy ($2048$ token chờ). Tỷ số $\rho_t^{\text{tok}}$ đo áp lực tính toán/hàng đợi.
  - Phép $\max$ gộp hai nút thắt lại: GPU bị coi là chịu áp lực cao ($\rho_t \to 1$) khi *hoặc* bộ nhớ KV-cache sắp đầy *hoặc* hàng đợi token đang chất đống. Công thức này hoàn toàn do nhóm tự thiết kế (`Docs/Latex/chapters/c5_giai_phap.tex:186`).

### 6.2. Công thức tổng hợp Họ 2 (`eq:family2_master` – `eq:positivity_guard`)

Điểm ưu tiên của một yêu cầu $r$ trong $\mathcal{R}_t$ (thuộc nút $v$ của workflow $w$) được tính theo cấu trúc nhân kết hợp bốn mảnh ghép:

$$\text{Score}(r, t) = g_W\!\big(W(w, t)\big) \times \Phi_+\!\big(r, t,\, U(r, t), \rho_t\big)$$

1. **Hệ số ưu tiên chống bỏ đói dạng logarit $g_W$** (`eq:log_aging`, kế thừa TOPAS Eq. 12):
   $$g_W\!\big(W(w, t)\big) = 1 + \theta_W \ln\!\big(1 + W(w, t)\big), \qquad \theta_W \ge 0$$
   Trong đó **$\theta_W \ge 0$ là hệ số cường độ chống bỏ đói** (*aging intensity*) điều chỉnh mức độ ưu tiên cộng thêm cho các workflow phải chờ lâu. Vì $W \ge 0$ và $\theta_W \ge 0$, ta luôn có $g_W \ge 1$. Đường cong logarit giúp một workflow mới bị kẹt được nâng điểm nhanh ở giai đoạn đầu rồi tăng chậm dần lại, đủ sức cứu các workflow lớn khỏi chết đói ở phần đuôi P95/P99 mà không đè bẹp hoàn toàn thứ tự của các đặc trưng cấu trúc khác. Khi bỏ $W$ khỏi tập đặc trưng ($W \notin S$), chỉ cần gán $\theta_W = 0$ thì $g_W \equiv 1$.

2. **Điểm lõi có trọng số $\Phi$** (`eq:core_phi`):
   $$\Phi(r, t,\, U, \rho_t) = w_C(U, \rho_t)\,\widetilde{C} + w_D(U, \rho_t)\,\widetilde{D} + w_P(\rho_t)\,\widetilde{P}_{\eta} + w_R(U, \rho_t)\,\widetilde{R}_{\text{short}}$$
   Mọi đặc trưng không thuộc tập $S$ đang xét đều có trọng số bằng $0$.

3. **Nội suy lồi theo áp lực tải $\rho_t$** (`eq:convex_rho`):
   $$w_{j, 0}(\rho_t) = (1 - \rho_t)\, w_j^{\text{low}} + \rho_t\, w_j^{\text{high}} \ge 0, \qquad \forall j \in S \setminus \{W\}$$
   - **Dấu vết tiến hóa (`Self_Review_2.md:72-75`, `R4`)**: Bản thiết kế sớm trong `Methodology_Resolution.md` viết trọng số tuyến tính dạng $a_k + b_k \rho_t$, dẫn tới nguy cơ trọng số bị âm khi $\rho_t \to 1$ nếu $b_k < 0$. Nhóm đã thay thế bằng **nội suy lồi** giữa hai điểm đầu mút không âm học được là $w_j^{\text{low}} \ge 0$ (khi GPU rảnh, $\rho_t = 0$) và $w_j^{\text{high}} \ge 0$ (khi GPU nghẽn, $\rho_t = 1$). Khi muốn tắt cơ chế thích nghi theo tải (như trong Bước 4.1), chỉ cần buộc $w_j^{\text{low}} = w_j^{\text{high}}$.

4. **Cổng chiết khấu thận trọng rủi ro theo Độ bất định $U$** (`eq:u_discount`):
   $$w_k(U, \rho_t) = w_{k, 0}(\rho_t) \cdot \exp\!\big(-\lambda_k \, U(r, t)\big), \qquad \lambda_k \ge 0, \quad k \in \{C, D, R\}$$
   - Riêng $P$ là dữ kiện lịch sử đã xảy ra nên không bị chiết khấu ($w_P = w_{P,0}(\rho_t)$). Khi đặt toàn bộ $\lambda_k = 0$, cơ chế thích nghi theo độ bất định được tắt độc lập hoàn toàn.
   - **Vì sao KHÔNG chuẩn hóa lại tổng trọng số sau khi nhân $\exp(-\lambda_k U)$? (Ba lập luận thiết kế và Giới hạn L1)** (`Docs/Latex/chapters/c5_giai_phap.tex:226-235`, `Respone_Self_Review_2.md:R3`):
     - *Lập luận 1 (Tránh bẫy workflow dài giả dạng ngắn)*: Dưới góc nhìn `Frontier-only`, một workflow thực chất rất dài khi mới đến chỉ lộ ra 1 hoặc 2 nút, khiến Khối lượng còn lại nhìn thấy $R$ trông cực nhỏ và dễ bị ưu tiên nhầm như workflow ngắn. Tuy nhiên, đúng lúc đó độ bất định cấu trúc $U_{\text{struct}}$ của nó rất cao, nên việc chiết khấu không chuẩn hóa sẽ hạ thấp trọng số của $R$ và giảm điểm tổng của yêu cầu đó xuống.
     - *Lập luận 2 (Hạn chế giữ KV-cache lơ lửng)*: Nếu ưu tiên sớm các workflow sắp gặp công cụ quá bất ổn, nhiều workflow bị kẹt giữa chừng có thể giữ KV-cache quá lâu. (Tuy nhiên, như sẽ thấy ở Phần 4, do mức chiếm KV-cache thực nghiệm chỉ đạt tối đa $9.5\%$, giả thuyết này chưa được kích hoạt và trở thành Giới hạn L8).
     - *Lập luận 3 (Tính nhất quán toán học và điểm rơi an toàn)*: Nếu chia cho tổng trọng số $\sum w_m$, thì với mọi tập con không chứa $P$ hoặc khi các $\lambda_k$ bằng nhau, thừa số $\exp(-\lambda U)$ ở tử số và mẫu số sẽ tự triệt tiêu nhau làm chiết khấu biến mất, thậm chí gây lỗi chia `0/0`. Việc giữ nguyên chiết khấu không chuẩn hóa (đặt tên là **Chiết khấu thận trọng rủi ro** hay *Risk-Averse Discounting*, ghi nhận ở **Giới hạn L1**) giúp khi $U \to 1$ (trong miền tìm kiếm $\lambda_k \in [0, 4.0]$, $e^{-4} \approx 0.018$), trọng số của các dự báo $C, D, R$ co lại gần $0$, nhường quyền quyết định về cho tiến độ thực tế $P$ (nếu có) hoặc lùi an toàn về mức sàn của hệ số chờ $g_W$.

5. **Khóa dương $\Phi_+$ bảo đảm tính chống bỏ đói** (`eq:aux_aging_derivative`, `eq:positivity_guard`):
   Hãy xét đạo hàm riêng của hàm điểm theo thời gian chờ $W$:
   $$\frac{\partial}{\partial W}\Big(g_W(W) \cdot \Phi(r, t)\Big) = \frac{\theta_W}{1 + W}\,\Phi(r, t)$$
   Nhìn vào phương trình đạo hàm này, bạn sẽ thấy ngay một hiểm họa ngầm: nếu điểm lõi $\Phi(r, t)$ tình cờ mang giá trị **âm**, thì với $\theta_W > 0$, đạo hàm lại mang dấu âm! Nghĩa là workflow chờ càng lâu thì điểm càng tụt xuống đáy và chết đói vĩnh viễn. Kể cả khi $\Phi = 0$, đạo hàm cũng bằng $0$ và $g_W$ bị vô hiệu hóa. Để ngăn chặn điều này, nhóm thiết lập **Khóa dương (*Positivity Guard*)** với mức sàn $\epsilon_0 = 0.05$ (`Docs/Latex/chapters/c5_giai_phap.tex:246-254`, `Docs/Latex/chapters/appendix.tex:30`):
   $$\Phi_+(r, t) = \begin{cases} \epsilon_0 + \max\big(0, \Phi(r, t)\big), & \text{trọng số không âm}, \\[6pt] \Phi(r, t) - \min\limits_{r' \in \mathcal{R}_t}\Phi(r', t) + \epsilon_0, & \text{cho phép trọng số âm}. \end{cases}$$
   *(Ghi chú tiến hóa nhỏ: bản `c5_giai_phap.tex:249` bổ sung $\max(0, \Phi)$ so với $\epsilon_0 + \Phi$ ở bản nháp `Methodology_Resolution.md` để bảo vệ chặt chẽ tính không âm).* Với khóa dương này, $\Phi_+ \ge \epsilon_0 = 0.05 > 0$ luôn đúng trong mọi tình huống, bảo đảm $\partial\text{Score}/\partial W > 0$ bất cứ khi nào $\theta_W > 0$.

### Tóm tắt Thuật toán 1: Lập lịch hàng đợi Họ 2 trên một GPU (`Docs/Latex/chapters/c5_giai_phap.tex:257-279`)

Tại mỗi thời điểm GPU sẵn sàng nhận thêm yêu cầu từ hàng đợi $\mathcal{R}_t$:
1. Nếu $|\mathcal{R}_t| \le 1$, trả về ngay $\mathcal{R}_t$ (không cần tính điểm hay sắp xếp).
2. Tính áp lực tải phần cứng $\rho_t$ từ bộ nhớ KV-cache và lượng token chờ hiện tại.
3. Với mỗi yêu cầu $r \in \mathcal{R}_t$, trích xuất các đặc trưng thuộc tập đang bật $S$ trên phần đồ thị quan sát được $\mathcal{I}_t$ và tính độ bất định $U(r, t)$.
4. Chuẩn hóa nội hàng đợi Min-Max cho các đặc trưng $C, D, P, R$, đồng thời đảo chiều $\widetilde{R}_{\text{short}} = 1 - \widetilde{R}$ và kiểm tra đảo chiều $\widetilde{P}_\eta$ nếu họ nguồn đủ $\ge 30$ mẫu và $\hat{\eta}_{\text{emp}} < -0.05$.
5. Với mỗi $r \in \mathcal{R}_t$, tính $w_{j,0}(\rho_t)$, chiết khấu $w_k(U, \rho_t)$ cho $k \in \{C, D, R\}$, tính điểm lõi qua khóa dương $\Phi_+$, nhân với hệ số chờ $g_W$ (đặt $\theta_W = 0$ nếu $W \notin S$).
6. Sắp xếp ổn định (*stable sort*) tập $\mathcal{R}_t$ theo thứ tự giảm dần của `Score(r, t)` (nếu hòa điểm thì giữ nguyên thứ tự đến trước phục vụ trước).

---

## Chuyển tiếp sang phần tiếp theo

Ta đã nắm trong tay bộ công thức toán học hoàn chỉnh của Họ 2, với 12 tham số học được tối đa khi bật cả 5 đặc trưng cùng $U$ và $\rho_t$ ($4$ cặp $\{w_j^{\text{low}}, w_j^{\text{high}}\}$ cho $\{C, D, P, R\}$, $3$ hệ số chiết khấu $\{\lambda_C, \lambda_D, \lambda_R\}$, và $1$ hệ số $\theta_W$). Nhưng làm thế nào để tối ưu bộ tham số này công bằng khi rút gọn tập đặc trưng, chạy chúng trên loại dữ liệu workflow nào, bên trong bộ mô phỏng Vidur hoạt động ra sao để không làm rò rỉ dữ liệu tương lai, và ta đo đạc sự thành bại bằng những chỉ số nào?

Mọi câu trả lời kỹ thuật đó sẽ được mở ra chi tiết trong **[Phần 3: Quy Trình Thí Nghiệm Tối Ưu Công Thức, Dữ Liệu, Bộ Mô Phỏng và Các Chỉ Số Đo Đạc](./03_Quy_Trinh_Thi_Nghiem_Va_He_Thong.md)**.
