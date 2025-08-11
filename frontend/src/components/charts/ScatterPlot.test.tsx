import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import ScatterPlot from './ScatterPlot';
import { ChartRecommendation, QueryResult } from '../../types';

// Mock Chart.js
jest.mock('react-chartjs-2', () => ({
  Scatter: jest.fn().mockImplementation(({ onClick, data, options }) => (
    <div 
      data-testid="scatter-plot"
      onClick={onClick}
      data-chart-data={JSON.stringify(data)}
      data-chart-options={JSON.stringify(options)}
    >
      Scatter Plot Mock
    </div>
  )),
  getElementAtEvent: jest.fn(() => [{ datasetIndex: 0, index: 0 }]),
}));

jest.mock('chart.js', () => ({
  Chart: {
    register: jest.fn(),
  },
  LinearScale: {},
  PointElement: {},
  LineElement: {},
  Title: {},
  Tooltip: {},
  Legend: {},
}));

const mockData: QueryResult = {
  data: [
    { height: 170, weight: 65 },
    { height: 180, weight: 75 },
    { height: 165, weight: 60 },
  ],
  columns: [
    { name: 'height', type: 'INTEGER' },
    { name: 'weight', type: 'INTEGER' },
  ],
  row_count: 3,
  execution_time: 0.5,
  sql_query: 'SELECT height, weight FROM people',
};

const mockRecommendation: ChartRecommendation = {
  chart_type: 'scatter',
  confidence: 0.75,
  reasoning: 'Scatter plot is suitable for showing correlation between two numeric variables',
  config: {
    x_column: 'height',
    y_column: 'weight',
    title: 'Height vs Weight',
    x_label: 'Height (cm)',
    y_label: 'Weight (kg)',
  },
};

describe('ScatterPlot', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders scatter plot with correct data', () => {
    render(
      <ScatterPlot
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('scatter-plot');
    expect(chart).toBeInTheDocument();

    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    expect(chartData.datasets[0].data).toEqual([
      { x: 170, y: 65 },
      { x: 180, y: 75 },
      { x: 165, y: 60 },
    ]);
  });

  it('handles size column for bubble chart effect', () => {
    const bubbleData: QueryResult = {
      ...mockData,
      data: [
        { height: 170, weight: 65, age: 25 },
        { height: 180, weight: 75, age: 30 },
        { height: 165, weight: 60, age: 20 },
      ],
      columns: [
        { name: 'height', type: 'INTEGER' },
        { name: 'weight', type: 'INTEGER' },
        { name: 'age', type: 'INTEGER' },
      ],
    };

    const bubbleRecommendation: ChartRecommendation = {
      ...mockRecommendation,
      config: {
        ...mockRecommendation.config,
        size_column: 'age',
      },
    };

    render(
      <ScatterPlot
        data={bubbleData}
        recommendation={bubbleRecommendation}
      />
    );

    const chart = screen.getByTestId('scatter-plot');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    // Should have different point sizes based on age
    const pointRadii = chartData.datasets[0].pointRadius;
    expect(pointRadii).toHaveLength(3);
    expect(pointRadii[0]).not.toBe(pointRadii[1]); // Different ages should have different sizes
  });

  it('groups data by color column', () => {
    const colorData: QueryResult = {
      ...mockData,
      data: [
        { height: 170, weight: 65, gender: 'Male' },
        { height: 180, weight: 75, gender: 'Male' },
        { height: 165, weight: 60, gender: 'Female' },
      ],
      columns: [
        { name: 'height', type: 'INTEGER' },
        { name: 'weight', type: 'INTEGER' },
        { name: 'gender', type: 'STRING' },
      ],
    };

    const colorRecommendation: ChartRecommendation = {
      ...mockRecommendation,
      config: {
        ...mockRecommendation.config,
        color_column: 'gender',
      },
    };

    render(
      <ScatterPlot
        data={colorData}
        recommendation={colorRecommendation}
      />
    );

    const chart = screen.getByTestId('scatter-plot');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    // Should have separate datasets for each gender
    expect(chartData.datasets).toHaveLength(2);
    expect(chartData.datasets[0].label).toBe('Male');
    expect(chartData.datasets[1].label).toBe('Female');
  });

  it('displays export controls', () => {
    render(
      <ScatterPlot
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    expect(screen.getByTitle('Export as PNG')).toBeInTheDocument();
    expect(screen.getByTitle('Export as SVG')).toBeInTheDocument();
  });

  it('shows chart reasoning', () => {
    render(
      <ScatterPlot
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    expect(screen.getByText(/Why this chart\?/)).toBeInTheDocument();
    expect(screen.getByText(/Confidence: 75\.0%/)).toBeInTheDocument();
    expect(screen.getByText(mockRecommendation.reasoning)).toBeInTheDocument();
  });

  it('handles data point clicks', async () => {
    const mockOnDataPointClick = jest.fn();
    
    render(
      <ScatterPlot
        data={mockData}
        recommendation={mockRecommendation}
        onDataPointClick={mockOnDataPointClick}
      />
    );

    const chart = screen.getByTestId('scatter-plot');
    fireEvent.click(chart);

    await waitFor(() => {
      expect(mockOnDataPointClick).toHaveBeenCalledWith(
        expect.objectContaining({
          x: 170,
          y: 65,
          rawData: { height: 170, weight: 65 },
        }),
        0
      );
    });
  });

  it('uses linear scales for both axes', () => {
    render(
      <ScatterPlot
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('scatter-plot');
    const chartOptions = JSON.parse(chart.getAttribute('data-chart-options') || '{}');
    
    expect(chartOptions.scales.x.type).toBe('linear');
    expect(chartOptions.scales.y.type).toBe('linear');
  });

  it('applies axis labels from config', () => {
    render(
      <ScatterPlot
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('scatter-plot');
    const chartOptions = JSON.parse(chart.getAttribute('data-chart-options') || '{}');
    
    expect(chartOptions.scales.x.title.text).toBe('Height (cm)');
    expect(chartOptions.scales.y.title.text).toBe('Weight (kg)');
  });

  it('handles trend line configuration', () => {
    const trendLineRecommendation: ChartRecommendation = {
      ...mockRecommendation,
      config: {
        ...mockRecommendation.config,
        showTrendLine: true,
      },
    };

    render(
      <ScatterPlot
        data={mockData}
        recommendation={trendLineRecommendation}
      />
    );

    const chart = screen.getByTestId('scatter-plot');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    expect(chartData.datasets[0].showLine).toBe(true);
  });

  it('handles invalid numeric data', () => {
    const invalidData: QueryResult = {
      ...mockData,
      data: [
        { height: 'invalid', weight: 65 },
        { height: 180, weight: null },
        { height: 165, weight: 60 },
      ],
    };

    render(
      <ScatterPlot
        data={invalidData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('scatter-plot');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    // Should convert invalid values to 0
    expect(chartData.datasets[0].data).toEqual([
      { x: 0, y: 65 },
      { x: 180, y: 0 },
      { x: 165, y: 60 },
    ]);
  });

  it('uses default columns when not specified', () => {
    const noConfigRecommendation: ChartRecommendation = {
      ...mockRecommendation,
      config: {},
    };

    render(
      <ScatterPlot
        data={mockData}
        recommendation={noConfigRecommendation}
      />
    );

    const chart = screen.getByTestId('scatter-plot');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    // Should use first column as x and second as y
    expect(chartData.datasets[0].data).toEqual([
      { x: 170, y: 65 },
      { x: 180, y: 75 },
      { x: 165, y: 60 },
    ]);
  });

  it('applies point interaction mode', () => {
    render(
      <ScatterPlot
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('scatter-plot');
    const chartOptions = JSON.parse(chart.getAttribute('data-chart-options') || '{}');
    
    expect(chartOptions.interaction.mode).toBe('point');
    expect(chartOptions.interaction.intersect).toBe(true);
  });

  it('includes tooltip with both x and y values', () => {
    render(
      <ScatterPlot
        data={mockData}
        recommendation={mockRecommendation}
      />
    );

    const chart = screen.getByTestId('scatter-plot');
    const chartOptions = JSON.parse(chart.getAttribute('data-chart-options') || '{}');
    
    expect(chartOptions.plugins.tooltip.callbacks.label).toBeDefined();
  });

  it('constrains point sizes within reasonable bounds', () => {
    const largeSizeData: QueryResult = {
      ...mockData,
      data: [
        { height: 170, weight: 65, size: 1000 }, // Very large size
        { height: 180, weight: 75, size: 1 },    // Very small size
        { height: 165, weight: 60, size: 10 },   // Normal size
      ],
      columns: [
        { name: 'height', type: 'INTEGER' },
        { name: 'weight', type: 'INTEGER' },
        { name: 'size', type: 'INTEGER' },
      ],
    };

    const sizeRecommendation: ChartRecommendation = {
      ...mockRecommendation,
      config: {
        ...mockRecommendation.config,
        size_column: 'size',
      },
    };

    render(
      <ScatterPlot
        data={largeSizeData}
        recommendation={sizeRecommendation}
      />
    );

    const chart = screen.getByTestId('scatter-plot');
    const chartData = JSON.parse(chart.getAttribute('data-chart-data') || '{}');
    
    const pointRadii = chartData.datasets[0].pointRadius;
    // All sizes should be constrained between 3 and 15
    pointRadii.forEach((radius: number) => {
      expect(radius).toBeGreaterThanOrEqual(3);
      expect(radius).toBeLessThanOrEqual(15);
    });
  });
});