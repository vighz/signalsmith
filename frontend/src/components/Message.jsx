import { useState } from 'react';
import Citations from './Citations';
import ResultsTable from './ResultsTable';
import LoadingSkeleton from './LoadingSkeleton';

/**
 * Single message in the chat
 */
export default function Message({ message, isLoading = false, onFeedback }) {
  const [feedback, setFeedback] = useState(null);
  const [copied, setCopied] = useState(false);
  const isUser = message.role === 'user';

  const handleFeedback = (type) => {
    setFeedback(type);
    onFeedback?.(message, type);
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy:', err);
    }
  };

  if (isLoading) {
    return (
      <div className="flex gap-4 animate-fade-in">
        <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 
                       flex-shrink-0 flex items-center justify-center">
          <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} 
                  d="M13 10V3L4 14h7v7l9-11h-7z" />
          </svg>
        </div>
        <div className="flex-1 card p-4">
          <LoadingSkeleton type="text" rows={3} />
        </div>
      </div>
    );
  }

  return (
    <div className={`flex gap-4 animate-slide-up ${isUser ? 'flex-row-reverse' : ''}`}>
      {/* Avatar */}
      <div className={`w-8 h-8 rounded-full flex-shrink-0 flex items-center justify-center
                      ${isUser 
                        ? 'bg-slate-700' 
                        : 'bg-gradient-to-br from-blue-500 to-purple-600'}`}>
        {isUser ? (
          <svg className="w-4 h-4 text-slate-300" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} 
                  d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
          </svg>
        ) : (
          <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} 
                  d="M13 10V3L4 14h7v7l9-11h-7z" />
          </svg>
        )}
      </div>

      {/* Message Content */}
      <div className={`flex-1 max-w-[85%] ${isUser ? 'text-right' : ''}`}>
        <div className={`inline-block text-left rounded-2xl px-4 py-3
                        ${isUser 
                          ? 'bg-blue-600 text-white' 
                          : 'card'
                        }
                        ${message.isError ? 'border-red-500/50 bg-red-500/10' : ''}`}>
          {/* Message Text */}
          <div className={`text-sm leading-relaxed whitespace-pre-wrap
                          ${isUser ? 'text-white' : 'text-slate-200'}`}>
            {message.content}
          </div>

          {/* SQL Results Table */}
          {message.data && message.data.length > 0 && (
            <ResultsTable data={message.data} sql={message.sql} />
          )}

          {/* Citations for RAG */}
          {message.citations && message.citations.length > 0 && (
            <Citations citations={message.citations} />
          )}
        </div>

        {/* Action bar for assistant messages */}
        {!isUser && !message.isError && (
          <div className="flex items-center gap-2 mt-2">
            {/* Latency indicator */}
            {message.latency_ms && (
              <span className="text-xs text-slate-600">
                {message.latency_ms}ms
              </span>
            )}
            
            <div className="flex items-center gap-1 ml-auto">
              {/* Copy button */}
              <button
                onClick={handleCopy}
                className="p-1.5 rounded-lg text-slate-500 hover:text-slate-300 
                         hover:bg-slate-800 transition-colors"
                title="Copy response"
              >
                {copied ? (
                  <svg className="w-4 h-4 text-emerald-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                ) : (
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} 
                          d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                  </svg>
                )}
              </button>

              {/* Thumbs up */}
              <button
                onClick={() => handleFeedback('up')}
                className={`p-1.5 rounded-lg transition-colors ${
                  feedback === 'up'
                    ? 'text-emerald-400 bg-emerald-500/10'
                    : 'text-slate-500 hover:text-slate-300 hover:bg-slate-800'
                }`}
                title="Good response"
              >
                <svg className="w-4 h-4" fill={feedback === 'up' ? 'currentColor' : 'none'} viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} 
                        d="M14 10h4.764a2 2 0 011.789 2.894l-3.5 7A2 2 0 0115.263 21h-4.017c-.163 0-.326-.02-.485-.06L7 20m7-10V5a2 2 0 00-2-2h-.095c-.5 0-.905.405-.905.905 0 .714-.211 1.412-.608 2.006L7 11v9m7-10h-2M7 20H5a2 2 0 01-2-2v-6a2 2 0 012-2h2.5" />
                </svg>
              </button>

              {/* Thumbs down */}
              <button
                onClick={() => handleFeedback('down')}
                className={`p-1.5 rounded-lg transition-colors ${
                  feedback === 'down'
                    ? 'text-red-400 bg-red-500/10'
                    : 'text-slate-500 hover:text-slate-300 hover:bg-slate-800'
                }`}
                title="Poor response"
              >
                <svg className="w-4 h-4" fill={feedback === 'down' ? 'currentColor' : 'none'} viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} 
                        d="M10 14H5.236a2 2 0 01-1.789-2.894l3.5-7A2 2 0 018.736 3h4.018a2 2 0 01.485.06l3.76.94m-7 10v5a2 2 0 002 2h.096c.5 0 .905-.405.905-.904 0-.715.211-1.413.608-2.008L17 13V4m-7 10h2m5-10h2a2 2 0 012 2v6a2 2 0 01-2 2h-2.5" />
                </svg>
              </button>
            </div>
          </div>
        )}

        {/* Error message latency only */}
        {message.isError && message.latency_ms && (
          <p className="text-xs text-slate-600 mt-1">
            {message.latency_ms}ms
          </p>
        )}
      </div>
    </div>
  );
}
