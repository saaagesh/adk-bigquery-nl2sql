import React, { useRef, useEffect } from 'react';
import {
  Chart as ChartJS,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  ChartOptions,
  ChartData,
} from 'chart.js';
import { Scatter, getElementAtEvent } from 'react-chartjs-2';
import { ChartRecommendation, QueryResult } from '../../types';
import { BaseChartProps, useChartExport, useChartResize } from './chartUtils';

ChartJS.register(LinearScale, PointElement, LineElement, Title, Tooltip, Legend);

interface ScatterPlotProps extends BaseChartProps {
  data: QueryResult;
  recommendation: ChartRecommendation;
  onDataPointClick?: (dataPoint: any, index: number) => void;
}

// Helper function to group scatter data by color
const groupByColor = (scatterData: any[], colorColumn: string, config: any) => {
  const groups = new Map();
  
  scatterData.forEach((point, index) => {
    const colorValue = String(point.color);
    if (!groups.has(colorValue)) {
      groups.set(colorValue, []);
    }
    groups.get(colorValue).push({ ...point, originalIndex: index });
  });

  return Array.from(groups.entries()).map(([colorValue, points], groupIndex) => ({
    label: colorValue,
    data: points.map((point: any) => ({ x: point.x, y: point.y })),
    backgroundColor: config.colors?.[groupIndex] || `hsl(${groupIndex * 60}, 70%, 50%)`,
    borderColor: config.colors?.[groupIndex] || `hsl(${groupIndex * 60}, 70%, 40%)`,
    pointRadius: points.map((point: any) => Math.max(3, Math.min(15, point.size))),
    pointHoverRadius: points.map((point: any) => Math.max(5, Math.min(20, point.size + 2))),
    showLine: config.showTrendLine || false,
  }));
};

const ScatterPlot: React.FC<ScatterPlotProps> = ({
  data,
  recommendation,
  height = 400,
  onDataPointClick,
  onExport,
}) => {
  const chartRef = useRef<ChartJS<'scatter'> | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);
  
  const { exportChart } = useChartExport(chartRef);
  const { dimensions } = useChartResize(containerRef);

  // Process data for scatter plot
  const chartData: ChartData<'scatter'> = React.useMemo(() => {
    const config = recommendation.config;
    const xColumn = config.x_column || data.columns[0]?.name;
    const yColumn = config.y_column || data.columns[1]?.name;
    const sizeColumn = config.size_column;
    const colorColumn = config.color_column;
    
    const scatterData = data.data.map((row, index) => {
      const x = row[xColumn];
      const y = row[yColumn];
      const size = sizeColumn ? row[sizeColumn] : 5;
      const color = colorColumn ? row[colorColumn] : index;
      
      return {
        x: typeof x === 'number' ? x : parseFloat(x) || 0,
        y: typeof y === 'number' ? y : parseFloat(y) || 0,
        size: typeof size === 'number' ? size : parseFloat(size) || 5,
        color,
        originalData: row,
      };
    });

    // Group by color if color column is specified
    const datasets = colorColumn ? 
      groupByColor(scatterData, colorColumn, config) : 
      [{
        label: `${yColumn} vs ${xColumn}`,
        data: scatterData.map(point => ({ x: point.x, y: point.y })),
        backgroundColor: config.color || 'rgba(54, 162, 235, 0.6)',
        borderColor: config.color || 'rgba(54, 162, 235, 1)',
        pointRadius: scatterData.map(point => Math.max(3, Math.min(15, point.size))),
        pointHoverRadius: scatterData.map(point => Math.max(5, Math.min(20, point.size + 2))),
        showLine: config.showTrendLine || false,
      }];

    return { datasets };
  }, [data, recommendation.config]);

  const options: ChartOptions<'scatter'> = React.useMemo(() => ({
    responsive: true,
    maintainAspectRatio: false,
    interaction: {
      mode: 'point' as const,
      intersect: true,
    },
    plugins: {
      legend: {
        position: 'top' as const,
        labels: {
          usePointStyle: true,
          padding: 20,
        },
      },
      title: {
        display: !!recommendation.config.title,
        text: recommendation.config.title || '',
        font: {
          size: 16,
          weight: 'bold',
        },
        padding: 20,
      },
      tooltip: {
        backgroundColor: 'rgba(0, 0, 0, 0.8)',
        titleColor: 'white',
        bodyColor: 'white',
        borderColor: 'rgba(255, 255, 255, 0.1)',
        borderWidth: 1,
        cornerRadius: 8,
        displayColors: true,
        callbacks: {
          title: (context) => {
            return context[0].dataset.label || 'Data Point';
          },
          label: (context) => {
            const x = typeof context.parsed.x === 'number' 
              ? context.parsed.x.toLocaleString() 
              : context.parsed.x;
            const y = typeof context.parsed.y === 'number' 
              ? context.parsed.y.toLocaleString() 
              : context.parsed.y;
            
            const xLabel = recommendation.config.x_column || data.columns[0]?.name;
            const yLabel = recommendation.config.y_column || data.columns[1]?.name;
            
            return [`${xLabel}: ${x}`, `${yLabel}: ${y}`];
          },
        },
      },
    },
    scales: {
      x: {
        type: 'linear' as const,
        position: 'bottom' as const,
        title: {
          display: !!recommendation.config.x_label,
          text: recommendation.config.x_label || recommendation.config.x_column || data.columns[0]?.name,
          font: {
            size: 14,
            weight: 'bold',
          },
        },
        grid: {
          color: 'rgba(0, 0, 0, 0.1)',
        },
        ticks: {
          callback: function(value) {
            return typeof value === 'number' ? value.toLocaleString() : value;
          },
        },
      },
      y: {
        type: 'linear' as const,
        title: {
          display: !!recommendation.config.y_label,
          text: recommendation.config.y_label || recommendation.config.y_column || data.columns[1]?.name,
          font: {
            size: 14,
            weight: 'bold',
          },
        },
        grid: {
          color: 'rgba(0, 0, 0, 0.1)',
        },
        ticks: {
          callback: function(value) {
            return typeof value === 'number' ? value.toLocaleString() : value;
          },
        },
      },
    },
    animation: {
      duration: 750,
      easing: 'easeInOutQuart',
    },
    onHover: (event, activeElements) => {
      if (event.native?.target) {
        (event.native.target as HTMLElement).style.cursor = 
          activeElements.length > 0 ? 'pointer' : 'default';
      }
    },
  }), [data, recommendation.config]);

  const handleChartClick = (event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!chartRef.current || !onDataPointClick) return;
    
    const elements = getElementAtEvent(chartRef.current, event);
    if (elements.length > 0) {
      const element = elements[0];
      const datasetIndex = element.datasetIndex;
      const index = element.index;
      const dataset = chartData.datasets[datasetIndex];
      const point = dataset.data[index] as { x: number; y: number };
      
      const dataPoint = {
        x: point.x,
        y: point.y,
        dataset: dataset.label,
        rawData: data.data[index], // This might need adjustment for grouped data
      };
      onDataPointClick(dataPoint, index);
    }
  };

  const handleExport = async (format: 'png' | 'svg') => {
    const result = await exportChart(format, `scatter-plot-${Date.now()}`);
    if (onExport) {
      onExport(format, result);
    }
    return result;
  };

  return (
    <div 
      ref={containerRef}
      className="chart-container scatter-plot-container"
      style={{ height: `${height}px`, position: 'relative' }}
    >
      <div className="chart-export-controls">
        <button
          className="export-button"
          onClick={() => handleExport('png')}
          title="Export as PNG"
        >
          📷 PNG
        </button>
        <button
          className="export-button"
          onClick={() => handleExport('svg')}
          title="Export as SVG"
        >
          🎨 SVG
        </button>
      </div>
      
      <Scatter
        ref={chartRef}
        data={chartData}
        options={options}
        onClick={handleChartClick}
      />
      
      {recommendation.reasoning && (
        <div className="chart-reasoning">
          <details>
            <summary>Why this chart? (Confidence: {(recommendation.confidence * 100).toFixed(1)}%)</summary>
            <p>{recommendation.reasoning}</p>
          </details>
        </div>
      )}
    </div>
  );
};

export default ScatterPlot;