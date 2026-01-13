import Citations from './Citations';
import ResultsTable from './ResultsTable';
import LoadingSkeleton from './LoadingSkeleton';

/**
 * Single message in the chat
 */
export default function Message({ message, isLoading = false }) {
  const isUser = message.role === 'user';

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

        {/* Latency indicator */}
        {message.latency_ms && (
          <p className="text-xs text-slate-600 mt-1">
            {message.latency_ms}ms
          </p>
        )}
      </div>
    </div>
  );
}
