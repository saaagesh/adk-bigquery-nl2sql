import React from 'react';
import { useAppContext } from '../context/AppContext';
import QueryInterface from '../components/QueryInterface';
import ChartRenderer from '../components/ChartRenderer';

const QueryPage: React.FC = () => {
  const { state, dispatch } = useAppContext();

  const handleQuerySubmit = async (query: string) => {
    dispatch({ type: 'SET_LOADING', payload: true });
    dispatch({ type: 'SET_ERROR', payload: undefined });
    
    try {
      console.log('Submitting query:', query);
      
      // Make API call to backend
      const response = await fetch('/api/query', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query: query,
          user_id: 'frontend-user',
          session_id: `session-${Date.now()}`
        }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || `HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      console.log('Query result:', result);

      // Add query to history
      dispatch({
        type: 'ADD_TO_HISTORY',
        payload: {
          text: query,
          user_id: 'frontend-user',
          timestamp: new Date()
        }
      });

      // Handle different response statuses
      if (result.status === 'success' && result.query_result) {
        // Successful query with results
        const queryResult = {
          data: result.query_result.data || [],
          columns: result.query_result.columns || [],
          row_count: result.query_result.row_count || 0,
          execution_time: result.query_result.execution_time || 0,
          sql_query: result.sql_query?.sql || ''
        };
        
        dispatch({ 
          type: 'SET_RESULT', 
          payload: queryResult
        });

        // Update chart recommendations if available
        if (result.chart_recommendations) {
          dispatch({ 
            type: 'SET_CHART_RECOMMENDATIONS', 
            payload: result.chart_recommendations 
          });
        }

        dispatch({ type: 'SET_ERROR', payload: undefined });
        
      } else if (result.status === 'clarification_needed') {
        // Query needs clarification
        let clarificationMessage = 'Your query needs clarification:\n';
        
        if (result.query_intent && result.query_intent.ambiguities) {
          clarificationMessage += result.query_intent.ambiguities.map((amb: string) => `• ${amb}`).join('\n');
        }
        
        if (result.error_message) {
          clarificationMessage += `\n\nDetails: ${result.error_message}`;
        }
        
        clarificationMessage += '\n\nPlease try being more specific about which tables and columns you want to query.';
        
        dispatch({ 
          type: 'SET_ERROR', 
          payload: clarificationMessage
        });
        
      } else if (result.status === 'error' || result.error_message) {
        // Query failed with error
        dispatch({ 
          type: 'SET_ERROR', 
          payload: result.error_message || 'Query processing failed'
        });
        
      } else {
        // Unknown status
        dispatch({ 
          type: 'SET_ERROR', 
          payload: `Unexpected response status: ${result.status}`
        });
      }
      
    } catch (error) {
      console.error('Query submission error:', error);
      dispatch({ 
        type: 'SET_ERROR', 
        payload: error instanceof Error ? error.message : 'An error occurred while processing your query' 
      });
    } finally {
      dispatch({ type: 'SET_LOADING', payload: false });
    }
  };

  return (
    <div className="query-page">
      <div className="page-header">
        <h2>Natural Language Query Interface</h2>
        <p>Ask questions about your data in plain English</p>
      </div>

      <div className="query-content">
        <div className="query-section">
          <QueryInterface onSubmit={handleQuerySubmit} />
        </div>

        <div className="results-section">
          <h3>Results</h3>
          {state.isLoading && (
            <div className="loading-indicator">
              <p>🔄 Processing your query...</p>
            </div>
          )}
          
          {state.error && (
            <div className="error-display">
              <h4>❌ Query Error</h4>
              <pre style={{ whiteSpace: 'pre-wrap', background: '#f5f5f5', padding: '10px', borderRadius: '4px' }}>
                {state.error}
              </pre>
            </div>
          )}
          
          {state.currentResult && !state.error && (
            <div className="results-display">
              <div className="result-summary">
                <p>✅ Query executed successfully: <strong>{state.currentResult?.row_count}</strong> rows returned</p>
                <p>⏱️ Execution time: <strong>{state.currentResult?.execution_time}s</strong></p>
              </div>
              
              <div className="result-data">
                <h4>Query Results:</h4>
                <div style={{ overflowX: 'auto', maxHeight: '400px', border: '1px solid #ddd', borderRadius: '4px' }}>
                  <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                    <thead style={{ background: '#f8f9fa', position: 'sticky', top: 0 }}>
                      <tr>
                        {state.currentResult?.columns.map((col: any, index: number) => (
                          <th key={index} style={{ padding: '12px', textAlign: 'left', borderBottom: '2px solid #dee2e6' }}>
                            {col.name || `Column ${index + 1}`}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {state.currentResult.data.map((row: any, rowIndex: number) => (
                        <tr key={rowIndex} style={{ borderBottom: '1px solid #dee2e6' }}>
                          {state.currentResult?.columns.map((col: any, colIndex: number) => (
                            <td key={colIndex} style={{ padding: '12px' }}>
                              {row[col.name] !== null && row[col.name] !== undefined 
                                ? String(row[col.name]) 
                                : 'N/A'}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
              
              {state.currentResult?.sql_query && (
                <div className="sql-display">
                  <h4>Generated SQL:</h4>
                  <pre style={{ 
                    background: '#f8f9fa', 
                    padding: '15px', 
                    borderRadius: '4px', 
                    overflow: 'auto',
                    fontSize: '14px',
                    border: '1px solid #e9ecef'
                  }}>
                    {state.currentResult.sql_query}
                  </pre>
                </div>
              )}
            </div>
          )}
        </div>

        <div className="charts-section">
          <h3>Visualizations</h3>
          {state.chartRecommendations.length > 0 ? (
            <div className="chart-recommendations">
              <p>📊 <strong>{state.chartRecommendations.length}</strong> chart recommendations available:</p>
              <div className="recommendations-list">
                {state.chartRecommendations.map((rec: any, index: number) => (
                  <div key={index} className="recommendation-card" style={{
                    border: '1px solid #ddd',
                    borderRadius: '8px',
                    padding: '15px',
                    margin: '10px 0',
                    background: '#f9f9f9'
                  }}>
                    <div className="rec-header">
                      <h4 style={{ margin: '0 0 8px 0', color: '#333' }}>
                        📈 {rec.chart_type.charAt(0).toUpperCase() + rec.chart_type.slice(1)} Chart
                      </h4>
                      <span style={{ 
                        background: rec.confidence > 0.8 ? '#d4edda' : rec.confidence > 0.6 ? '#fff3cd' : '#f8d7da',
                        color: rec.confidence > 0.8 ? '#155724' : rec.confidence > 0.6 ? '#856404' : '#721c24',
                        padding: '2px 8px',
                        borderRadius: '12px',
                        fontSize: '12px',
                        fontWeight: 'bold'
                      }}>
                        {Math.round(rec.confidence * 100)}% confidence
                      </span>
                    </div>
                    <p style={{ margin: '8px 0', color: '#666' }}>{rec.reasoning}</p>
                    
                    {/* Render the actual chart */}
                    {state.currentResult && (
                      <ChartRenderer
                        queryResult={state.currentResult}
                        recommendation={rec}
                        onDataPointClick={(dataPoint, index) => {
                          console.log('Chart data point clicked:', dataPoint, index);
                        }}
                      />
                    )}
                    
                    {rec.config && (
                      <details style={{ marginTop: '10px' }}>
                        <summary style={{ fontSize: '12px', color: '#888', cursor: 'pointer' }}>
                          <strong>Chart Configuration</strong>
                        </summary>
                        <pre style={{ 
                          fontSize: '11px', 
                          color: '#666', 
                          background: '#f5f5f5', 
                          padding: '8px', 
                          borderRadius: '4px',
                          overflow: 'auto',
                          marginTop: '5px'
                        }}>
                          {JSON.stringify(rec.config, null, 2)}
                        </pre>
                      </details>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ) : (
            !state.isLoading && !state.currentResult && (
              <p style={{ color: '#666', fontStyle: 'italic' }}>
                Submit a query to see chart recommendations
              </p>
            )
          )}
        </div>
      </div>
    </div>
  );
};

export default QueryPage;