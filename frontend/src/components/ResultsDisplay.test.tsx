import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import '@testing-library/jest-dom';
import ResultsDisplay from './ResultsDisplay';
import { AppProvider } from '../context/AppContext';
import { QueryResult, ColumnInfo } from '../types';

// Mock data for testing
const mockColumns: ColumnInfo[] = [
  { name: 'id', type: 'INTEGER' },
  { name: 'name', type: 'STRING' }
];

const mockData = [
  { id: 1, name: 'Product A' },
  { id: 2, name: 'Product B' }
];

const mockQueryResult: QueryResult = {
  data: mockData,
  columns: mockColumns,
  row_count: 2,
  execution_time: 1.23,
  sql_query: 'SELECT * FROM products'
};

// Mock URL.createObjectURL and related functions for export testing
global.URL.createObjectURL = jest.fn(() => 'mock-url');
global.URL.revokeObjectURL = jest.fn();

// Mock document.createElement for export testing
const mockLink = {
  href: '',
  download: '',
  click: jest.fn(),
};
const originalCreateElement = document.createElement;
document.createElement = jest.fn((tagName) => {
  if (tagName === 'a') {
    return mockLink as any;
  }
  return originalCreateElement.call(document, tagName);
});

// Mock document.body methods
document.body.appendChild = jest.fn();
document.body.removeChild = jest.fn();

describe('ResultsDisplay', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders without crashing', () => {
    render(
      <AppProvider>
        <ResultsDisplay />
      </AppProvider>
    );
    
    expect(screen.getByText('No Results Yet')).toBeInTheDocument();
    expect(screen.getByText('Submit a query to see results here')).toBeInTheDocument();
  });

  it('displays query results with metadata', () => {
    render(
      <AppProvider>
        <ResultsDisplay result={mockQueryResult} />
      </AppProvider>
    );
    
    expect(screen.getByText('Query Results')).toBeInTheDocument();
    expect(screen.getByText((content, element) => {
      return element?.textContent === '📊 2 rows';
    })).toBeInTheDocument();
    expect(screen.getByText((content, element) => {
      return element?.textContent === '⏱️ 1.23s';
    })).toBeInTheDocument();
    expect(screen.getByText((content, element) => {
      return element?.textContent === '📋 2 columns';
    })).toBeInTheDocument();
  });

  it('displays table with correct structure and data', () => {
    render(
      <AppProvider>
        <ResultsDisplay result={mockQueryResult} />
      </AppProvider>
    );
    
    // Check table structure
    expect(screen.getByRole('table')).toBeInTheDocument();
    expect(screen.getAllByRole('columnheader')).toHaveLength(2);
    expect(screen.getAllByRole('row')).toHaveLength(3); // 1 header + 2 data rows

    // Check data content
    expect(screen.getByText('Product A')).toBeInTheDocument();
    expect(screen.getByText('Product B')).toBeInTheDocument();
  });

  it('handles empty data gracefully', () => {
    const emptyResult: QueryResult = {
      ...mockQueryResult,
      data: [],
      row_count: 0
    };
    
    render(
      <AppProvider>
        <ResultsDisplay result={emptyResult} />
      </AppProvider>
    );
    
    expect(screen.getByText('Query Results')).toBeInTheDocument();
    expect(screen.getByText((content, element) => {
      return element?.textContent === '📊 0 rows';
    })).toBeInTheDocument();
    expect(screen.getByText('No data to display')).toBeInTheDocument();
  });

  it('sorts data when column header is clicked', () => {
    render(
      <AppProvider>
        <ResultsDisplay result={mockQueryResult} />
      </AppProvider>
    );

    // Click on name column to sort
    const nameHeader = screen.getByText('name');
    fireEvent.click(nameHeader);

    // Check if data is sorted (first row should be Product A)
    const rows = screen.getAllByRole('row');
    expect(rows[1]).toHaveTextContent('Product A');
  });

  it('filters data based on search input', () => {
    render(
      <AppProvider>
        <ResultsDisplay result={mockQueryResult} />
      </AppProvider>
    );

    const filterInput = screen.getByPlaceholderText('Filter results...');
    fireEvent.change(filterInput, { target: { value: 'Product A' } });

    // Should only show Product A
    expect(screen.getByText('Product A')).toBeInTheDocument();
    expect(screen.queryByText('Product B')).not.toBeInTheDocument();
    
    // Check filtered count
    expect(screen.getByText((content, element) => {
      return element?.textContent === '📊 1 rows (filtered from 2)';
    })).toBeInTheDocument();
  });

  it('shows clear filter button when filtering', () => {
    render(
      <AppProvider>
        <ResultsDisplay result={mockQueryResult} />
      </AppProvider>
    );

    const filterInput = screen.getByPlaceholderText('Filter results...');
    fireEvent.change(filterInput, { target: { value: 'Product' } });

    const clearButton = screen.getByTitle('Clear filter');
    expect(clearButton).toBeInTheDocument();

    fireEvent.click(clearButton);
    expect(filterInput).toHaveValue('');
  });

  it('renders export buttons', () => {
    render(
      <AppProvider>
        <ResultsDisplay result={mockQueryResult} />
      </AppProvider>
    );
    
    expect(screen.getByText('📄 CSV')).toBeInTheDocument();
    expect(screen.getByText('📋 JSON')).toBeInTheDocument();
  });

  it('disables export buttons when no data', () => {
    const emptyResult: QueryResult = {
      ...mockQueryResult,
      data: [],
      row_count: 0
    };
    
    render(
      <AppProvider>
        <ResultsDisplay result={emptyResult} />
      </AppProvider>
    );
    
    const csvButton = screen.getByText('📄 CSV');
    const jsonButton = screen.getByText('📋 JSON');
    
    expect(csvButton).toBeDisabled();
    expect(jsonButton).toBeDisabled();
  });

  it('calls export handler when export buttons are clicked', () => {
    const mockOnExport = jest.fn();
    
    render(
      <AppProvider>
        <ResultsDisplay result={mockQueryResult} onExport={mockOnExport} />
      </AppProvider>
    );

    const csvButton = screen.getByText('📄 CSV');
    fireEvent.click(csvButton);

    expect(mockOnExport).toHaveBeenCalledWith('csv', expect.any(Array));
  });

  it('creates download link for CSV export', () => {
    render(
      <AppProvider>
        <ResultsDisplay result={mockQueryResult} />
      </AppProvider>
    );

    const csvButton = screen.getByText('📄 CSV');
    fireEvent.click(csvButton);

    expect(global.URL.createObjectURL).toHaveBeenCalled();
    expect(mockLink.click).toHaveBeenCalled();
    expect(mockLink.download).toContain('.csv');
  });

  it('creates download link for JSON export', () => {
    render(
      <AppProvider>
        <ResultsDisplay result={mockQueryResult} />
      </AppProvider>
    );

    const jsonButton = screen.getByText('📋 JSON');
    fireEvent.click(jsonButton);

    expect(global.URL.createObjectURL).toHaveBeenCalled();
    expect(mockLink.click).toHaveBeenCalled();
    expect(mockLink.download).toContain('.json');
  });

  it('handles null and undefined values', () => {
    const dataWithNulls = [
      { id: 1, name: null }
    ];
    
    const resultWithNulls: QueryResult = {
      ...mockQueryResult,
      data: dataWithNulls,
      row_count: 1
    };

    render(
      <AppProvider>
        <ResultsDisplay result={resultWithNulls} />
      </AppProvider>
    );

    // Should handle null/undefined gracefully
    const rows = screen.getAllByRole('row');
    expect(rows[1]).toBeInTheDocument(); // Data row should still render
  });

  it('applies responsive classes', () => {
    render(
      <AppProvider>
        <ResultsDisplay result={mockQueryResult} />
      </AppProvider>
    );

    const container = screen.getByText('Query Results').closest('.results-display');
    expect(container).toHaveClass('results-display');
    
    // Check that responsive CSS classes are applied
    const table = screen.getByRole('table');
    expect(table).toHaveClass('results-table');
  });

  it('has proper ARIA labels and roles', () => {
    render(
      <AppProvider>
        <ResultsDisplay result={mockQueryResult} />
      </AppProvider>
    );

    // Check table accessibility
    expect(screen.getByRole('table')).toBeInTheDocument();
    expect(screen.getAllByRole('columnheader')).toHaveLength(2);
    expect(screen.getAllByRole('row')).toHaveLength(3);

    // Check button accessibility
    const csvButton = screen.getByTitle('Export as CSV');
    expect(csvButton).toBeInTheDocument();
    
    const jsonButton = screen.getByTitle('Export as JSON');
    expect(jsonButton).toBeInTheDocument();
  });

  it('supports keyboard navigation', () => {
    render(
      <AppProvider>
        <ResultsDisplay result={mockQueryResult} />
      </AppProvider>
    );

    // Focus on filter input
    const filterInput = screen.getByPlaceholderText('Filter results...');
    filterInput.focus();
    expect(filterInput).toHaveFocus();

    // Check that export buttons are focusable
    const csvButton = screen.getByText('📄 CSV');
    csvButton.focus();
    expect(csvButton).toHaveFocus();
  });
});