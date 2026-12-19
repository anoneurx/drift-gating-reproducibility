"""Write a plain Word copy of the cover letter: cover_letter_docx.py IN.md OUT.docx"""
import sys
import zipfile
from xml.sax.saxutils import escape

paras = open(sys.argv[1], encoding="utf-8").read().strip().split("\n\n")
body = []
for p in paras:
    lines = p.split("\n")
    if "(corresponding author)" not in p:  # only the address block keeps its line breaks
        lines = [" ".join(lines)]
    runs = "<w:r><w:br/></w:r>".join(
        f'<w:r><w:t xml:space="preserve">{escape(x)}</w:t></w:r>' for x in lines)
    body.append(f'<w:p><w:pPr><w:spacing w:after="200"/></w:pPr>{runs}</w:p>')
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
H = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
PK = "http://schemas.openxmlformats.org/package/2006"
files = {
    "[Content_Types].xml": f'{H}<Types xmlns="{PK}/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" '
    'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
    "_rels/.rels": f'{H}<Relationships xmlns="{PK}/relationships"><Relationship Id="rId1" Type='
    '"http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
    'Target="word/document.xml"/></Relationships>',
    "word/document.xml": f'{H}<w:document xmlns:w="{W}"><w:body>{"".join(body)}<w:sectPr>'
    '<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" '
    'w:left="1440" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>',
}
with zipfile.ZipFile(sys.argv[2], "w", zipfile.ZIP_DEFLATED) as z:
    for name, data in files.items():
        z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), data)
