from pathlib import Path
import sys,json,math
from board_evidence import load_board_evidence
root=Path(__file__).resolve().parents[1]
board=load_board_evidence(root)
sys.path.insert(0,str(root/'scripts/pydeps'))
import pymupdf as fitz
from PIL import Image,ImageDraw
pdf=root/'report/main.pdf';doc=fitz.open(pdf)
log=(root/'report/main.log').read_text(encoding='utf-8',errors='replace')
fail=[]
for s in ['Overfull','Missing character:','There were undefined references','There were undefined citations']:
 if s in log:fail.append('TeX: '+s)
texts=[];outside=[]
out=root/'results/pdf_review';out.mkdir(exist_ok=True)
thumbs=[]
for i,page in enumerate(doc):
 text=page.get_text();texts.append(text)
 if '\ufffd' in text or '??' in text:fail.append(f'Unresolved/replacement text p{i+1}')
 for word in page.get_text('words'):
  x0,y0,x1,y1,*_=word
  if x0<22 or y0<15 or x1>page.rect.width-18 or y1>page.rect.height-15:outside.append({'page':i+1,'word':word})
 pix=page.get_pixmap(matrix=fitz.Matrix(.42,.42))
 im=Image.frombytes('RGB',[pix.width,pix.height],pix.samples)
 thumb=Image.new('RGB',(im.width,im.height+22),'#dddddd');thumb.paste(im,(0,22));ImageDraw.Draw(thumb).text((5,4),f'Page {i+1}',fill='black');thumbs.append(thumb)
 for token in ['Tóm tắt','Tài nguyên sau route','Timing sau route','CHƯA KIỂM CHỨNG']:
  if token in text:page.get_pixmap(matrix=fitz.Matrix(1.2,1.2)).save(str(out/f'page_{i+1:02}.png'))
 if i<3:page.get_pixmap(matrix=fitz.Matrix(1.2,1.2)).save(str(out/f'page_{i+1:02}.png'))
full='\n'.join(texts)
tokens=['Khương Xuân Tuân','DT070247','L02','10.876','0.025','1522','1740']
tokens+=['250/250','125/125','COM3','8589934590'] if board else ['CHƯA KIỂM CHỨNG']
for token in tokens:
 if token not in full:fail.append('Missing report evidence: '+token)
if outside:fail.append(f'Text outside broad printable area: {len(outside)}')
board_images=set()
if board:
 for page in doc:
  for im in page.get_images():
   if (im[2],im[3])==(1320,790):board_images.add(im[0])
 if len(board_images)<3:fail.append('Not all three live UART window captures embedded')
sheet=Image.new('RGB',(4*thumbs[0].width,math.ceil(len(thumbs)/4)*thumbs[0].height),'#cccccc')
for i,im in enumerate(thumbs):sheet.paste(im,((i%4)*im.width,(i//4)*im.height))
sheet.save(out/'contact_sheet.png')
(root/'results/report_text.txt').write_text(full,encoding='utf-8')
result={'pdf':str(pdf),'pages':len(doc),'errors':fail,'out_of_bounds_words':outside,'review_images':'results/pdf_review/','fonts':[f[3] for f in doc[0].get_fonts()],'board_images_embedded':len(board_images),'board_test':board['status'] if board else 'NOT RUN'}
(root/'results/pdf_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'pages':len(doc),'errors':fail},ensure_ascii=True,indent=2))
if fail:raise SystemExit(1)
