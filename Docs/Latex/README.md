# Tài liệu Báo cáo Đồ án Chuyên ngành (LaTeX)

> **Trạng thái phiên bản:** **Bản thảo v5.** Báo cáo được tổ chức lại theo cấu trúc 8 chương của tài liệu *Hướng dẫn viết báo cáo ĐACN HK261* và định dạng theo mẫu `bkthesis` của trường. Nội dung chỉ trình bày phân tích và lập luận, không đưa chi tiết mã nguồn vào thân bài. Mọi số liệu lấy từ `Results/analysis_outputs/tables/*.csv` và `Results/vidur/`. Các bước `step4_1`, `step4_5`, `extensions` / `--supplement-k23` chưa có kết quả và được ghi là **[Chờ bổ sung]**.

Thư mục `Docs/Latex/` chứa toàn bộ mã nguồn LaTeX của báo cáo **Đồ án Chuyên ngành (ĐACN)** cho đề tài:
> *"Nghiên cứu và phát triển giải thuật lập lịch dựa trên đặc điểm thực thi của workflow AI agent trên hạ tầng tính toán hiệu năng cao"*

Không suy diễn số liệu cho các bước chưa chạy xong (theo `.agent/rules/CONTRACT.md` và `.agent/rules/PLAN.md`).

---

## 1. Cấu trúc thư mục

```text
Docs/Latex/
├── main.tex                        # Tệp chính: lớp book, định dạng bkthesis, thông tin trang bìa, ghép các chương
├── bkthesis.sty                    # Gói định dạng mẫu HCMUT: trang bìa, lề trang, tiêu đề chương
├── LogoBK.png                      # Logo BK trên trang bìa
├── references.bib                  # 30 tài liệu tham khảo, trích dẫn theo kiểu IEEE (IEEEtran)
├── README.md                       # Tệp này
├── figures/                        # 11 biểu đồ thực nghiệm 300 DPI lấy từ Results/analysis_outputs/figures/
│   ├── fig0_1_load_calibration_probe.png
│   ├── fig0_2_rq6_uncached_overhead.png
│   ├── fig1_1_baselines_overall_ci.png
│   ├── fig1_2_baselines_by_tier_and_load.png
│   ├── fig1_3_baselines_hpc_fairness.png
│   ├── fig2_1_spearman_kendall_simpson.png
│   ├── fig3_1_full_ablation_single_loo.png
│   ├── fig3_3_swap_test_layer1.png
│   ├── fig4_1_partial_degradation_curves.png
│   ├── fig4_3_step3_learned_weights.png
│   └── fig5_1_partial_ablation_h1_vs_frontier.png
└── chapters/
    ├── frontmatter.tex             # Lời cam đoan, Lời ngỏ, Tóm tắt, Ký hiệu và thuật ngữ
    ├── c1_gioi_thieu.tex           # Chương 1: Giới thiệu (bối cảnh, mục tiêu, câu hỏi nghiên cứu, phương pháp)
    ├── c2_co_so_ly_thuyet.tex      # Chương 2: Cơ sở lý thuyết (DAG workflow tác nhân, HEFT/CPM, phục vụ LLM trên GPU)
    ├── c3_nghien_cuu_lien_quan.tex # Chương 3: Nghiên cứu liên quan (9 công trình, 8 đặc trưng, khoảng trống)
    ├── c4_phan_tich_bai_toan.tex   # Chương 4: Phân tích bài toán (định nghĩa hình thức, hàm mục tiêu, ba vấn đề)
    ├── c5_giai_phap.tex            # Chương 5: Giải pháp đề xuất (đặc trưng, hàm ưu tiên Họ 2, giao thức RART)
    ├── c6a_danh_gia_thiet_lap.tex  # Chương 6 (phần 1): Mục tiêu đánh giá, dữ liệu 3 tầng, môi trường Vidur, cấu hình
    ├── c6b_ket_qua.tex             # Chương 6 (phần 2): Kết quả Bước 1 đến Bước 4 và thảo luận mức bằng chứng
    ├── c7_ke_hoach.tex             # Chương 7: Kế hoạch ĐATN (thí nghiệm còn lại, cột mốc, rủi ro)
    ├── c8_ket_luan.tex             # Chương 8: Kết luận (trả lời câu hỏi nghiên cứu, giới hạn L1-L11, hướng phát triển)
    └── appendix.tex                # Phụ lục A: hằng số hệ thống; Phụ lục B: lệnh tái lập thực nghiệm
```

---

## 2. Biên dịch sang PDF

Quá trình biên dịch không chạy tự động; người dùng tự biên dịch trên môi trường mong muốn.

### Cách 1: Overleaf (không cần cài đặt)
1. Nén toàn bộ nội dung thư mục `Docs/Latex/` (gồm `main.tex`, `bkthesis.sty`, `LogoBK.png`, `references.bib`, `chapters/`, `figures/`) thành tệp `.zip`.
2. Trên [Overleaf](https://www.overleaf.com/), chọn **New Project** → **Upload Project** và tải tệp `.zip` lên.
3. Trong **Menu**: đặt **Compiler** là `pdfLaTeX` và **Main document** là `main.tex`.
4. Nhấn **Recompile**.

### Cách 2: Biên dịch cục bộ (TeX Live hoặc MiKTeX)
Chạy tuần tự bốn lệnh để giải quyết đủ trích dẫn, tham chiếu chéo và mục lục:

```bash
cd Docs/Latex
pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

*(Trên Ubuntu, nếu thiếu gói tiếng Việt: `sudo apt install texlive-lang-other texlive-latex-extra texlive-science`.)*

### Cách 3: Docker (không cần cài TeX)

```bash
cd Docs/Latex
docker run --rm -v "$PWD:/w" -w /w texlive/texlive:latest sh -c \
  "pdflatex -interaction=nonstopmode main.tex; bibtex main; pdflatex -interaction=nonstopmode main.tex; pdflatex -interaction=nonstopmode main.tex"
```

---

## 3. Các hạng mục còn chờ bổ sung

1. **Phân công và thời gian của các cột mốc** (`chapters/c7_ke_hoach.tex`, Bảng `tab:c7_milestones`): nhóm tự điền người phụ trách và thời gian.
2. **Ba bước thực nghiệm chưa có kết quả.** Khi có số liệu, cần cập nhật đồng thời Chương 7 (Bảng `tab:c7_pending_results`, `tab:step4_1_factorial_template`), Chương 8 (Bảng `tab:conc_rq_answers`, đoạn về RQ5) và các ô **[Chờ bổ sung]** ở Chương 1, 5, 6:
   - **Bước 4.1** (`Results/vidur/Partial_DAG/step4_1_factorial_2x2/`): kết quả 4 tổ hợp $2 \times 2$ trên tập $\{C, P, R, W\}$.
   - **Bước 4.5** (`Results/vidur/Partial_DAG/step4_5_hpc_scalability/`): kết quả $1\times$/$2\times$/$4\times$ A100.
   - **Mở rộng** (`extensions/`, `supplement_k23.json`): lớp kiểm chứng 2 (mạng nơ-ron nhỏ + CMA-ES), $\lambda \in \{0, 3\}$ và các tập trung gian $k \in \{2, 3\}$, sau khi chạy lại `python Results/analyze_results.py --pdf`.
3. **Mục 19 của hướng dẫn (dùng GenAI):** công cụ AI chỉ được dùng để sửa chính tả, ngữ pháp và trau chuốt câu do nhóm tự viết; nhóm cần đọc duyệt toàn bộ nội dung trước khi nộp.
