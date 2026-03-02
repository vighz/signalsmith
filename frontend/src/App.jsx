import { useState, useCallback, useEffect } from 'react';
import { queryAPI, checkHealth } from './lib/api';
import Chat from './components/Chat';
import DailyBrief from './components/DailyBrief';

function App() {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState('checking');

  // Check API health on mount
  useEffect(() => {
    const checkConnection = async () => {
      try {
        const health = await checkHealth();
        setConnectionStatus(health.database === 'connected' ? 'connected' : 'degraded');
      } catch {
        setConnectionStatus('disconnected');
      }
    };

    checkConnection();
    // Check every 30 seconds
    const interval = setInterval(checkConnection, 30000);
    return () => clearInterval(interval);
  }, []);

  const handleSubmit = useCallback(async (question) => {
    setIsLoading(true);

    // Capture history before adding the new user message
    const historySnapshot = messages;

    // Add user message immediately
    setMessages((prev) => [...prev, { role: 'user', content: question }]);

    try {
      const response = await queryAPI(question, 'auto', historySnapshot);
      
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
          content: getErrorMessage(err),
          isError: true,
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const handleFeedback = useCallback((message, type) => {
    // Log feedback (in production, this would go to an API)
    console.log('Feedback:', { message: message.content?.slice(0, 50), type });
    // Could also show a toast notification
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
              href="http://localhost:8000/docs" 
              target="_blank" 
              rel="noopener noreferrer"
              className="text-xs text-slate-500 hover:text-slate-300 transition-colors hidden sm:block"
            >
              API Docs
            </a>
            <ConnectionStatus status={connectionStatus} />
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
            onFeedback={handleFeedback}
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

/**
 * Connection status indicator component
 */
function ConnectionStatus({ status }) {
  const statusConfig = {
    checking: { color: 'bg-yellow-500', text: 'Connecting...', animate: true },
    connected: { color: 'bg-emerald-500', text: 'Connected', animate: true },
    degraded: { color: 'bg-yellow-500', text: 'Degraded', animate: false },
    disconnected: { color: 'bg-red-500', text: 'Disconnected', animate: false },
  };

  const config = statusConfig[status] || statusConfig.disconnected;

  return (
    <div className="flex items-center gap-2 text-xs text-slate-500">
      <span className={`w-2 h-2 rounded-full ${config.color} ${config.animate ? 'animate-pulse' : ''}`} />
      <span className="hidden sm:inline">{config.text}</span>
    </div>
  );
}

/**
 * Get user-friendly error message
 */
function getErrorMessage(error) {
  const message = error.message?.toLowerCase() || '';
  
  if (message.includes('api key') || message.includes('unauthorized')) {
    return "I'm having trouble connecting to the AI service. Please check that your API key is configured correctly.";
  }
  
  if (message.includes('network') || message.includes('fetch')) {
    return "I couldn't reach the server. Please check your internet connection and try again.";
  }
  
  if (message.includes('timeout')) {
    return "The request took too long. Please try a simpler question or try again in a moment.";
  }
  
  if (message.includes('rate limit')) {
    return "We've hit the rate limit. Please wait a moment before trying again.";
  }
  
  return `Sorry, something went wrong: ${error.message}. Please try again.`;
}

export default App;
