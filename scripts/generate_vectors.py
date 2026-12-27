from pathlib import Path
import random, json
root=Path(__file__).resolve().parents[1]
(root/'tb').mkdir(exist_ok=True)
rng=random.Random(51)
sets=[[10,20,5,8,30],[0]*20,[0xffffffff]*20,list(range(80)),list(range(80,0,-1))]
sets += [[rng.getrandbits(32) for _ in range(100)] for _ in range(12)]
values=[(int(i==0),x) for group in sets for i,x in enumerate(group)]
mn=mx=total=count=0
rows=[]
for reset,x in values:
    if reset:mn=mx=total=count=0
    mn=x if count==0 else min(mn,x); mx=x if count==0 else max(mx,x)
    total+=x; count+=1
    rows.append(f'{reset:x} {x:08x} {mn:08x} {mx:08x} {total:016x} {count:08x}')
(root/'tb/vectors.txt').write_text('\n'.join(rows)+'\n',encoding='ascii')
(root/'results/vector_manifest.json').write_text(json.dumps({'seed':51,'samples':len(values),'reference':'Python min/max/sum with arbitrary precision integers','first_five':{'min':5,'max':30,'sum':73,'count':5}},indent=2),encoding='utf-8')
print(f'Generated {len(values)} Python reference vectors, seed=51')
