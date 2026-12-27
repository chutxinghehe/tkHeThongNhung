# Tổng hợp chỉnh sửa báo cáo và danh mục ảnh thực tế còn thiếu

## 1. Các tệp đầu ra
- **Báo cáo PDF hoàn chỉnh:** `report/report_ttcs2_full.pdf`
- **Mã nguồn LaTeX đã chỉnh sửa:** `report/report_ttcs2_full.tex`
- **Bản gốc giữ lại để đối chiếu:** `report/report_ttcs2_full_original.tex`, `report/report_ttcs2_full_original.pdf`
- **Thư mục hình ảnh và sơ đồ mới:** `report/figures_v2/` (sinh từ dữ liệu gốc bằng `scripts/make_report_v2_figures.py`)

## 2. Tóm tắt các nội dung đã chỉnh sửa

### Nội dung và văn phong
- Giữ nguyên hoàn toàn trang bìa, thông tin sinh viên (`Khương Xuân Tuân / DT070247 / L02`), giảng viên (`Ths. Nguyễn Thanh Ngọc`), tên đề tài và template *Báo cáo Thực tập cơ sở 2*.
- Viết lại toàn bộ nội dung theo văn phong học thuật khách quan của báo cáo đồ án cuối kỳ đại học: loại bỏ ngôi thứ nhất, loại bỏ văn phong README/nhật ký phát triển, giảm gạch đầu dòng vụn, bổ sung phần **Mở đầu** chuẩn mực và đoạn **Nhận xét chương** ở cuối Chương I–IV.
- Chuẩn hóa thuật ngữ tiếng Việt kèm tiếng Anh trong lần xuất hiện đầu tiên (*xung nhịp*, *tín hiệu đặt lại*, *thanh ghi*, *tràn số*, *cơ chế bắt tay*, *dạng sóng tín hiệu*, *môi trường kiểm thử mô phỏng*, *cơ chế chụp trạng thái dữ liệu*, *thanh ghi dữ liệu hiện thời*, *thông số thời gian*, *gỡ lỗi*).
- Bổ sung phân tích kỹ thuật chiều sâu cho các câu hỏi phản biện: lý do chọn dữ liệu 32 bit / tổng 64 bit, xử lý mẫu đầu tiên bằng cờ `valid` độc lập với `count_value`, thứ tự ưu tiên `CLEAR > SNAPSHOT` và `CLEAR > SAMPLE`, hiện tượng đọc rách 64 bit và cách `snapshot` khắc phục, xử lý lệch pha `AW`/`W` và chống tăng lặp mẫu khi trì hoãn kênh `B`.
- Tổ chức Chương III theo từng trường hợp kiểm thử rõ ràng (Mục đích, Điều kiện ban đầu/đầu vào, Kết quả mong đợi/thực tế, Dạng sóng, Phân tích).
- Tổ chức Chương IV theo hướng báo cáo thực nghiệm: đối chiếu số liệu trực tiếp với `results/utilization.rpt`, `utilization_hierarchical.rpt`, `timing.rpt`, `drc.rpt`, `cdc.rpt`, `board_results.md`; phân biệt rõ tài nguyên IP (171 LUT, 410 FF) và toàn hệ thống (1.522 LUT, 1.740 FF), WNS 50 MHz (+11,233 ns) và WNS toàn thiết kế (+10,876 ns tại MDM UPDATE), WHS (+0,025 ns giữa `max_value_reg[22]` và `snap_max_reg[22]`), kiểm thử mô phỏng vs thực nghiệm, host mock vs FPGA, thông lượng đỉnh lý thuyết vs UART.
- Chuyển toàn bộ câu lệnh PowerShell, ràng buộc XDC và mã nguồn đầy đủ xuống Phụ lục A–D; sửa lỗi hiển thị ký tự tiếng Việt trong khối lệnh PowerShell ở Phụ lục D.

### Hình ảnh và sơ đồ (26 hình được rà soát trực quan từng trang)
- **Bổ sung và vẽ lại bằng TikZ vector thống nhất (13 sơ đồ):** kiến trúc cơ bản FPGA Artix-7, 5 kênh AXI4-Lite, giản đồ thời gian ghi AXI4-Lite (sửa chồng chữ), giản đồ thời gian đọc AXI4-Lite, khung truyền UART 8N1, sơ đồ khối tổng thể hệ thống (sửa triệt để lỗi chồng lấn giữa BRAM và `minmax_ip_0` ở bản gốc và tách máy tính ra ngoài khung FPGA), luồng dữ liệu hai chiều PC $\leftrightarrow$ IP, mạch dữ liệu nội bộ `minmax_core`, lưu đồ thuật toán cập nhật và mẫu đầu tiên, sơ đồ cơ chế `live`/`snapshot` (vẽ lại thoáng hơn), lưu đồ chương trình MicroBlaze, sơ đồ kết nối thực nghiệm PC--kit và sơ đồ quy trình RTL $\rightarrow$ bitstream.
- **Tạo mới 7 hình dạng sóng độ phân giải cao từ tệp VCD XSim gốc (`results/sim_core/simulation.vcd`, `results/sim_axi/simulation.vcd`):** thay thế các ảnh chụp màn hình Vivado chữ nhỏ/trùng lặp (loại bỏ Hình 5 biến `j` thừa của bản gốc); hiển thị rõ mốc `j=16` (`count_overflow`) và `j=17` (`sum_overflow`) trên lõi rút gọn, cả hai trường hợp `AW` trước `W` và `W` trước `AW`, chống đọc rách 64 bit, phản hồi `SLVERR` và ghi liên tiếp `VALID=1`.
- **Tạo mới 2 biểu đồ kỹ thuật từ báo cáo Vivado thật:** biểu đồ tài nguyên (`chart_utilization.png`) và biểu đồ phân tích Setup/Hold theo miền xung nhịp (`chart_timing.png`).
- **Cắt gọn khoảng trống đen trên 3 ảnh UART thật (`board_*_crop.png`):** giữ nguyên 100% nội dung ký tự thực nghiệm, tăng kích thước chữ hiển thị gấp ~1,6–2,2 lần khi in trên khổ A4; loại bỏ trích dẫn terminal lặp lại dưới dạng mã nguồn.

## 3. Danh sách ảnh thực tế hoặc dữ liệu còn thiếu cần người thực hiện dự án bổ sung (nếu muốn hoàn thiện thêm)
1. **Ảnh chụp bo mạch Digilent Arty A7-35T thật** đang kết nối cáp micro-USB và cấp nguồn khi chạy thực nghiệm (chưa có trong kho dự án).
2. **Ảnh xuất trực tiếp sơ đồ Block Design từ giao diện Vivado** (`system.bd`) để đặt đối chiếu bên cạnh sơ đồ kiến trúc tự vẽ.
3. **Ảnh chụp bảng tổng hợp Utilization / Timing từ giao diện Vivado GUI** (hiện báo cáo sử dụng biểu đồ dựng trực tiếp từ số liệu trong `results/utilization.rpt` và `results/timing.rpt`).
4. **Dữ liệu đo thực nghiệm bổ sung (nếu triển khai tiếp):** kết quả thử nghiệm nút đặt lại vật lý `CK_RST`, thử nghiệm ngắt/cấp lại nguồn (power-cycle) sau khi nạp QSPI Flash, phép đo công suất tiêu thụ thực tế và phép đo so sánh thời gian xử lý giữa MicroBlaze thuần phần mềm với `minmax_ip`.
