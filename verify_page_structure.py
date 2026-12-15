"""Static structure checks; native rendering and interactions are separate."""
from html.parser import HTMLParser
from pathlib import Path
import collections,json,re,subprocess,tempfile
r=Path(__file__).resolve().parent
class Page(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.ids=[];self.inline=[];self.script=None;self.svg=[]
 def handle_starttag(self,tag,attrs):
  attrs=dict(attrs)
  if 'id' in attrs:self.ids.append(attrs['id'])
  if tag=='script' and 'src' not in attrs:self.script=''
  if tag=='svg':self.svg.append(attrs)
 def handle_endtag(self,tag):
  if tag=='script' and self.script is not None:self.inline.append(self.script);self.script=None
 def handle_data(self,data):
  if self.script is not None:self.script+=data
p=Page();p.feed((r/'site/index.html').read_text());counts=collections.Counter(p.ids)
assert not {k:v for k,v in counts.items() if v!=1}
for required in ['ui-content','ui-toolbar','ui-edit-bar','ui-editor-modal','review','trace','coordinates','load-status','retry','cost-table']:assert required in counts,required
assert all('viewbox' in s for s in p.svg)
for code in p.inline:
 with tempfile.NamedTemporaryFile(suffix='.js',mode='w') as f:
  f.write(code);f.flush();subprocess.run(['node','--check',f.name],check=True)
for name in ['app.js','presentation.js']:subprocess.run(['node','--check',str(r/'site'/name)],check=True)
assert not re.search(r'\b(?:Claude|Codex|ChatGPT)\b',(r/'site/index.html').read_text(),re.I)
print(json.dumps({'passed':True,'unique_ids':len(counts),'inline_scripts_checked':len(p.inline),'svg_viewboxes':len(p.svg),'scope':'Static structure and script syntax only; not rendered UI, contrast or interaction proof.'}))
