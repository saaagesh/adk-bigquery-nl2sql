import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import LineChart from './LineChart';
import { ChartRecommendation, QueryResult } from '../../types';

// Mock Chart.js
jest.mock('react-chartjs-2', () => ({
  Line: jest.fn().mockImplementation(({ onClick, data, options }) => (
    <div 
      data-testid="line-chart"
      onClick={onClick}
      data-chart-data={JSON.stringify(data)}
      data-chart-options={JSON.stringify(options)}
    >
      Line Chart Mock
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
  PointElement: {},
  LineElement: {},
  Title: {},
  Tooltip: {},
  Legend: {},
}));

const mockData: QueryResult = {
  data: [
    { date: '2023-01', sales: 100 },
    { date: '2023-02', sales: 150 },
    { date: '2023-03', sales: 120 },
  ],
  columns: [
    { name: 'date', type: 'STRING' },
    { name: 'sales', type: 'INTEGER' },
  ],
  row_count: 3,
  execution_time: 0.5,
  sql_query: 'SELECT date, sales FROM sales_table',
};

const mockRecommendation: ChartRecommendation = {
  chart_type: 'line',
  confidence: 0.85,
  reasoning: 'Line chart is suitable for time series data',
  config: {
    x_column: 'date',
    y_columns: ['sales'],
    title: 'Sales Over Time',
    x_label: 'Date',
    y_label: 'Sales',
    smooth: true,
  },
};

describe('LineChart', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders line chart with correct data', () => {
    render(
      <LineChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('line-chart');
    expect(chart).toBeInTheDocument();

    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    expect(chartData.labels).toEqual(['2023-01', '2023-02', '2023-03']);
    expect(chartData.datasets[0].data).toEqual([100, 150, 120]);
  });

  it('applies smooth curve when configured', () => {
    render(
      <LineChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('line-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    // Should have tension for smooth curves
    expect(chartData.datasets[0].tension).toBe(0.4);
  });

  it('applies straight lines when smooth is false', () => {
    const straightLineRecommendation: ChartRecommendation = {
      ...mockRecommendation,
      config: {
        ...mockRecommendation.config,
        smooth: false,
      },
    };

    render(
      <LineChart
        data={mockData}
        recommendation={straightLineRecommendation}
      />
    );

    const chart = screen.getByTestId('line-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    // Should have no tension for straight lines
    expect(chartData.datasets[0].tension).toBe(0);
  });

  it('handles fill configuration', () => {
    const filledRecommendation: ChartRecommendation = {
      ...mockRecommendation,
      config: {
        ...mockRecommendation.config,
        fill: true,
      },
    };

    render(
      <LineChart
        data={mockData}
        recommendation={filledRecommendation}
      />
    );

    const chart = screen.getByTestId('line-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    expect(chartData.datasets[0].fill).toBe(true);
  });

  it('displays export controls', () => {
    render(
      <LineChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    expect(screen.getByTitle('Export as PNG')).toBeInTheDocument();
    expect(screen.getByTitle('Export as SVG')).toBeInTheDocument();
  });

  it('shows chart reasoning', () => {
    render(
      <LineChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    expect(screen.getByText(/Why this chart\?/)).toBeInTheDocument();
    expect(screen.getByText(/Confidence: 85\.0%/)).toBeInTheDocument();
    expect(screen.getByText(mockRecommendation.reasoning)).toBeInTheDocument();
  });

  it('handles data point clicks', async () => {
    const mockOnDataPointClick = jest.fn();
    
    render(
      <LineChart
        data={mockData}
        recommendation={mockRecommendation}
        onDataPointClick={mockOnDataPointClick}
      />
    );

    const chart = screen.getByTestId('line-chart');
    fireEvent.click(chart);

    await waitFor(() => {
      expect(mockOnDataPointClick).toHaveBeenCalledWith(
        expect.objectContaining({
          label: '2023-01',
          value: 100,
          dataset: 'sales',
          rawData: { date: '2023-01', sales: 100 },
        }),
        0
      );
    });
  });

  it('handles multiple y-columns', () => {
    const multiColumnData: QueryResult = {
      ...mockData,
      data: [
        { date: '2023-01', sales: 100, profit: 20 },
        { date: '2023-02', sales: 150, profit: 30 },
        { date: '2023-03', sales: 120, profit: 25 },
      ],
      columns: [
        { name: 'date', type: 'STRING' },
        { name: 'sales', type: 'INTEGER' },
        { name: 'profit', type: 'INTEGER' },
      ],
    };

    const multiColumnRecommendation: ChartRecommendation = {
      ...mockRecommendation,
      config: {
        ...mockRecommendation.config,
        y_columns: ['sales', 'profit'],
      },
    };

    render(
      <LineChart
        data={multiColumnData}
        recommendation={multiColumnRecommendation}
      />
    );

    const chart = screen.getByTestId('line-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    expect(chartData.datasets).toHaveLength(2);
    expect(chartData.datasets[0].label).toBe('sales');
    expect(chartData.datasets[1].label).toBe('profit');
    expect(chartData.datasets[0].data).toEqual([100, 150, 120]);
    expect(chartData.datasets[1].data).toEqual([20, 30, 25]);
  });

  it('applies different colors for multiple datasets', () => {
    const multiColumnData: QueryResult = {
      ...mockData,
      data: [
        { date: '2023-01', sales: 100, profit: 20 },
        { date: '2023-02', sales: 150, profit: 30 },
      ],
      columns: [
        { name: 'date', type: 'STRING' },
        { name: 'sales', type: 'INTEGER' },
        { name: 'profit', type: 'INTEGER' },
      ],
    };

    const multiColumnRecommendation: ChartRecommendation = {
      ...mockRecommendation,
      config: {
        ...mockRecommendation.config,
        y_columns: ['sales', 'profit'],
      },
    };

    render(
      <LineChart
        data={multiColumnData}
        recommendation={multiColumnRecommendation}
      />
    );

    const chart = screen.getByTestId('line-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    // Should have different colors for different datasets
    expect(chartData.datasets[0].borderColor).not.toBe(chartData.datasets[1].borderColor);
  });

  it('handles custom colors from config', () => {
    const customColorRecommendation: ChartRecommendation = {
      ...mockRecommendation,
      config: {
        ...mockRecommendation.config,
        colors: ['#ff0000', '#00ff00'],
        y_columns: ['sales'],
      },
    };

    render(
      <LineChart
        data={mockData}
        recommendation={customColorRecommendation}
      />
    );

    const chart = screen.getByTestId('line-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    expect(chartData.datasets[0].borderColor).toBe('#ff0000');
  });

  it('handles invalid numeric data', () => {
    const invalidData: QueryResult = {
      ...mockData,
      data: [
        { date: '2023-01', sales: 'invalid' },
        { date: '2023-02', sales: null },
        { date: '2023-03', sales: 120 },
      ],
    };

    render(
      <LineChart
        data={invalidData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('line-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    // Should convert invalid values to 0
    expect(chartData.datasets[0].data).toEqual([0, 0, 120]);
  });
});