import { useState, useCallback } from 'react';
import { queryAPI } from './lib/api';
import Chat from './components/Chat';
import DailyBrief from './components/DailyBrief';

function App() {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = useCallback(async (question) => {
    setIsLoading(true);

    // Add user message immediately
    setMessages((prev) => [...prev, { role: 'user', content: question }]);

    try {
      const response = await queryAPI(question);
      
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: response.answer,
          citations: response.citations,
          data: response.data,
          sql: response.sql_query,
          latency_ms: response.latency_ms,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `Sorry, I encountered an error: ${err.message}. Please try again.`,
          isError: true,
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  }, []);

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col">
      {/* Header */}
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur-sm sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-500 via-purple-500 to-pink-500 
                           flex items-center justify-center shadow-lg shadow-purple-500/20">
              <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} 
                      d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
            </div>
            <div>
              <h1 className="text-lg font-bold text-white tracking-tight">SignalSmith</h1>
              <p className="text-xs text-slate-500">Market Intelligence Copilot</p>
            </div>
          </div>
          
          <div className="flex items-center gap-4">
            <a 
              href="http://localhost:8001/docs" 
              target="_blank" 
              rel="noopener noreferrer"
              className="text-xs text-slate-500 hover:text-slate-300 transition-colors"
            >
              API Docs
            </a>
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
              Connected
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 flex flex-col max-w-6xl mx-auto w-full">
        {/* Daily Brief Section */}
        <div className="px-4 py-4">
          <DailyBrief />
        </div>

        {/* Chat Section */}
        <div className="flex-1 flex flex-col min-h-0">
          <Chat
            messages={messages}
            onSubmit={handleSubmit}
            isLoading={isLoading}
          />
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800 py-3 px-4">
        <p className="text-center text-xs text-slate-600">
          SignalSmith v0.1.0 • Built with RAG + NL2SQL • 
          <span className="text-slate-500"> Data delayed 15 min</span>
        </p>
      </footer>
    </div>
  );
}

export default App;
