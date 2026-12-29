import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import PageContainer from '../components/layout/PageContainer';
import CitationBadge from '../components/chat/CitationBadge';
import api from '../api/client';
import { 
  Send, 
  Plus, 
  Trash2, 
  Copy, 
  Check, 
  RotateCcw, 
  MessageSquare, 
  Sparkles, 
  User, 
  Bot,
  FileText
} from 'lucide-react';

export default function Chat() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [conversations, setConversations] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [selectedDocumentId, setSelectedDocumentId] = useState('');
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [copiedId, setCopiedId] = useState(null);
  const messagesEndRef = useRef(null);

  const loadConversations = async () => {
    try {
      const res = await api.get('/chat/conversations');
      setConversations(res.data);
    } catch (err) {
      console.error("Error loading conversations:", err);
    }
  };

  const loadMessages = async (convId) => {
    if (!convId) {
      setMessages([]);
      return;
    }
    try {
      const res = await api.get(`/chat/conversations/${convId}/messages`);
      setMessages(res.data);
    } catch (err) {
      console.error("Error loading messages:", err);
    }
  };

  const loadDocuments = async () => {
    try {
      const res = await api.get('/documents');
      setDocuments(res.data.filter((document) => document.status === 'Indexed'));
    } catch (err) {
      console.error('Error loading documents for chat selection:', err);
    }
  };

  useEffect(() => {
    loadConversations();
    loadDocuments();
  }, []);

  useEffect(() => {
    if (id) {
      loadMessages(id);
    } else {
      setMessages([]);
    }
  }, [id]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSend = async (e) => {
    e?.preventDefault();
    if (!input.trim() || loading) return;

    const userText = input.trim();
    setInput('');

    // Optimistic UI append
    const tempUserMsg = {
      id: `temp_${Date.now()}`,
      sender: 'user',
      text: userText,
      citations: [],
      created_at: new Date().toISOString()
    };
    setMessages((prev) => [...prev, tempUserMsg]);
    setLoading(true);

    try {
      const res = await api.post('/chat/send', {
        conversation_id: id || null,
        message: userText,
        document_ids: selectedDocumentId ? [selectedDocumentId] : null,
      });

      const { conversation_id, message: asstMsg } = res.data;

      if (!id) {
        navigate(`/chat/${conversation_id}`);
        await loadConversations();
      } else {
        setMessages((prev) => [...prev, asstMsg]);
      }
    } catch (err) {
      console.error("Failed to send message:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = (text, msgId) => {
    navigator.clipboard.writeText(text);
    setCopiedId(msgId);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleRegenerate = async () => {
    if (messages.length === 0 || loading) return;
    const lastUserMsg = [...messages].reverse().find(m => m.sender === 'user');
    if (!lastUserMsg) return;

    setInput(lastUserMsg.text);
  };

  const handleClearConversation = async () => {
    if (!id || !window.confirm("Clear this conversation?")) return;
    try {
      await api.delete(`/chat/conversations/${id}`);
      navigate('/chat');
      await loadConversations();
    } catch (err) {
      console.error("Failed to clear conversation:", err);
    }
  };

  return (
    <PageContainer
      title="RAG Grounded Chat"
      subtitle="Ask questions grounded strictly in your uploaded resumes, job descriptions, DSA notes, and interview materials."
      action={
        <div className="flex items-center space-x-2">
          {id && (
            <button
              onClick={handleClearConversation}
              className="px-3 py-2 rounded-xl border border-rose-500/30 text-rose-600 dark:text-rose-400 hover:bg-rose-500/10 text-xs font-semibold flex items-center space-x-1.5 transition-colors"
            >
              <Trash2 className="h-4 w-4" />
              <span>Clear Chat</span>
            </button>
          )}
          <button
            onClick={() => navigate('/chat')}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-xs flex items-center space-x-1.5 shadow-md shadow-indigo-500/20 transition-all"
          >
            <Plus className="h-4 w-4" />
            <span>New Chat</span>
          </button>
        </div>
      }
    >
      <div className="h-[calc(100vh-210px)] flex gap-6">
        {/* Conversation History Sidebar */}
        <div className="w-64 border border-gray-200 dark:border-gray-800 rounded-2xl bg-white dark:bg-gray-900 p-4 flex flex-col justify-between shrink-0 hidden lg:flex">
          <div className="space-y-2 overflow-y-auto pr-1">
            <p className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2">History Threads</p>
            {conversations.length === 0 ? (
              <p className="text-xs text-gray-400 italic">No previous threads</p>
            ) : (
              conversations.map((c) => (
                <button
                  key={c.id}
                  onClick={() => navigate(`/chat/${c.id}`)}
                  className={`w-full text-left p-3 rounded-xl text-xs font-medium transition-all flex items-center space-x-2.5 truncate ${
                    id === c.id
                      ? 'bg-indigo-600 text-white font-semibold shadow-sm'
                      : 'text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800'
                  }`}
                >
                  <MessageSquare className="h-4 w-4 shrink-0" />
                  <span className="truncate">{c.title}</span>
                </button>
              ))
            )}
          </div>
        </div>

        {/* Main Chat Stream Area */}
        <div className="flex-1 flex flex-col border border-gray-200 dark:border-gray-800 rounded-2xl bg-white dark:bg-gray-900 overflow-hidden shadow-sm">
          {/* Messages Container */}
          <div className="flex-1 overflow-y-auto p-6 space-y-6">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center p-8 space-y-4">
                <div className="h-14 w-14 rounded-2xl bg-gradient-to-tr from-indigo-500 to-purple-600 flex items-center justify-center text-white shadow-xl shadow-indigo-500/20">
                  <Sparkles className="h-7 w-7" />
                </div>
                <div className="max-w-md">
                  <h3 className="text-lg font-bold text-gray-900 dark:text-white">Ask CareerPath AI</h3>
                  <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                    Try asking: <br />
                    • "What skills am I missing for the uploaded Job Description?" <br />
                    • "Summarize my resume experience and key accomplishments." <br />
                    • "Generate 5 DSA questions based on my DSA notes."
                  </p>
                </div>
              </div>
            ) : (
              messages.map((m) => (
                <div
                  key={m.id}
                  className={`flex space-x-3.5 ${m.sender === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  {m.sender === 'assistant' && (
                    <div className="h-8 w-8 rounded-xl bg-indigo-600 text-white flex items-center justify-center shrink-0 shadow-md shadow-indigo-500/20 mt-1">
                      <Bot className="h-4 w-4" />
                    </div>
                  )}

                  <div
                    className={`max-w-2xl rounded-2xl p-4 space-y-2 text-sm leading-relaxed ${
                      m.sender === 'user'
                        ? 'bg-indigo-600 text-white font-medium rounded-tr-none'
                        : 'bg-gray-100 dark:bg-gray-800/80 text-gray-900 dark:text-gray-100 border border-gray-200 dark:border-gray-700/60 rounded-tl-none'
                    }`}
                  >
                    {m.sender === 'user' ? (
                      <p>{m.text}</p>
                    ) : (
                      <>
                        <div className="prose dark:prose-invert text-sm max-w-none">
                          <ReactMarkdown remarkPlugins={[remarkGfm]}>
                            {m.text}
                          </ReactMarkdown>
                        </div>
                        <CitationBadge citations={m.citations} />

                        <div className="pt-2 flex items-center justify-end space-x-2 text-xs text-gray-400 border-t border-gray-200/50 dark:border-gray-700/40 mt-3">
                          <button
                            onClick={() => handleCopy(m.text, m.id)}
                            className="flex items-center space-x-1 hover:text-indigo-500 transition-colors"
                          >
                            {copiedId === m.id ? <Check className="h-3.5 w-3.5 text-emerald-500" /> : <Copy className="h-3.5 w-3.5" />}
                            <span>{copiedId === m.id ? 'Copied' : 'Copy'}</span>
                          </button>
                          <button
                            onClick={handleRegenerate}
                            className="flex items-center space-x-1 hover:text-indigo-500 transition-colors ml-2"
                          >
                            <RotateCcw className="h-3.5 w-3.5" />
                            <span>Regenerate</span>
                          </button>
                        </div>
                      </>
                    )}
                  </div>

                  {m.sender === 'user' && (
                    <div className="h-8 w-8 rounded-xl bg-purple-600 text-white flex items-center justify-center shrink-0 shadow-md shadow-purple-500/20 mt-1">
                      <User className="h-4 w-4" />
                    </div>
                  )}
                </div>
              ))
            )}

            {loading && (
              <div className="flex space-x-3.5">
                <div className="h-8 w-8 rounded-xl bg-indigo-600 text-white flex items-center justify-center shrink-0 shadow-md animate-pulse">
                  <Bot className="h-4 w-4" />
                </div>
                <div className="p-4 rounded-2xl bg-gray-100 dark:bg-gray-800/80 border border-gray-200 dark:border-gray-700/60 text-xs font-semibold text-gray-500 flex items-center space-x-2">
                  <div className="h-2 w-2 rounded-full bg-indigo-500 animate-ping"></div>
                  <span>RAG agent retrieving vector chunks & generating answer...</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Chat Input Bar */}
          <form onSubmit={handleSend} className="p-4 border-t border-gray-200 dark:border-gray-800 bg-gray-50 dark:bg-gray-900/60 space-y-3">
            <div className="flex items-center gap-2 text-xs text-gray-500 dark:text-gray-400">
              <FileText className="h-4 w-4 text-indigo-500" />
              <label htmlFor="chat-document" className="font-semibold">Answer from</label>
              <select
                id="chat-document"
                value={selectedDocumentId}
                onChange={(event) => setSelectedDocumentId(event.target.value)}
                className="min-w-0 flex-1 max-w-md rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 px-3 py-2 text-xs text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <option value="">All uploaded documents</option>
                {documents.map((document) => (
                  <option key={document.id} value={document.id}>
                    {document.filename} ({document.document_type})
                  </option>
                ))}
              </select>
            </div>
            <div className="flex items-center space-x-3">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={selectedDocumentId ? 'Ask about the selected file...' : 'Ask a question about your uploaded career materials...'}
                className="flex-1 px-4 py-3 rounded-xl bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 text-sm text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            <button
              type="submit"
              disabled={!input.trim() || loading}
              className="p-3 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold shadow-md shadow-indigo-500/20 transition-all disabled:opacity-50"
            >
              <Send className="h-5 w-5" />
            </button>
            </div>
          </form>
        </div>
      </div>
    </PageContainer>
  );
}
