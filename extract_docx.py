from docx import Document

doc = Document(r"c:\Users\Gokul Jayachandran\Downloads\PAIMANA-AI\DOCS\PAIMANA_AI_Updated_Integration_PRD_v4.0.docx")
for para in doc.paragraphs[:50]:
    if para.text.strip():
        print(para.text)
