import React, { useState, useEffect, useCallback } from 'react';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { tomorrow } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { useAppContext } from '../context/AppContext';
import { SQLQuery, SQLValidationResult } from '../types';
import './SQLDisplay.css';

interface SQLDisplayProps {
  sqlQuery?: SQLQuery;
  onExecute?: (sql: string) => void;
  onValidate?: (sql: string) => Promise<SQLValidationResult>;
  isExecuting?: boolean;
  executionResult?: {
    success: boolean;
    message?: string;
    executionTime?: number;
    rowCount?: number;
  };
}

const SQLDisplay: React.FC<SQLDisplayProps> = ({
  sqlQuery,
  onExecute,
  onValidate,
  isExecuting = false,
  executionResult
}) => {
  const { state } = useAppContext();
  const [isEditing, setIsEditing] = useState(false);
  const [editedSQL, setEditedSQL] = useState('');
  const [validationResult, setValidationResult] = useState<SQLValidationResult | null>(null);
  const [isValidating, setIsValidating] = useState(false);
  const [showExplanation, setShowExplanation] = useState(true);
  const [copySuccess, setCopySuccess] = useState(false);

  // Get SQL from props or state
  const currentSQL = sqlQuery?.sql || state.currentResult?.sql_query || '';
  const explanation = sqlQuery?.explanation || '';
  const confidence = sqlQuery?.confidence || 0;
  const tablesUsed = sqlQuery?.tables_used || [];

  // Update edited SQL when current SQL changes
  useEffect(() => {
    if (currentSQL && !isEditing) {
      setEditedSQL(currentSQL);
    }
  }, [currentSQL, isEditing]);

  // Validate SQL when edited
  const validateSQL = useCallback(async (sql: string) => {
    if (!onValidate || !sql.trim()) {
      setValidationResult(null);
      return;
    }

    setIsValidating(true);
    try {
      const result = await onValidate(sql);
      setValidationResult(result);
    } catch (error) {
      setValidationResult({
        isValid: false,
        errors: ['Validation failed: ' + (error as Error).message],
        warnings: []
      });
    } finally {
      setIsValidating(false);
    }
  }, [onValidate]);

  // Debounced validation
  useEffect(() => {
    if (!isEditing) return;

    const timeoutId = setTimeout(() => {
      validateSQL(editedSQL);
    }, 500);

    return () => clearTimeout(timeoutId);
  }, [editedSQL, isEditing, validateSQL]);

  const handleEdit = () => {
    setIsEditing(true);
    setEditedSQL(currentSQL);
  };

  const handleSave = () => {
    setIsEditing(false);
    // In a real implementation, you might want to update the SQL in the parent component
  };

  const handleCancel = () => {
    setIsEditing(false);
    setEditedSQL(currentSQL);
    setValidationResult(null);
  };

  const handleExecute = () => {
    if (onExecute) {
      const sqlToExecute = isEditing ? editedSQL : currentSQL;
      onExecute(sqlToExecute);
    }
  };

  const handleCopy = async () => {
    try {
      const sqlToCopy = isEditing ? editedSQL : currentSQL;
      await navigator.clipboard.writeText(sqlToCopy);
      setCopySuccess(true);
      setTimeout(() => setCopySuccess(false), 2000);
    } catch (error) {
      console.error('Failed to copy SQL:', error);
    }
  };

  const handleFormat = () => {
    // Simple SQL formatting - in a real implementation, you might use a proper SQL formatter
    const formatted = formatSQL(editedSQL);
    setEditedSQL(formatted);
  };

  const formatSQL = (sql: string): string => {
    // Basic SQL formatting
    return sql
      .replace(/\s+/g, ' ')
      .replace(/\s*,\s*/g, ',\n  ')
      .replace(/\bSELECT\b/gi, 'SELECT')
      .replace(/\bFROM\b/gi, '\nFROM')
      .replace(/\bWHERE\b/gi, '\nWHERE')
      .replace(/\bGROUP BY\b/gi, '\nGROUP BY')
      .replace(/\bHAVING\b/gi, '\nHAVING')
      .replace(/\bORDER BY\b/gi, '\nORDER BY')
      .replace(/\bLIMIT\b/gi, '\nLIMIT')
      .replace(/\bJOIN\b/gi, '\nJOIN')
      .replace(/\bLEFT JOIN\b/gi, '\nLEFT JOIN')
      .replace(/\bRIGHT JOIN\b/gi, '\nRIGHT JOIN')
      .replace(/\bINNER JOIN\b/gi, '\nINNER JOIN')
      .replace(/\bON\b/gi, '\n  ON')
      .replace(/\bAND\b/gi, '\n  AND')
      .replace(/\bOR\b/gi, '\n  OR')
      .trim();
  };

  const getConfidenceColor = (confidence: number): string => {
    if (confidence >= 0.8) return '#10b981'; // green
    if (confidence >= 0.6) return '#f59e0b'; // yellow
    return '#ef4444'; // red
  };

  const getConfidenceLabel = (confidence: number): string => {
    if (confidence >= 0.8) return 'High';
    if (confidence >= 0.6) return 'Medium';
    return 'Low';
  };

  if (!currentSQL) {
    return (
      <div className="sql-display">
        <div className="no-sql">
          <div className="no-sql-icon">🔍</div>
          <div className="no-sql-title">No SQL Query</div>
          <div className="no-sql-message">
            Submit a natural language query to see the generated SQL here
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="sql-display">
      {/* Header */}
      <div className="sql-header">
        <div className="sql-title">
          <h3>Generated SQL Query</h3>
          {confidence > 0 && (
            <div className="confidence-indicator">
              <span 
                className="confidence-badge"
                style={{ backgroundColor: getConfidenceColor(confidence) }}
              >
                {getConfidenceLabel(confidence)} Confidence ({Math.round(confidence * 100)}%)
              </span>
            </div>
          )}
        </div>

        <div className="sql-actions">
          <button
            className="action-button copy-button"
            onClick={handleCopy}
            title="Copy SQL to clipboard"
          >
            {copySuccess ? '✅ Copied!' : '📋 Copy'}
          </button>
          
          {!isEditing ? (
            <button
              className="action-button edit-button"
              onClick={handleEdit}
              title="Edit SQL query"
            >
              ✏️ Edit
            </button>
          ) : (
            <>
              <button
                className="action-button format-button"
                onClick={handleFormat}
                title="Format SQL"
              >
                🎨 Format
              </button>
              <button
                className="action-button save-button"
                onClick={handleSave}
                title="Save changes"
              >
                💾 Save
              </button>
              <button
                className="action-button cancel-button"
                onClick={handleCancel}
                title="Cancel editing"
              >
                ❌ Cancel
              </button>
            </>
          )}

          <button
            className="action-button execute-button"
            onClick={handleExecute}
            disabled={isExecuting || (validationResult !== null && !validationResult.isValid)}
            title="Execute SQL query"
          >
            {isExecuting ? '⏳ Executing...' : '▶️ Execute'}
          </button>
        </div>
      </div>

      {/* Tables Used */}
      {tablesUsed.length > 0 && (
        <div className="tables-used">
          <span className="tables-label">Tables used:</span>
          {tablesUsed.map((table, index) => (
            <span key={index} className="table-tag">
              {table}
            </span>
          ))}
        </div>
      )}

      {/* SQL Content */}
      <div className="sql-content">
        {isEditing ? (
          <div className="sql-editor">
            <textarea
              value={editedSQL}
              onChange={(e) => setEditedSQL(e.target.value)}
              className="sql-textarea"
              placeholder="Enter your SQL query here..."
              rows={Math.max(10, editedSQL.split('\n').length + 2)}
            />
            
            {/* Validation Status */}
            {isValidating && (
              <div className="validation-status validating">
                <span className="validation-icon">⏳</span>
                Validating SQL...
              </div>
            )}
            
            {validationResult && (
              <div className={`validation-status ${validationResult.isValid ? 'valid' : 'invalid'}`}>
                <span className="validation-icon">
                  {validationResult.isValid ? '✅' : '❌'}
                </span>
                <div className="validation-details">
                  <div className="validation-summary">
                    {validationResult.isValid ? 'SQL is valid' : 'SQL has errors'}
                  </div>
                  
                  {validationResult.errors.length > 0 && (
                    <div className="validation-errors">
                      <strong>Errors:</strong>
                      <ul>
                        {validationResult.errors.map((error, index) => (
                          <li key={index}>{error}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  
                  {validationResult.warnings.length > 0 && (
                    <div className="validation-warnings">
                      <strong>Warnings:</strong>
                      <ul>
                        {validationResult.warnings.map((warning, index) => (
                          <li key={index}>{warning}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="sql-viewer">
            <SyntaxHighlighter
              language="sql"
              style={tomorrow}
              customStyle={{
                margin: 0,
                borderRadius: '0.5rem',
                fontSize: '0.9rem',
                lineHeight: '1.5'
              }}
              showLineNumbers={true}
              wrapLines={true}
            >
              {currentSQL}
            </SyntaxHighlighter>
          </div>
        )}
      </div>

      {/* Explanation */}
      {explanation && (
        <div className="sql-explanation">
          <div className="explanation-header">
            <button
              className="explanation-toggle"
              onClick={() => setShowExplanation(!showExplanation)}
            >
              <span className="toggle-icon">
                {showExplanation ? '🔽' : '▶️'}
              </span>
              SQL Explanation & Reasoning
            </button>
          </div>
          
          {showExplanation && (
            <div className="explanation-content">
              <p>{explanation}</p>
            </div>
          )}
        </div>
      )}

      {/* Execution Status */}
      {executionResult && (
        <div className={`execution-status ${executionResult.success ? 'success' : 'error'}`}>
          <div className="execution-header">
            <span className="execution-icon">
              {executionResult.success ? '✅' : '❌'}
            </span>
            <span className="execution-title">
              {executionResult.success ? 'Query Executed Successfully' : 'Query Execution Failed'}
            </span>
          </div>
          
          <div className="execution-details">
            {executionResult.message && (
              <div className="execution-message">{executionResult.message}</div>
            )}
            
            {executionResult.success && (
              <div className="execution-metrics">
                {executionResult.executionTime && (
                  <span className="metric">
                    ⏱️ {executionResult.executionTime.toFixed(2)}s
                  </span>
                )}
                {executionResult.rowCount !== undefined && (
                  <span className="metric">
                    📊 {executionResult.rowCount.toLocaleString()} rows
                  </span>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default SQLDisplay;