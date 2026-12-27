# Bộ tính thống kê `minmax_ip` trên Arty A7-35T (MicroBlaze + AXI4-Lite)

- **Custom IP `minmax_ip` (Verilog / AXI4-Lite):** Thiết kế RTL (`minmax_core.v`, `minmax_ip.v`), đóng gói IP, kiểm thử mô phỏng (1.405 mẫu ngẫu nhiên/biên, kiểm tra tràn 64/32 bit, AW/W lệch pha, 16 giá trị `WSTRB`, stall `B`/`R`, địa chỉ lỗi) và triển khai thực tế trên kit Arty A7-35T.
- **Hệ thống nhúng MicroBlaze + UARTLite:** Xây dựng Block Design, firmware C standalone (driver, parser, self-test, terminal UART 115200 8N1) và kiểm chứng trên board thật đạt **250/250 phép kiểm tra PASS** qua hai cách nạp (`BIT + ELF` và bitstream gộp ELF `minmax_demo.bit`).

## Video mô phỏng & báo cáo
- **Video mô phỏng sản phẩm:** [Tkhtn - Google Drive](https://drive.google.com/drive/folders/1rOaNlK_kH2uPziZWUibchQiAJ5XJkDv1)
- **Báo cáo đồ án (PDF):** [`_report/bao_cao_tkHTN.pdf`](_report/bao_cao_tkHTN.pdf)

## Thông số kỹ thuật chính

| Thành phần | Giá trị |
|---|---|
| Kit FPGA | Digilent Arty A7-35T (`xc7a35ticsg324-1L`) |
| CPU & Bộ nhớ | MicroBlaze + BRAM 64 KiB (`0x00000000–0x0000FFFF`) |
| Clock hệ thống | 50 MHz (tạo từ clock 100 MHz trên board qua Clocking Wizard) |
| Giao tiếp IP | AXI4-Lite 32 bit tại `0x44A00000` (cửa sổ 4 KiB) |
| Giao tiếp quan sát | UARTLite 115200 8N1 (`0x40600000–0x4060FFFF`) |
| Chức năng IP | `MIN`/`MAX` 32 bit, `SUM` 64 bit, `COUNT` 32 bit (mẫu `uint32`) |
| Công cụ phát triển | Vivado / Vitis 2025.2 |
| Tài nguyên toàn hệ thống | 1.522 LUT (7,32%), 1.740 FF (4,18%), 16 BRAM (32%), 0 DSP |
| Timing (routed) | `WNS = 10.876 ns`, `WHS = 0.025 ns`, `TNS = THS = 0` |

## Cấu trúc project

```text
.
├── _report/                        # Báo cáo đồ án (PDF & ZIP)
│   ├── bao_cao_work/               # Mã nguồn LaTeX báo cáo (main.tex, bia.tex, chuong*.tex, figures/)
│   ├── bao_cao_tkHTN.pdf           # Báo cáo đồ án đã biên dịch
│   └── baocaotkHTN.zip
├── rtl/                            # Mã nguồn Verilog RTL của custom IP minmax_ip
│   ├── minmax_core.v               # Lõi tính toán MIN/MAX/SUM/COUNT & cờ tràn
│   └── minmax_ip.v                 # Wrapper giao tiếp AXI4-Lite 32 bit
├── ip/minmax_ip/                   # Gói IP Packager (component.xml, HDL, XGUI)
├── constraints/                    # File ràng buộc chân Arty A7-35T (XDC)
├── tb/                             # Testbench SystemVerilog, vectors & host test C
├── vitis/src/                      # Firmware C cho MicroBlaze (driver, parser, main)
├── vivado/minmax_system/           # File project Vivado (.xpr)
├── report/figures/                 # Hình ảnh thực nghiệm, mô phỏng & tổng hợp Vivado
├── REGISTER_MAP.md                 # Tài liệu chi tiết bản đồ thanh ghi AXI4-Lite
├── .gitignore
└── README.md
```

### Các module RTL & firmware chính
- `rtl/minmax_core.v`: Lõi tính thống kê `MIN`/`MAX` (32 bit không dấu), `SUM` (64 bit), `COUNT` (32 bit) kèm cờ `VALID`, `SUM_OVF`, `COUNT_OVF` (sticky đến `CLEAR`/reset).
- `rtl/minmax_ip.v`: Khối bọc giao tiếp AXI4-Lite 32 bit giải mã đầy đủ 12 bit địa chỉ, hỗ trợ `SNAPSHOT` chụp nhất quán, kiểm tra `WSTRB` và trả `SLVERR` cho truy cập không hợp lệ.
- `vitis/src/minmax.c` & `minmax.h`: Driver truy cập thanh ghi `minmax_ip` qua MMIO.
- `vitis/src/parse.c`: Bộ phân tích lệnh người dùng qua UART (`clear`, `add <uint32>`, `show`, `test`).
- `vitis/src/main.c`: Chương trình terminal UART 115200 8N1 và bộ self-test 1.024 mẫu trên MicroBlaze.

## Bản đồ thanh ghi & lệnh điều khiển UART

### Thanh ghi AXI4-Lite (`0x44A00000`)

| Offset | Tên | Quyền | Ý nghĩa |
|---|---|---|---|
| `0x00` | `CTRL` | W / R=0 | bit 0: `CLEAR`, bit 1: `SNAPSHOT` (ghi 1 tạo xung thao tác) |
| `0x04` | `STATUS` | R | Trạng thái trực tiếp: bit 0 `VALID`, bit 1 `SUM_OVF`, bit 2 `COUNT_OVF` |
| `0x08` | `DATA` | W | Ghi một mẫu `uint32` (`WSTRB = 4'b1111`) |
| `0x10` | `MIN` | R | Giá trị `MIN` trong bản chụp (`SNAPSHOT`) |
| `0x14` | `MAX` | R | Giá trị `MAX` trong bản chụp |
| `0x18` | `SUM_LO` | R | `SUM[31:0]` trong bản chụp |
| `0x1C` | `SUM_HI` | R | `SUM[63:32]` trong bản chụp |
| `0x20` | `COUNT` | R | Số lượng mẫu trong bản chụp |
| `0x24` | `SNAP_STATUS` | R | Các cờ trạng thái tại thời điểm chụp |
| `0x28` | `ID_VERSION` | R | `0x4D4D0100` (`MM`, phiên bản 1.0) |

### Lệnh trên terminal UART (115200 8N1)

| Lệnh | Chức năng |
|---|---|
| `clear` | Xóa bộ thống kê và các cờ tràn về `0` |
| `add <n>` | Thêm một mẫu số nguyên không dấu 32 bit vào IP (hỗ trợ thập phân hoặc `0xHEX`) |
| `show` | Chụp `SNAPSHOT` và in `MIN`, `MAX`, `SUM`, `COUNT`, cờ trạng thái |
| `test` | Chạy self-test tự động 1.024 mẫu biên/ngẫu nhiên đối chiếu với phần mềm C |

## Hình ảnh dự án (gợi ý thứ tự xem)

Toàn bộ ảnh nằm trong [`report/figures/`](report/figures/). Dưới đây là các hình ảnh quan trọng nhất sắp theo trình tự từ thiết kế → mô phỏng → tổng hợp → chạy trên board thật:

### 1. Kiến trúc hệ thống (Block Design)
MicroBlaze kết nối `minmax_ip_0` (`0x44A00000`), `axi_uartlite_0` (`0x40600000`), `clk_wiz_0` (50 MHz) và BRAM 64 KiB.

![Block Design hệ thống MicroBlaze và minmax_ip](report/figures/block_design.png)

*(Xem thêm: [`address_editor.png`](report/figures/address_editor.png) — bản đồ địa chỉ trong Vivado; [`ip_pack.png`](report/figures/ip_pack.png) — giao diện đóng gói `minmax_ip`.)*

### 2. Kết quả mô phỏng (XSim)
- **Kiểm tra tràn `SUM`/`COUNT` trên lõi `minmax_core`:** xác nhận cờ tràn `SUM_OVF`, `COUNT_OVF` được bật chính xác tại biên.

![Mô phỏng kiểm tra tràn minmax_core](report/figures/tb_core_overflow_vars.png)

- **Kiểm tra giao tiếp AXI4-Lite (`tb_axi.sv`):** bộ đếm kiểm tra đọc/ghi, `bresp`/`rresp = 0` cho giao dịch hợp lệ.

![Mô phỏng AXI4-Lite](report/figures/tb_axi_variables.png)

### 3. Tổng hợp & Timing sau Implementation (Vivado)
- **Tài nguyên FPGA sử dụng:** 1.522 LUT (7,32%), 1.740 FF (4,18%), 16 BRAM (32%), 1 MMCM.

![Báo cáo sử dụng tài nguyên Vivado](report/figures/vivado_utilization.png)

- **Timing Summary:** `WNS = 10.876 ns`, `WHS = 0.025 ns`, không có endpoint vi phạm setup/hold.

![Báo cáo Timing Summary Vivado](report/figures/vivado_timing.png)

### 4. Thực nghiệm trên kit Arty A7-35T (UART 115200 8N1)
- **Chạy dãy mẫu ví dụ (`10, 20, 5, 8, 30`):** cho kết quả `MIN=5 MAX=30 SUM=73 COUNT=5`.

![Kết quả UART chạy dãy mẫu ví dụ](report/figures/board_example.png)

- **Kiểm tra `SUM` 64 bit và bắt lỗi nhập sai:** cộng hai mẫu `0xFFFFFFFF` ra đúng `8589934590`, từ chối `-1` và `4294967296`.

![Kết quả UART kiểm tra SUM 64 bit](report/figures/board_sum64.png)

- **Self-test tự động trên board:** ba lần chạy liên tiếp lệnh `test` đều đạt `SELFTEST PASS`.

![Kết quả UART self-test](report/figures/board_selftest.png)

## Video mô phỏng & báo cáo
- **Video mô phỏng sản phẩm:** [Tkhtn - Google Drive](https://drive.google.com/drive/folders/1rOaNlK_kH2uPziZWUibchQiAJ5XJkDv1)
- **Báo cáo đồ án (PDF):** [`_report/bao_cao_tkHTN.pdf`](_report/bao_cao_tkHTN.pdf)
