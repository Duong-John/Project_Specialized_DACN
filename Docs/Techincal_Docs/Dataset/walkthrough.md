# Tổng kết Hiện thực Mục 3.1: Dataset 3 Tầng (`WorkflowIR`) & Tham số Simulator

## 1. Các File Đã Hiện Thực

Tuân thủ [PLAN.md (§3.1)](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L29-L40), toàn bộ mã nguồn được đặt tại `Dataset/` ngang cấp với `WfInstances/` và `BurstGPT/`, không tạo file testcase, và tài liệu thiết kế được ghi tại `Docs/Techincal_Docs/Dataset/`:

### Mã nguồn tại `Dataset/`
- [config.py](file:///extend/Project_Specialized/Dataset/dataset_builder/config.py): Khóa toàn bộ hằng số bất biến (`max_context_len = 4096` khớp `Llama3_8BModelConfig` của Vidur, `max_wf_nodes = 64`, `tool_timeout_s = 60.0`, `kappa_ref = 4`, `epsilon_0 = 0.05`, thông số thực đo **Continuum Table 2**, và dải seed tách biệt Calibration `1000+` vs. Test `2000+`).
- [schema.py](file:///extend/Project_Specialized/Dataset/dataset_builder/schema.py): Định nghĩa `NodeIR`, `EdgeIR`, `WorkflowIR` kèm hàm kiểm định tĩnh `validate()` (Kahn kiểm tra DAG không chu trình, kiểm tra `L_in + L_out <= 4096`, `0 <= T_tool <= 60.0s`, tổng `branch_prob == 1.0` cho mọi nhóm cạnh `OR`) và `isolated_critical_path_s()`.
- [proxy_calibrator.py](file:///extend/Project_Specialized/Dataset/dataset_builder/proxy_calibrator.py): Khớp hồi quy bình phương tối thiểu cho hàm chi phí $O(1)$ bậc 2 $\hat{w}_v = c_0 + c_1 L_{\text{in}} + c_2 L_{\text{in}}^2 + c_3 \hat{L}_{\text{out}}$ trực tiếp từ `mlp.csv` và `attention.csv` của `a100 / Meta-Llama-3-8B` (`TP=1`, 32 tầng Transformer, bám sát [execution_time.py](file:///extend/Project_Specialized/Simulator/vidur/vidur/entities/execution_time.py)).
- [burstgpt_loader.py](file:///extend/Project_Specialized/Dataset/dataset_builder/burstgpt_loader.py): Đọc luồng `BurstGPT_3.csv` (5.34M dòng), lọc `<= 4096` tokens, tách cứng theo trung điểm thời gian (~55 ngày đầu Calibration / ~55 ngày sau Test), hỗ trợ lấy mẫu sắp xếp theo thứ hạng phục vụ *Rank-Preserving Lifting* và co giãn lưu lượng `Poisson` / `Bursty` theo $\rho \in \{0.4, 0.7, 0.9\}$.
- [wfinstances_loader.py](file:///extend/Project_Specialized/Dataset/dataset_builder/wfinstances_loader.py): Nạp 6 họ `WfFormat 1.6` (`montage, soykb, blast, bwa, 1000genome, cycles`), tách xen kẽ 50/50 không trùng file giữa Calibration và Test, và trích xuất subgraph bảo toàn đường găng/phân tầng `<= 64` nút bằng rút gọn bắc cầu trên bitmask khả đạt.
- [tier1_parametric.py](file:///extend/Project_Specialized/Dataset/dataset_builder/tier1_parametric.py): Tầng 1 — Bộ sinh DAG tham số HEFT (12 kịch bản Core Grid + ~19 kịch bản OFAT Sweeps) kèm hàm lấy mẫu Log-normal cắt trần `60.0s`.
- [tier2_real_lifted.py](file:///extend/Project_Specialized/Dataset/dataset_builder/tier2_real_lifted.py): Tầng 2 — Real-Lifted (`WfInstances × BurstGPT × Continuum Table 2`, 18 kịch bản/tập) với *Deterministic Rank-Preserving Lifting*.
- [tier3_dynamic_agentic.py](file:///extend/Project_Specialized/Dataset/dataset_builder/tier3_dynamic_agentic.py): Tầng 3 — 5 mẫu Helium nguyên thủy, 2 chế độ ReAct đối chứng hệ số nhớ (`react_memoryful` $\eta > 0$ và `react_memoryless` $\eta < -0.05$ đã kiểm chứng điều kiện đóng của $\text{Cov}(k, N-k) > 0$), và cây tìm kiếm động `lats_tree`.
- [manifest.py](file:///extend/Project_Specialized/Dataset/dataset_builder/manifest.py): Xuất `.jsonl`, tính đầy đủ *sanity stats* (bao gồm $\hat{\eta}_{\text{emp}}$), hiệu chuẩn `H_age_s` từ trung vị Calibration và lưu `simulator_params.json` + `dataset_manifest.json`.
- [build_dataset.py](file:///extend/Project_Specialized/Dataset/build_dataset.py): Điểm vào CLI hỗ trợ `--only-proxy`, `--tiers`, `--splits`, `--workflows-per-scenario`, `--out-dir`.

### Tài liệu Kỹ thuật
- [Dataset_Implementation.md](file:///extend/Project_Specialized/Docs/Techincal_Docs/Dataset/Dataset_Implementation.md): Đặc tả đầy đủ kiến trúc, công thức toán học, lược đồ đầu ra và hướng dẫn chạy thủ công từng bước trên Ubuntu.

---

## 2. Kết quả Rà soát Logic Tĩnh (Không tự chạy script)

1. **Đối chiếu trực tiếp bảng đo `Vidur` (`a100 / Meta-Llama-3-8B`):** Xác nhận tồn tại đầy đủ các hàng `TP=1, batch_size=1, is_prefill=True/False` trong `attention.csv` và `num_tokens=1..32768` trong `mlp.csv` khớp bộ lọc của `proxy_calibrator.py`.
2. **Sửa 2 điểm tinh tế trong quá trình rà soát tĩnh:**
   - Thay `hash(str)` (vốn thay đổi theo `PYTHONHASHSEED` giữa các tiến trình Python) bằng tổng mã ASCII tất định trong `tier2_real_lifted.py` để bảo đảm **100% tất định đa tiến trình**.
   - Bổ sung kẹp sàn `>= 0.05` trước khi chuẩn hóa xác suất nhánh `OR` trong `tier3_dynamic_agentic.py` để loại trừ mọi rủi ro số âm do làm tròn chữ số thập phân.
3. **Kiểm chứng toán học chế độ ReAct `react_memoryless`:** Đã kiểm chứng bất đẳng thức đóng $\frac{\mathbb{E}[N^3]-\mathbb{E}[N]}{6\mathbb{E}[N]} > \frac{(\mathbb{E}[N^2])^2-(\mathbb{E}[N])^2}{4(\mathbb{E}[N])^2}$ cho phân phối đa thang đo `[2..3, 7..10, 20..28, 50..60]` nhằm bảo chứng $\hat{\eta}_{\text{emp}} < -0.05$ kích hoạt đúng quy tắc đảo chiều $\widetilde{P}_\eta$ (`R4`).

---

## 3. Hướng dẫn Bạn Chạy Thủ công trên Ubuntu

Tuân thủ [CONTRACT.md](file:///extend/Project_Specialized/.agent/rules/CONTRACT.md#L12) và [PLAN.md (§3.1)](file:///extend/Project_Specialized/.agent/rules/PLAN.md#L39), tôi **chưa tự chạy bất kỳ lệnh Python nào**. Bạn vui lòng chạy thủ công theo 2 lệnh sau tại thư mục gốc `/extend/Project_Specialized` (yêu cầu Python $\ge 3.10$ có `numpy` và `pandas`):

1. **Kiểm tra nhanh hiệu chuẩn Proxy $O(1)$ (~1 giây):**
   ```bash
   python3 Dataset/build_dataset.py --only-proxy
   ```
   *Mục đích:* Khớp 4 hệ số $(c_0, c_1, c_2, c_3)$ từ bảng đo `Vidur` và xuất `Dataset/processed/simulator_params.json`.

2. **Sinh toàn bộ Dataset 3 Tầng (Calibration & Test) + Manifest (~15–30 giây):**
   ```bash
   python3 Dataset/build_dataset.py --tiers all --splits all --workflows-per-scenario 200
   ```
   *Mục đích:* Lọc và tách `BurstGPT_3.csv`, nạp 6 họ `WfInstances`, sinh toàn bộ `WorkflowIR` `.jsonl` (tự động chạy `validate()` từng DAG), cập nhật `H_age_s` vào `Dataset/processed/simulator_params.json` và xuất `Dataset/processed/dataset_manifest.json`.
