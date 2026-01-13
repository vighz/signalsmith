import { formatDate } from '../lib/api';

/**
 * Citations component for RAG answers
 */
export default function Citations({ citations }) {
  if (!citations || citations.length === 0) {
    return null;
  }

  return (
    <div className="mt-4 pt-4 border-t border-slate-800">
      <h4 className="text-sm font-medium text-slate-400 mb-3">Sources</h4>
      <div className="space-y-2">
        {citations.map((citation) => (
          <a
            key={citation.index}
            href={citation.url}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-start gap-3 p-3 rounded-lg bg-slate-800/50 
                       hover:bg-slate-800 transition-colors group"
          >
            <span className="flex-shrink-0 w-6 h-6 rounded-full bg-blue-500/20 
                           text-blue-400 text-xs font-medium flex items-center 
                           justify-center border border-blue-500/30">
              {citation.index}
            </span>
            <div className="flex-1 min-w-0">
              <p className="text-sm text-white group-hover:text-blue-400 
                          transition-colors truncate">
                {citation.title}
              </p>
              <p className="text-xs text-slate-500 mt-0.5">
                {citation.source} • {formatDate(citation.published_at)}
              </p>
            </div>
            <svg 
              className="w-4 h-4 text-slate-600 group-hover:text-blue-400 
                        transition-colors flex-shrink-0 mt-0.5"
              fill="none" 
              viewBox="0 0 24 24" 
              stroke="currentColor"
            >
              <path 
                strokeLinecap="round" 
                strokeLinejoin="round" 
                strokeWidth={2} 
                d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" 
              />
            </svg>
          </a>
        ))}
      </div>
    </div>
  );
}
