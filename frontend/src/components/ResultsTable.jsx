import { formatCurrency, formatPercent, formatVolume } from '../lib/api';

/**
 * Results table for SQL query data
 */
export default function ResultsTable({ data, sql }) {
  if (!data || data.length === 0) {
    return (
      <div className="text-center py-8 text-slate-500">
        No data to display
      </div>
    );
  }

  const columns = Object.keys(data[0]);

  // Format cell value based on column name
  const formatCell = (value, column) => {
    if (value === null || value === undefined) return '—';
    
    const col = column.toLowerCase();
    
    // Price columns
    if (['open', 'high', 'low', 'close', 'price'].includes(col)) {
      return formatCurrency(value);
    }
    
    // Percentage columns
    if (col.includes('pct') || col.includes('percent') || col.includes('change')) {
      const numValue = parseFloat(value);
      return (
        <span className={numValue >= 0 ? 'text-gain' : 'text-loss'}>
          {formatPercent(numValue)}
        </span>
      );
    }
    
    // Volume columns
    if (col === 'volume' || col.includes('vol')) {
      return formatVolume(value);
    }
    
    // Date columns
    if (col === 'date' || col.includes('_at')) {
      if (typeof value === 'string' && value.includes('T')) {
        return new Date(value).toLocaleDateString();
      }
      return value;
    }
    
    // Default: return as-is
    return typeof value === 'number' ? value.toLocaleString() : value;
  };

  // Format column header
  const formatHeader = (column) => {
    return column
      .replace(/_/g, ' ')
      .replace(/\b\w/g, (c) => c.toUpperCase());
  };

  return (
    <div className="mt-4">
      {/* SQL Query Display */}
      {sql && (
        <details className="mb-4">
          <summary className="text-xs text-slate-500 cursor-pointer hover:text-slate-400">
            View SQL Query
          </summary>
          <pre className="mt-2 p-3 bg-slate-800 rounded-lg text-xs text-slate-300 
                         overflow-x-auto font-mono">
            {sql}
          </pre>
        </details>
      )}

      {/* Data Table */}
      <div className="overflow-x-auto rounded-lg border border-slate-800">
        <table className="min-w-full divide-y divide-slate-800">
          <thead className="bg-slate-800/50">
            <tr>
              {columns.map((column) => (
                <th
                  key={column}
                  className="px-4 py-3 text-left text-xs font-medium text-slate-400 
                           uppercase tracking-wider"
                >
                  {formatHeader(column)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/50">
            {data.map((row, rowIdx) => (
              <tr 
                key={rowIdx} 
                className="hover:bg-slate-800/30 transition-colors"
              >
                {columns.map((column) => (
                  <td
                    key={column}
                    className="px-4 py-3 whitespace-nowrap text-sm text-slate-300"
                  >
                    {formatCell(row[column], column)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      
      <p className="mt-2 text-xs text-slate-600">
        {data.length} row{data.length !== 1 ? 's' : ''} returned
      </p>
    </div>
  );
}
