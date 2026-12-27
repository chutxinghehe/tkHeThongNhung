"""Validate physical-board evidence and generate its report section.

Images are unchanged captures of the live Windows Forms serial terminal.
UART RX bytes and actual/expected assertions remain separate evidence files.
"""
from pathlib import Path
import json,hashlib,re,shutil

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load_board_evidence(root):
    p=root/'results/board/evidence.json'
    if not p.exists():return None
    evidence=json.loads(p.read_text(encoding='utf-8'))
    assert evidence['status']=='PASS'
    total=0
    for run in evidence['sessions']:
        report=root/run['results'];metadata=root/run['metadata']
        assert sha(report)==run['results_sha256']
        assert sha(metadata)==run['metadata_sha256']
        r=json.loads(report.read_text(encoding='utf-8'));m=json.loads(metadata.read_text(encoding='utf-8'))
        assert r['status']=='PASS' and not r['failed'] and not r['reader_errors']
        assert r['passed']==r['assertions']==len(r['cases'])
        assert all(case['passed'] and case['actual']==case['expected'] for case in r['cases'])
        for name,digest in m['artifacts'].items():assert sha(root/'deliverables'/name)==digest,('Board-tested artifact changed',name)
        assert sha(root/run['raw_uart'])==run['raw_uart_sha256']
        assert sha(root/run['jtag_log'])==run['jtag_log_sha256']
        raw=(root/run['raw_uart']).read_bytes()
        assert b'MIN=5 MAX=30 SUM=73 COUNT=5' in raw
        assert b'SUM=8589934590' in raw and b'SELFTEST PASS' in raw
        total+=r['passed']
    assert total==evidence['assertions_total']
    for pic in evidence['images']:
        assert sha(root/pic['source'])==pic['sha256']
        assert sha(root/pic['report_copy'])==pic['sha256']
    return evidence

def main():
    root=Path(__file__).resolve().parents[1]
    sessions=[]
    for folder in ['acceptance_retry1','merged_boot']:
        base=root/'results/board'/folder
        r=json.loads((base/'results.json').read_text(encoding='utf-8'))
        m=json.loads((base/'metadata.json').read_text(encoding='utf-8'))
        assert r['status']=='PASS'
        log=(base/'jtag_program.log').read_text(encoding='utf-8',errors='replace')
        method=m.get('program_method','bitstream_and_elf' if 'HARDWARE_IP_ID_READ_BEGIN' in log else 'merged_bitstream')
        entry={'method':method,'started_at':r['started_at'],'finished_at':r['finished_at'],'assertions':r['assertions'],'passed':r['passed']}
        for key,name in [('results','results.json'),('metadata','metadata.json'),('raw_uart','uart_rx.bin'),('jtag_log','jtag_program.log')]:
            p=base/name;entry[key]=p.relative_to(root).as_posix();entry[key+'_sha256']=sha(p)
        sessions.append(entry)
    inventory=(root/'results/board/jtag_inventory.log').read_text(encoding='utf-8',errors='replace')
    cable=re.search(r'jtag_cable_serial (\S+)',inventory).group(1)
    assert 'name xc7a35t' in inventory and 'MicroBlaze #0' in inventory
    images=[]
    for name in ['board_example','board_selftest','board_sum64']:
        p=root/'results/board/screenshots'/(name+'.png')
        target=root/'report/figures'/p.name;shutil.copy2(p,target)
        images.append({'source':p.relative_to(root).as_posix(),'report_copy':target.relative_to(root).as_posix(),'sha256':sha(p),'capture_method':'System.Windows.Forms.Control.DrawToBitmap of live COM3 terminal','rx_log':'results/board/screenshots/live_uart_raw.log','events':'results/board/screenshots/capture_events.jsonl'})
    events=[json.loads(line) for line in (root/'results/board/screenshots/capture_events.jsonl').read_text(encoding='utf-8').splitlines()]
    assert sum(e['kind']=='native_window_screenshot' for e in events)==3
    assert all(e['source']=='System.Windows.Forms.Control.DrawToBitmap' for e in events if e['kind']=='native_window_screenshot')
    for name,token in [('board_example','MIN=5 MAX=30 SUM=73 COUNT=5'),('board_selftest','SELFTEST PASS'),('board_sum64','SUM=8589934590')]:
        assert token in (root/'results/board/screenshots'/(name+'.txt')).read_text(encoding='utf-8-sig')
    e={'status':'PASS','date':'2026-12-12','timezone':'Asia/Saigon','port':'COM3','uart':'115200 8N1, no flow control','part_from_jtag':'xc7a35t','jtag_cable_serial':cable,'pcb_revision':'Not read physically; no physical-board photograph','sessions':sessions,'assertions_total':sum(s['passed'] for s in sessions),'firmware_selftests_in_acceptance_suites':6,'images':images,'limits':['Physical CK_RST button not pressed','No physical power cycle','No QSPI persistent boot test','64-bit SUM and 32-bit COUNT overflow tested in simulation only','Board AXI byte-strobe/backpressure not externally driven by this UART suite','Screenshots capture the software UART window, not a photograph of the kit']}
    (root/'results/board/evidence.json').write_text(json.dumps(e,ensure_ascii=False,indent=2),encoding='utf-8')
    load_board_evidence(root)
    run=json.loads((root/sessions[0]['results']).read_text(encoding='utf-8'))
    selected=['mandatory_example/sample_1','mandatory_example/sample_2','mandatory_example/sample_3','mandatory_example/sample_4','mandatory_example/sample_5','mandatory_example/show','firmware_selftest_1']
    excerpt=''.join(c['response'] for key in selected for c in run['cases'] if c['case']==key)
    (root/'report/board_uart_excerpt.txt').write_text(excerpt,encoding='ascii')
    md=f'''# Biên bản kiểm thử phần cứng minmax_ip

Ngày 12/12/2026, Asia/Saigon. **PASS: {e['assertions_total']}/{e['assertions_total']} phép kiểm tra trên kit thật.**

- JTAG nhận FPGA xc7a35t, Digilent Arty serial `{cable}`.
- UART COM3, 115200 baud, 8N1, không flow control.
- Đọc ID trực tiếp qua JTAG tại 0x44A00028: **0x4D4D0100**.
- Lượt BIT+ELF: {sessions[0]['started_at']} → {sessions[0]['finished_at']}, 125/125 PASS.
- Lượt bitstream đã ghép ELF: {sessions[1]['started_at']} → {sessions[1]['finished_at']}, 125/125 PASS.
- Mỗi lượt chạy ba self-test firmware; mỗi self-test gửi 1.024 mẫu biên/ngẫu nhiên và ví dụ bắt buộc vào IP rồi đối chiếu bằng C.
- SHA-256 artifact đã nạp, từng case actual/expected, raw RX và timestamp: `results/board/evidence.json` và hai thư mục phiên được tham chiếu trong đó.

| Nhóm | Kết quả quan sát thật |
|---|---|
| Khởi động và ID | Banner đúng; không có identity mismatch; JTAG đọc 4D4D0100 |
| 10,20,5,8,30 | MIN=5 MAX=30 SUM=73 COUNT=5 VALID=1 |
| Toàn 0 / bằng nhau | Đúng MIN/MAX/SUM/COUNT sau mỗi mẫu |
| Hai mẫu FFFFFFFF | SUM=8589934590, COUNT=2, không cắt còn 32 bit |
| Tăng / giảm | Đúng từng trạng thái, không bỏ mẫu |
| Random seed 51 | 40 mẫu uint32 đối chiếu Python sau từng lần add |
| Số âm / vượt uint32 / lệnh sai | ERROR, thống kê không đổi |
| Dòng quá dài | Loại toàn dòng, COUNT không đổi |
| Self-test | Ba lần PASS cho mỗi cách nạp; clear sau test |
| Trạng thái bàn giao | Kit chạy bit gộp; cuối suite giữ MIN=5 MAX=30 SUM=73 COUNT=5 |

## Minh chứng hình

Ba ảnh `report/figures/board_example.png`, `board_selftest.png`, `board_sum64.png` được xuất từ chính cửa sổ Windows Forms đang đọc UART thật bằng Control.DrawToBitmap. Không dựng màn hình từ expected hoặc transcript đã lưu. Nội dung RX độc lập lưu trong `results/board/screenshots/live_uart_raw.log`, sự kiện TX/RX/capture lưu JSONL. Hình được giữ nguyên byte khi đưa vào report; không gọi đây là ảnh chụp kit vật lý hoặc ảnh desktop.

## Debug thực tế

Lần nạp đầu dừng ở lệnh stop khi CPU đã ở trạng thái Stopped. Script được sửa để chấp nhận thông báo Already stopped, đồng thời trả mã lỗi khác 0 khi nạp thất bại và yêu cầu marker PROGRAMMED trước chạy test. Log lần lỗi được giữ ở results/board/acceptance/. Sau sửa, JTAG đọc đúng ID, tải ELF và cả hai suite PASS; không cần sửa RTL hoặc firmware.

Thử chụp bằng PrintWindow không cập nhật hết nội dung TextBox; CopyFromScreen lấy cửa sổ IDE đang ở desktop. Các ảnh đó không đưa vào báo cáo. Phương thức cuối dùng DrawToBitmap của cửa sổ UART sống, đã xem ảnh và đối chiếu với raw RX.

## Giới hạn còn lại

Chưa đọc revision PCB hoặc chụp ảnh kit vật lý. Không nhấn nút CK_RST, không ngắt/cấp lại nguồn, không lập trình QSPI; thử bit gộp là khởi động sau cấu hình JTAG, không phải xác nhận tự boot sau power-cycle. Tràn SUM 64 bit/COUNT 32 bit và stress AXI strobe/backpressure được chứng minh ở mô phỏng, không gán chúng thành ca board đã đo. Tên môn học/giảng viên vẫn cần người dùng xác nhận.
'''
    (root/'results/board_results.md').write_text(md,encoding='utf-8')
    tex=r'''\subsection{Thiết lập thực nghiệm và chuỗi bằng chứng}
Kiểm thử thực hiện ngày 12/12/2026 trên kit kết nối thực tế. JTAG nhận FPGA \texttt{xc7a35t}, cable Digilent Arty serial \texttt{210319A27924A}; UART là COM3, 115200 baud, 8N1, không flow control. Revision in trên PCB chưa được đọc trực tiếp và chưa có ảnh kit vật lý. Địa chỉ \texttt{0x44A00028} đọc qua JTAG trả \texttt{0x4D4D0100}, khớp ID của IP.

Công cụ mở UART trước khi nạp để thu banner. Hai phương pháp được thực hiện độc lập: nạp \texttt{minmax\_system.bit} rồi tải \texttt{minmax\_demo.elf}; và nạp duy nhất \texttt{minmax\_demo.bit} có ELF khởi tạo trong BRAM. Cả hai đều nhận banner và chạy bộ kiểm tra UART. Mỗi phiên lưu metadata, SHA-256 của artifact được nạp, raw RX dạng binary, transcript và sự kiện TX/RX có timestamp. Không dùng kết quả host mock thay cho các kết quả này.

\begin{table}[htbp]\centering\caption{Kết quả kiểm thử thật theo phương pháp nạp}
\begin{tabularx}{\linewidth}{Ylll}\toprule
Phương pháp & Giờ bắt đầu & Giờ kết thúc & Kết quả \\\midrule
BIT và ELF riêng & 12:34:47 & 12:34:59 & 125/125 PASS \\
Bitstream ghép ELF & 12:37:44 & 12:37:53 & 125/125 PASS \\\bottomrule
\end{tabularx}\end{table}

Tổng cộng 250 phép kiểm tra được đối chiếu tự động bằng Python trên phản hồi UART của MicroBlaze thật. Mỗi phiên gồm ba lần gọi self-test firmware; mỗi self-test kiểm tra ví dụ bắt buộc và 1.024 mẫu biên/ngẫu nhiên. Các phép kiểm tra được đếm là assertion của harness, không phải 250 bộ dữ liệu độc lập hoặc phép đo thông lượng.

\subsection{Kết quả chức năng quan sát được}
\begin{table}[htbp]\centering\caption{Các nhóm kiểm thử trên kit}
\begin{tabularx}{\linewidth}{lYl}\toprule
Nhóm & Quan sát thực tế & Kết quả \\\midrule
Khởi động & Banner đúng, ID 4D4D0100, không identity mismatch & PASS \\
Ví dụ bắt buộc & 10,20,5,8,30 cho 5/30/73/5 & PASS \\
Rỗng, 0, bằng nhau & Clear đúng, VALID và COUNT nhất quán & PASS \\
Giá trị uint32 lớn & Hai FFFFFFFF cho SUM=8589934590, COUNT=2 & PASS \\
Tăng, giảm & Đối chiếu sau từng mẫu trong chuỗi 10 số & PASS \\
Ngẫu nhiên & 40 mẫu uint32 seed 51, tham chiếu Python & PASS \\
Đầu vào không hợp lệ & Số âm, vượt miền, ký tự dư, lệnh sai không đổi thống kê & PASS \\
Dòng quá dài & Loại toàn dòng và giữ COUNT & PASS \\
Self-test & Ba lần PASS mỗi phương pháp nạp; trạng thái rỗng sau test & PASS \\\bottomrule
\end{tabularx}\end{table}

\begin{figure}[htbp]\centering\includegraphics[width=\linewidth]{figures/board_example.png}
\caption{Cửa sổ terminal UART đang kết nối COM3: ví dụ bắt buộc trên kit thật. Ảnh xuất trực tiếp bằng Control.DrawToBitmap.}\label{fig:boardexample}\end{figure}

Hình~\ref{fig:boardexample} cho thấy cập nhật sau từng lần ghi: MIN hạ khi nhận 5, MAX tăng khi nhận 30 và kết quả cuối là MIN=5, MAX=30, SUM=73, COUNT=5. Nội dung TextBox đến từ các byte thực nhận qua UART; không lấy giá trị expected để dựng màn hình. Tệp raw RX và sự kiện capture giữ độc lập để đối chiếu nguồn ảnh.

\begin{figure}[htbp]\centering\includegraphics[width=\linewidth]{figures/board_selftest.png}
\caption{Ba lượt SELFTEST PASS trên MicroBlaze; show xác nhận IP được clear sau mỗi test.}\label{fig:boardselftest}\end{figure}

\begin{figure}[htbp]\centering\includegraphics[width=\linewidth]{figures/board_sum64.png}
\caption{SUM=8589934590 sau hai mẫu FFFFFFFF và từ chối số âm/số vượt uint32.}\label{fig:boardsum64}\end{figure}

Hình~\ref{fig:boardsum64} kiểm chứng đường đọc và in SUM vượt miền 32 bit. Đây là carry từ nửa thấp sang nửa cao của SUM 64 bit, chưa phải tràn toàn bộ 64 bit. Sau hai lệnh sai, show vẫn trả COUNT=2 và SUM cũ, xác nhận lỗi parser không gửi thêm mẫu vào IP.

\subsection{Trích transcript thật và tệp tái kiểm chứng}
\lstinputlisting[caption={Trích nguyên phản hồi UART từ các ca ví dụ và self-test}]{board_uart_excerpt.txt}
Tệp \file{results/board/evidence.json} liên kết hai phiên đạt với hash của bitstream/ELF, kết quả từng case và hash ảnh. Transcript đầy đủ nằm trong các thư mục \file{results/board/acceptance_retry1/} và \file{results/board/merged_boot/}; biên bản đọc nhanh ở \file{results/board_results.md}. Ba ảnh là bản xuất cửa sổ ứng dụng nối tiếp đang hoạt động, không phải ảnh desktop hoặc ảnh kit vật lý.

\subsection{Lỗi phát hiện, cách sửa và giới hạn}
Lần nạp đầu gặp thông báo Already stopped khi script gửi stop đến CPU vốn đã dừng. Script được sửa để chấp nhận riêng trạng thái này, giữ các lỗi khác và trả exit code thất bại khi nạp lỗi. Harness yêu cầu marker PROGRAMMED trước khi kiểm tra banner. Sau sửa, cả hai phương pháp nạp đều đạt; không thay đổi RTL hoặc mã C.

Không thực hiện ngắt nguồn, nhấn nút reset vật lý hoặc ghi bộ nhớ QSPI. Bản bit gộp đã được xác nhận khởi động sau cấu hình JTAG; chưa xác nhận tự boot sau power-cycle. Kiểm thử tràn SUM 64 bit, COUNT 32 bit và stress AXI strobe/backpressure vẫn là bằng chứng mô phỏng. Không đo baud bằng thiết bị ngoài, công suất hoặc nhiệt độ. Tên môn học và giảng viên trên bìa còn cần xác nhận.
'''
    (root/'report/board_results.tex').write_text(tex,encoding='utf-8')
    print('BOARD_EVIDENCE_VERIFIED assertions='+str(e['assertions_total'])+' screenshots='+str(len(images)))
if __name__=='__main__':main()
