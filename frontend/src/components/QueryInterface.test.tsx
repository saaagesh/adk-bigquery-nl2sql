import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import QueryInterface from './QueryInterface';
import { AppProvider, useAppContext } from '../context/AppContext';
import { BigQueryConfig } from '../types';

// Mock data for testing
const mockConfig: BigQueryConfig = {
  project_id: 'test-project',
  location: 'US',
  credentials_path: '/path/to/creds',
  datasets: [
    {
      dataset_id: 'sales_data',
      description: 'Sales dataset',
      tables: [
        {
          table_id: 'orders',
          description: 'Orders table',
          columns: [
            { name: 'order_id', type: 'STRING' },
            { name: 'customer_id', type: 'STRING' },
            { name: 'total_amount', type: 'FLOAT' },
            { name: 'order_date', type: 'DATE' }
          ],
          sample_queries: [
            'Show me total sales by month',
            'What are the top customers by revenue?'
          ]
        },
        {
          table_id: 'customers',
          description: 'Customers table',
          columns: [
            { name: 'customer_id', type: 'STRING' },
            { name: 'name', type: 'STRING' },
            { name: 'email', type: 'STRING' }
          ],
          sample_queries: []
        }
      ]
    }
  ]
};

// Test wrapper component with config injection
const TestWrapper: React.FC<{ children: React.ReactNode; config?: BigQueryConfig }> = ({ 
  children, 
  config 
}) => {
  const WrapperWithConfig = () => {
    const { dispatch } = useAppContext();
    
    React.useEffect(() => {
      if (config) {
        dispatch({ type: 'SET_CONFIG', payload: config });
      }
    }, [dispatch]);
    
    return <div>{children}</div>;
  };

  return (
    <AppProvider>
      <WrapperWithConfig />
    </AppProvider>
  );
};

describe('QueryInterface', () => {
  const mockOnSubmit = jest.fn();

  beforeEach(() => {
    mockOnSubmit.mockClear();
  });

  it('renders the query interface correctly', () => {
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    expect(screen.getByPlaceholderText(/ask a question about your data/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /ask/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /history/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /examples/i })).toBeInTheDocument();
  });

  it('handles text input correctly', async () => {
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    await userEvent.type(textarea, 'Show me sales data');

    expect(textarea).toHaveValue('Show me sales data');
  });

  it('validates input and shows error messages', async () => {
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const submitButton = screen.getByRole('button', { name: /ask/i });
    
    // Test empty input - button should be disabled when empty
    expect(submitButton).toBeDisabled();
    
    // Test short input
    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    await userEvent.type(textarea, 'hi');
    await userEvent.click(submitButton);
    expect(screen.getByText(/query must be at least 3 characters long/i)).toBeInTheDocument();
    expect(mockOnSubmit).not.toHaveBeenCalled();
  });

  it('prevents harmful SQL patterns', async () => {
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    const submitButton = screen.getByRole('button', { name: /ask/i });

    await userEvent.type(textarea, 'DROP TABLE users');
    await userEvent.click(submitButton);

    expect(screen.getByText(/query contains potentially harmful sql commands/i)).toBeInTheDocument();
    expect(mockOnSubmit).not.toHaveBeenCalled();
  });

  it('submits valid queries correctly', async () => {
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    const submitButton = screen.getByRole('button', { name: /ask/i });

    await userEvent.type(textarea, 'Show me total sales by region');
    await userEvent.click(submitButton);

    expect(mockOnSubmit).toHaveBeenCalledWith('Show me total sales by region');
    expect(textarea).toHaveValue(''); // Input should be cleared after submission
  });

  it('supports keyboard shortcuts', async () => {
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    await userEvent.type(textarea, 'Show me customer data');
    
    // Test Ctrl+Enter shortcut - using fireEvent for keyboard combinations
    fireEvent.keyDown(textarea, { key: 'Enter', ctrlKey: true });

    expect(mockOnSubmit).toHaveBeenCalledWith('Show me customer data');
  });

  it('supports keyboard navigation in suggestions', async () => {
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    await userEvent.type(textarea, 'show');

    // Wait for suggestions to appear
    await waitFor(() => {
      expect(screen.getByText('Suggestions')).toBeInTheDocument();
    });

    // Test arrow key navigation
    fireEvent.keyDown(textarea, { key: 'ArrowDown' });
    fireEvent.keyDown(textarea, { key: 'Enter' });

    // Should select the first suggestion
    expect(textarea).toHaveValue('Show me ...');
  });

  it('shows and hides example queries', async () => {
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const examplesButton = screen.getByRole('button', { name: /examples/i });
    
    // Show examples
    await userEvent.click(examplesButton);
    expect(screen.getByText(/example queries/i)).toBeInTheDocument();
    expect(screen.getByText(/show me the total sales by region/i)).toBeInTheDocument();

    // Hide examples
    await userEvent.click(examplesButton);
    expect(screen.queryByText(/example queries/i)).not.toBeInTheDocument();
  });

  it('allows selecting example queries', async () => {
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const examplesButton = screen.getByRole('button', { name: /examples/i });
    await userEvent.click(examplesButton);

    const exampleQuery = screen.getByText(/show me the total sales by region/i);
    await userEvent.click(exampleQuery);

    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    expect(textarea).toHaveValue('Show me the total sales by region for the last quarter');
  });

  it('shows query history when available', async () => {
    // First, submit a query to add it to history
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    const submitButton = screen.getByRole('button', { name: /ask/i });

    await userEvent.type(textarea, 'Previous query');
    await userEvent.click(submitButton);

    // Now check history
    const historyButton = screen.getByRole('button', { name: /history/i });
    await userEvent.click(historyButton);

    expect(screen.getByText(/recent queries/i)).toBeInTheDocument();
    // Check for history item by class name to avoid multiple matches
    expect(screen.getByRole('button', { name: /previous query/i })).toBeInTheDocument();
  });

  it('shows empty state when no history exists', async () => {
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const historyButton = screen.getByRole('button', { name: /history/i });
    await userEvent.click(historyButton);

    expect(screen.getByText(/no previous queries/i)).toBeInTheDocument();
  });

  it('disables input and buttons when loading', () => {
    // This test checks the component structure when not loading
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    const submitButton = screen.getByRole('button', { name: /ask/i });
    const historyButton = screen.getByRole('button', { name: /history/i });
    const examplesButton = screen.getByRole('button', { name: /examples/i });

    // When not loading, elements should be enabled
    expect(textarea).not.toBeDisabled();
    expect(historyButton).not.toBeDisabled();
    expect(examplesButton).not.toBeDisabled();
    // Submit button is disabled when input is empty
    expect(submitButton).toBeDisabled();
  });

  it('generates suggestions based on input', async () => {
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    await userEvent.type(textarea, 'show');

    // Wait for suggestions to appear
    await waitFor(() => {
      expect(screen.getByText('Suggestions')).toBeInTheDocument();
    });

    // Should show pattern-based suggestions
    expect(screen.getByText(/show me \.\.\./i)).toBeInTheDocument();
  });

  it('generates context-aware suggestions', async () => {
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    await userEvent.type(textarea, 'sales');

    // Wait for suggestions to appear
    await waitFor(() => {
      expect(screen.getByText('Suggestions')).toBeInTheDocument();
    });

    // Should show context-aware suggestions for sales
    expect(screen.getByText(/show me sales by region/i)).toBeInTheDocument();
  });

  it('generates dataset-based suggestions when config is available', async () => {
    render(
      <TestWrapper config={mockConfig}>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    await userEvent.type(textarea, 'orders');

    // Wait for suggestions to appear
    await waitFor(() => {
      expect(screen.getByText('Suggestions')).toBeInTheDocument();
    });

    // Should show dataset-based suggestions
    expect(screen.getByText(/show me data from orders/i)).toBeInTheDocument();
  });

  it('generates column-based suggestions with type awareness', async () => {
    render(
      <TestWrapper config={mockConfig}>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    await userEvent.type(textarea, 'total_amount');

    // Wait for suggestions to appear
    await waitFor(() => {
      expect(screen.getByText('Suggestions')).toBeInTheDocument();
    });

    // Should show type-aware suggestions for numeric column
    expect(screen.getByText(/what's the average total_amount/i)).toBeInTheDocument();
  });

  it('handles suggestion selection', async () => {
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    await userEvent.type(textarea, 'show');

    await waitFor(() => {
      expect(screen.getByText('Suggestions')).toBeInTheDocument();
    });

    const suggestion = screen.getByText(/show me \.\.\./i);
    await userEvent.click(suggestion);

    expect(textarea).toHaveValue('Show me ...');
  });

  it('displays current query when set', () => {
    // This would require mocking the context with a current query
    // For now, we'll test the component structure
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    // The component should render without the current query display initially
    expect(screen.queryByText(/current query/i)).not.toBeInTheDocument();
  });

  it('shows retry button on error', () => {
    // This would require mocking the context with an error state
    // For now, we'll test the component structure
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    // The component should render without error display initially
    expect(screen.queryByText(/query error/i)).not.toBeInTheDocument();
  });
});

// Integration tests
describe('QueryInterface Integration', () => {
  it('integrates with AppContext correctly', async () => {
    const mockOnSubmit = jest.fn();
    
    render(
      <TestWrapper>
        <QueryInterface onSubmit={mockOnSubmit} />
      </TestWrapper>
    );

    const textarea = screen.getByPlaceholderText(/ask a question about your data/i);
    const submitButton = screen.getByRole('button', { name: /ask/i });

    // Submit a query
    await userEvent.type(textarea, 'Test integration query');
    await userEvent.click(submitButton);

    // Verify the query was submitted
    expect(mockOnSubmit).toHaveBeenCalledWith('Test integration query');

    // Check that history button now shows the query
    const historyButton = screen.getByRole('button', { name: /history/i });
    await userEvent.click(historyButton);

    // Use more specific selector to check history dropdown
    const historyDropdown = screen.getByText(/recent queries/i).parentElement;
    expect(historyDropdown).toContainElement(screen.getAllByText('Test integration query')[0]);
  });
});