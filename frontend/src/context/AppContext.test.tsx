import React from 'react';
import { render, screen, act } from '@testing-library/react';
import { AppProvider, useAppContext } from './AppContext';
import { NLQuery, QueryResult, ChartRecommendation, AgentStep, BigQueryConfig } from '../types';

// Test component to access context
function TestComponent() {
  const { state, dispatch } = useAppContext();
  
  return (
    <div>
      <div data-testid="current-query">{state.currentQuery}</div>
      <div data-testid="loading">{state.isLoading.toString()}</div>
      <div data-testid="error">{state.error || 'no-error'}</div>
      <div data-testid="history-count">{state.queryHistory.length}</div>
      
      <button 
        onClick={() => dispatch({ type: 'SET_CURRENT_QUERY', payload: 'test query' })}
        data-testid="set-query"
      >
        Set Query
      </button>
      
      <button 
        onClick={() => dispatch({ type: 'SET_LOADING', payload: true })}
        data-testid="set-loading"
      >
        Set Loading
      </button>
      
      <button 
        onClick={() => dispatch({ type: 'SET_ERROR', payload: 'test error' })}
        data-testid="set-error"
      >
        Set Error
      </button>
      
      <button 
        onClick={() => {
          const query: NLQuery = {
            text: 'test query',
            user_id: 'test-user',
            timestamp: new Date(),
          };
          dispatch({ type: 'ADD_TO_HISTORY', payload: query });
        }}
        data-testid="add-history"
      >
        Add to History
      </button>
    </div>
  );
}

describe('AppContext', () => {
  test('provides initial state', () => {
    render(
      <AppProvider>
        <TestComponent />
      </AppProvider>
    );
    
    expect(screen.getByTestId('current-query')).toHaveTextContent('');
    expect(screen.getByTestId('loading')).toHaveTextContent('false');
    expect(screen.getByTestId('error')).toHaveTextContent('no-error');
    expect(screen.getByTestId('history-count')).toHaveTextContent('0');
  });

  test('updates current query', () => {
    render(
      <AppProvider>
        <TestComponent />
      </AppProvider>
    );
    
    act(() => {
      screen.getByTestId('set-query').click();
    });
    
    expect(screen.getByTestId('current-query')).toHaveTextContent('test query');
  });

  test('updates loading state', () => {
    render(
      <AppProvider>
        <TestComponent />
      </AppProvider>
    );
    
    act(() => {
      screen.getByTestId('set-loading').click();
    });
    
    expect(screen.getByTestId('loading')).toHaveTextContent('true');
  });

  test('updates error state', () => {
    render(
      <AppProvider>
        <TestComponent />
      </AppProvider>
    );
    
    act(() => {
      screen.getByTestId('set-error').click();
    });
    
    expect(screen.getByTestId('error')).toHaveTextContent('test error');
  });

  test('adds query to history', () => {
    render(
      <AppProvider>
        <TestComponent />
      </AppProvider>
    );
    
    act(() => {
      screen.getByTestId('add-history').click();
    });
    
    expect(screen.getByTestId('history-count')).toHaveTextContent('1');
  });

  test('throws error when used outside provider', () => {
    // Suppress console.error for this test
    const consoleSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
    
    expect(() => {
      render(<TestComponent />);
    }).toThrow('useAppContext must be used within an AppProvider');
    
    consoleSpy.mockRestore();
  });
});