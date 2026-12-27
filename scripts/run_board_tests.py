"""Real Arty UART/JTAG acceptance test. Programs SRAM/BRAM; never QSPI.

Requires a connected Arty A7-35T; evidence is read directly from the serial port.
"""
from pathlib import Path
import sys,json,time,hashlib,subprocess,threading,re,random,argparse
from datetime import datetime,timezone,timedelta
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/pydeps'))
import serial
from serial.tools import list_ports
TZ=timezone(timedelta(hours=7))
def timestamp():return datetime.now(TZ).isoformat(timespec='milliseconds')
parser=argparse.ArgumentParser()
parser.add_argument('--port',default='COM3')
parser.add_argument('--tools-root',default=r'D:\ChutXinh\vvd\2025.2')
parser.add_argument('--no-program',action='store_true')
parser.add_argument('--merged',action='store_true')
parser.add_argument('--out',default='results/board/acceptance')
args=parser.parse_args()
out=ROOT/args.out;out.mkdir(parents=True,exist_ok=True)
ports=[{'device':p.device,'description':p.description,'serial_number':p.serial_number,'hwid':p.hwid} for p in list_ports.comports()]
if args.port not in [p['device'] for p in ports]:raise SystemExit(f'Port not connected: {args.port}; {ports}')
meta={'started_at':timestamp(),'port':args.port,'baud':115200,'format':'8N1','flow_control':'none','connected_ports':ports,'programmed':not args.no_program,'program_method':'merged_bitstream' if args.merged else 'bitstream_and_elf','artifacts':{}}
for name in ['minmax_system.bit','minmax_demo.elf','minmax_demo.bit','minmax_system.xsa']:
 p=ROOT/'deliverables'/name;meta['artifacts'][name]=hashlib.sha256(p.read_bytes()).hexdigest()
(out/'metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
buffer=bytearray();lock=threading.Lock();quit_reader=threading.Event();reader_errors=[]
events=(out/'events.jsonl').open('w',encoding='utf-8')
raw=(out/'uart_rx.bin').open('wb')
textlog=(out/'uart_raw.log').open('w',encoding='utf-8',newline='')
port=serial.Serial(args.port,115200,timeout=.1,write_timeout=3,rtscts=False,dsrdtr=False,xonxoff=False)
port.dtr=False;port.rts=False
def event(kind,**data):
 with lock:
  events.write(json.dumps({'at':timestamp(),'kind':kind,**data},ensure_ascii=False)+'\n');events.flush()
def reader():
 try:
  while not quit_reader.is_set():
   b=port.read(port.in_waiting or 1)
   if not b:continue
   with lock:
    buffer.extend(b);raw.write(b);raw.flush();textlog.write(b.decode('ascii',errors='backslashreplace'));textlog.flush()
    events.write(json.dumps({'at':timestamp(),'kind':'rx','hex':b.hex(),'text':b.decode('ascii',errors='backslashreplace')})+'\n');events.flush()
 except Exception as e:reader_errors.append(repr(e))
thread=threading.Thread(target=reader,daemon=True);thread.start()
results=[]
def wait_prompt(start,timeout=8):
 deadline=time.monotonic()+timeout
 while time.monotonic()<deadline:
  if reader_errors:raise RuntimeError(reader_errors)
  with lock:b=bytes(buffer[start:])
  if b.endswith(b'> '):return b.decode('ascii',errors='backslashreplace')
  time.sleep(.015)
 with lock:b=bytes(buffer[start:])
 raise TimeoutError(f'UART prompt timeout; received {b!r}')
def command(line,timeout=8):
 with lock:start=len(buffer)
 payload=line.encode('ascii')+b'\r'
 event('tx',command=line,hex=payload.hex())
 # Pace characters: avoid overflowing the UARTLite RX FIFO while echo runs.
 for byte in payload:
  port.write(bytes([byte]));time.sleep(.002)
 port.flush()
 return wait_prompt(start,timeout)
pattern=re.compile(r'MIN=(\d+) MAX=(\d+) SUM=(\d+) COUNT=(\d+) VALID=(\d+) SUM_OVF=(\d+) COUNT_OVF=(\d+)')
def stats(response):
 m=list(pattern.finditer(response))
 if not m:raise AssertionError('No statistics in '+repr(response))
 return dict(zip(['min','max','sum','count','valid','sum_overflow','count_overflow'],map(int,m[-1].groups())))
def expected(values):
 return {'min':min(values) if values else 0,'max':max(values) if values else 0,'sum':sum(values),'count':len(values),'valid':int(bool(values)),'sum_overflow':0,'count_overflow':0}
def check(case,actual,want,response=''):
 passed=actual==want
 results.append({'case':case,'passed':passed,'actual':actual,'expected':want,'response':response,'at':timestamp()})
 event('assertion',case=case,passed=passed,actual=actual,expected=want)
 if not passed:raise AssertionError(f'{case}: {actual!r} != {want!r}')
 print('PASS',case,flush=True)
def sequence(name,values):
 check(name+'/clear',stats(command('clear')),expected([]))
 prefix=[]
 for i,x in enumerate(values):
  prefix.append(x);response=command(f'add {x}')
  check(f'{name}/sample_{i+1}',stats(response),expected(prefix),response)
 response=command('show');check(name+'/show',stats(response),expected(values),response)
 return response
try:
 event('connected',port=args.port)
 if not args.no_program:
  xsdb=Path(args.tools_root)/'Vitis/bin/xsdb.bat'
  program_script='program_merged_board.tcl' if args.merged else 'program_board.tcl'
  p=subprocess.Popen([str(xsdb),str(ROOT/'scripts'/program_script).replace('\\','/')],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  try:program_output,_=p.communicate(timeout=100)
  except subprocess.TimeoutExpired:p.kill();program_output,_=p.communicate();raise
  (out/'jtag_program.log').write_bytes(program_output)
  print(program_output.decode('utf-8',errors='replace'),flush=True)
  if p.returncode or b'PROGRAMMED:' not in program_output:raise RuntimeError(f'XSDB programming failed: {p.returncode}; see jtag_program.log')
  boot=wait_prompt(0,12)
  check('startup_banner','MINMAX_IP - Arty A7-35T - 115200 8N1' in boot,True,boot)
  check('startup_identity_error_absent','identity mismatch' not in boot,True)
 else:
  time.sleep(.2);command('help')
 response=command('help');check('help_commands',all(x in response for x in ['add <uint32','show','clear','test','help']),True,response)
 sequence('mandatory_example',[10,20,5,8,30])
 sequence('zeros',[0,0,0])
 sequence('equal_values',[7,7,7,7])
 sequence('uint32_max_and_sum_carry',[4294967295,4294967295,1,0])
 sequence('ascending',list(range(1,11)))
 sequence('descending',list(range(10,0,-1)))
 rng=random.Random(51)
 sequence('random_seed51',[rng.getrandbits(32) for _ in range(40)])
 baseline=stats(command('show'))
 for line in ['add -1','add +1','add 4294967296','add 0x100000000','add 123x','add 0x','unknown']:
  response=command(line);check('invalid_command/'+line,'ERROR:' in response,True,response)
  check('unchanged_after_invalid/'+line,stats(command('show')),baseline)
 sequence('hex_max',[])
 response=command('add 0xFFFFFFFF');check('hex_uint32_max',stats(response),expected([4294967295]),response)
 response=command('add '+('9'*100));check('overlong_line_rejected','entire line ignored' in response,True,response)
 check('overlong_keeps_count',stats(command('show')),expected([4294967295]))
 for i in range(3):
  response=command('test',30);check(f'firmware_selftest_{i+1}','SELFTEST PASS (statistics cleared)' in response,True,response)
  check(f'empty_after_selftest_{i+1}',stats(command('show')),expected([]))
 # Finish with the required example, ready for the user to inspect.
 sequence('final_example',[10,20,5,8,30])
 event('suite_complete',passed=True,assertions=len(results))
 status='PASS'
except Exception as exc:
 event('suite_failure',error=repr(exc));status='FAIL'
 (out/'failure.txt').write_text(repr(exc),encoding='utf-8')
 raise
finally:
 quit_reader.set();thread.join(timeout=2);port.close();events.close();raw.close();textlog.close()
 summary={'status':locals().get('status','FAIL'),'started_at':meta['started_at'],'finished_at':timestamp(),'port':args.port,'baud':115200,'assertions':len(results),'passed':sum(r['passed'] for r in results),'failed':sum(not r['passed'] for r in results),'cases':results,'metadata':'metadata.json','raw_uart':'uart_rx.bin','program_log':'jtag_program.log' if not args.no_program else None,'reader_errors':reader_errors}
 (out/'results.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
 print('BOARD_'+summary['status']+' assertions='+str(len(results)),flush=True)
