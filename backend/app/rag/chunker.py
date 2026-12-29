import os
import uuid
import re
import logging
from typing import List, Dict, Any, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)

def extract_text_with_pages(file_path: str, file_type: str) -> List[Tuple[int, str]]:
    """Returns list of (page_number, text_content) tuples with fallback reading."""
    file_type = file_type.lower()
    pages_content = []

    if file_type == "pdf" or file_path.endswith(".pdf"):
        try:
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                for idx, page in enumerate(pdf.pages):
                    txt = page.extract_text() or ""
                    if txt.strip():
                        pages_content.append((idx + 1, txt))
        except Exception as e:
            logger.warning(f"pdfplumber failed: {e}. Trying pypdf...")
            try:
                from pypdf import PdfReader
                reader = PdfReader(file_path)
                for idx, page in enumerate(reader.pages):
                    txt = page.extract_text() or ""
                    if txt.strip():
                        pages_content.append((idx + 1, txt))
            except Exception as ex:
                logger.error(f"Failed to parse PDF with pypdf: {ex}")

    elif file_type == "docx" or file_path.endswith(".docx"):
        try:
            import docx
            doc = docx.Document(file_path)
            full_text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
            if full_text.strip():
                pages_content.append((1, full_text))
        except Exception as e:
            logger.error(f"Failed to parse DOCX: {e}")

    # Fallback to plain text / markdown / raw reading if pages_content is still empty
    if not pages_content:
        for enc in ["utf-8", "latin-1", "cp1252"]:
            try:
                with open(file_path, "r", encoding=enc, errors="ignore") as f:
                    content = f.read()
                    if content.strip():
                        pages_content.append((1, content))
                        break
            except Exception as e:
                logger.error(f"Failed to read text file with {enc}: {e}")

    return pages_content

class DocumentChunker:
    def __init__(self, chunk_size: int = 120, chunk_overlap: int = 30):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_document(
        self,
        file_path: str,
        user_id: str,
        document_id: str,
        filename: str,
        document_type: str
    ) -> List[Dict[str, Any]]:
        file_ext = filename.split(".")[-1].lower() if "." in filename else "txt"
        pages_content = extract_text_with_pages(file_path, file_ext)

        chunks = []
        global_chunk_idx = 0

        for page_num, page_text in pages_content:
            clean_text = self._clean_text(page_text)
            if not clean_text:
                continue

            # Section-aware splitting on standard resume/career headings.
            # PDF text extraction usually yields INLINE headings (e.g. "...Present PROJECTS
            # AI Grocery...") rather than headings on their own line, so splitting only on
            # "\n(?=HEADING)" collapsed the whole resume into one chunk. We instead mark a
            # boundary before each heading wherever it appears. Only UPPERCASE occurrences
            # count as headings (so a lowercase mention like "soft skills" won't split a
            # section), and multi-word headings are listed first so a single left-to-right
            # pass consumes "TECHNICAL SKILLS" as a unit instead of splitting it twice.
            heading = (
                r'(?:TECHNICAL SKILLS|WORK EXPERIENCE|PROFESSIONAL EXPERIENCE|PROJECTS'
                r'|EXPERIENCE|EDUCATION|SKILLS|CERTIFICATIONS|ACHIEVEMENTS|SUMMARY'
                r'|PUBLICATIONS|LEADERSHIP)'
            )
            _sentinel = "\x00SEC\x00"
            marked = re.sub(rf'\b({heading})\b', rf'{_sentinel}\1', clean_text)
            raw_sections = marked.split(_sentinel)

            
            sub_blocks = []
            for sec in raw_sections:
                sec_text = sec.strip()
                if not sec_text:
                    continue
                words = sec_text.split()
                if len(words) <= self.chunk_size:
                    sub_blocks.append(sec_text)
                else:
                    curr = 0
                    step = max(1, self.chunk_size - self.chunk_overlap)
                    while curr < len(words):
                        block = " ".join(words[curr : curr + self.chunk_size])
                        if block.strip():
                            sub_blocks.append(block.strip())
                        curr += step

            for block_text in sub_blocks:
                if len(block_text.strip()) > 10:
                    chunk_id = f"{document_id}_chk_{global_chunk_idx}"
                    chunk_meta = {
                        "user_id": user_id,
                        "document_id": document_id,
                        "filename": filename,
                        "document_type": document_type,
                        "page_number": page_num,
                        "chunk_id": chunk_id,
                        "chunk_index": global_chunk_idx,
                        "upload_date": datetime.utcnow().isoformat(),
                        "text": block_text.strip(),
                        "source": f"{filename} — Page {page_num}" if page_num else filename
                    }
                    chunks.append(chunk_meta)
                    global_chunk_idx += 1

        return chunks

    def _clean_text(self, text: str) -> str:
        if not text:
            return ""
        # 1. Repair PDF extraction word fusion at camelCase/boundaries
        t = re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', text)
        for kw in ["PROJECTS", "EXPERIENCE", "EDUCATION", "SKILLS", "CERTIFICATIONS", "ACHIEVEMENTS", "SUMMARY", "PUBLICATIONS", "LEADERSHIP"]:
            t = re.sub(rf'([a-zA-Z0-9])({kw})', r'\1 \2', t)
        t = re.sub(r'[ \t]+', ' ', t)
        lines = [line.strip() for line in t.splitlines() if line.strip()]
        return "\n".join(lines)

document_chunker = DocumentChunker()
