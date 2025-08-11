import React, { useState, useMemo } from 'react';
import { AgentStep, AgentTrace } from '../types';
import './TraceViewer.css';

interface TraceViewerProps {
  trace?: AgentTrace;
  steps?: AgentStep[];
  showPerformanceMetrics?: boolean;
  expandAll?: boolean;
}

interface StepNodeProps {
  step: AgentStep;
  isExpanded: boolean;
  onToggle: () => void;
  depth: number;
}

const StepNode: React.FC<StepNodeProps> = ({ step, isExpanded, onToggle, depth }) => {
  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return '✅';
      case 'failed':
        return '❌';
      case 'running':
        return '⏳';
      case 'pending':
        return '⏸️';
      case 'skipped':
        return '⏭️';
      case 'cancelled':
        return '🚫';
      default:
        return '❓';
    }
  };

  const getAgentTypeColor = (agentType: string) => {
    const colors = {
      'root_nl2sql': '#4CAF50',
      'nl_understanding': '#2196F3',
      'sql_generation': '#FF9800',
      'query_execution': '#9C27B0',
      'chart_recommendation': '#E91E63',
      'trace_collection': '#607D8B'
    };
    return colors[agentType as keyof typeof colors] || '#757575';
  };

  const formatExecutionTime = (time?: number) => {
    if (!time) return 'N/A';
    if (time < 1) return `${(time * 1000).toFixed(0)}ms`;
    return `${time.toFixed(2)}s`;
  };

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleTimeString();
  };

  return (
    <div className={`step-node depth-${depth}`} data-testid={`step-${step.step_id}`}>
      <div className="step-header" onClick={onToggle}>
        <div className="step-summary">
          <span className="expand-icon">{isExpanded ? '▼' : '▶'}</span>
          <span className="status-icon">{getStatusIcon(step.status)}</span>
          <span 
            className="agent-badge" 
            style={{ backgroundColor: getAgentTypeColor(step.agent_type) }}
          >
            {step.agent_type.replace('_', ' ').toUpperCase()}
          </span>
          <span className="step-type">{step.step_type.replace('_', ' ')}</span>
          <span className="execution-time">{formatExecutionTime(step.execution_time)}</span>
          {step.confidence && (
            <span className="confidence">
              {(step.confidence * 100).toFixed(0)}% confidence
            </span>
          )}
        </div>
        <div className="step-timestamps">
          <span className="start-time">{formatTimestamp(step.start_time)}</span>
          {step.end_time && (
            <span className="end-time">→ {formatTimestamp(step.end_time)}</span>
          )}
        </div>
      </div>

      {isExpanded && (
        <div className="step-details">
          {step.reasoning && (
            <div className="reasoning-section">
              <h4>Reasoning</h4>
              <p>{step.reasoning}</p>
            </div>
          )}

          {step.error_message && (
            <div className="error-section">
              <h4>Error</h4>
              <p className="error-message">{step.error_message}</p>
            </div>
          )}

          <div className="data-sections">
            {Object.keys(step.input_data).length > 0 && (
              <div className="input-data-section">
                <h4>Input Data</h4>
                <pre className="data-content">
                  {JSON.stringify(step.input_data, null, 2)}
                </pre>
              </div>
            )}

            {Object.keys(step.output_data).length > 0 && (
              <div className="output-data-section">
                <h4>Output Data</h4>
                <pre className="data-content">
                  {JSON.stringify(step.output_data, null, 2)}
                </pre>
              </div>
            )}

            {Object.keys(step.metadata).length > 0 && (
              <div className="metadata-section">
                <h4>Metadata</h4>
                <pre className="data-content">
                  {JSON.stringify(step.metadata, null, 2)}
                </pre>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

const PerformanceMetrics: React.FC<{ metrics: Record<string, any> }> = ({ metrics }) => {
  return (
    <div className="performance-metrics" data-testid="performance-metrics">
      <h3>Performance Metrics</h3>
      <div className="metrics-grid">
        <div className="metric-card">
          <div className="metric-value">{metrics.total_steps || 0}</div>
          <div className="metric-label">Total Steps</div>
        </div>
        <div className="metric-card">
          <div className="metric-value">{metrics.successful_steps || 0}</div>
          <div className="metric-label">Successful</div>
        </div>
        <div className="metric-card">
          <div className="metric-value">{metrics.failed_steps || 0}</div>
          <div className="metric-label">Failed</div>
        </div>
        <div className="metric-card">
          <div className="metric-value">
            {metrics.average_step_time ? `${metrics.average_step_time.toFixed(2)}s` : 'N/A'}
          </div>
          <div className="metric-label">Avg Step Time</div>
        </div>
      </div>

      {metrics.slowest_step && (
        <div className="slowest-step">
          <h4>Slowest Step</h4>
          <p>
            <strong>{metrics.slowest_step.agent_type}</strong> - {metrics.slowest_step.step_type}
            ({metrics.slowest_step.execution_time.toFixed(2)}s)
          </p>
        </div>
      )}

      {metrics.agent_breakdown && (
        <div className="agent-breakdown">
          <h4>Agent Performance</h4>
          <div className="agent-metrics">
            {Object.entries(metrics.agent_breakdown).map(([agentType, breakdown]: [string, any]) => (
              <div key={agentType} className="agent-metric">
                <div className="agent-name">{agentType.replace('_', ' ').toUpperCase()}</div>
                <div className="agent-stats">
                  <span>{breakdown.step_count} steps</span>
                  <span>{breakdown.total_time.toFixed(2)}s total</span>
                  <span>{(breakdown.success_rate * 100).toFixed(0)}% success</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

const SQLGenerationVisualization: React.FC<{ steps: AgentStep[] }> = ({ steps }) => {
  const sqlSteps = steps.filter(step => 
    step.agent_type === 'sql_generation' || 
    step.step_type === 'sql_generation' ||
    step.step_type === 'sql_validation'
  );

  if (sqlSteps.length === 0) return null;

  return (
    <div className="sql-generation-viz" data-testid="sql-generation-viz">
      <h3>SQL Generation Process</h3>
      <div className="sql-flow">
        {sqlSteps.map((step, index) => (
          <div key={step.step_id} className="sql-step">
            <div className="sql-step-header">
              <span className="step-number">{index + 1}</span>
              <span className="step-name">{step.step_type.replace('_', ' ')}</span>
              <span className="step-time">{step.execution_time ? `${step.execution_time.toFixed(2)}s` : 'N/A'}</span>
            </div>
            {step.output_data.sql && (
              <div className="sql-content">
                <pre>{step.output_data.sql}</pre>
              </div>
            )}
            {step.reasoning && (
              <div className="sql-reasoning">
                <p>{step.reasoning}</p>
              </div>
            )}
            {index < sqlSteps.length - 1 && <div className="sql-arrow">↓</div>}
          </div>
        ))}
      </div>
    </div>
  );
};

const TraceViewer: React.FC<TraceViewerProps> = ({ 
  trace, 
  steps, 
  showPerformanceMetrics = true, 
  expandAll = false 
}) => {
  const [expandedSteps, setExpandedSteps] = useState<Set<string>>(new Set());
  const [showSQLVisualization, setShowSQLVisualization] = useState(false);

  const traceSteps = trace?.steps || steps || [];

  // Group steps by parent-child relationships
  const { rootSteps, childSteps } = useMemo(() => {
    const rootSteps: AgentStep[] = [];
    const childSteps: Record<string, AgentStep[]> = {};

    traceSteps.forEach(step => {
      if (step.parent_step_id) {
        if (!childSteps[step.parent_step_id]) {
          childSteps[step.parent_step_id] = [];
        }
        childSteps[step.parent_step_id].push(step);
      } else {
        rootSteps.push(step);
      }
    });

    return { rootSteps, childSteps };
  }, [traceSteps]);

  // Initialize expanded state based on expandAll prop
  React.useEffect(() => {
    if (expandAll) {
      setExpandedSteps(new Set(traceSteps.map(step => step.step_id)));
    }
  }, [expandAll, traceSteps]);

  const toggleStep = (stepId: string) => {
    const newExpanded = new Set(expandedSteps);
    if (newExpanded.has(stepId)) {
      newExpanded.delete(stepId);
    } else {
      newExpanded.add(stepId);
    }
    setExpandedSteps(newExpanded);
  };

  const toggleAllSteps = () => {
    if (expandedSteps.size === traceSteps.length) {
      setExpandedSteps(new Set());
    } else {
      setExpandedSteps(new Set(traceSteps.map(step => step.step_id)));
    }
  };

  const renderStepWithChildren = (step: AgentStep, depth: number = 0): React.ReactNode => {
    const children = childSteps[step.step_id] || [];
    
    return (
      <div key={step.step_id} className="step-with-children">
        <StepNode
          step={step}
          isExpanded={expandedSteps.has(step.step_id)}
          onToggle={() => toggleStep(step.step_id)}
          depth={depth}
        />
        {children.length > 0 && (
          <div className="child-steps">
            {children.map(childStep => renderStepWithChildren(childStep, depth + 1))}
          </div>
        )}
      </div>
    );
  };

  if (traceSteps.length === 0) {
    return (
      <div className="trace-viewer empty" data-testid="trace-viewer-empty">
        <div className="empty-state">
          <h3>No Trace Data Available</h3>
          <p>Execute a query to see the agent execution workflow.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="trace-viewer" data-testid="trace-viewer">
      <div className="trace-header">
        <div className="trace-info">
          <h3>Agent Execution Trace</h3>
          {trace && (
            <div className="trace-metadata">
              <span className="query-text">"{trace.query_text}"</span>
              <span className="trace-status" data-status={trace.status}>
                {trace.status.toUpperCase()}
              </span>
              {trace.total_execution_time && (
                <span className="total-time">
                  Total: {trace.total_execution_time.toFixed(2)}s
                </span>
              )}
            </div>
          )}
        </div>
        
        <div className="trace-controls">
          <button 
            className="control-button"
            onClick={toggleAllSteps}
            data-testid="toggle-all-button"
          >
            {expandedSteps.size === traceSteps.length ? 'Collapse All' : 'Expand All'}
          </button>
          <button 
            className="control-button"
            onClick={() => setShowSQLVisualization(!showSQLVisualization)}
            data-testid="toggle-sql-viz-button"
          >
            {showSQLVisualization ? 'Hide SQL Process' : 'Show SQL Process'}
          </button>
        </div>
      </div>

      {showSQLVisualization && (
        <SQLGenerationVisualization steps={traceSteps} />
      )}

      {showPerformanceMetrics && trace?.performance_metrics && (
        <PerformanceMetrics metrics={trace.performance_metrics} />
      )}

      <div className="trace-steps">
        <h4>Execution Steps ({traceSteps.length})</h4>
        <div className="steps-container">
          {rootSteps.map(step => renderStepWithChildren(step))}
        </div>
      </div>

      {trace?.error_summary && (
        <div className="trace-error-summary">
          <h4>Error Summary</h4>
          <p className="error-message">{trace.error_summary}</p>
        </div>
      )}
    </div>
  );
};

export default TraceViewer;