import { useState, useRef, useEffect } from 'react';
import Message from './Message';

/**
 * Chat interface component
 */
export default function Chat({ messages, onSubmit, isLoading, onFeedback }) {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  // Focus input on mount
  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (input.trim() && !isLoading) {
      onSubmit(input.trim());
      setInput('');
    }
  };

  // Example queries for empty state
  const exampleQueries = [
    "What were the top gainers yesterday?",
    "Show me NVDA price history for the last week",
    "Which stocks dropped the most today?",
    "Compare AAPL and MSFT performance",
  ];

  return (
    <div className="flex flex-col h-full">
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto px-4 py-6 space-y-6">
        {messages.length === 0 ? (
          // Empty state
          <div className="flex flex-col items-center justify-center h-full text-center">
            <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-blue-500 to-purple-600 
                           flex items-center justify-center mb-6 shadow-lg shadow-blue-500/20">
              <svg className="w-8 h-8 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} 
                      d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
            </div>
            <h2 className="text-2xl font-semibold text-white mb-2">
              What would you like to know?
            </h2>
            <p className="text-slate-400 mb-8 max-w-md">
              Ask about stock prices, market movers, or recent news. 
              I'll fetch real-time data and provide sourced answers.
            </p>
            
            {/* Example queries */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 max-w-xl">
              {exampleQueries.map((query) => (
                <button
                  key={query}
                  onClick={() => {
                    setInput(query);
                    inputRef.current?.focus();
                  }}
                  className="text-left px-4 py-3 rounded-xl bg-slate-800/50 border border-slate-700
                           hover:bg-slate-800 hover:border-slate-600 transition-all duration-200
                           text-sm text-slate-300 hover:text-white"
                >
                  {query}
                </button>
              ))}
            </div>
          </div>
        ) : (
          // Messages list
          <>
            {messages.map((message, index) => (
              <Message key={index} message={message} onFeedback={onFeedback} />
            ))}
            {isLoading && <Message message={{}} isLoading />}
            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      {/* Input Area */}
      <div className="border-t border-slate-800 bg-slate-900/50 backdrop-blur-sm p-4">
        <form onSubmit={handleSubmit} className="max-w-4xl mx-auto">
          <div className="relative flex items-center">
            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about stocks, prices, or market news..."
              disabled={isLoading}
              className="input pr-24"
            />
            <button
              type="submit"
              disabled={!input.trim() || isLoading}
              className="absolute right-2 btn-primary py-2 px-4 flex items-center gap-2"
            >
              {isLoading ? (
                <>
                  <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" 
                            stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" 
                          d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  <span className="hidden sm:inline">Thinking...</span>
                </>
              ) : (
                <>
                  <span className="hidden sm:inline">Send</span>
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} 
                          d="M14 5l7 7m0 0l-7 7m7-7H3" />
                  </svg>
                </>
              )}
            </button>
          </div>
          <p className="text-xs text-slate-600 mt-2 text-center">
            SignalSmith analyzes real market data. Always verify important financial decisions.
          </p>
        </form>
      </div>
    </div>
  );
}
