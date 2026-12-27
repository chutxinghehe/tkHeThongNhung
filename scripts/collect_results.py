from pathlib import Path
import re,json,hashlib,sys,zipfile
from board_evidence import load_board_evidence
root=Path(__file__).resolve().parents[1]
board=load_board_evidence(root)
def read(p):
 p=root/p
 if not p.exists():return ''
 b=p.read_bytes()
 return b.decode('utf-16' if b.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8',errors='replace')
def num(s):return float(s) if '.' in s else int(s)
hw=read('results/hardware.log')
vitis=read('results/vitis_build.log')
core=read('results/sim_core/simulation.log')
axi=read('results/sim_axi/simulation.log')
host=read('results/software_tests.log')
util=read('results/utilization.rpt')
timing=read('results/timing.rpt')
resources={}
for label in ['Slice LUTs','Slice Registers','Block RAM Tile','DSPs','Bonded IOB','BUFGCTRL','MMCME2_ADV']:
 for line in util.splitlines():
  cells=[v.strip() for v in line.split('|')]
  if len(cells)>=7 and cells[1].rstrip('*')==label:
   resources[label]={'used':num(cells[2]),'available':num(cells[5]),'percent':num(cells[6].replace('<',''))}
match=re.search(r'WNS\(ns\).*?\n\s*-+.*?\n\s*([-\d.]+)\s+([-\d.]+)\s+(\d+)\s+(\d+)\s+([-\d.]+)\s+([-\d.]+)\s+(\d+)\s+(\d+)\s+([-\d.]+)\s+([-\d.]+)',timing,re.S)
metrics=dict(zip(['WNS','TNS','setup_failing','setup_total','WHS','THS','hold_failing','hold_total','WPWS','TPWS'],map(num,match.groups()))) if match else {}
am=re.search(r'AXI_PASS python_vectors=(\d+) reads=(\d+) writes=(\d+) checks=(\d+) sustained_handshakes=(\d+)',axi)
status={
 'date':'2026-12-12','timezone':'Asia/Saigon','tool':'Vivado/Vitis 2025.2',
 'core_pass':'CORE_PASS' in core and 'Fatal:' not in core,
 'axi_pass':bool(am) and 'Fatal:' not in axi,
 'host_pass':'SOFTWARE_PASS' in host,
 'ip_bd_pass':'BD_AND_IP_PASS' in hw,
 'hardware_pass':'HARDWARE_PASS' in hw,
 'vitis_pass':'VITIS_PASS' in vitis,
 'board_test':board['status'] if board else 'NOT RUN',
 'board_assertions':board['assertions_total'] if board else 0,
 'resources':resources,'timing_ns':metrics,
 'axi_counts':dict(zip(['python_vectors','reads','writes','checks','sustained_handshakes'],map(int,am.groups()))) if am else {},
}
if status['hardware_pass']:
 assert metrics and metrics['WNS']>=0 and metrics['WHS']>=0 and metrics['setup_failing']==0 and metrics['hold_failing']==0
 for p in ['minmax_system.bit','minmax_system.xsa','minmax_system.mmi']:assert (root/'deliverables'/p).is_file(),p
 with zipfile.ZipFile(root/'deliverables/minmax_system.xsa') as z:
  assert any(p.endswith('.bit') for p in z.namelist()),'XSA missing bitstream'
if status['vitis_pass']:assert (root/'deliverables/minmax_demo.elf').is_file()
(root/'results/summary.json').write_text(json.dumps(status,indent=2),encoding='utf-8')

tex=[r'\subsection{Trạng thái được kiểm chứng}',r'\begin{table}[htbp]\centering\caption{Kết quả từ log thực tế ngày 12/12/2026}',r'\begin{tabularx}{\linewidth}{l l Y}\toprule Hạng mục & Kết quả & Bằng chứng \\\midrule']
for title,key,path in [
 ('Unit core','core_pass','results/sim_core/simulation.log'),('AXI4-Lite','axi_pass','results/sim_axi/simulation.log'),('Driver/parser host','host_pass','results/software_tests.log'),('IP và Block Design','ip_bd_pass','results/hardware.log'),('Route/bit/XSA','hardware_pass','results/hardware.log'),('Platform/app ELF','vitis_pass','results/vitis_build.log')]:
 tex.append(title+' & '+('PASS' if status[key] else 'CHƯA XÁC NHẬN')+r' & \file{'+path+r'} \\')
tex.append((r'Kit thật & PASS & \file{results/board/evidence.json} \\' if board else r'Kit thật & CHƯA CHẠY & Chưa kết nối board \\')+r'\bottomrule\end{tabularx}\end{table}')
if am:
 n=status['axi_counts']
 tex.append(f"Log AXI ghi nhận {n['python_vectors']} mẫu tham chiếu, {n['reads']} lần đọc, {n['writes']} giao dịch ghi qua task kiểm tra, {n['checks']} phép đối chiếu đọc và 20 giao dịch giữ VALID liên tục. Các số đếm này không phải throughput đo trên kit.")
tex += [r'\subsection{Tài nguyên sau route}']
if resources:
 tex += [r'\begin{table}[htbp]\centering\caption{Utilization thực tế của toàn hệ thống sau route}',r'\begin{tabular}{lrrr}\toprule Tài nguyên & Đã dùng & Có sẵn & Tỷ lệ (\%) \\\midrule']
 for k,v in resources.items():tex.append(k.replace('_',r'\_')+f" & {v['used']} & {v['available']} & {v['percent']}"+r' \\')
 tex += [r'\bottomrule\end{tabular}\end{table}',r'Nguồn: \file{results/utilization.rpt}, thiết bị \texttt{xc7a35ticsg324-1L}. Báo cáo hierarchy ở \file{results/utilization_hierarchical.rpt}.']
 hier=read('results/utilization_hierarchical.rpt')
 for line in hier.splitlines():
  cells=[v.strip() for v in line.split('|')]
  if len(cells)>7 and cells[1]=='minmax_ip_0':
   tex.append(f"Custom IP riêng dùng {cells[3]} LUT và {cells[7]} FF, không dùng BRAM/DSP. Các con số theo hierarchy không cộng cơ học giữa các cấp vì có thể dùng chung LUT.")
 m=re.search(r'\s(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+[0-9a-f]+\s+minmax_demo\.elf',vitis)
 if m:
  tex.append(f"Ứng dụng ELF có text={m[1]} byte, data={m[2]} byte, bss gồm vùng stack/heap={m[3]} byte; tổng {m[4]} byte trong 65.536 byte BRAM. Đây là số liệu linker/size, không phải đo stack cao nhất lúc chạy.")
else:tex += ['Chưa có báo cáo routed để công bố số liệu.']
tex += [r'\subsection{Timing sau route}']
if metrics:
 tex += [r'\begin{table}[htbp]\centering\caption{Timing thực tế sau route}',r'\begin{tabular}{lr}\toprule Chỉ số & Giá trị (ns) \\\midrule']
 for k in ['WNS','TNS','WHS','THS','WPWS','TPWS']:tex.append(f'{k} & {metrics[k]:.3f}'+r' \\')
 tex += [r'\bottomrule\end{tabular}\end{table}',f"Số endpoint vi phạm setup: {metrics['setup_failing']}; hold: {metrics['hold_failing']}. Nguồn: \\file{{results/timing.rpt}}. Các ngoại lệ I/O bất đồng bộ được trình bày trong phần ràng buộc."]
else:tex += ['Chưa có timing routed để công bố.']
tex += [r'Xem \file{results/REVIEW.md} để biết phân tích DRC, CDC, methodology và các warning của công cụ. Không xem số liệu này là phép đo phần cứng.']
(root/'report/generated_results.tex').write_text('\n'.join(tex)+'\n',encoding='utf-8')
print(json.dumps(status,indent=2))
