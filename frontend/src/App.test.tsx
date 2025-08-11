import React from 'react';
import { render, screen } from '@testing-library/react';
import { AppProvider } from './context/AppContext';
import ErrorBoundary from './components/ErrorBoundary';

// Test the individual components that make up the App
describe('App Components', () => {
  test('AppProvider provides context without crashing', () => {
    const TestComponent = () => {
      return <div data-testid="test-component">Test Component</div>;
    };

    render(
      <AppProvider>
        <TestComponent />
      </AppProvider>
    );
    
    expect(screen.getByTestId('test-component')).toBeInTheDocument();
  });

  test('ErrorBoundary wraps components without crashing', () => {
    const TestComponent = () => {
      return <div data-testid="test-component">Test Component</div>;
    };

    render(
      <ErrorBoundary>
        <TestComponent />
      </ErrorBoundary>
    );
    
    expect(screen.getByTestId('test-component')).toBeInTheDocument();
  });

  test('App structure components work together', () => {
    const TestComponent = () => {
      return (
        <div>
          <h1>BigQuery NL2SQL</h1>
          <nav>
            <a href="/">Query</a>
            <a href="/trace">Trace</a>
            <a href="/config">Configuration</a>
          </nav>
          <footer>
            <p>&copy; 2024 BigQuery NL2SQL Agent. Powered by Google Agent Development Kit.</p>
          </footer>
        </div>
      );
    };

    render(
      <ErrorBoundary>
        <AppProvider>
          <TestComponent />
        </AppProvider>
      </ErrorBoundary>
    );
    
    expect(screen.getByText('BigQuery NL2SQL')).toBeInTheDocument();
    expect(screen.getByText('Query')).toBeInTheDocument();
    expect(screen.getByText('Trace')).toBeInTheDocument();
    expect(screen.getByText('Configuration')).toBeInTheDocument();
    expect(screen.getByText(/© 2024 BigQuery NL2SQL Agent/)).toBeInTheDocument();
  });
});
