from pathlib import Path
import sys, json, hashlib
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/pydeps'))
import pymupdf as fitz
import openpyxl
out=ROOT/'results'
records=[]
for p in sorted((ROOT/'báo cáo mẫu').glob('*.pdf')):
    doc=fitz.open(p)
    text='\n'.join(page.get_text() for page in doc)
    (out/(p.stem+'.txt')).write_text(text,encoding='utf-8')
    doc[0].get_pixmap(matrix=fitz.Matrix(1.2,1.2)).save(str(out/(p.stem+'_cover.png')))
    records.append({'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'pages':len(doc),'fonts':doc[0].get_fonts()})
wb=openpyxl.load_workbook(ROOT/'DangKy_DeTai_90IP.xlsx',data_only=True)
lines=[]
for ws in wb:
    lines.append('SHEET '+ws.title)
    for row in ws.values:
        lines.append(' | '.join('' if v is None else str(v) for v in row))
(out/'topic_registration.txt').write_text('\n'.join(lines),encoding='utf-8')
(out/'original_inputs.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
print('Input PDFs and workbook extracted into results/')
