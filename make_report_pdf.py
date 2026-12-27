"""Render report.md to a small, dependency-free, printable PDF."""
import re, os
from textwrap import wrap

ROOT=os.path.dirname(os.path.abspath(__file__))
SRC=os.path.join(ROOT,'report.md'); DEST=os.path.join(ROOT,'report.pdf')
PAGE_W,PAGE_H=595.28,841.89
LEFT,RIGHT=48,48
TOP,BOTTOM=48,46
INK=(0.09,0.15,0.13); MUTED=(0.37,0.42,0.39); LIME=(0.75,0.88,0.42); PALE=(0.96,0.96,0.93); WHITE=(1,1,1)
pages=[]; ops=[]; y=PAGE_H-TOP

def plain(s):
    s=s.replace('₹','INR ').replace('–','-').replace('—','-').replace('×','x').replace('≥','>=').replace('−','-')
    s=re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',s)
    s=s.replace('**','').replace('`','')
    return s.encode('cp1252','replace').decode('cp1252')
def esc(s):
    return plain(s).replace('\\','\\\\').replace('(','\\(').replace(')','\\)')
def text(x,yy,s,font='F1',size=9,color=INK):
    ops.append(f"{color[0]:.3f} {color[1]:.3f} {color[2]:.3f} rg BT /{font} {size} Tf 1 0 0 1 {x:.2f} {yy:.2f} Tm ({esc(s)}) Tj ET")
def line(x1,yy,x2,color=INK,width=.5): ops.append(f"{color[0]:.3f} {color[1]:.3f} {color[2]:.3f} RG {width} w {x1:.2f} {yy:.2f} m {x2:.2f} {yy:.2f} l S")
def rect(x,yy,w,h,color): ops.append(f"{color[0]:.3f} {color[1]:.3f} {color[2]:.3f} rg {x:.2f} {yy:.2f} {w:.2f} {h:.2f} re f")
def newpage():
    global ops,y
    if ops: pages.append(ops)
    ops=[]; y=PAGE_H-TOP
    rect(0,PAGE_H-8,PAGE_W,8,INK)
    text(LEFT,PAGE_H-30,'ZIPPTO / NIGHT OWL',font='F2',size=8,color=MUTED)
    text(PAGE_W-RIGHT-127,PAGE_H-30,'DECISION MEMO   /   2026',font='F2',size=7.5,color=MUTED)
    line(LEFT,PAGE_H-38,PAGE_W-RIGHT,color=LIME,width=2)
    y=PAGE_H-60
def need(h):
    global y
    if y-h < BOTTOM+18: newpage()
def paragraph(s,indent=0,font='F1',size=8.7,color=INK,leading=12.3,bullet=False):
    global y
    s=plain(s).strip()
    maxchars=max(32,int((PAGE_W-LEFT-RIGHT-indent)/(size*.52)))
    lines=wrap(s,width=maxchars,break_long_words=False,break_on_hyphens=False) or ['']
    need(len(lines)*leading+3)
    for i,t in enumerate(lines):
        text(LEFT+indent+(11 if bullet else 0),y,t,font,size,color); y-=leading
    y-=3
def table(rows):
    global y
    n=max(len(r) for r in rows); widths=[PAGE_W-LEFT-RIGHT]*n
    if n==2: widths=[128, PAGE_W-LEFT-RIGHT-128]
    elif n==3 and rows[0][0].strip() in ('#','No.'): widths=[36, PAGE_W-LEFT-RIGHT-164,128]
    elif n==3: widths=[112,105,PAGE_W-LEFT-RIGHT-217]
    elif n==4: widths=[75,125,135,PAGE_W-LEFT-RIGHT-335]
    else: widths=[(PAGE_W-LEFT-RIGHT)/n]*n
    for ri,row in enumerate(rows):
        row=(row+['']*n)[:n]; cells=[]
        for c,w in zip(row,widths):
            c=plain(c).strip(); chars=max(8,int((w-10)/3.65))
            cells.append(wrap(c,width=chars,break_long_words=False,break_on_hyphens=False) or [''])
        h=max(22,max(len(c) for c in cells)*9.1+8)
        need(h)
        y0=y-12
        if ri==0: rect(LEFT,y-h+4,PAGE_W-LEFT-RIGHT,h,INK)
        elif ri%2==0: rect(LEFT,y-h+4,PAGE_W-LEFT-RIGHT,h,PALE)
        x=LEFT+5
        for ci,(cell,w) in enumerate(zip(cells,widths)):
            col=WHITE if ri==0 else INK
            for j,t in enumerate(cell): text(x,y0-j*9.1,t,'F2' if ri==0 else 'F1',7.15,col)
            x+=w
        y-=h
    y-=8

newpage()
lines=open(SRC,encoding='utf-8').read().splitlines(); i=0; first_title=True
while i<len(lines):
    raw=lines[i].rstrip(); s=raw.strip()
    if not s: y-=3; i+=1; continue
    if s.startswith('|'):
        rows=[]
        while i<len(lines) and lines[i].strip().startswith('|'):
            cells=[c.strip() for c in lines[i].strip().strip('|').split('|')]
            if not all(re.fullmatch(r':?-{3,}:?',c.replace(' ','')) for c in cells): rows.append(cells)
            i+=1
        if rows: table(rows)
        continue
    if s.startswith('# '):
        title=s[2:]
        if first_title:
            text(LEFT,y,title,'F2',25,INK); y-=34; rect(LEFT,y,PAGE_W-LEFT-RIGHT,4,LIME); y-=17; first_title=False
        else:
            need(26); y-=4; text(LEFT,y,s[2:],'F2',14,INK); y-=8; line(LEFT,y,PAGE_W-RIGHT,LIME,1.5); y-=14
        i+=1; continue
    if s.startswith('## Reproducibility and dashboard'):
        break
    if s.startswith('## '):
        need(22); y-=4; text(LEFT,y,s[3:],'F2',11,INK); y-=16; i+=1; continue
    if s.startswith('### '):
        need(18); y-=2; text(LEFT,y,s[4:],'F2',9.5,INK); y-=13; i+=1; continue
    if s.startswith('---'):
        line(LEFT,y,PAGE_W-RIGHT,LIME,1); y-=10; i+=1; continue
    if s.startswith('- '): paragraph(s[2:],indent=5,bullet=True); i+=1; continue
    if re.match(r'^\d+\.\s',s): paragraph(re.sub(r'^\d+\.\s*','- ',s),indent=5,bullet=True); i+=1; continue
    paragraph(s); i+=1
if ops: pages.append(ops)

for page_no,pageops in enumerate(pages,1):
    pageops.append(f"0.370 0.420 0.390 rg BT /F2 7 Tf 1 0 0 1 {LEFT} 24 Tm (ZIPPTO / NIGHT OWL - DECISION RECORD) Tj ET")
    pageops.append(f"0.370 0.420 0.390 rg BT /F2 7 Tf 1 0 0 1 {PAGE_W-RIGHT-52} 24 Tm (PAGE {page_no} / {len(pages)}) Tj ET")

objects=[]
def add(obj): objects.append(obj); return len(objects)
font1=add(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>')
font2=add(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>')
page_ids=[]; content_ids=[]
for pageops in pages:
    # Consistent folio footer, numbered after all pages are known.
    content='\n'.join(pageops).encode('cp1252','replace')
    content_ids.append(add(b'<< /Length '+str(len(content)).encode()+b' >>\nstream\n'+content+b'\nendstream'))
    page_ids.append(0)
for n in range(len(pages)):
    page_ids[n]=add(f'<< /Type /Page /Parent PAGES 0 R /MediaBox [0 0 {PAGE_W:.2f} {PAGE_H:.2f}] /Resources << /Font << /F1 {font1} 0 R /F2 {font2} 0 R >> >> /Contents {content_ids[n]} 0 R >>'.encode())
pages_id=add(('<< /Type /Pages /Count %d /Kids [%s] >>'%(len(page_ids),' '.join(f'{x} 0 R' for x in page_ids))).encode())
for pid in page_ids: objects[pid-1]=objects[pid-1].replace(b'/Parent PAGES 0 R',f'/Parent {pages_id} 0 R'.encode())
catalog=add(f'<< /Type /Catalog /Pages {pages_id} 0 R >>'.encode())
pdf=bytearray(b'%PDF-1.4\n%ZipptoReport\n'); offsets=[0]
for ix,obj in enumerate(objects,1):
    offsets.append(len(pdf)); pdf.extend(f'{ix} 0 obj\n'.encode()+obj+b'\nendobj\n')
xref=len(pdf); pdf.extend(f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'.encode())
for off in offsets[1:]: pdf.extend(f'{off:010d} 00000 n \n'.encode())
pdf.extend(f'trailer\n<< /Size {len(objects)+1} /Root {catalog} 0 R >>\nstartxref\n{xref}\n%%EOF'.encode())
open(DEST,'wb').write(pdf)
print(f'Wrote {DEST} ({len(pages)} pages, {len(pdf)} bytes)')
