import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import PageContainer from '../components/layout/PageContainer';
import StatusBadge from '../components/ui/StatusBadge';
import api from '../api/client';
import { ArrowLeft, Hash, Layers } from 'lucide-react';

export default function DocumentDetail() {
  const { id } = useParams();
  const [doc, setDoc] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchDoc = async () => {
      try {
        const res = await api.get(`/documents/${id}`);
        setDoc(res.data);
      } catch (err) {
        console.error("Error loading document detail:", err);
      } finally {
        setLoading(false);
      }
    };
    fetchDoc();
  }, [id]);

  if (loading) {
    return (
      <PageContainer title="Loading Document...">
        <div className="p-8 text-center text-gray-400">Loading indexed vector chunks...</div>
      </PageContainer>
    );
  }

  if (!doc) {
    return (
      <PageContainer title="Document Not Found">
        <div className="p-8 text-center text-gray-400">The requested document could not be located.</div>
      </PageContainer>
    );
  }

  return (
    <PageContainer
      title={doc.filename}
      subtitle={`Type: ${doc.document_type} • Indexed Chunks: ${doc.chunk_count}`}
      action={
        <Link
          to="/documents"
          className="px-4 py-2 rounded-xl bg-gray-200 dark:bg-gray-800 hover:bg-gray-300 dark:hover:bg-gray-700 text-gray-900 dark:text-white font-semibold text-sm flex items-center space-x-2 transition-all"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>Back to Documents</span>
        </Link>
      }
    >
      {/* Metadata Header */}
      <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 grid grid-cols-2 md:grid-cols-4 gap-4">
        <div>
          <p className="text-xs text-gray-400 uppercase font-semibold">Document Status</p>
          <div className="mt-1"><StatusBadge status={doc.status} /></div>
        </div>
        <div>
          <p className="text-xs text-gray-400 uppercase font-semibold">File Format</p>
          <p className="text-sm font-bold uppercase text-gray-900 dark:text-white mt-1">{doc.file_type}</p>
        </div>
        <div>
          <p className="text-xs text-gray-400 uppercase font-semibold">File Size</p>
          <p className="text-sm font-bold text-gray-900 dark:text-white mt-1">{(doc.file_size / 1024).toFixed(1)} KB</p>
        </div>
        <div>
          <p className="text-xs text-gray-400 uppercase font-semibold">Qdrant Vectors</p>
          <p className="text-sm font-bold text-indigo-600 dark:text-indigo-400 mt-1">{doc.chunk_count} Indexed</p>
        </div>
      </div>

      {/* Chunk Breakdown List */}
      <div className="space-y-4">
        <h3 className="text-lg font-bold text-gray-900 dark:text-white flex items-center space-x-2">
          <Layers className="h-5 w-5 text-indigo-500" />
          <span>Extracted & Indexed Text Chunks</span>
        </h3>

        {doc.chunks.length === 0 ? (
          <div className="p-8 text-center border-2 border-dashed border-gray-200 dark:border-gray-800 rounded-xl text-gray-400">
            No chunks extracted.
          </div>
        ) : (
          <div className="space-y-3">
            {doc.chunks.map((chunk, idx) => (
              <div
                key={chunk.chunk_id || idx}
                className="p-5 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-2"
              >
                <div className="flex items-center justify-between text-xs font-semibold text-gray-400">
                  <span className="flex items-center space-x-1">
                    <Hash className="h-3.5 w-3.5 text-indigo-500" />
                    <span>Chunk #{idx + 1}</span>
                    {chunk.page_number && <span className="ml-2 px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-600 dark:text-indigo-400">Page {chunk.page_number}</span>}
                  </span>
                  <span className="font-mono text-[11px]">{chunk.chunk_id}</span>
                </div>
                <p className="text-sm text-gray-800 dark:text-gray-200 leading-relaxed font-sans bg-gray-50 dark:bg-gray-800/50 p-3.5 rounded-xl border border-gray-100 dark:border-gray-800">
                  {chunk.text}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>
    </PageContainer>
  );
}
