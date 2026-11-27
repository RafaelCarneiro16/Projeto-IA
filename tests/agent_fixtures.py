"""Synthetic PDFs for software checks only; never scientific references."""
import io
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject


def text_pdf(pages):
    writer=PdfWriter()
    font=writer._add_object(DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')}))
    for text in pages:
        page=writer.add_blank_page(width=600,height=800)
        page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):font})})
        escaped=text.replace('\\','\\\\').replace('(','\\(').replace(')','\\)')
        content=DecodedStreamObject(); content.set_data(f'BT /F1 12 Tf 30 730 Td ({escaped}) Tj ET'.encode('latin-1',errors='replace'))
        page[NameObject('/Contents')]=writer._add_object(content)
    stream=io.BytesIO(); writer.write(stream)
    return stream.getvalue()
