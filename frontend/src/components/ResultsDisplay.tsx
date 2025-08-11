import React, { useState, useMemo } from 'react';
import { useAppContext } from '../context/AppContext';
import { QueryResult, ColumnInfo } from '../types';
import './ResultsDisplay.css';

interface ResultsDisplayProps {
  result?: QueryResult;
  onExport?: (format: 'csv' | 'json', data: any[]) => void;
}

type SortDirection = 'asc' | 'desc' | null;

interface SortConfig {
  column: string;
  direction: SortDirection;
}

const ResultsDisplay: React.FC<ResultsDisplayProps> = ({ result, onExport }) => {
  const { state } = useAppContext();
  const [sortConfig, setSortConfig] = useState<SortConfig>({ column: '', direction: null });
  const [filterText, setFilterText] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(25);
  const [selectedColumns, setSelectedColumns] = useState<string[]>([]);

  // Use result from props or state
  const queryResult = result || state.currentResult;

  // Initialize selected columns when result changes
  React.useEffect(() => {
    if (queryResult?.columns && selectedColumns.length === 0) {
      setSelectedColumns(queryResult.columns.map(col => col.name));
    }
  }, [queryResult?.columns, selectedColumns.length]);

  // Memoized filtered and sorted data
  const processedData = useMemo(() => {
    if (!queryResult?.data) return [];

    let filteredData = queryResult.data;

    // Apply text filter
    if (filterText.trim()) {
      const searchTerm = filterText.toLowerCase();
      filteredData = queryResult.data.filter(row =>
        Object.values(row).some(value =>
          String(value).toLowerCase().includes(searchTerm)
        )
      );
    }

    // Apply sorting
    if (sortConfig.column && sortConfig.direction) {
      filteredData = [...filteredData].sort((a, b) => {
        const aVal = a[sortConfig.column];
        const bVal = b[sortConfig.column];

        // Handle null/undefined values
        if (aVal == null && bVal == null) return 0;
        if (aVal == null) return sortConfig.direction === 'asc' ? -1 : 1;
        if (bVal == null) return sortConfig.direction === 'asc' ? 1 : -1;

        // Handle different data types
        if (typeof aVal === 'number' && typeof bVal === 'number') {
          return sortConfig.direction === 'asc' ? aVal - bVal : bVal - aVal;
        }

        // Handle dates
        const aDate = new Date(aVal);
        const bDate = new Date(bVal);
        if (!isNaN(aDate.getTime()) && !isNaN(bDate.getTime())) {
          return sortConfig.direction === 'asc' 
            ? aDate.getTime() - bDate.getTime()
            : bDate.getTime() - aDate.getTime();
        }

        // Handle strings
        const aStr = String(aVal).toLowerCase();
        const bStr = String(bVal).toLowerCase();
        
        if (sortConfig.direction === 'asc') {
          return aStr < bStr ? -1 : aStr > bStr ? 1 : 0;
        } else {
          return aStr > bStr ? -1 : aStr < bStr ? 1 : 0;
        }
      });
    }

    return filteredData;
  }, [queryResult?.data, filterText, sortConfig]);

  // Pagination
  const totalPages = Math.ceil(processedData.length / pageSize);
  const startIndex = (currentPage - 1) * pageSize;
  const paginatedData = processedData.slice(startIndex, startIndex + pageSize);

  // Filter columns based on selection
  const visibleColumns = useMemo(() => {
    if (!queryResult?.columns) return [];
    return queryResult.columns.filter(col => selectedColumns.includes(col.name));
  }, [queryResult?.columns, selectedColumns]);

  const handleSort = (columnName: string) => {
    setSortConfig(prevConfig => {
      if (prevConfig.column === columnName) {
        // Cycle through: asc -> desc -> null
        const newDirection: SortDirection = 
          prevConfig.direction === 'asc' ? 'desc' :
          prevConfig.direction === 'desc' ? null : 'asc';
        return { column: columnName, direction: newDirection };
      } else {
        return { column: columnName, direction: 'asc' };
      }
    });
  };

  const handleExport = (format: 'csv' | 'json') => {
    if (!queryResult?.data) return;

    const exportData = processedData.map(row => {
      const filteredRow: Record<string, any> = {};
      selectedColumns.forEach(col => {
        filteredRow[col] = row[col];
      });
      return filteredRow;
    });

    if (format === 'csv') {
      const csvContent = convertToCSV(exportData, visibleColumns);
      downloadFile(csvContent, `query_results_${Date.now()}.csv`, 'text/csv');
    } else if (format === 'json') {
      const jsonContent = JSON.stringify(exportData, null, 2);
      downloadFile(jsonContent, `query_results_${Date.now()}.json`, 'application/json');
    }

    if (onExport) {
      onExport(format, exportData);
    }
  };

  const convertToCSV = (data: Record<string, any>[], columns: ColumnInfo[]): string => {
    const headers = columns.map(col => col.name).join(',');
    const rows = data.map(row => 
      columns.map(col => {
        const value = row[col.name];
        // Escape quotes and wrap in quotes if contains comma or quote
        const stringValue = String(value ?? '');
        if (stringValue.includes(',') || stringValue.includes('"') || stringValue.includes('\n')) {
          return `"${stringValue.replace(/"/g, '""')}"`;
        }
        return stringValue;
      }).join(',')
    );
    return [headers, ...rows].join('\n');
  };

  const downloadFile = (content: string, filename: string, mimeType: string) => {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const formatCellValue = (value: any, column: ColumnInfo): string => {
    if (value == null) return '';
    
    // Handle different data types
    if (column.type === 'FLOAT' || column.type === 'NUMERIC') {
      const num = parseFloat(value);
      return isNaN(num) ? String(value) : num.toLocaleString();
    }
    
    if (column.type === 'INTEGER') {
      const num = parseInt(value);
      return isNaN(num) ? String(value) : num.toLocaleString();
    }
    
    if (column.type === 'DATE') {
      const date = new Date(value);
      return isNaN(date.getTime()) ? String(value) : date.toLocaleDateString();
    }
    
    if (column.type === 'TIMESTAMP' || column.type === 'DATETIME') {
      const date = new Date(value);
      return isNaN(date.getTime()) ? String(value) : date.toLocaleString();
    }
    
    if (column.type === 'BOOLEAN') {
      return value ? 'true' : 'false';
    }
    
    return String(value);
  };

  const getSortIcon = (columnName: string) => {
    if (sortConfig.column !== columnName) return '↕️';
    if (sortConfig.direction === 'asc') return '↑';
    if (sortConfig.direction === 'desc') return '↓';
    return '↕️';
  };

  const handleColumnToggle = (columnName: string) => {
    setSelectedColumns(prev => {
      if (prev.includes(columnName)) {
        // Don't allow removing all columns
        if (prev.length === 1) return prev;
        return prev.filter(col => col !== columnName);
      } else {
        return [...prev, columnName];
      }
    });
  };

  const handleSelectAllColumns = () => {
    if (!queryResult?.columns) return;
    setSelectedColumns(queryResult.columns.map(col => col.name));
  };

  const handleDeselectAllColumns = () => {
    if (!queryResult?.columns) return;
    // Keep at least one column selected
    setSelectedColumns([queryResult.columns[0].name]);
  };

  if (!queryResult) {
    return (
      <div className="results-display">
        <div className="no-results">
          <div className="no-results-icon">📊</div>
          <div className="no-results-title">No Results Yet</div>
          <div className="no-results-message">
            Submit a query to see results here
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="results-display">
      {/* Results Header */}
      <div className="results-header">
        <div className="results-title">
          <h3>Query Results</h3>
          <div className="results-metadata">
            <span className="metadata-item">
              📊 {processedData.length.toLocaleString()} rows
              {processedData.length !== queryResult.row_count && (
                <span className="filtered-indicator">
                  (filtered from {queryResult.row_count.toLocaleString()})
                </span>
              )}
            </span>
            <span className="metadata-item">
              ⏱️ {queryResult.execution_time.toFixed(2)}s
            </span>
            <span className="metadata-item">
              📋 {visibleColumns.length} columns
            </span>
          </div>
        </div>

        <div className="results-actions">
          <button
            className="export-button"
            onClick={() => handleExport('csv')}
            disabled={processedData.length === 0}
            title="Export as CSV"
          >
            📄 CSV
          </button>
          <button
            className="export-button"
            onClick={() => handleExport('json')}
            disabled={processedData.length === 0}
            title="Export as JSON"
          >
            📋 JSON
          </button>
        </div>
      </div>

      {/* Controls */}
      <div className="results-controls">
        <div className="filter-section">
          <input
            type="text"
            placeholder="Filter results..."
            value={filterText}
            onChange={(e) => {
              setFilterText(e.target.value);
              setCurrentPage(1); // Reset to first page when filtering
            }}
            className="filter-input"
          />
          {filterText && (
            <button
              className="clear-filter"
              onClick={() => setFilterText('')}
              title="Clear filter"
            >
              ✕
            </button>
          )}
        </div>

        <div className="column-selector">
          <details className="column-dropdown">
            <summary className="column-toggle">
              📋 Columns ({selectedColumns.length}/{queryResult.columns.length})
            </summary>
            <div className="column-list">
              <div className="column-actions">
                <button onClick={handleSelectAllColumns} className="column-action">
                  Select All
                </button>
                <button onClick={handleDeselectAllColumns} className="column-action">
                  Deselect All
                </button>
              </div>
              {queryResult.columns.map(column => (
                <label key={column.name} className="column-checkbox">
                  <input
                    type="checkbox"
                    checked={selectedColumns.includes(column.name)}
                    onChange={() => handleColumnToggle(column.name)}
                  />
                  <span className="column-name">{column.name}</span>
                  <span className="column-type">({column.type})</span>
                </label>
              ))}
            </div>
          </details>
        </div>

        <div className="page-size-selector">
          <label htmlFor="pageSize">Rows per page:</label>
          <select
            id="pageSize"
            value={pageSize}
            onChange={(e) => {
              setPageSize(Number(e.target.value));
              setCurrentPage(1);
            }}
            className="page-size-select"
          >
            <option value={10}>10</option>
            <option value={25}>25</option>
            <option value={50}>50</option>
            <option value={100}>100</option>
          </select>
        </div>
      </div>

      {/* Results Table */}
      {processedData.length > 0 ? (
        <div className="table-container">
          <table className="results-table">
            <thead>
              <tr>
                {visibleColumns.map(column => (
                  <th
                    key={column.name}
                    className={`sortable ${sortConfig.column === column.name ? 'sorted' : ''}`}
                    onClick={() => handleSort(column.name)}
                    title={`Sort by ${column.name} (${column.type})`}
                  >
                    <div className="column-header">
                      <span className="column-name">{column.name}</span>
                      <span className="sort-icon">{getSortIcon(column.name)}</span>
                    </div>
                    <div className="column-type">{column.type}</div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {paginatedData.map((row, index) => (
                <tr key={startIndex + index} className="data-row">
                  {visibleColumns.map(column => (
                    <td key={column.name} className={`cell cell-${column.type.toLowerCase()}`}>
                      {formatCellValue(row[column.name], column)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="no-data">
          <div className="no-data-icon">🔍</div>
          <div className="no-data-message">
            {filterText ? 'No results match your filter' : 'No data to display'}
          </div>
          {filterText && (
            <button
              className="clear-filter-button"
              onClick={() => setFilterText('')}
            >
              Clear Filter
            </button>
          )}
        </div>
      )}

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="pagination">
          <div className="pagination-info">
            Showing {startIndex + 1}-{Math.min(startIndex + pageSize, processedData.length)} of {processedData.length} rows
          </div>
          
          <div className="pagination-controls">
            <button
              className="pagination-button"
              onClick={() => setCurrentPage(1)}
              disabled={currentPage === 1}
              title="First page"
            >
              ⏮️
            </button>
            <button
              className="pagination-button"
              onClick={() => setCurrentPage(prev => Math.max(1, prev - 1))}
              disabled={currentPage === 1}
              title="Previous page"
            >
              ⏪
            </button>
            
            <span className="page-indicator">
              Page {currentPage} of {totalPages}
            </span>
            
            <button
              className="pagination-button"
              onClick={() => setCurrentPage(prev => Math.min(totalPages, prev + 1))}
              disabled={currentPage === totalPages}
              title="Next page"
            >
              ⏩
            </button>
            <button
              className="pagination-button"
              onClick={() => setCurrentPage(totalPages)}
              disabled={currentPage === totalPages}
              title="Last page"
            >
              ⏭️
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default ResultsDisplay;