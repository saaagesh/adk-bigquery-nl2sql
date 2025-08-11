import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import BarChart from './BarChart';
import { ChartRecommendation, QueryResult } from '../../types';

// Mock Chart.js
jest.mock('react-chartjs-2', () => ({
  Bar: jest.fn().mockImplementation(({ onClick, data, options }) => (
    <div 
      data-testid="bar-chart"
      onClick={onClick}
      data-chart-data={JSON.stringify(data)}
      data-chart-options={JSON.stringify(options)}
    >
      Bar Chart Mock
    </div>
  )),
  getElementAtEvent: jest.fn(() => [{ datasetIndex: 0, index: 0 }]),
}));

jest.mock('chart.js', () => ({
  Chart: {
    register: jest.fn(),
  },
  CategoryScale: {},
  LinearScale: {},
  BarElement: {},
  Title: {},
  Tooltip: {},
  Legend: {},
}));

const mockData: QueryResult = {
  data: [
    { category: 'A', value: 10 },
    { category: 'B', value: 20 },
    { category: 'C', value: 15 },
  ],
  columns: [
    { name: 'category', type: 'STRING' },
    { name: 'value', type: 'INTEGER' },
  ],
  row_count: 3,
  execution_time: 0.5,
  sql_query: 'SELECT category, value FROM test_table',
};

const mockRecommendation: ChartRecommendation = {
  chart_type: 'bar',
  confidence: 0.9,
  reasoning: 'Bar chart is suitable for categorical data with numeric values',
  config: {
    x_column: 'category',
    y_columns: ['value'],
    title: 'Test Bar Chart',
    x_label: 'Categories',
    y_label: 'Values',
  },
};

describe('BarChart', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders bar chart with correct data', () => {
    render(
      <BarChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    // Check that the container is rendered
    expect(screen.getByText('📷 PNG')).toBeInTheDocument();
    expect(screen.getByText('🎨 SVG')).toBeInTheDocument();
    expect(screen.getByText(/Why this chart\?/)).toBeInTheDocument();
  });

  it('displays export controls', () => {
    render(
      <BarChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    expect(screen.getByTitle('Export as PNG')).toBeInTheDocument();
    expect(screen.getByTitle('Export as SVG')).toBeInTheDocument();
  });

  it('shows chart reasoning when provided', () => {
    render(
      <BarChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    expect(screen.getByText(/Why this chart\?/)).toBeInTheDocument();
    expect(screen.getByText(/Confidence: 90\.0%/)).toBeInTheDocument();
  });

  it('handles data point clicks', async () => {
    const mockOnDataPointClick = jest.fn();
    
    render(
      <BarChart
        data={mockData}
        recommendation={mockRecommendation}
        onDataPointClick={mockOnDataPointClick}
      />
    );

    const chart = screen.getByTestId('bar-chart');
    fireEvent.click(chart);

    await waitFor(() => {
      expect(mockOnDataPointClick).toHaveBeenCalledWith(
        expect.objectContaining({
          label: 'A',
          value: 10,
          dataset: 'value',
          rawData: { category: 'A', value: 10 },
        }),
        0
      );
    });
  });

  it('handles export functionality', async () => {
    const mockOnExport = jest.fn();
    
    // Mock canvas and toDataURL
    const mockCanvas = {
      toDataURL: jest.fn(() => 'data:image/png;base64,mock-data'),
    };
    
    // Mock chart ref
    jest.spyOn(React, 'useRef').mockReturnValue({
      current: { canvas: mockCanvas },
    });

    render(
      <BarChart
        data={mockData}
        recommendation={mockRecommendation}
        onExport={mockOnExport}
      />
    );

    const pngButton = screen.getByTitle('Export as PNG');
    fireEvent.click(pngButton);

    await waitFor(() => {
      expect(mockOnExport).toHaveBeenCalledWith('png', expect.any(String));
    });
  });

  it('applies custom height', () => {
    const customHeight = 500;
    
    render(
      <BarChart
        data={mockData}
        recommendation={mockRecommendation}
        height={customHeight}
      />
    );

    const container = screen.getByTestId('bar-chart').parentElement;
    expect(container).toHaveStyle(`height: ${customHeight}px`);
  });

  it('handles multiple y-columns', () => {
    const multiColumnRecommendation: ChartRecommendation = {
      ...mockRecommendation,
      config: {
        ...mockRecommendation.config,
        y_columns: ['value', 'value2'],
      },
    };

    const multiColumnData: QueryResult = {
      ...mockData,
      data: [
        { category: 'A', value: 10, value2: 5 },
        { category: 'B', value: 20, value2: 15 },
        { category: 'C', value: 15, value2: 10 },
      ],
      columns: [
        { name: 'category', type: 'STRING' },
        { name: 'value', type: 'INTEGER' },
        { name: 'value2', type: 'INTEGER' },
      ],
    };

    render(
      <BarChart
        data={multiColumnData}
        recommendation={multiColumnRecommendation}
      />
    );

    const chart = screen.getByTestId('bar-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    expect(chartData.datasets).toHaveLength(2);
    expect(chartData.datasets[0].label).toBe('value');
    expect(chartData.datasets[1].label).toBe('value2');
  });

  it('handles missing or invalid data gracefully', () => {
    const invalidData: QueryResult = {
      ...mockData,
      data: [
        { category: 'A', value: 'invalid' },
        { category: 'B', value: null },
        { category: 'C', value: 15 },
      ],
    };

    render(
      <BarChart
        data={invalidData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('bar-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    // Should convert invalid values to 0
    expect(chartData.datasets[0].data).toEqual([0, 0, 15]);
  });

  it('applies responsive options on mobile', () => {
    // Mock mobile viewport
    Object.defineProperty(window, 'innerWidth', {
      writable: true,
      configurable: true,
      value: 500,
    });

    render(
      <BarChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('bar-chart');
    const chartOptions = JSON.parse(chart.getAttribute('data-chart-options') || '{}');
    
    // Should have responsive settings
    expect(chartOptions.responsive).toBe(true);
    expect(chartOptions.maintainAspectRatio).toBe(false);
  });
});