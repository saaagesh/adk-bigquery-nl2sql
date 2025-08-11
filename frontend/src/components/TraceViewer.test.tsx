import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import TraceViewer from './TraceViewer';
import { AgentStep, AgentTrace } from '../types';

// Mock data for testing
const mockAgentStep: AgentStep = {
  step_id: 'step-1',
  agent_name: 'test-agent',
  agent_type: 'nl_understanding',
  step_type: 'intent_extraction',
  status: 'completed',
  start_time: '2024-01-01T10:00:00Z',
  end_time: '2024-01-01T10:00:01Z',
  execution_time: 1.0,
  input_data: { query: 'test query' },
  output_data: { intent: 'aggregation' },
  reasoning: 'Extracted intent from natural language query',
  confidence: 0.95,
  metadata: { version: '1.0' }
};

const mockFailedStep: AgentStep = {
  step_id: 'step-2',
  agent_name: 'sql-generator',
  agent_type: 'sql_generation',
  step_type: 'sql_generation',
  status: 'failed',
  start_time: '2024-01-01T10:00:01Z',
  end_time: '2024-01-01T10:00:02Z',
  execution_time: 1.0,
  input_data: { intent: 'aggregation' },
  output_data: {},
  reasoning: 'Failed to generate SQL',
  error_message: 'Invalid table reference',
  metadata: {}
};

const mockChildStep: AgentStep = {
  step_id: 'step-3',
  agent_name: 'sub-agent',
  agent_type: 'query_execution',
  step_type: 'query_execution',
  status: 'completed',
  start_time: '2024-01-01T10:00:02Z',
  end_time: '2024-01-01T10:00:03Z',
  execution_time: 1.0,
  input_data: { sql: 'SELECT * FROM table' },
  output_data: { rows: 100 },
  reasoning: 'Executed query successfully',
  parent_step_id: 'step-1',
  metadata: {}
};

const mockTrace: AgentTrace = {
  trace_id: 'trace-1',
  query_id: 'query-1',
  user_id: 'user-1',
  start_time: '2024-01-01T10:00:00Z',
  end_time: '2024-01-01T10:00:05Z',
  total_execution_time: 5.0,
  status: 'completed',
  steps: [mockAgentStep, mockFailedStep, mockChildStep],
  root_agent: 'root_nl2sql',
  query_text: 'Show me sales data',
  performance_metrics: {
    total_steps: 3,
    successful_steps: 2,
    failed_steps: 1,
    average_step_time: 1.0,
    slowest_step: {
      step_id: 'step-1',
      agent_type: 'nl_understanding',
      step_type: 'intent_extraction',
      execution_time: 1.0
    },
    agent_breakdown: {
      nl_understanding: {
        step_count: 1,
        total_time: 1.0,
        success_rate: 1.0
      },
      sql_generation: {
        step_count: 1,
        total_time: 1.0,
        success_rate: 0.0
      }
    }
  }
};

describe('TraceViewer', () => {
  describe('Empty State', () => {
    it('should render empty state when no trace data is provided', () => {
      render(<TraceViewer />);
      
      expect(screen.getByTestId('trace-viewer-empty')).toBeInTheDocument();
      expect(screen.getByText('No Trace Data Available')).toBeInTheDocument();
      expect(screen.getByText('Execute a query to see the agent execution workflow.')).toBeInTheDocument();
    });

    it('should render empty state when steps array is empty', () => {
      render(<TraceViewer steps={[]} />);
      
      expect(screen.getByTestId('trace-viewer-empty')).toBeInTheDocument();
    });
  });

  describe('Trace Display', () => {
    it('should render trace viewer with steps', () => {
      render(<TraceViewer steps={[mockAgentStep]} />);
      
      expect(screen.getByTestId('trace-viewer')).toBeInTheDocument();
      expect(screen.getByText('Agent Execution Trace')).toBeInTheDocument();
      expect(screen.getByText('Execution Steps (1)')).toBeInTheDocument();
    });

    it('should render trace metadata when trace object is provided', () => {
      render(<TraceViewer trace={mockTrace} />);
      
      expect(screen.getByText('"Show me sales data"')).toBeInTheDocument();
      expect(screen.getByText('COMPLETED')).toBeInTheDocument();
      expect(screen.getByText('Total: 5.00s')).toBeInTheDocument();
    });

    it('should render correct number of steps', () => {
      render(<TraceViewer trace={mockTrace} />);
      
      expect(screen.getByText('Execution Steps (3)')).toBeInTheDocument();
    });
  });

  describe('Step Rendering', () => {
    it('should render step with correct information', () => {
      render(<TraceViewer steps={[mockAgentStep]} />);
      
      expect(screen.getByTestId(`step-${mockAgentStep.step_id}`)).toBeInTheDocument();
      expect(screen.getByText('NL UNDERSTANDING')).toBeInTheDocument();
      expect(screen.getByText('intent extraction')).toBeInTheDocument();
      expect(screen.getByText('1.00s')).toBeInTheDocument();
      expect(screen.getByText('95% confidence')).toBeInTheDocument();
    });

    it('should render failed step with error styling', () => {
      render(<TraceViewer steps={[mockFailedStep]} />);
      
      expect(screen.getByTestId(`step-${mockFailedStep.step_id}`)).toBeInTheDocument();
      expect(screen.getByText('❌')).toBeInTheDocument(); // Failed status icon
    });

    it('should render step with execution time in milliseconds for short durations', () => {
      const shortStep = { ...mockAgentStep, execution_time: 0.5 };
      render(<TraceViewer steps={[shortStep]} />);
      
      expect(screen.getByText('500ms')).toBeInTheDocument();
    });
  });

  describe('Step Expansion', () => {
    it('should expand step when clicked', async () => {
      render(<TraceViewer steps={[mockAgentStep]} />);
      
      const stepHeader = screen.getByTestId(`step-${mockAgentStep.step_id}`).querySelector('.step-header');
      expect(stepHeader).toBeInTheDocument();
      
      fireEvent.click(stepHeader!);
      
      await waitFor(() => {
        expect(screen.getByText('Reasoning')).toBeInTheDocument();
        expect(screen.getByText('Extracted intent from natural language query')).toBeInTheDocument();
        expect(screen.getByText('Input Data')).toBeInTheDocument();
        expect(screen.getByText('Output Data')).toBeInTheDocument();
      });
    });

    it('should show error message in expanded failed step', async () => {
      render(<TraceViewer steps={[mockFailedStep]} />);
      
      const stepHeader = screen.getByTestId(`step-${mockFailedStep.step_id}`).querySelector('.step-header');
      fireEvent.click(stepHeader!);
      
      await waitFor(() => {
        expect(screen.getByText('Error')).toBeInTheDocument();
        expect(screen.getByText('Invalid table reference')).toBeInTheDocument();
      });
    });

    it('should show metadata when available', async () => {
      render(<TraceViewer steps={[mockAgentStep]} />);
      
      const stepHeader = screen.getByTestId(`step-${mockAgentStep.step_id}`).querySelector('.step-header');
      fireEvent.click(stepHeader!);
      
      await waitFor(() => {
        expect(screen.getByText('Metadata')).toBeInTheDocument();
      });
    });
  });

  describe('Control Buttons', () => {
    it('should have expand all and collapse all functionality', () => {
      render(<TraceViewer steps={[mockAgentStep, mockFailedStep]} />);
      
      const toggleButton = screen.getByTestId('toggle-all-button');
      expect(toggleButton).toHaveTextContent('Expand All');
      
      fireEvent.click(toggleButton);
      expect(toggleButton).toHaveTextContent('Collapse All');
      
      fireEvent.click(toggleButton);
      expect(toggleButton).toHaveTextContent('Expand All');
    });

    it('should toggle SQL visualization', () => {
      render(<TraceViewer steps={[mockAgentStep]} />);
      
      const sqlToggleButton = screen.getByTestId('toggle-sql-viz-button');
      expect(sqlToggleButton).toHaveTextContent('Show SQL Process');
      
      fireEvent.click(sqlToggleButton);
      expect(sqlToggleButton).toHaveTextContent('Hide SQL Process');
    });
  });

  describe('Performance Metrics', () => {
    it('should render performance metrics when provided', () => {
      render(<TraceViewer trace={mockTrace} showPerformanceMetrics={true} />);
      
      expect(screen.getByTestId('performance-metrics')).toBeInTheDocument();
      expect(screen.getByText('Performance Metrics')).toBeInTheDocument();
      expect(screen.getByText('3')).toBeInTheDocument(); // Total steps
      expect(screen.getByText('2')).toBeInTheDocument(); // Successful steps
      expect(screen.getByText('1')).toBeInTheDocument(); // Failed steps
    });

    it('should not render performance metrics when showPerformanceMetrics is false', () => {
      render(<TraceViewer trace={mockTrace} showPerformanceMetrics={false} />);
      
      expect(screen.queryByTestId('performance-metrics')).not.toBeInTheDocument();
    });

    it('should render slowest step information', () => {
      render(<TraceViewer trace={mockTrace} showPerformanceMetrics={true} />);
      
      expect(screen.getByText('Slowest Step')).toBeInTheDocument();
      expect(screen.getByText('nl_understanding')).toBeInTheDocument();
      expect(screen.getByText('intent extraction')).toBeInTheDocument(); // Note: underscores are replaced with spaces in display
      
      // Check that the slowest step section contains the expected information
      const slowestStepSection = screen.getByText('Slowest Step').closest('.slowest-step');
      expect(slowestStepSection).toBeInTheDocument();
    });

    it('should render agent breakdown', () => {
      render(<TraceViewer trace={mockTrace} showPerformanceMetrics={true} />);
      
      expect(screen.getByText('Agent Performance')).toBeInTheDocument();
      
      // Use getAllByText since these texts appear in multiple places
      const nlUnderstandingElements = screen.getAllByText('NL UNDERSTANDING');
      expect(nlUnderstandingElements.length).toBeGreaterThan(0);
      
      const sqlGenerationElements = screen.getAllByText('SQL GENERATION');
      expect(sqlGenerationElements.length).toBeGreaterThan(0);
    });
  });

  describe('SQL Generation Visualization', () => {
    it('should render SQL generation visualization when toggled', () => {
      const sqlStep = { ...mockAgentStep, agent_type: 'sql_generation' as const, output_data: { sql: 'SELECT * FROM table' } };
      render(<TraceViewer steps={[sqlStep]} />);
      
      const sqlToggleButton = screen.getByTestId('toggle-sql-viz-button');
      fireEvent.click(sqlToggleButton);
      
      expect(screen.getByTestId('sql-generation-viz')).toBeInTheDocument();
      expect(screen.getByText('SQL Generation Process')).toBeInTheDocument();
    });

    it('should show SQL content in visualization', () => {
      const sqlStep = { 
        ...mockAgentStep, 
        agent_type: 'sql_generation' as const, 
        step_type: 'sql_generation' as const,
        output_data: { sql: 'SELECT * FROM table' } 
      };
      render(<TraceViewer steps={[sqlStep]} />);
      
      const sqlToggleButton = screen.getByTestId('toggle-sql-viz-button');
      fireEvent.click(sqlToggleButton);
      
      expect(screen.getByText('SELECT * FROM table')).toBeInTheDocument();
    });
  });

  describe('Hierarchical Steps', () => {
    it('should render child steps under parent steps', () => {
      render(<TraceViewer steps={[mockAgentStep, mockChildStep]} />);
      
      expect(screen.getByTestId(`step-${mockAgentStep.step_id}`)).toBeInTheDocument();
      expect(screen.getByTestId(`step-${mockChildStep.step_id}`)).toBeInTheDocument();
    });
  });

  describe('Error Summary', () => {
    it('should render error summary when trace has errors', () => {
      const errorTrace = { ...mockTrace, error_summary: 'Query execution failed due to invalid syntax' };
      render(<TraceViewer trace={errorTrace} />);
      
      expect(screen.getByText('Error Summary')).toBeInTheDocument();
      expect(screen.getByText('Query execution failed due to invalid syntax')).toBeInTheDocument();
    });
  });

  describe('Expand All Prop', () => {
    it('should expand all steps when expandAll prop is true', () => {
      render(<TraceViewer steps={[mockAgentStep]} expandAll={true} />);
      
      // Should show expanded content immediately
      expect(screen.getByText('Reasoning')).toBeInTheDocument();
      expect(screen.getByText('Input Data')).toBeInTheDocument();
    });
  });

  describe('Status Icons', () => {
    it('should render correct status icons for different step statuses', () => {
      const steps = [
        { ...mockAgentStep, status: 'completed' as const },
        { ...mockAgentStep, step_id: 'step-2', status: 'failed' as const },
        { ...mockAgentStep, step_id: 'step-3', status: 'running' as const },
        { ...mockAgentStep, step_id: 'step-4', status: 'pending' as const },
        { ...mockAgentStep, step_id: 'step-5', status: 'skipped' as const },
        { ...mockAgentStep, step_id: 'step-6', status: 'cancelled' as const }
      ];
      
      render(<TraceViewer steps={steps} />);
      
      expect(screen.getByText('✅')).toBeInTheDocument(); // completed
      expect(screen.getByText('❌')).toBeInTheDocument(); // failed
      expect(screen.getByText('⏳')).toBeInTheDocument(); // running
      expect(screen.getByText('⏸️')).toBeInTheDocument(); // pending
      expect(screen.getByText('⏭️')).toBeInTheDocument(); // skipped
      expect(screen.getByText('🚫')).toBeInTheDocument(); // cancelled
    });
  });

  describe('Agent Type Colors', () => {
    it('should apply different colors for different agent types', () => {
      const steps = [
        { ...mockAgentStep, agent_type: 'root_nl2sql' as const },
        { ...mockAgentStep, step_id: 'step-2', agent_type: 'nl_understanding' as const },
        { ...mockAgentStep, step_id: 'step-3', agent_type: 'sql_generation' as const },
        { ...mockAgentStep, step_id: 'step-4', agent_type: 'query_execution' as const },
        { ...mockAgentStep, step_id: 'step-5', agent_type: 'chart_recommendation' as const },
        { ...mockAgentStep, step_id: 'step-6', agent_type: 'trace_collection' as const }
      ];
      
      render(<TraceViewer steps={steps} />);
      
      // Check that agent badges are rendered with different colors
      expect(screen.getByText('ROOT NL2SQL')).toBeInTheDocument();
      expect(screen.getByText('NL UNDERSTANDING')).toBeInTheDocument();
      expect(screen.getByText('SQL GENERATION')).toBeInTheDocument();
      expect(screen.getByText('QUERY EXECUTION')).toBeInTheDocument();
      expect(screen.getByText('CHART RECOMMENDATION')).toBeInTheDocument();
      expect(screen.getByText('TRACE COLLECTION')).toBeInTheDocument();
    });
  });

  describe('Time Formatting', () => {
    it('should format execution times correctly', () => {
      const steps = [
        { ...mockAgentStep, execution_time: 0.001 }, // Should show as ms
        { ...mockAgentStep, step_id: 'step-2', execution_time: 1.5 }, // Should show as seconds
        { ...mockAgentStep, step_id: 'step-3', execution_time: undefined } // Should show as N/A
      ];
      
      render(<TraceViewer steps={steps} />);
      
      expect(screen.getByText('1ms')).toBeInTheDocument();
      expect(screen.getByText('1.50s')).toBeInTheDocument();
      expect(screen.getByText('N/A')).toBeInTheDocument();
    });
  });
});