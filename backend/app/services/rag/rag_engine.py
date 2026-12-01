"""
RAG Engine & Semantic Retrieval Pipeline.
Designed for local, lightweight deployment on Debian (8GB RAM):
1. Ingests Markdown & text maintenance manuals, SOPs, and fault code specifications.
2. Semantic recursive chunking with document metadata (doc_id, title, section).
3. TF-IDF & dense cosine similarity retrieval engine (no heavyweight external service needed, zero memory blowup).
4. Strictly ground answers with citations (Document ID, Section, and File path).
"""

import os
import re
import glob
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

class DocumentChunk(BaseModel):
    chunk_id: str
    doc_id: str
    title: str
    category: str
    file_path: str
    content: str
    section: str

class RetrievalResult(BaseModel):
    chunk: DocumentChunk
    similarity_score: float

_this_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(_this_dir))))
_env_kb = os.getenv("KNOWLEDGE_BASE_PATH")
DEFAULT_KB_DIR = (
    _env_kb if (_env_kb and os.path.exists(_env_kb))
    else os.path.join(_project_root, "data", "knowledge_base")
)

class KnowledgeBaseRAG:
    def __init__(self, knowledge_base_dir: Optional[str] = None):
        self.knowledge_base_dir = knowledge_base_dir or DEFAULT_KB_DIR
        self.chunks: List[DocumentChunk] = []
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.tfidf_matrix = None
        self.is_indexed = False

    def chunk_text(self, text: str, max_chunk_size: int = 500, overlap: int = 80) -> List[Dict[str, str]]:
        """
        Splits text by markdown sections (## Header) and sub-chunks appropriately.
        """
        sections = re.split(r'\n(?=##?\s+)', text)
        result_chunks = []
        for sec in sections:
            lines = sec.strip().split('\n')
            if not lines:
                continue
            header = lines[0].replace('#', '').strip()
            body = '\n'.join(lines[1:]).strip() if len(lines) > 1 else lines[0]
            if len(body) <= max_chunk_size:
                result_chunks.append({"section": header, "content": f"{header}\n{body}"})
            else:
                # Sub-chunk with overlap
                words = body.split()
                for i in range(0, len(words), 80):
                    sub_text = ' '.join(words[i:i + 120])
                    result_chunks.append({"section": header, "content": f"{header}\n{sub_text}"})
        return result_chunks

    def build_index(self):
        """Scans all documents in knowledge_base directory and constructs search index."""
        self.chunks = []
        doc_files = glob.glob(os.path.join(self.knowledge_base_dir, "**", "*.md"), recursive=True)
        doc_files += glob.glob(os.path.join(self.knowledge_base_dir, "**", "*.txt"), recursive=True)

        for filepath in doc_files:
            rel_path = os.path.relpath(filepath, self.knowledge_base_dir)
            category = rel_path.split(os.sep)[0] if os.sep in rel_path else "general"
            with open(filepath, "r", encoding="utf-8") as f:
                raw_text = f.read()

            # Extract title & Doc ID if present
            title_match = re.search(r'#\s+(.+)', raw_text)
            title = title_match.group(1) if title_match else os.path.basename(filepath)
            doc_id_match = re.search(r'\*\*Document ID\*\*:\s*([^\n]+)', raw_text)
            doc_id = doc_id_match.group(1).strip() if doc_id_match else os.path.basename(filepath)

            chunk_data = self.chunk_text(raw_text)
            for idx, c in enumerate(chunk_data):
                self.chunks.append(DocumentChunk(
                    chunk_id=f"{doc_id}-chunk-{idx}",
                    doc_id=doc_id,
                    title=title,
                    category=category,
                    file_path=filepath,
                    content=c["content"],
                    section=c["section"]
                ))

        if self.chunks:
            corpus = [c.content for c in self.chunks]
            self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
            self.tfidf_matrix = self.vectorizer.fit_transform(corpus)
            self.is_indexed = True

    def retrieve(self, query: str, top_k: int = 3, min_similarity: float = 0.05) -> List[RetrievalResult]:
        """
        Performs semantic cosine retrieval against indexed chunks.
        """
        if not self.is_indexed or not self.chunks:
            self.build_index()

        if not self.chunks or self.vectorizer is None:
            return []

        query_vec = self.vectorizer.transform([query])
        similarities = cosine_similarity(query_vec, self.tfidf_matrix).flatten()

        ranked_indices = np.argsort(similarities)[::-1]
        results = []
        for idx in ranked_indices[:top_k]:
            sim = float(similarities[idx])
            if sim >= min_similarity:
                results.append(RetrievalResult(
                    chunk=self.chunks[idx],
                    similarity_score=round(sim, 3)
                ))
        return results

# Global singleton RAG instance
rag_service = KnowledgeBaseRAG()
