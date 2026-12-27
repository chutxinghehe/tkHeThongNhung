# Register map minmax_ip 1.0

AXI4-Lite 32 bit, clock 50 MHz; reset đồng bộ active-low. Base: `0x44A00000`, cửa sổ 4 KiB. Offset là byte, truy cập căn hàng 4 byte. Toàn bộ 12 bit địa chỉ được giải mã, không tạo alias trong cửa sổ này.

| Offset | Tên | Quyền | Ý nghĩa |
|---|---|---|---|
| 0x00 | CTRL | W / R=0 | bit 0 CLEAR, bit 1 SNAPSHOT; ghi 1 tạo thao tác, không lưu bit |
| 0x04 | STATUS | R | Trạng thái **live**: bit 0 VALID, bit 1 SUM_OVF, bit 2 COUNT_OVF |
| 0x08 | DATA | W | Ghi một mẫu không dấu 32 bit |
| 0x10 | MIN | R | MIN trong bản chụp |
| 0x14 | MAX | R | MAX trong bản chụp |
| 0x18 | SUM_LO | R | SUM[31:0] trong bản chụp |
| 0x1C | SUM_HI | R | SUM[63:32] trong bản chụp |
| 0x20 | COUNT | R | COUNT trong bản chụp |
| 0x24 | SNAP_STATUS | R | Các cờ trạng thái tại thời điểm chụp |
| 0x28 | ID_VERSION | R | `0x4D4D0100` (MM, phiên bản 1.0) |

Sau reset/CLEAR: tất cả kết quả và cờ bằng 0. VALID=0 nghĩa là chưa có mẫu; MIN=MAX=0 lúc này chỉ là giá trị quy ước. VALID=1 vẫn có ý nghĩa khi COUNT quay về 0 do tràn.

**Ghi DATA:** WSTRB=1111 chấp nhận đúng một mẫu khi cả AW và W đã handshake. WSTRB=0000 trả OKAY và không làm gì. Các mask còn lại trả SLVERR và không cập nhật. Không ghép các lần ghi byte thành mẫu. Ghi CTRL chỉ xét byte 0 khi WSTRB[0]=1; các bit dự trữ bỏ qua. CLEAR ưu tiên SNAPSHOT nếu đồng thời ghi cả hai bit.

Đọc DATA, offset dự trữ/không căn hàng, ghi thanh ghi chỉ đọc: SLVERR (`2'b10`), RDATA=0 khi đọc lỗi. Giao dịch hợp lệ trả OKAY (`2'b00`). IP bỏ qua AWPROT/ARPROT, không có burst hay ID. Mỗi kênh chỉ có một giao dịch đang chờ; READY có thể hạ để điều tiết.

**Đọc nhất quán:** ghi `CTRL=2`, đợi giao dịch ghi hoàn thành rồi đọc MIN/MAX/SUM_LO/SUM_HI/COUNT/SNAP_STATUS. Toàn bộ bản chụp giữ nguyên dù DATA tiếp tục được ghi. CLEAR hoặc SNAPSHOT mới thay bản chụp. Một chủ phần mềm sở hữu thao tác chụp/đọc; nếu thêm ISR/CPU khác thì phải dùng khóa. Đọc và ghi cùng cạnh clock trả dữ liệu đọc từ trạng thái trước cạnh đó, do phép gán nonblocking.

**Tràn:** SUM cộng modulo 2^64, COUNT tăng modulo 2^32. Cờ tràn sticky đến CLEAR/reset. MIN/MAX vẫn theo toàn bộ dòng kể từ CLEAR, không tái khởi tạo khi COUNT tràn. SUM sau tràn không còn là tổng chính xác; phần mềm phải xét SUM_OVF.

BRAM MicroBlaze: `0x00000000..0x0000FFFF` (64 KiB, instruction và data cùng bộ nhớ); UARTLite: `0x40600000..0x4060FFFF`. Đối chiếu địa chỉ thực tế tại `results/address_map.txt`.
