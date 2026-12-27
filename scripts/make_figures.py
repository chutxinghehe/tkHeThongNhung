"""Figures from actual XSim VCD and supplied PDF; no synthetic test evidence."""
from pathlib import Path
import sys,json,bisect
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts/pydeps'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import pymupdf
figdir=root/'report/figures';figdir.mkdir(parents=True,exist_ok=True)
doc=pymupdf.open(next((root/'báo cáo mẫu').glob('Bao*.pdf')))
xref=doc[0].get_images()[0][0]
pix=pymupdf.Pixmap(doc,xref)
mask=doc[0].get_images()[0][1]
if mask:pix=pymupdf.Pixmap(pix,pymupdf.Pixmap(doc,mask))
pix.save(str(figdir/'logo.png'))

def read_vcd(path):
    scope=[];names={};changes={};t=0;started=False
    for line in path.read_text().splitlines():
        p=line.split()
        if not p:continue
        if line.startswith('$scope'):scope.append(p[2])
        elif line.startswith('$upscope'):scope.pop()
        elif line.startswith('$var'):
            names['.'.join(scope+[p[4]])]=(p[3],int(p[2]));changes.setdefault(p[3],[])
        elif line.startswith('$enddefinitions'):started=True
        elif started:
            if line[0]=='#':t=int(line[1:])/1000 # source timescale 1 ps -> ns
            elif line[0] in 'bB':
                v,code=p[0][1:],p[1]
                if code in changes:changes[code].append((t,int(v,2) if not any(c in v.lower() for c in 'xz') else None))
            elif line[0] in '01xz':
                code=line[1:]
                if code in changes:changes[code].append((t,int(line[0]) if line[0] in '01' else None))
    return {name:(width,changes[code]) for name,(code,width) in names.items()}

def val_at(trace,t):
    idx=bisect.bisect_right([a for a,b in trace],t)-1
    return trace[idx][1] if idx>=0 else None

def wave(data,names,start,end,path,title):
    fig,ax=plt.subplots(figsize=(12,0.55*len(names)+1.1))
    for i,name in enumerate(names):
        y=len(names)-1-i;width,events=data[name]
        cut=[(start,val_at(events,start))]+[(t,v) for t,v in events if start<t<end]+[(end,val_at(events,end))]
        ax.text(start-0.025*(end-start),y+0.35,name.split('.')[-1],ha='right',va='center',fontfamily='monospace',fontsize=10)
        if width==1:
            ax.step([t for t,v in cut],[y+0.65*(v or 0) for t,v in cut],where='post',color='#17664c',lw=1.4)
        else:
            for (a,v),(b,_) in zip(cut,cut[1:]):
                if b<=a:continue
                ax.add_patch(Rectangle((a,y+0.08),b-a,0.55,fill=False,edgecolor='#245b8a',lw=0.8))
                label='X' if v is None else (str(v) if v<10000 else f'{v:X}')
                if b-a>(end-start)/40:ax.text((a+b)/2,y+0.35,label,ha='center',va='center',fontsize=9)
        ax.axhline(y-0.1,color='#e5e5e5',lw=0.5)
    ax.set(xlim=(start,end),ylim=(-0.3,len(names)),xlabel='Time (ns)',title=title)
    ax.set_yticks([]);ax.spines[['top','left','right']].set_visible(False);ax.grid(axis='x',alpha=.15)
    fig.subplots_adjust(left=.20,right=.99,top=.90,bottom=.12)
    fig.savefig(path,dpi=190);plt.close(fig)

core=read_vcd(root/'results/sim_core/simulation.vcd')
wave(core,['tb_core.clk','tb_core.resetn','tb_core.clear','tb_core.sample_valid','tb_core.sample_data','tb_core.mn','tb_core.mx','tb_core.s','tb_core.n'],60,295,figdir/'core_wave.png','XSim: first five samples 10, 20, 5, 8, 30 (actual VCD)')
axi=read_vcd(root/'results/sim_axi/simulation.vcd')
ts=None
for t,v in axi['tb_axi.dut.sample'][1]:
    if v!=1 or t<1800:continue
    aw=max(q for q,z in axi['tb_axi.awvalid'][1] if q<t and z==1)
    w=max(q for q,z in axi['tb_axi.wvalid'][1] if q<t and z==1)
    ready=next((q for q,z in axi['tb_axi.bready'][1] if q>t and z==1),t)
    if aw!=w and ready-t>=60:ts=t;break
if ts is None:raise RuntimeError('No skewed AW/W sample with B backpressure found')
wave(axi,['tb_axi.clk','tb_axi.awvalid','tb_axi.awready','tb_axi.wvalid','tb_axi.wready','tb_axi.wdata','tb_axi.dut.commit_write','tb_axi.bvalid','tb_axi.bready','tb_axi.dut.live_count'],ts-180,ts+200,figdir/'axi_wave.png','XSim: independent AW/W, one commit, B response (actual VCD)')
(root/'results/figure_provenance.json').write_text(json.dumps({'core':{'source':'results/sim_core/simulation.vcd','time_ns':[60,295]},'axi':{'source':'results/sim_axi/simulation.vcd','time_ns':[ts-180,ts+200]},'logo':'supplied report PDF, page 1 embedded image'},indent=2),encoding='utf-8')
print('Actual VCD figures and template logo extracted')
