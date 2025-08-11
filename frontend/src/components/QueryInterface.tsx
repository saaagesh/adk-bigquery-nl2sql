import React, { useState, useRef } from 'react';
import { useAppContext } from '../context/AppContext';
import { NLQuery } from '../types';
import './QueryInterface.css';

interface QueryInterfaceProps {
  onSubmit?: (query: string) => void;
}

const QueryInterface: React.FC<QueryInterfaceProps> = ({ onSubmit }) => {
  const { state, dispatch } = useAppContext();
  const [inputValue, setInputValue] = useState('');
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [showHistory, setShowHistory] = useState(false);
  const [showExamples, setShowExamples] = useState(false);
  const [validationError, setValidationError] = useState<string>('');
  const [selectedSuggestionIndex, setSelectedSuggestionIndex] = useState(-1);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Example queries based on common use cases
  const exampleQueries = [
    "Show me the total sales by region for the last quarter",
    "What are the top 10 products by revenue?",
    "How many customers do we have in each state?",
    "What's the average order value by month?",
    "Show me the sales trend over the past year",
    "Which products have the highest profit margin?",
    "How many orders were placed last week?",
    "What's the customer retention rate by cohort?"
  ];

  // Auto-suggestions based on available datasets and common patterns
  const generateSuggestions = (input: string): string[] => {
    if (!input.trim()) return [];
    
    const suggestions: string[] = [];
    const lowerInput = input.toLowerCase();
    
    // Dataset-based suggestions
    if (state.config?.datasets) {
      state.config.datasets.forEach(dataset => {
        dataset.tables.forEach(table => {
          // Suggest table names
          if (table.table_id.toLowerCase().includes(lowerInput)) {
            suggestions.push(`Show me data from ${table.table_id}`);
            suggestions.push(`How many records are in ${table.table_id}?`);
          }
          
          // Suggest based on table descriptions
          if (table.description && table.description.toLowerCase().includes(lowerInput)) {
            suggestions.push(`Show me ${table.table_id} data`);
          }
          
          // Suggest based on sample queries
          table.sample_queries?.forEach(sampleQuery => {
            if (sampleQuery.toLowerCase().includes(lowerInput)) {
              suggestions.push(sampleQuery);
            }
          });
          
          // Suggest based on column names
          table.columns.forEach(column => {
            if (column.name.toLowerCase().includes(lowerInput)) {
              suggestions.push(`Show me ${column.name} from ${table.table_id}`);
              
              // Type-specific suggestions
              if (column.type === 'FLOAT' || column.type === 'INTEGER' || column.type === 'NUMERIC') {
                suggestions.push(`What's the average ${column.name}?`);
                suggestions.push(`What's the total ${column.name}?`);
                suggestions.push(`Show me the maximum ${column.name}`);
              }
              
              if (column.type === 'DATE' || column.type === 'TIMESTAMP') {
                suggestions.push(`Group ${table.table_id} by ${column.name}`);
                suggestions.push(`Show trends over ${column.name}`);
              }
              
              if (column.type === 'STRING') {
                suggestions.push(`Group by ${column.name}`);
                suggestions.push(`Count distinct ${column.name}`);
              }
            }
          });
        });
        
        // Dataset-level suggestions
        if (dataset.dataset_id.toLowerCase().includes(lowerInput)) {
          suggestions.push(`Show me tables in ${dataset.dataset_id}`);
        }
      });
    }
    
    // Common query pattern suggestions
    const patterns = [
      'Show me',
      'What is',
      'How many',
      'Count of',
      'Average',
      'Total',
      'Sum of',
      'Group by',
      'Order by',
      'Filter by',
      'Top 10',
      'Bottom 10',
      'Trends in',
      'Compare'
    ];
    
    patterns.forEach(pattern => {
      if (pattern.toLowerCase().includes(lowerInput)) {
        suggestions.push(`${pattern} ...`);
      }
    });
    
    // Context-aware suggestions based on common BI queries
    const contextSuggestions = [
      { trigger: 'sales', suggestions: ['Show me sales by region', 'What are the top selling products?', 'Sales trends over time'] },
      { trigger: 'customer', suggestions: ['How many customers do we have?', 'Customer demographics', 'Customer retention rate'] },
      { trigger: 'revenue', suggestions: ['Total revenue by month', 'Revenue by product category', 'Revenue growth rate'] },
      { trigger: 'order', suggestions: ['Order volume trends', 'Average order value', 'Orders by status'] },
      { trigger: 'product', suggestions: ['Top products by sales', 'Product performance', 'Product categories'] }
    ];
    
    contextSuggestions.forEach(({ trigger, suggestions: contextSugs }) => {
      if (lowerInput.includes(trigger)) {
        suggestions.push(...contextSugs);
      }
    });
    
    // Remove duplicates and limit to 8 suggestions
    return Array.from(new Set(suggestions)).slice(0, 8);
  };

  const validateQuery = (query: string): string => {
    if (!query.trim()) {
      return 'Please enter a query';
    }
    
    if (query.trim().length < 3) {
      return 'Query must be at least 3 characters long';
    }
    
    if (query.length > 500) {
      return 'Query must be less than 500 characters';
    }
    
    // Check for potentially harmful patterns (basic SQL injection prevention)
    const harmfulPatterns = [
      /drop\s+table/i,
      /delete\s+from/i,
      /truncate\s+table/i,
      /alter\s+table/i,
      /create\s+table/i,
      /insert\s+into/i,
      /update\s+set/i
    ];
    
    for (const pattern of harmfulPatterns) {
      if (pattern.test(query)) {
        return 'Query contains potentially harmful SQL commands';
      }
    }
    
    return '';
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const value = e.target.value;
    setInputValue(value);
    setValidationError('');
    setSelectedSuggestionIndex(-1);
    
    // Show suggestions when typing
    setShowSuggestions(value.length > 0);
    setShowHistory(false);
    setShowExamples(false);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    const error = validateQuery(inputValue);
    if (error) {
      setValidationError(error);
      return;
    }
    
    // Create query object
    const query: NLQuery = {
      text: inputValue.trim(),
      user_id: 'current_user', // In a real app, this would come from auth
      timestamp: new Date(),
      context: {
        datasets: state.config?.datasets?.map(d => d.dataset_id) || []
      }
    };
    
    // Add to history
    dispatch({ type: 'ADD_TO_HISTORY', payload: query });
    
    // Update current query
    dispatch({ type: 'SET_CURRENT_QUERY', payload: inputValue.trim() });
    
    // Clear previous results
    dispatch({ type: 'CLEAR_RESULT' });
    
    // Call onSubmit callback if provided
    if (onSubmit) {
      onSubmit(inputValue.trim());
    }
    
    // Clear input
    setInputValue('');
    setShowSuggestions(false);
    setValidationError('');
  };

  const handleSuggestionClick = (suggestion: string) => {
    setInputValue(suggestion);
    setShowSuggestions(false);
    setSelectedSuggestionIndex(-1);
    inputRef.current?.focus();
  };

  const handleHistoryClick = (query: NLQuery) => {
    setInputValue(query.text);
    setShowHistory(false);
    setShowSuggestions(false);
    inputRef.current?.focus();
  };

  const handleExampleClick = (example: string) => {
    setInputValue(example);
    setShowExamples(false);
    setShowSuggestions(false);
    inputRef.current?.focus();
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    const suggestions = generateSuggestions(inputValue);
    
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
      handleSubmit(e as any);
    } else if (showSuggestions && suggestions.length > 0) {
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        setSelectedSuggestionIndex(prev => 
          prev < suggestions.length - 1 ? prev + 1 : 0
        );
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        setSelectedSuggestionIndex(prev => 
          prev > 0 ? prev - 1 : suggestions.length - 1
        );
      } else if (e.key === 'Enter' && selectedSuggestionIndex >= 0) {
        e.preventDefault();
        handleSuggestionClick(suggestions[selectedSuggestionIndex]);
      } else if (e.key === 'Escape') {
        setShowSuggestions(false);
        setSelectedSuggestionIndex(-1);
      }
    }
  };

  const suggestions = generateSuggestions(inputValue);

  return (
    <div className="query-interface">
      <div className="query-input-section">
        <form onSubmit={handleSubmit} className="query-form">
          <div className="input-container">
            <textarea
              ref={inputRef}
              value={inputValue}
              onChange={handleInputChange}
              onKeyDown={handleKeyDown}
              placeholder="Ask a question about your data in natural language..."
              className={`query-input ${validationError ? 'error' : ''}`}
              rows={3}
              disabled={state.isLoading}
            />
            
            <div className="input-actions">
              <button
                type="button"
                onClick={() => {
                  setShowHistory(!showHistory);
                  setShowSuggestions(false);
                  setShowExamples(false);
                }}
                className="action-button"
                disabled={state.isLoading}
                title="Query History"
              >
                📋 History
              </button>
              
              <button
                type="button"
                onClick={() => {
                  setShowExamples(!showExamples);
                  setShowSuggestions(false);
                  setShowHistory(false);
                }}
                className="action-button"
                disabled={state.isLoading}
                title="Example Queries"
              >
                💡 Examples
              </button>
              
              <button
                type="submit"
                className="submit-button"
                disabled={state.isLoading || !inputValue.trim()}
              >
                {state.isLoading ? '⏳ Processing...' : '🚀 Ask'}
              </button>
            </div>
          </div>
          
          {validationError && (
            <div className="validation-error">
              ⚠️ {validationError}
            </div>
          )}
          
          <div className="input-hint">
            💡 Tip: Press Ctrl+Enter (Cmd+Enter on Mac) to submit quickly. Use ↑↓ arrows to navigate suggestions.
          </div>
        </form>

        {/* Auto-suggestions dropdown */}
        {showSuggestions && suggestions.length > 0 && (
          <div className="suggestions-dropdown">
            <div className="dropdown-header">Suggestions</div>
            {suggestions.map((suggestion, index) => (
              <button
                key={index}
                className={`suggestion-item ${index === selectedSuggestionIndex ? 'selected' : ''}`}
                onClick={() => handleSuggestionClick(suggestion)}
              >
                {suggestion}
              </button>
            ))}
          </div>
        )}

        {/* Query history dropdown */}
        {showHistory && (
          <div className="history-dropdown">
            <div className="dropdown-header">Recent Queries</div>
            {state.queryHistory.length > 0 ? (
              state.queryHistory.map((query, index) => (
                <button
                  key={index}
                  className="history-item"
                  onClick={() => handleHistoryClick(query)}
                >
                  <div className="history-text">{query.text}</div>
                  <div className="history-timestamp">
                    {new Date(query.timestamp).toLocaleString()}
                  </div>
                </button>
              ))
            ) : (
              <div className="empty-state">No previous queries</div>
            )}
          </div>
        )}

        {/* Example queries dropdown */}
        {showExamples && (
          <div className="examples-dropdown">
            <div className="dropdown-header">Example Queries</div>
            {exampleQueries.map((example, index) => (
              <button
                key={index}
                className="example-item"
                onClick={() => handleExampleClick(example)}
              >
                {example}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Current query display */}
      {state.currentQuery && (
        <div className="current-query-display">
          <div className="current-query-header">Current Query</div>
          <div className="current-query-text">{state.currentQuery}</div>
          {state.isLoading && (
            <div className="processing-indicator">
              <div className="spinner"></div>
              <span>Processing your query...</span>
            </div>
          )}
        </div>
      )}

      {/* Error display */}
      {state.error && (
        <div className="query-error">
          <div className="error-header">❌ Query Error</div>
          <div className="error-message">{state.error}</div>
          <button
            className="retry-button"
            onClick={() => {
              dispatch({ type: 'SET_ERROR', payload: undefined });
              if (state.currentQuery && onSubmit) {
                onSubmit(state.currentQuery);
              }
            }}
          >
            🔄 Retry
          </button>
        </div>
      )}
    </div>
  );
};

export default QueryInterface;