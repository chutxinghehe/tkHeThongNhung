import subprocess,sys
from pathlib import Path
log=Path(sys.argv[1]);log.parent.mkdir(exist_ok=True,parents=True)
with log.open('wb') as f:
 p=subprocess.Popen(sys.argv[2:],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 for b in iter(p.stdout.readline,b''):
  f.write(b);f.flush()
  sys.stdout.buffer.write(b);sys.stdout.buffer.flush()
 sys.exit(p.wait())
