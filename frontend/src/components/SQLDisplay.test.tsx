import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import SQLDisplay from './SQLDisplay';
import { SQLQuery, SQLValidationResult, AppState } from '../types';

// Mock react-syntax-highlighter
jest.mock('react-syntax-highlighter', () => ({
  Prism: ({ children, ...props }: any) => (
    <pre data-testid="syntax-highlighter" {...props}>
      <code>{children}</code>
    </pre>
  )
}));

jest.mock('react-syntax-highlighter/dist/esm/styles/prism', () => ({
  tomorrow: {}
}));

// Mock clipboard API
Object.assign(navigator, {
  clipboard: {
    writeText: jest.fn(() => Promise.resolve())
  }
});

// Mock AppContext
const mockAppState: AppState = {
  currentQuery: '',
  queryHistory: [],
  currentResult: {
    data: [],
    columns: [],
    row_count: 0,
    execution_time: 1.5,
    sql_query: 'SELECT * FROM test_table WHERE id = 1'
  },
  chartRecommendations: [],
  currentTrace: [],
  isLoading: false
};

// Mock the useAppContext hook
const mockUseAppContext = jest.fn();

jest.mock('../context/AppContext', () => ({
  useAppContext: () => mockUseAppContext()
}));

const MockAppContextProvider: React.FC<{ children: React.ReactNode; state?: Partial<AppState> }> = ({ 
  children, 
  state = {} 
}) => {
  const mockState = { ...mockAppState, ...state };
  const mockDispatch = jest.fn();
  
  // Set up the mock to return our test state
  mockUseAppContext.mockReturnValue({ state: mockState, dispatch: mockDispatch });
  
  return <>{children}</>;
};

describe('SQLDisplay Component', () => {
  const mockSQLQuery: SQLQuery = {
    sql: 'SELECT name, age FROM users WHERE age > 25 ORDER BY name',
    explanation: 'This query selects names and ages of users older than 25, ordered by name',
    confidence: 0.85,
    tables_used: ['users']
  };

  const mockValidationResult: SQLValidationResult = {
    isValid: true,
    errors: [],
    warnings: []
  };

  const mockExecutionResult = {
    success: true,
    message: 'Query executed successfully',
    executionTime: 2.3,
    rowCount: 150
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Rendering', () => {
    it('renders no SQL state when no query is provided', () => {
      render(
        <MockAppContextProvider state={{ currentResult: undefined }}>
          <SQLDisplay />
        </MockAppContextProvider>
      );

      expect(screen.getByText('No SQL Query')).toBeInTheDocument();
      expect(screen.getByText('Submit a natural language query to see the generated SQL here')).toBeInTheDocument();
    });

    it('renders SQL query from props', () => {
      render(
        <MockAppContextProvider>
          <SQLDisplay sqlQuery={mockSQLQuery} />
        </MockAppContextProvider>
      );

      expect(screen.getByText('Generated SQL Query')).toBeInTheDocument();
      expect(screen.getByTestId('syntax-highlighter')).toHaveTextContent(mockSQLQuery.sql);
    });

    it('renders SQL query from context when no props provided', () => {
      render(
        <MockAppContextProvider>
          <SQLDisplay />
        </MockAppContextProvider>
      );

      expect(screen.getByText('Generated SQL Query')).toBeInTheDocument();
      expect(screen.getByTestId('syntax-highlighter')).toHaveTextContent(mockAppState.currentResult!.sql_query);
    });

    it('displays confidence indicator when confidence is provided', () => {
      render(
        <MockAppContextProvider>
          <SQLDisplay sqlQuery={mockSQLQuery} />
        </MockAppContextProvider>
      );

      expect(screen.getByText('High Confidence (85%)')).toBeInTheDocument();
    });

    it('displays tables used when provided', () => {
      render(
        <MockAppContextProvider>
          <SQLDisplay sqlQuery={mockSQLQuery} />
        </MockAppContextProvider>
      );

      expect(screen.getByText('Tables used:')).toBeInTheDocument();
      expect(screen.getByText('users')).toBeInTheDocument();
    });

    it('displays explanation when provided', () => {
      render(
        <MockAppContextProvider>
          <SQLDisplay sqlQuery={mockSQLQuery} />
        </MockAppContextProvider>
      );

      expect(screen.getByText('SQL Explanation & Reasoning')).toBeInTheDocument();
      expect(screen.getByText(mockSQLQuery.explanation)).toBeInTheDocument();
    });
  });

  describe('Actions', () => {
    it('copies SQL to clipboard when copy button is clicked', async () => {
      render(
        <MockAppContextProvider>
          <SQLDisplay sqlQuery={mockSQLQuery} />
        </MockAppContextProvider>
      );

      const copyButton = screen.getByText('📋 Copy');
      fireEvent.click(copyButton);

      expect(navigator.clipboard.writeText).toHaveBeenCalledWith(mockSQLQuery.sql);
      await waitFor(() => {
        expect(screen.getByText('✅ Copied!')).toBeInTheDocument();
      });
    });

    it('enters edit mode when edit button is clicked', () => {
      render(
        <MockAppContextProvider>
          <SQLDisplay sqlQuery={mockSQLQuery} />
        </MockAppContextProvider>
      );

      const editButton = screen.getByText('✏️ Edit');
      fireEvent.click(editButton);

      expect(screen.getByDisplayValue(mockSQLQuery.sql)).toBeInTheDocument();
      expect(screen.getByText('💾 Save')).toBeInTheDocument();
      expect(screen.getByText('❌ Cancel')).toBeInTheDocument();
    });

    it('calls onExecute when execute button is clicked', () => {
      const mockOnExecute = jest.fn();
      
      render(
        <MockAppContextProvider>
          <SQLDisplay sqlQuery={mockSQLQuery} onExecute={mockOnExecute} />
        </MockAppContextProvider>
      );

      const executeButton = screen.getByText('▶️ Execute');
      fireEvent.click(executeButton);

      expect(mockOnExecute).toHaveBeenCalledWith(mockSQLQuery.sql);
    });

    it('shows executing state when isExecuting is true', () => {
      render(
        <MockAppContextProvider>
          <SQLDisplay sqlQuery={mockSQLQuery} isExecuting={true} />
        </MockAppContextProvider>
      );

      expect(screen.getByText('⏳ Executing...')).toBeInTheDocument();
      expect(screen.getByText('⏳ Executing...')).toBeDisabled();
    });
  });

  describe('Execution Results', () => {
    it('displays successful execution result', () => {
      render(
        <MockAppContextProvider>
          <SQLDisplay 
            sqlQuery={mockSQLQuery} 
            executionResult={mockExecutionResult}
          />
        </MockAppContextProvider>
      );

      expect(screen.getByText('Query Executed Successfully')).toBeInTheDocument();
      expect(screen.getByText('Query executed successfully')).toBeInTheDocument();
      expect(screen.getByText('⏱️ 2.30s')).toBeInTheDocument();
      expect(screen.getByText('📊 150 rows')).toBeInTheDocument();
    });

    it('displays failed execution result', () => {
      const failedResult = {
        success: false,
        message: 'Table not found: invalid_table'
      };

      render(
        <MockAppContextProvider>
          <SQLDisplay 
            sqlQuery={mockSQLQuery} 
            executionResult={failedResult}
          />
        </MockAppContextProvider>
      );

      expect(screen.getByText('Query Execution Failed')).toBeInTheDocument();
      expect(screen.getByText('Table not found: invalid_table')).toBeInTheDocument();
    });
  });

  describe('Confidence Levels', () => {
    it('displays high confidence correctly', () => {
      render(
        <MockAppContextProvider>
          <SQLDisplay sqlQuery={{ ...mockSQLQuery, confidence: 0.9 }} />
        </MockAppContextProvider>
      );

      expect(screen.getByText('High Confidence (90%)')).toBeInTheDocument();
    });

    it('displays medium confidence correctly', () => {
      render(
        <MockAppContextProvider>
          <SQLDisplay sqlQuery={{ ...mockSQLQuery, confidence: 0.7 }} />
        </MockAppContextProvider>
      );

      expect(screen.getByText('Medium Confidence (70%)')).toBeInTheDocument();
    });

    it('displays low confidence correctly', () => {
      render(
        <MockAppContextProvider>
          <SQLDisplay sqlQuery={{ ...mockSQLQuery, confidence: 0.4 }} />
        </MockAppContextProvider>
      );

      expect(screen.getByText('Low Confidence (40%)')).toBeInTheDocument();
    });
  });
});