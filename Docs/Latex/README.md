# Tài liệu Báo cáo Đồ án Chuyên ngành (LaTeX)

> **Trạng thái phiên bản:** **Bản nháp báo cáo đầu tiên (First Draft / Draft v1)** — Đã hoàn thiện khung cấu trúc 6 chương + Phụ lục bám sát 100% hệ thống `Resolution` và mã nguồn hiện thực; đang chờ bổ sung thông tin hành chính trang bìa và điền số liệu thực nghiệm sau khi chạy trên máy chủ Ubuntu (`Results/vidur/`).

Thư mục `Docs/Latex/` chứa toàn bộ mã nguồn LaTeX của báo cáo **Đồ án Chuyên ngành (ĐACN)** cho đề tài:
> *"Nghiên cứu và phát triển giải thuật lập lịch dựa trên đặc điểm thực thi của workflow AI agent trên hạ tầng tính toán hiệu năng cao"*

Toàn bộ nội dung, công thức toán học, sơ đồ kiến trúc và danh mục trích dẫn được tổng hợp trung thực 100% từ hệ thống tài liệu thiết kế và kiểm chứng tại `Docs/` (tuân thủ nghiêm ngặt `.agent/rules/CONTRACT.md` và `.agent/rules/PLAN.md`, không tự ý suy diễn số liệu thực nghiệm chưa chạy).

---

## 1. Cấu trúc Thư mục

```text
Docs/Latex/
├── main.tex                              # Tệp điều phối chính (khai báo gói lệnh và ghép các chương)
├── references.bib                        # Cơ sở dữ liệu BibTeX gồm 24 tài liệu đã kiểm chứng trực tiếp
├── README.md                             # Hướng dẫn cấu trúc và cách biên dịch thủ công (tệp này)
└── chapters/
    ├── frontmatter.tex                   # Trang bìa, Tóm tắt (VN/EN), Bảng ký hiệu & thuật ngữ, Mục lục
    ├── chapter1_introduction.tex         # Chương 1: Tổng quan đề tài
    ├── chapter2_related_work.tex         # Chương 2: Cơ sở lý thuyết và khảo sát các công trình liên quan
    ├── chapter3_methodology.tex          # Chương 3: Mô hình hóa trạng thái và giải thuật lập lịch thích nghi
    ├── chapter4_dataset_simulator.tex    # Chương 4: Thiết kế bộ dữ liệu chuẩn hóa và hạ tầng mô phỏng HPC
    ├── chapter5_evaluation.tex           # Chương 5: Thiết lập thực nghiệm, giao thức đánh giá và khung kết quả
    ├── chapter6_conclusion.tex           # Chương 6: Kết luận, giới hạn nghiên cứu (L1-L5) và hướng ĐATN
    └── appendix.tex                      # Phụ lục: Bảng chốt quyết định, lược đồ WorkflowIR và lệnh tái lập
```

---

## 2. Hướng dẫn Biên dịch Thủ công sang PDF (Không hộp đen)

Theo quy định tại `.agent/rules/CONTRACT.md`, quá trình biên dịch PDF không chạy ngầm tự động để bạn hoàn toàn chủ động kiểm soát trên môi trường mong muốn:

### Cách 1: Biên dịch trên Overleaf (Khuyên dùng, không cần cài đặt phần mềm)
1. Nén toàn bộ nội bộ thư mục `Docs/Latex/` (gồm `main.tex`, `references.bib` và thư mục `chapters/`) thành một tệp `.zip`.
2. Trên [Overleaf](https://www.overleaf.com/), chọn **New Project** $\rightarrow$ **Upload Project** và tải tệp `.zip` lên.
3. Trong mục **Menu** góc trái trên của Overleaf:
   - Đặt **Compiler**: `pdfLaTeX`
   - Đặt **Main document**: `main.tex`
4. Nhấn **Recompile** để xuất tệp PDF hoàn chỉnh.

### Cách 2: Biên dịch cục bộ trên máy cá nhân (TeX Live trên Ubuntu hoặc MiKTeX trên Windows)
Mở terminal hoặc PowerShell, di chuyển vào thư mục `Docs/Latex/` và chạy tuần tự 4 lệnh chuẩn của chuỗi `pdflatex + bibtex` (để cập nhật đầy đủ cả trích dẫn tài liệu tham khảo lẫn mục lục):

```bash
cd Docs/Latex
pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

*(Lưu ý trên Ubuntu: nếu hệ thống chưa có gói tiếng Việt `T5`, cài đặt trước bằng lệnh `sudo apt install texlive-lang-other texlive-latex-extra texlive-science`.)*

---

## 3. Các Trường Chờ Điền sau khi Chạy Thực nghiệm trên Máy Ubuntu

1. **Thông tin hành chính trên trang bìa (`chapters/frontmatter.tex`):** Điền mã số sinh viên (`MSSV`) và họ tên Giảng viên hướng dẫn vào các vị trí đánh dấu `[Chờ bổ sung]`.
2. **Số liệu hệ số hiệu chuẩn bậc 2 và kết quả mô phỏng (`chapters/chapter5_evaluation.tex` và `chapters/appendix.tex`):** Sau khi chạy xong `Dataset/build_dataset.py` và `Simulator/run_vidur_experiments.py` trên máy chủ Ubuntu (`Ryzen 7 9800X3D`), điền các con số trích xuất trực tiếp từ `Dataset/processed/simulator_params.json`, `Dataset/processed/dataset_manifest.json` và `Results/vidur/` vào các bảng mẫu đã dựng sẵn tại Chương 5.
