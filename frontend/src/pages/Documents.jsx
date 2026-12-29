import React, { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import PageContainer from '../components/layout/PageContainer';
import StatusBadge from '../components/ui/StatusBadge';
import api from '../api/client';
import { 
  Upload, 
  Search, 
  Filter, 
  Trash2, 
  Eye, 
  FileText
} from 'lucide-react';

export default function Documents() {
  const [documents, setDocuments] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [search, setSearch] = useState('');
  const [filterType, setFilterType] = useState('all');
  const [docTypeInput, setDocTypeInput] = useState('resume');
  const [uploadError, setUploadError] = useState('');

  const loadDocuments = useCallback(async () => {
    try {
      const res = await api.get('/documents', {
        params: { document_type: filterType, search: search }
      });
      setDocuments(res.data);
    } catch (err) {
      console.error("Error loading documents:", err);
    } finally {
      // Keep the current document list visible when a refresh fails.
    }
  }, [filterType, search]);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setUploading(true);
    setUploadError('');

    const formData = new FormData();
    formData.append('file', file);
    formData.append('document_type', docTypeInput);

    try {
      await api.post('/documents/upload', formData);
      await loadDocuments();
    } catch (err) {
      setUploadError(err.response?.data?.detail || 'Failed to upload document.');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleDelete = async (docId) => {
    if (!window.confirm('Are you sure you want to delete this document and remove its vectors?')) return;
    try {
      await api.delete(`/documents/${docId}`);
      setDocuments(documents.filter(d => d.id !== docId));
    } catch (err) {
      console.error("Failed to delete document:", err);
    }
  };

  return (
    <PageContainer
      title="Document Management"
      subtitle="Upload resumes, job descriptions, DSA notes, and interview prep docs to vector index."
    >
      {/* File Upload Dropzone */}
      <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border-2 border-dashed border-indigo-500/30 hover:border-indigo-500 transition-colors space-y-4 text-center">
        <div className="h-12 w-12 rounded-2xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 flex items-center justify-center mx-auto">
          <Upload className="h-6 w-6" />
        </div>
        <div>
          <h3 className="text-base font-bold text-gray-900 dark:text-white">Upload New Document</h3>
          <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">Supported Formats: PDF, DOCX, TXT, Markdown (Max 25MB)</p>
        </div>

        {uploadError && (
          <div className="p-3 rounded-xl bg-rose-500/20 text-rose-300 text-xs font-semibold max-w-md mx-auto">
            {uploadError}
          </div>
        )}

        <div className="flex flex-col sm:flex-row items-center justify-center gap-3 max-w-md mx-auto">
          <select
            value={docTypeInput}
            onChange={(e) => setDocTypeInput(e.target.value)}
            className="px-3.5 py-2.5 rounded-xl bg-gray-100 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 text-sm font-medium text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <option value="resume">Type: Resume</option>
            <option value="job_description">Type: Job Description</option>
            <option value="interview_exp">Type: Interview Experience</option>
            <option value="dsa_notes">Type: DSA Notes</option>
            <option value="cs_notes">Type: CS Subject Notes</option>
            <option value="general">Type: General Material</option>
          </select>

          <label className="cursor-pointer px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm flex items-center space-x-2 shadow-md shadow-indigo-500/20 transition-all disabled:opacity-50">
            <span>{uploading ? 'Processing & Vectorizing...' : 'Select File'}</span>
            <input
              type="file"
              accept=".pdf,.docx,.txt,.md"
              onChange={handleFileUpload}
              disabled={uploading}
              className="hidden"
            />
          </label>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="relative w-full sm:w-80">
          <Search className="absolute left-3.5 top-3 h-4 w-4 text-gray-400" />
          <input
            type="text"
            placeholder="Search documents by name..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 text-sm text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div className="flex items-center space-x-2 w-full sm:w-auto">
          <Filter className="h-4 w-4 text-gray-400" />
          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className="px-3.5 py-2.5 rounded-xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 text-sm text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <option value="all">All Document Types</option>
            <option value="resume">Resumes</option>
            <option value="job_description">Job Descriptions</option>
            <option value="interview_exp">Interview Experiences</option>
            <option value="dsa_notes">DSA Notes</option>
            <option value="cs_notes">CS Notes</option>
          </select>
        </div>
      </div>

      {/* Document List Table */}
      <div className="rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 overflow-hidden shadow-sm">
        {documents.length === 0 ? (
          <div className="p-12 text-center">
            <FileText className="h-10 w-10 text-gray-400 mx-auto mb-3" />
            <h3 className="text-base font-bold text-gray-900 dark:text-white">No documents found</h3>
            <p className="text-xs text-gray-400 mt-1">Upload a document above to begin chunking and RAG vector indexing.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-gray-600 dark:text-gray-300">
              <thead className="bg-gray-50 dark:bg-gray-800/60 text-xs font-semibold uppercase text-gray-400 border-b border-gray-200 dark:border-gray-800">
                <tr>
                  <th className="px-6 py-4">Filename</th>
                  <th className="px-6 py-4">Type</th>
                  <th className="px-6 py-4">Status</th>
                  <th className="px-6 py-4">Chunks</th>
                  <th className="px-6 py-4">Upload Date</th>
                  <th className="px-6 py-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200 dark:divide-gray-800">
                {documents.map((doc) => (
                  <tr key={doc.id} className="hover:bg-gray-50 dark:hover:bg-gray-800/40 transition-colors">
                    <td className="px-6 py-4 font-semibold text-gray-900 dark:text-white flex items-center space-x-3">
                      <FileText className="h-5 w-5 text-indigo-500 shrink-0" />
                      <span className="truncate max-w-xs">{doc.filename}</span>
                    </td>
                    <td className="px-6 py-4">
                      <span className="px-2.5 py-1 rounded-full text-xs font-medium bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 border border-gray-200 dark:border-gray-700 uppercase">
                        {doc.document_type}
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      <StatusBadge status={doc.status} />
                    </td>
                    <td className="px-6 py-4 font-mono font-medium text-gray-900 dark:text-white">
                      {doc.chunk_count}
                    </td>
                    <td className="px-6 py-4 text-xs text-gray-400">
                      {new Date(doc.upload_date).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-4 text-right space-x-2">
                      <Link
                        to={`/documents/${doc.id}`}
                        className="inline-flex p-2 rounded-lg text-gray-500 hover:text-indigo-600 dark:hover:text-indigo-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
                        title="View Chunks"
                      >
                        <Eye className="h-4 w-4" />
                      </Link>
                      <button
                        onClick={() => handleDelete(doc.id)}
                        className="inline-flex p-2 rounded-lg text-gray-500 hover:text-rose-600 dark:hover:text-rose-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
                        title="Delete Document"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </PageContainer>
  );
}
