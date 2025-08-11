import React, { useRef, useEffect } from 'react';
import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend,
  ChartOptions,
  ChartData,
} from 'chart.js';
import { Pie, getElementAtEvent } from 'react-chartjs-2';
import { ChartRecommendation, QueryResult } from '../../types';
import { BaseChartProps, useChartExport, useChartResize } from './chartUtils';

ChartJS.register(ArcElement, Tooltip, Legend);

interface PieChartProps extends BaseChartProps {
  data: QueryResult;
  recommendation: ChartRecommendation;
  onDataPointClick?: (dataPoint: any, index: number) => void;
}

const PieChart: React.FC<PieChartProps> = ({
  data,
  recommendation,
  height = 400,
  onDataPointClick,
  onExport,
}) => {
  const chartRef = useRef<ChartJS<'pie'> | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);
  
  const { exportChart } = useChartExport(chartRef);
  const { dimensions } = useChartResize(containerRef);

  // Process data for pie chart
  const chartData: ChartData<'pie'> = React.useMemo(() => {
    const config = recommendation.config;
    const labelColumn = config.label_column || data.columns[0]?.name;
    const valueColumn = config.value_column || data.columns[1]?.name;
    
    const labels = data.data.map(row => String(row[labelColumn] || ''));
    const values = data.data.map(row => {
      const value = row[valueColumn];
      return typeof value === 'number' ? value : parseFloat(value) || 0;
    });

    // Generate colors for pie slices
    const colors = config.colors || labels.map((_, index) => 
      `hsl(${(index * 360) / labels.length}, 70%, 50%)`
    );

    const borderColors = colors.map((color: string) => 
      color.replace('50%)', '40%)')
    );

    return {
      labels,
      datasets: [{
        data: values,
        backgroundColor: colors,
        borderColor: borderColors,
        borderWidth: 2,
        hoverBorderWidth: 3,
        hoverOffset: 10,
      }],
    };
  }, [data, recommendation.config]);

  const options: ChartOptions<'pie'> = React.useMemo(() => ({
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'right' as const,
        labels: {
          usePointStyle: true,
          padding: 20,
          generateLabels: (chart) => {
            const data = chart.data;
            if (data.labels && data.datasets.length > 0) {
              const dataset = data.datasets[0];
              return data.labels.map((label, index) => {
                const value = dataset.data[index] as number;
                const total = (dataset.data as number[]).reduce((sum, val) => sum + val, 0);
                const percentage = total > 0 ? ((value / total) * 100).toFixed(1) : '0.0';
                
                return {
                  text: `${label} (${percentage}%)`,
                  fillStyle: Array.isArray(dataset.backgroundColor) 
                    ? (dataset.backgroundColor[index] as string) 
                    : (dataset.backgroundColor as string),
                  strokeStyle: Array.isArray(dataset.borderColor) 
                    ? (dataset.borderColor[index] as string) 
                    : (dataset.borderColor as string),
                  lineWidth: dataset.borderWidth as number,
                  hidden: false,
                  index,
                };
              });
            }
            return [];
          },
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
            return context[0].label || '';
          },
          label: (context) => {
            const value = context.parsed;
            const total = (context.dataset.data as number[]).reduce((sum, val) => sum + val, 0);
            const percentage = total > 0 ? ((value / total) * 100).toFixed(1) : '0.0';
            const formattedValue = typeof value === 'number' ? value.toLocaleString() : value;
            return `${context.label}: ${formattedValue} (${percentage}%)`;
          },
        },
      },
    },
    animation: {
      animateRotate: true,
      animateScale: true,
      duration: 1000,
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
      const index = element.index;
      const dataPoint = {
        label: chartData.labels?.[index],
        value: chartData.datasets[0].data[index],
        rawData: data.data[index],
      };
      onDataPointClick(dataPoint, index);
    }
  };

  const handleExport = async (format: 'png' | 'svg') => {
    const result = await exportChart(format, `pie-chart-${Date.now()}`);
    if (onExport) {
      onExport(format, result);
    }
    return result;
  };

  return (
    <div 
      ref={containerRef}
      className="chart-container pie-chart-container"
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
      
      <Pie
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

export default PieChart;