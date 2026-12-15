"""Assemble the static presentation from checked-in parts, without changing evidence."""
from pathlib import Path
r=Path(__file__).resolve().parent/'site'
page=(r/'page.html').read_text()
for marker,path in [('DATA_HASH','data-hash.txt'),('APP_STYLE','style.css'),('EDITOR_INFRA','editor-infrastructure.html')]:
 assert page.count(marker)==1
 page=page.replace(marker,(r/path).read_text().strip())
(r/'index.html').write_text(page)
