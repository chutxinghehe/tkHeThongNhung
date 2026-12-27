"""Audit actual artifacts, preserve originals, generate status, planning and ZIP."""
from pathlib import Path
import sys,json,hashlib,struct,subprocess,zipfile,shutil
import xml.etree.ElementTree as ET
from board_evidence import load_board_evidence
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts/pydeps'))
import openpyxl
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.worksheet.table import Table,TableStyleInfo
subprocess.run([sys.executable,str(root/'scripts/collect_results.py')],check=True)
subprocess.run([sys.executable,str(root/'scripts/audit_pdf.py')],check=True)
s=json.loads((root/'results/summary.json').read_text())
board=load_board_evidence(root)
for key in ['core_pass','axi_pass','host_pass','ip_bd_pass','hardware_pass','vitis_pass']:assert s[key],key
# A repeated Vivado export can alter only its generation timestamps. Retain the
# exact XSA used to build Vitis after proving all hardware payloads are identical.
built_xsa=root/'vitis/workspace/platform/hw/minmax_system.xsa'
exported_xsa=root/'deliverables/minmax_system.xsa'
assert built_xsa.is_file()
def normalized_json(obj):
 if isinstance(obj,dict):return {k:normalized_json(v) for k,v in obj.items() if k!='generatedTimestamp'}
 if isinstance(obj,list):return [normalized_json(v) for v in obj]
 return obj
with zipfile.ZipFile(built_xsa) as built,zipfile.ZipFile(exported_xsa) as exported:
 assert set(built.namelist())==set(exported.namelist()),'XSA contents differ'
 differences=[]
 for name in built.namelist():
  a,b=built.read(name),exported.read(name)
  if a==b:continue
  differences.append(name)
  if name=='xsa.json':assert normalized_json(json.loads(a))==normalized_json(json.loads(b))
  elif name=='xsa.xml':
   xa,xb=ET.fromstring(a),ET.fromstring(b)
   for tree in [xa,xb]:
    for node in tree.iter('GenAppInfo'):node.attrib.pop('TimeStamp',None)
   assert ET.tostring(xa)==ET.tostring(xb)
  else:raise AssertionError('Hardware payload changed after Vitis build: '+name)
 assert built.read('minmax_system.bit')==(root/'deliverables/minmax_system.bit').read_bytes()
if differences:shutil.copy2(built_xsa,exported_xsa)
assert hashlib.sha256(exported_xsa.read_bytes()).hexdigest()==(root/'vitis/workspace/platform/xsa.sha256').read_text().strip()
(root/'results/xsa_compatibility.json').write_text(json.dumps({'all_hardware_payloads_identical':True,'metadata_entries_with_timestamp_changes':differences,'delivered_xsa':'Exact original XSA consumed by the successful Vitis build'},indent=2),encoding='utf-8')
for item in json.loads((root/'results/original_inputs.json').read_text(encoding='utf-8')):
 assert hashlib.sha256((root/item['path']).read_bytes()).hexdigest()==item['sha256'],'Original modified: '+item['path']
source_matches={}
for p in (root/'rtl').glob('*.v'):
 copies=list((root/'ip/minmax_ip').rglob(p.name));assert len(copies)==1,(p,copies)
 assert p.read_bytes()==copies[0].read_bytes(),'Packaged RTL mismatch '+p.name
 source_matches[str(p.relative_to(root))]=str(copies[0].relative_to(root))
elf=(root/'deliverables/minmax_demo.elf').read_bytes()
assert elf[:4]==b'\x7fELF' and elf[4:6]==bytes([1,1]),'Expected ELF32 little endian'
machine=struct.unpack_from('<H',elf,18)[0];assert machine==189,'Expected MicroBlaze ELF'
assert b'VITIS_PASS' in (root/'results/vitis_build.log').read_bytes()
assert (root/'deliverables/minmax_demo.bit').is_file(),'Missing merged bit'
assert (root/'deliverables/minmax_demo.bit').read_bytes()!=(root/'deliverables/minmax_system.bit').read_bytes(),'ELF merge unchanged'
audit={'original_pdfs_unchanged':True,'packaged_sources_match':source_matches,'elf_class':'ELF32','elf_endianness':'little','elf_machine':machine,'merged_bit_different':True,'hardware_connected_during_test':bool(board),'programming_script_executed':bool(board),'board_evidence':'results/board/evidence.json' if board else None,'board_assertions':board['assertions_total'] if board else 0}
(root/'results/artifact_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')

wb=openpyxl.Workbook();ws=wb.active;ws.title='Phan cong thuc te'
ws.append(['Công việc','Phụ trách','Ngày bắt đầu thực tế','Ngày hoàn tất','Trạng thái','Minh chứng / ghi chú'])
tasks=[('Đọc yêu cầu và mẫu','results/original_inputs.json'),('Thiết kế RTL và register map','rtl/; REGISTER_MAP.md'),('Core/AXI simulation','results/sim_core/; results/sim_axi/'),('Host C tests','results/software_tests.log'),('Đóng gói IP và BD','ip/minmax_ip/; results/hardware.log'),('Synthesis, route, DRC, timing','results/*.rpt'),('Bitstream, XSA','deliverables/'),('Vitis platform/app/ELF','results/vitis_build.log'),('Báo cáo LaTeX/PDF','report/main.tex; report/main.pdf'),('Hướng dẫn demo và bảo vệ','TEST_ON_BOARD.md; STUDY_GUIDE.md')]
for task,evidence in tasks:ws.append([task,'Khương Xuân Tuân (chủ đồ án), công cụ tự động hỗ trợ','12/12/2026','12/12/2026','HOÀN THÀNH OFFLINE',evidence])
if board:
 ws.append(['Kiểm thử kit, lưu transcript/ảnh','Công cụ tự động trên kit sinh viên kết nối','12/12/2026','12/12/2026',str(board['assertions_total'])+'/'+str(board['assertions_total'])+' PASS','results/board/evidence.json; results/board_results.md'])
else:ws.append(['Kiểm thử kit, lưu transcript/ảnh','Sinh viên','CHƯA THỰC HIỆN','','CHỜ KẾT NỐI KIT','results/BOARD_RESULTS_TEMPLATE.md'])
ws.append(['Xác nhận môn học và giảng viên','Sinh viên','CHƯA XÁC NHẬN','','CẦN BỔ SUNG','report/main.tex'])
ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
for c in ws[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='1F4E78')
for row in ws.iter_rows(min_row=2):
 for c in row:c.alignment=Alignment(vertical='top',wrap_text=True)
 ws.row_dimensions[row[0].row].height=42
for k,width in {'A':36,'B':42,'C':25,'D':20,'E':28,'F':58}.items():ws.column_dimensions[k].width=width
notes=wb.create_sheet('Luu y')
for row in [['Bảng ghi nhận đợt thực hiện ngày 12/12/2026.'],['Không tạo lịch sử hoặc tiến độ tuần trước khi không có bằng chứng.'],['Họ tên/MSSV/lớp theo workbook gốc: Khương Xuân Tuân / DT070247 / L02.'],['Các bài ILA/VIO/Gray/Barrel Shifter của môn học là đầu việc riêng.'],['Sinh viên rà soát phân công, deadline và yêu cầu báo cáo tuần theo lớp trước khi nộp.']]:notes.append(row)
notes.column_dimensions['A'].width=120
wb.save(root/'PHAN_CONG_CONG_VIEC.xlsx')

pages=json.loads((root/'results/pdf_audit.json').read_text(encoding='utf-8'))['pages']
t=s['timing_ns'];n=s['axi_counts']
scope='Đã hoàn thành phát triển và kiểm thử trên kit thật; báo cáo có minh chứng UART.' if board else 'Đã hoàn thành phần phát triển ngoại tuyến, chưa chạy trên kit.'
board_check=(f"- [x] Kit thật: {board['assertions_total']}/{board['assertions_total']} phép kiểm tra PASS, hai cách nạp (BIT+ELF và bit gộp), 3 ảnh cửa sổ UART, transcript và hash đã xác minh." if board else '- [ ] Chạy kit/JTAG/UART/self-test trên MicroBlaze thật, lưu transcript/ảnh và cập nhật báo cáo.')
status=f'''# Trạng thái thực tế đồ án minmax_ip

Cập nhật 12/12/2026 (Asia/Saigon). **{scope}**

- [x] Đọc workbook đăng ký và toàn bộ hai PDF đầu vào; giữ nguyên bản gốc.
- [x] RTL core và AXI4-Lite, register map/giả định nhất quán.
- [x] Core simulation PASS: 1.405 vector Python, 33 mẫu kiểm tra tràn độ rộng nhỏ, gieo trạng thái biên 64/32 bit.
- [x] AXI simulation PASS: 1.405 vector, {n['reads']} phép đối chiếu đọc, {n['writes']} giao dịch ghi bằng task; thêm 20 giao dịch giữ VALID liên tục.
- [x] Parser/driver host C PASS: 20 ca; 6.168 lần đọc MMIO mock, 2.063 lần ghi, 1.028 snapshot.
- [x] Lưu log, WDB, VCD và hình từ VCD thật.
- [x] Custom IP đóng gói, integrity check PASS; packaged RTL khớp nguồn.
- [x] Block Design validate PASS, map đúng một vùng IP 0x44A00000.
- [x] Synthesis thành công.
- [x] Implementation/route thành công.
- [x] DRC: 0 checks/violations; không hạ severity.
- [x] Timing: WNS={t['WNS']:.3f} ns, WHS={t['WHS']:.3f} ns; TNS/THS=0, không endpoint setup/hold lỗi.
- [x] Bitstream và XSA có bitstream được tạo.
- [x] Vitis 2025.2 platform và ứng dụng standalone build thành công, ELF32 MicroBlaze little endian có thật.
- [x] UpdateMEM ghép ELF vào minmax_demo.bit thành công.
- [x] Báo cáo LaTeX tiếng Việt và PDF {pages} trang đã biên dịch, kiểm tra font/tham chiếu/tràn nội dung tự động và xem ảnh bố cục.
- [x] TEST_ON_BOARD.md, STUDY_GUIDE.md và bảng phân công Excel được tạo.
- [x] Manifest SHA-256 và ZIP bàn giao được tạo từ tệp thật.
{board_check}
- [ ] Xác nhận tên môn học/giảng viên; rà lại thông tin sinh viên trước nộp.

## Số liệu routed

Toàn hệ thống: 1.522 LUT (7,32%), 1.740 register (4,18%), 16 BRAM tile (32%), 0 DSP. Custom IP: 171 LUT, 410 FF, 0 BRAM/DSP; core bên trong: 90 LUT, 163 FF theo hierarchy (không cộng cơ học số LUT cấp con vì có logic dùng chung).

ELF: text 18.748 byte, data 96 byte, bss gồm vùng dành stack/heap 12.644 byte, tổng 31.488 byte trong 64 KiB. Bằng chứng: results/vitis_build.log và minmax_demo.map.

## Giới hạn còn lại

Methodology còn LUTAR-1 trong MDM và TIMING-9; report_cdc chi tiết chỉ có 11 CDC-3 Info với synchronizer. UART/reset là I/O bất đồng bộ có false path, không công bố timing ngoài chip hay công suất đo thật. Có thông báo startup thư mục 'C' ở một số worker Vivado, dù checkpoint/link/route thành công; phân tích ở results/REVIEW.md. Không có critical warning bị che bằng waiver.

Mẫu ban đầu chỉ có PDF nên báo cáo tái dựng phong cách, chưa thể bảo đảm trùng chính xác source template chưa được cung cấp. File mẫu và workbook gốc không bị chỉnh sửa. Các bài thực hành tuần riêng không thuộc chứng nhận hoàn thành minmax.

Chưa chụp ảnh kit vật lý hoặc đọc revision PCB, chưa nhấn nút CK_RST, chưa power-cycle hoặc tự boot từ QSPI. Tràn SUM 64 bit/COUNT 32 bit và stress AXI vẫn là minh chứng mô phỏng. Các ảnh được đưa vào báo cáo là bản xuất trực tiếp từ cửa sổ terminal UART đang kết nối, không phải ảnh desktop hoặc ảnh vật lý của board.

## Việc cần làm khi cắm kit

Đọc TEST_ON_BOARD.md: dùng cáp USB dữ liệu, mở COM thực tế 115200/8N1, chạy XSDB scripts/program_board.tcl để nạp bit+ELF hoặc nạp minmax_demo.bit đã gộp. Gõ clear; add 10; add 20; add 5; add 8; add 30; show; test (mỗi lệnh một dòng). Kỳ vọng 5/30/73/5 và SELFTEST PASS. Lưu log thật vào biên bản, bổ sung thông tin bìa rồi cập nhật báo cáo.
'''
if board:
 status=status.replace('## Việc cần làm khi cắm kit','## Tái hiện demo đã kiểm chứng').replace('Lưu log thật vào biên bản, bổ sung thông tin bìa rồi cập nhật báo cáo.','Báo cáo đã có kết quả thật; chỉ cần bổ sung thông tin môn học/giảng viên trước khi nộp.')
 status+='\n## Kết quả kit và trạng thái hiện tại\n\nUART COM3, 115200/8N1; Digilent Arty serial '+board['jtag_cable_serial']+'. Hai lượt 125/125 PASS, đọc ID 4D4D0100 và xác nhận SUM=8589934590. Kit được để chạy minmax_demo.bit đã gộp, thống kê cuối 5/30/73/5; cổng COM đã được nhả để người dùng mở terminal. Biên bản: results/board_results.md. Lỗi Already stopped của script nạp đã sửa; không cần sửa RTL/firmware.\n'
(root/'STATUS.md').write_text(status,encoding='utf-8')

manifest=[]
for folder in ['deliverables','report','rtl','vitis/src','constraints','tb','ip/minmax_ip','results/board']:
 for p in sorted((root/folder).rglob('*')):
  if not p.is_file() or p.suffix in ['.zip','.log','.aux','.toc','.lot','.lof','.xdv','.bak'] or p.name in ['manifest.json','minmax_submission.zip.sha256']:continue
  manifest.append({'path':p.relative_to(root).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
for p in sorted((root/'scripts').glob('*')):
 if p.is_file():manifest.append({'path':p.relative_to(root).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(root/'deliverables/manifest.json').write_text(json.dumps({'date':'2026-12-12','board_test':s['board_test'],'board_assertions':s.get('board_assertions',0),'files':manifest},indent=2),encoding='utf-8')
archive=root/'deliverables/minmax_submission.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for folder in ['rtl','ip/minmax_ip','constraints','tb','report','results','scripts','deliverables','báo cáo mẫu']:
  for p in sorted((root/folder).rglob('*')):
   if not p.is_file() or p==archive or p.name in ['minmax_submission.zip.sha256','final_audit.log']:continue
   if 'pydeps' in p.parts or '__pycache__' in p.parts or 'xsim.dir' in p.parts or 'pdf_review' in p.parts or 'font-cache' in p.parts or p.suffix in ['.exe','.dcp','.pb','.jou','.vdi','.wdf','.btr','.str','.vds','.lck','.backup']:continue
   if p.suffix in ['.aux','.toc','.lot','.lof','.xdv','.bak']:continue
   z.write(p,p.relative_to(root).as_posix())
 for p in root.glob('*'):
  if p.is_file() and p.suffix in ['.md','.xlsx']:z.write(p,p.name)
 # Include the portable TeX engine used for this build, not the Python packages.
 z.write(root/'scripts/tools/tectonic.exe','scripts/tools/tectonic.exe')
(root/'deliverables/minmax_submission.zip.sha256').write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+'  minmax_submission.zip\n',encoding='ascii')
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None,'ZIP CRC failure'
 assert 'báo cáo mẫu/Bao_cao_SPI_Flash_Tam_thoi.pdf' in z.namelist()
 for item in manifest:
  if item['path'] in z.namelist():assert hashlib.sha256(z.read(item['path'])).hexdigest()==item['sha256'],item['path']
print(f'FINAL_AUDIT_PASS PDF_pages={pages} source_matches={len(source_matches)} archive_bytes={archive.stat().st_size}')
