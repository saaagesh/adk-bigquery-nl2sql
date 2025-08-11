import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import PieChart from './PieChart';
import { ChartRecommendation, QueryResult } from '../../types';

// Mock Chart.js
jest.mock('react-chartjs-2', () => ({
  Pie: jest.fn().mockImplementation(({ onClick, data, options }) => (
    <div 
      data-testid="pie-chart"
      onClick={onClick}
      data-chart-data={JSON.stringify(data)}
      data-chart-options={JSON.stringify(options)}
    >
      Pie Chart Mock
    </div>
  )),
  getElementAtEvent: jest.fn(() => [{ index: 0 }]),
}));

jest.mock('chart.js', () => ({
  Chart: {
    register: jest.fn(),
  },
  ArcElement: {},
  Tooltip: {},
  Legend: {},
}));

const mockData: QueryResult = {
  data: [
    { category: 'Product A', revenue: 1000 },
    { category: 'Product B', revenue: 1500 },
    { category: 'Product C', revenue: 800 },
  ],
  columns: [
    { name: 'category', type: 'STRING' },
    { name: 'revenue', type: 'INTEGER' },
  ],
  row_count: 3,
  execution_time: 0.5,
  sql_query: 'SELECT category, revenue FROM products',
};

const mockRecommendation: ChartRecommendation = {
  chart_type: 'pie',
  confidence: 0.8,
  reasoning: 'Pie chart is suitable for showing parts of a whole',
  config: {
    label_column: 'category',
    value_column: 'revenue',
    title: 'Revenue by Product',
  },
};

describe('PieChart', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders pie chart with correct data', () => {
    render(
      <PieChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('pie-chart');
    expect(chart).toBeInTheDocument();

    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    expect(chartData.labels).toEqual(['Product A', 'Product B', 'Product C']);
    expect(chartData.datasets[0].data).toEqual([1000, 1500, 800]);
  });

  it('generates different colors for each slice', () => {
    render(
      <PieChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('pie-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    const colors = chartData.datasets[0].backgroundColor;
    expect(colors).toHaveLength(3);
    expect(colors[0]).not.toBe(colors[1]);
    expect(colors[1]).not.toBe(colors[2]);
  });

  it('uses custom colors when provided', () => {
    const customColorRecommendation: ChartRecommendation = {
      ...mockRecommendation,
      config: {
        ...mockRecommendation.config,
        colors: ['#ff0000', '#00ff00', '#0000ff'],
      },
    };

    render(
      <PieChart
        data={mockData}
        recommendation={customColorRecommendation}
      />
    );

    const chart = screen.getByTestId('pie-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    expect(chartData.datasets[0].backgroundColor).toEqual(['#ff0000', '#00ff00', '#0000ff']);
  });

  it('displays export controls', () => {
    render(
      <PieChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    expect(screen.getByTitle('Export as PNG')).toBeInTheDocument();
    expect(screen.getByTitle('Export as SVG')).toBeInTheDocument();
  });

  it('shows chart reasoning', () => {
    render(
      <PieChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    expect(screen.getByText(/Why this chart\?/)).toBeInTheDocument();
    expect(screen.getByText(/Confidence: 80\.0%/)).toBeInTheDocument();
    expect(screen.getByText(mockRecommendation.reasoning)).toBeInTheDocument();
  });

  it('handles data point clicks', async () => {
    const mockOnDataPointClick = jest.fn();
    
    render(
      <PieChart
        data={mockData}
        recommendation={mockRecommendation}
        onDataPointClick={mockOnDataPointClick}
      />
    );

    const chart = screen.getByTestId('pie-chart');
    fireEvent.click(chart);

    await waitFor(() => {
      expect(mockOnDataPointClick).toHaveBeenCalledWith(
        expect.objectContaining({
          label: 'Product A',
          value: 1000,
          rawData: { category: 'Product A', revenue: 1000 },
        }),
        0
      );
    });
  });

  it('configures legend to show percentages', () => {
    render(
      <PieChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('pie-chart');
    const chartOptions = JSON.parse(chart.getAttribute('data-chart-options') || '{}');
    
    expect(chartOptions.plugins.legend.labels.generateLabels).toBeDefined();
  });

  it('positions legend on the right', () => {
    render(
      <PieChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('pie-chart');
    const chartOptions = JSON.parse(chart.getAttribute('data-chart-options') || '{}');
    
    expect(chartOptions.plugins.legend.position).toBe('right');
  });

  it('handles invalid numeric data', () => {
    const invalidData: QueryResult = {
      ...mockData,
      data: [
        { category: 'Product A', revenue: 'invalid' },
        { category: 'Product B', revenue: null },
        { category: 'Product C', revenue: 800 },
      ],
    };

    render(
      <PieChart
        data={invalidData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('pie-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    // Should convert invalid values to 0
    expect(chartData.datasets[0].data).toEqual([0, 0, 800]);
  });

  it('applies hover effects', () => {
    render(
      <PieChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('pie-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    expect(chartData.datasets[0].hoverOffset).toBe(10);
    expect(chartData.datasets[0].hoverBorderWidth).toBe(3);
  });

  it('includes tooltip with percentage calculation', () => {
    render(
      <PieChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('pie-chart');
    const chartOptions = JSON.parse(chart.getAttribute('data-chart-options') || '{}');
    
    expect(chartOptions.plugins.tooltip.callbacks.label).toBeDefined();
  });

  it('applies animation settings', () => {
    render(
      <PieChart
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('pie-chart');
    const chartOptions = JSON.parse(chart.getAttribute('data-chart-options') || '{}');
    
    expect(chartOptions.animation.animateRotate).toBe(true);
    expect(chartOptions.animation.animateScale).toBe(true);
    expect(chartOptions.animation.duration).toBe(1000);
  });

  it('handles empty data gracefully', () => {
    const emptyData: QueryResult = {
      ...mockData,
      data: [],
      row_count: 0,
    };

    render(
      <PieChart
        data={emptyData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('pie-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    expect(chartData.labels).toEqual([]);
    expect(chartData.datasets[0].data).toEqual([]);
  });

  it('uses default columns when not specified in config', () => {
    const noConfigRecommendation: ChartRecommendation = {
      ...mockRecommendation,
      config: {},
    };

    render(
      <PieChart
        data={mockData}
        recommendation={noConfigRecommendation}
      />
    );

    const chart = screen.getByTestId('pie-chart');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    // Should use first column as label and second as value
    expect(chartData.labels).toEqual(['Product A', 'Product B', 'Product C']);
    expect(chartData.datasets[0].data).toEqual([1000, 1500, 800]);
  });
});