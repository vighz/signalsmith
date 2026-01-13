import { useState, useEffect } from 'react';
import { getDailyBrief, formatCurrency, formatPercent, formatVolume, formatDate } from '../lib/api';
import LoadingSkeleton from './LoadingSkeleton';

/**
 * Daily market brief component showing top movers and headlines
 */
export default function DailyBrief() {
  const [brief, setBrief] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [isExpanded, setIsExpanded] = useState(true);

  useEffect(() => {
    loadBrief();
  }, []);

  const loadBrief = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await getDailyBrief();
      setBrief(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  if (error) {
    return (
      <div className="card p-4 border-red-500/30">
        <div className="flex items-center justify-between">
          <p className="text-red-400 text-sm">Failed to load market brief</p>
          <button 
            onClick={loadBrief}
            className="text-xs text-slate-400 hover:text-white"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="card overflow-hidden">
      {/* Header */}
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full px-4 py-3 flex items-center justify-between 
                   hover:bg-slate-800/30 transition-colors"
      >
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-amber-500 to-orange-600 
                         flex items-center justify-center">
            <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} 
                    d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
            </svg>
          </div>
          <div className="text-left">
            <h3 className="text-sm font-semibold text-white">Market Brief</h3>
            <p className="text-xs text-slate-500">
              {brief ? formatDate(brief.date) : 'Loading...'}
            </p>
          </div>
        </div>
        <svg 
          className={`w-5 h-5 text-slate-500 transition-transform duration-200 
                     ${isExpanded ? 'rotate-180' : ''}`}
          fill="none" viewBox="0 0 24 24" stroke="currentColor"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {/* Content */}
      {isExpanded && (
        <div className="px-4 pb-4 pt-2 border-t border-slate-800/50">
          {isLoading ? (
            <LoadingSkeleton type="brief" />
          ) : brief ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Top Gainers */}
              <div>
                <h4 className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-3 
                             flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-emerald-500" />
                  Top Gainers
                </h4>
                {brief.top_gainers.length > 0 ? (
                  <div className="space-y-2">
                    {brief.top_gainers.slice(0, 4).map((stock) => (
                      <div 
                        key={stock.ticker}
                        className="flex items-center justify-between p-2 rounded-lg 
                                 bg-emerald-500/5 border border-emerald-500/10"
                      >
                        <div>
                          <span className="font-mono font-semibold text-white">
                            {stock.ticker}
                          </span>
                          <span className="text-xs text-slate-500 ml-2">
                            {formatCurrency(stock.close)}
                          </span>
                        </div>
                        <div className="text-right">
                          <span className="badge-gain">
                            {formatPercent(stock.change_pct)}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-slate-600">No gainers today</p>
                )}
              </div>

              {/* Top Losers */}
              <div>
                <h4 className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-3
                             flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-red-500" />
                  Top Losers
                </h4>
                {brief.top_losers.length > 0 ? (
                  <div className="space-y-2">
                    {brief.top_losers.slice(0, 4).map((stock) => (
                      <div 
                        key={stock.ticker}
                        className="flex items-center justify-between p-2 rounded-lg 
                                 bg-red-500/5 border border-red-500/10"
                      >
                        <div>
                          <span className="font-mono font-semibold text-white">
                            {stock.ticker}
                          </span>
                          <span className="text-xs text-slate-500 ml-2">
                            {formatCurrency(stock.close)}
                          </span>
                        </div>
                        <div className="text-right">
                          <span className="badge-loss">
                            {formatPercent(stock.change_pct)}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-slate-600">No losers today</p>
                )}
              </div>
            </div>
          ) : null}

          {/* Headlines */}
          {brief?.headlines?.length > 0 && (
            <div className="mt-4 pt-4 border-t border-slate-800/50">
              <h4 className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-3">
                Recent Headlines
              </h4>
              <div className="space-y-2">
                {brief.headlines.slice(0, 3).map((headline, idx) => (
                  <a
                    key={idx}
                    href={headline.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="block p-2 rounded-lg hover:bg-slate-800/50 transition-colors"
                  >
                    <p className="text-sm text-slate-300 line-clamp-1">{headline.title}</p>
                    <p className="text-xs text-slate-600 mt-0.5">
                      {headline.source} • {headline.tickers?.join(', ')}
                    </p>
                  </a>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
