import React, { useState } from 'react';
import { FileText, ChevronDown, ChevronUp } from 'lucide-react';

export default function CitationBadge({ citations }) {
  const [isOpen, setIsOpen] = useState(false);

  if (!citations || citations.length === 0) return null;

  return (
    <div className="mt-3 pt-3 border-t border-gray-200 dark:border-gray-800">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center space-x-2 text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:underline focus:outline-none"
      >
        <FileText className="h-3.5 w-3.5" />
        <span>Sources ({citations.length})</span>
        {isOpen ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
      </button>

      {isOpen && (
        <div className="mt-2 space-y-2">
          {citations.map((c, i) => (
            <div
              key={i}
              className="p-2.5 rounded-xl bg-gray-100 dark:bg-gray-800/80 border border-gray-200 dark:border-gray-700/60 text-xs text-gray-700 dark:text-gray-300 space-y-1"
            >
              <div className="flex items-center justify-between font-semibold text-indigo-700 dark:text-indigo-300">
                <span className="truncate">Source: {c.filename} {c.page_number ? `— Page ${c.page_number}` : ''}</span>
                {c.score && <span className="text-[10px] text-gray-400">Score: {Math.round(c.score * 100)}%</span>}
              </div>
              <p className="italic text-gray-600 dark:text-gray-400 line-clamp-2">"{c.snippet}"</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
