import React, { useRef, useEffect } from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  ChartOptions,
  ChartData,
} from 'chart.js';
import { Line, getElementAtEvent } from 'react-chartjs-2';
import { ChartRecommendation, QueryResult } from '../../types';
import { BaseChartProps, useChartExport, useChartResize } from './chartUtils';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
);

interface LineChartProps extends BaseChartProps {
  data: QueryResult;
  recommendation: ChartRecommendation;
  onDataPointClick?: (dataPoint: any, index: number) => void;
}

const LineChart: React.FC<LineChartProps> = ({
  data,
  recommendation,
  height = 400,
  onDataPointClick,
  onExport,
}) => {
  const chartRef = useRef<ChartJS<'line'> | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);
  
  const { exportChart } = useChartExport(chartRef);
  const { dimensions } = useChartResize(containerRef);

  // Process data for line chart
  const chartData: ChartData<'line'> = React.useMemo(() => {
    const config = recommendation.config;
    const xColumn = config.x_column || data.columns[0]?.name;
    const yColumns = config.y_columns || [data.columns[1]?.name];
    
    const labels = data.data.map(row => String(row[xColumn] || ''));
    
    const datasets = yColumns.map((yColumn: string, index: number) => ({
      label: yColumn,
      data: data.data.map(row => {
        const value = row[yColumn];
        return typeof value === 'number' ? value : parseFloat(value) || 0;
      }),
      borderColor: config.colors?.[index] || `hsl(${index * 60}, 70%, 50%)`,
      backgroundColor: config.colors?.[index] || `hsl(${index * 60}, 70%, 50%)`,
      pointBackgroundColor: config.colors?.[index] || `hsl(${index * 60}, 70%, 50%)`,
      pointBorderColor: '#fff',
      pointBorderWidth: 2,
      pointRadius: 4,
      pointHoverRadius: 6,
      borderWidth: 2,
      fill: config.fill || false,
      tension: config.smooth ? 0.4 : 0,
    }));

    return { labels, datasets };
  }, [data, recommendation.config]);

  const options: ChartOptions<'line'> = React.useMemo(() => ({
    responsive: true,
    maintainAspectRatio: false,
    interaction: {
      mode: 'index' as const,
      intersect: false,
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
            return `${recommendation.config.x_column || data.columns[0]?.name}: ${context[0].label}`;
          },
          label: (context) => {
            const value = typeof context.parsed.y === 'number' 
              ? context.parsed.y.toLocaleString() 
              : context.parsed.y;
            return `${context.dataset.label}: ${value}`;
          },
        },
      },
    },
    scales: {
      x: {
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
          maxRotation: 45,
          minRotation: 0,
        },
      },
      y: {
        title: {
          display: !!recommendation.config.y_label,
          text: recommendation.config.y_label || 'Value',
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
      const dataPoint = {
        label: chartData.labels?.[index],
        value: chartData.datasets[datasetIndex].data[index],
        dataset: chartData.datasets[datasetIndex].label,
        rawData: data.data[index],
      };
      onDataPointClick(dataPoint, index);
    }
  };

  const handleExport = async (format: 'png' | 'svg') => {
    const result = await exportChart(format, `line-chart-${Date.now()}`);
    if (onExport) {
      onExport(format, result);
    }
    return result;
  };

  return (
    <div 
      ref={containerRef}
      className="chart-container line-chart-container"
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
      
      <Line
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

export default LineChart;