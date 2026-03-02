/**
 * SignalSmith API Client
 */

// In production (nginx), API calls are proxied to /api
// In development, we need the full URL
const API_BASE = import.meta.env.PROD ? '' : (import.meta.env.VITE_API_URL || 'http://localhost:8000');

/**
 * Send a query to the SignalSmith API
 * @param {string} question - The user's question
 * @param {string} mode - Query mode: 'auto', 'rag', or 'sql'
 * @param {Array} conversationHistory - Prior messages for context (last N turns)
 * @returns {Promise<Object>} Query response
 */
export async function queryAPI(question, mode = 'auto', conversationHistory = []) {
  // Send last 6 messages (3 exchanges) as context; strip non-serializable fields
  const history = conversationHistory
    .slice(-6)
    .filter(m => m.role === 'user' || m.role === 'assistant')
    .map(m => ({ role: m.role, content: String(m.content).slice(0, 2000) }));

  const response = await fetch(`${API_BASE}/api/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, mode, conversation_history: history }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail?.error || `Request failed: ${response.status}`);
  }

  return response.json();
}

/**
 * Get the daily market brief
 * @returns {Promise<Object>} Daily brief with top movers and headlines
 */
export async function getDailyBrief() {
  const response = await fetch(`${API_BASE}/api/daily-brief`);
  
  if (!response.ok) {
    throw new Error('Failed to fetch daily brief');
  }
  
  return response.json();
}

/**
 * Check API health
 * @returns {Promise<Object>} Health status
 */
export async function checkHealth() {
  const response = await fetch(`${API_BASE}/api/health`);
  
  if (!response.ok) {
    throw new Error('API health check failed');
  }
  
  return response.json();
}

/**
 * Format a number as currency
 * @param {number} value - The value to format
 * @returns {string} Formatted currency string
 */
export function formatCurrency(value) {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
}

/**
 * Format a number as percentage
 * @param {number} value - The percentage value
 * @returns {string} Formatted percentage string with sign
 */
export function formatPercent(value) {
  const sign = value >= 0 ? '+' : '';
  return `${sign}${value.toFixed(2)}%`;
}

/**
 * Format large numbers with abbreviations
 * @param {number} value - The number to format
 * @returns {string} Abbreviated number (e.g., 1.2M, 3.4B)
 */
export function formatVolume(value) {
  if (value >= 1e9) return `${(value / 1e9).toFixed(1)}B`;
  if (value >= 1e6) return `${(value / 1e6).toFixed(1)}M`;
  if (value >= 1e3) return `${(value / 1e3).toFixed(1)}K`;
  return value.toString();
}

/**
 * Format a date for display
 * @param {string} dateString - ISO date string
 * @returns {string} Formatted date
 */
export function formatDate(dateString) {
  if (!dateString) return '';
  const date = new Date(dateString);
  return date.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}
