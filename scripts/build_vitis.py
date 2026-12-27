"""Vitis 2025.2 unified Python API: vitis -s scripts/build_vitis.py."""
from pathlib import Path
import hashlib, shutil
import vitis
import build_pb2
root=Path(__file__).resolve().parents[1]
ws=root/'vitis/workspace'
xsa=root/'deliverables/minmax_system.xsa'
if not xsa.is_file():raise RuntimeError('Build hardware first')
client=vitis.create_client()
try:
 client.set_workspace(path=str(ws))
 fingerprint=hashlib.sha256(xsa.read_bytes()).hexdigest()
 marker=ws/'platform/xsa.sha256'
 if (ws/'platform').exists():
  platform=client.get_component(name='platform')
  if not marker.exists() or marker.read_text().strip()!=fingerprint:platform.update_hw(hw_design=str(xsa))
 else:
  platform=client.create_platform_component(name='platform',hw_design=str(xsa),cpu='microblaze_0',os='standalone',domain_name='standalone_microblaze_0',generate_dtb=False)
 domain=platform.get_domain(name='standalone_microblaze_0')
 domain.set_config('os','standalone_stdin','axi_uartlite_0')
 domain.set_config('os','standalone_stdout','axi_uartlite_0')
 status=platform.build();print('PLATFORM_BUILD_STATUS:',status)
 if status!=build_pb2.BuildResponse.SUCCESS:raise RuntimeError('Platform build failed')
 marker.write_text(fingerprint+'\n',encoding='ascii')
 xpfm=ws/'platform/export/platform/platform.xpfm'
 if (ws/'minmax_demo').exists():app=client.get_component(name='minmax_demo')
 else:app=client.create_app_component(name='minmax_demo',platform=str(xpfm),domain='standalone_microblaze_0',template='empty_application')
 app.import_files(from_loc=str(root/'vitis/src'),dest_dir_in_cmp='src')
 app.set_app_config(key='USER_COMPILE_WARNINGS_ALL',values='-Wall')
 app.set_app_config(key='USER_COMPILE_WARNINGS_AS_ERRORS',values='-Werror')
 app.set_app_config(key='USER_COMPILE_OPTIMIZATION_LEVEL',values='-Os')
 app.set_app_config(key='USER_COMPILE_OTHER_FLAGS',values='-fstack-usage')
 app.set_app_config(key='USER_LINK_OTHER_FLAGS',values='-Wl,--defsym,_STACK_SIZE=0x2000 -Wl,--defsym,_HEAP_SIZE=0x1000 -Wl,-Map=minmax_demo.map')
 status=app.build();print('APPLICATION_BUILD_STATUS:',status)
 if status!=build_pb2.BuildResponse.SUCCESS:raise RuntimeError('Application build failed')
 elf=list((ws/'minmax_demo').rglob('*.elf'))
 if len(elf)!=1:raise RuntimeError(f'Unexpected ELF count {elf}')
 shutil.copy2(elf[0],root/'deliverables/minmax_demo.elf')
 for p in (ws/'minmax_demo/build').rglob('*.map'):shutil.copy2(p,root/'results'/p.name)
 (root/'results/stack_usage.txt').write_text(''.join(p.read_text() for p in (ws/'minmax_demo/build').rglob('*.su')),encoding='utf-8')
 print('VITIS_PASS ELF exported')
finally:vitis.dispose()
