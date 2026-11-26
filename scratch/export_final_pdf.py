import os
import win32com.client

docx_path = os.path.abspath(r'd:\Antigravity\ads_statistics\issues\20261015_파워링크_입찰과열이슈_및_대응방안_보고서.docx')
pdf_path = os.path.abspath(r'd:\Antigravity\ads_statistics\issues\20261015_파워링크_입찰과열이슈_및_대응방안_보고서.pdf')

word = win32com.client.DispatchEx('Word.Application')
word.Visible = False
word.DisplayAlerts = False

try:
    doc = word.Documents.Open(docx_path)
    # 17 = wdFormatPDF
    doc.SaveAs(pdf_path, FileFormat=17)
    doc.Close()
    print('SUCCESS_PDF_EXPORTED')
finally:
    word.Quit()
