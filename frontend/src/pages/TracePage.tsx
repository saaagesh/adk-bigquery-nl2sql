import React from 'react';
import { useAppContext } from '../context/AppContext';
import TraceViewer from '../components/TraceViewer';

const TracePage: React.FC = () => {
  const { state } = useAppContext();

  return (
    <div className="trace-page">
      <div className="page-header">
        <h2>Agent Execution Trace</h2>
        <p>View how agents collaborate to process your queries</p>
      </div>

      <div className="trace-content">
        <TraceViewer 
          steps={state.currentTrace}
          showPerformanceMetrics={true}
          expandAll={false}
        />

        <div className="sql-section">
          <h3>Generated SQL</h3>
          <p>SQL display component will be implemented in task 18</p>
          {state.currentResult && (
            <div className="sql-preview">
              <pre>{state.currentResult.sql_query}</pre>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default TracePage;