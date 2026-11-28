from pathlib import Path
import tempfile
import io
import zipfile
from .core import MAX_BYTES

ALLOWED={'.pdf','.docx','.pptx','.xlsx','.csv','.html','.htm','.txt','.md'}


def _convert_docx(data):
    """Extract paragraph and table text with python-docx, independent of MarkItDown."""
    from docx import Document

    try:
        document = Document(io.BytesIO(data))
    except Exception as exc:
        raise ValueError('Invalid DOCX file: could not read document structure.') from exc

    parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip().replace('\\n', ' / ') for cell in row.cells]
            if any(cells):
                parts.append(' | '.join(cells))

    text = '\\n'.join(parts)
    if not text.strip():
        raise ValueError('No text extracted from DOCX file.')
    return text[:1000000]


def convert(name,data):
    suffix=Path(name).suffix.lower()
    if suffix not in ALLOWED: raise ValueError('Unsupported document type.')
    if len(data)>MAX_BYTES: raise ValueError('File exceeds the 10 MB limit.')
    if suffix in {'.txt','.md','.csv','.html','.htm'}: return data.decode('utf-8-sig')[:1000000]
    if suffix in {'.docx','.pptx','.xlsx'} and not zipfile.is_zipfile(io.BytesIO(data)):
        raise ValueError('Invalid Office file: expected a valid ZIP-based document.')
    if suffix == '.docx':
        return _convert_docx(data)
    from markitdown import MarkItDown
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/('upload'+suffix); path.write_bytes(data)
        text=MarkItDown().convert(str(path)).text_content
    if not text.strip(): raise ValueError('No text extracted. Scanned files may require OCR.')
    return text[:1000000]
