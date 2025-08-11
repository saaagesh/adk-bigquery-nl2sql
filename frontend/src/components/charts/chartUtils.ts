import { RefObject, useState, useEffect, useCallback } from 'react';
import { Chart as ChartJS, ChartTypeRegistry } from 'chart.js';

// Base props interface for all chart components
export interface BaseChartProps {
  height?: number;
  onExport?: (format: 'png' | 'svg', data: string | null) => void;
}

// Hook for chart export functionality
export const useChartExport = (chartRef: RefObject<ChartJS<keyof ChartTypeRegistry> | null>) => {
  const exportChart = useCallback(async (format: 'png' | 'svg', filename: string): Promise<string | null> => {
    if (!chartRef.current) return null;

    try {
      if (format === 'png') {
        const canvas = chartRef.current.canvas;
        const dataURL = canvas.toDataURL('image/png');
        
        // Create download link
        const link = document.createElement('a');
        link.download = `${filename}.png`;
        link.href = dataURL;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        
        return dataURL;
      } else if (format === 'svg') {
        // For SVG export, we need to recreate the chart as SVG
        // This is a simplified implementation - in production you might want to use a library like chart.js-to-svg
        const canvas = chartRef.current.canvas;
        const ctx = canvas.getContext('2d');
        
        if (!ctx) return null;
        
        // Get canvas as data URL and convert to SVG
        const dataURL = canvas.toDataURL('image/png');
        const svgContent = createSVGFromCanvas(canvas, dataURL);
        
        // Create download link
        const blob = new Blob([svgContent], { type: 'image/svg+xml' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.download = `${filename}.svg`;
        link.href = url;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
        
        return svgContent;
      }
    } catch (error) {
      console.error('Error exporting chart:', error);
      return null;
    }
    
    return null;
  }, [chartRef]);

  return { exportChart };
};

// Helper function to create SVG from canvas
const createSVGFromCanvas = (canvas: HTMLCanvasElement, dataURL: string): string => {
  const { width, height } = canvas;
  return `
    <svg width="${width}" height="${height}" xmlns="http://www.w3.org/2000/svg">
      <image width="${width}" height="${height}" href="${dataURL}"/>
    </svg>
  `;
};

// Hook for responsive chart sizing
export const useChartResize = (containerRef: RefObject<HTMLDivElement | null>) => {
  const [dimensions, setDimensions] = useState({ width: 0, height: 0 });

  useEffect(() => {
    const updateDimensions = () => {
      if (containerRef.current) {
        const { offsetWidth, offsetHeight } = containerRef.current;
        setDimensions({ width: offsetWidth, height: offsetHeight });
      }
    };

    // Initial measurement
    updateDimensions();

    // Set up resize observer if available
    let resizeObserver: ResizeObserver | null = null;
    if (typeof ResizeObserver !== 'undefined') {
      resizeObserver = new ResizeObserver(updateDimensions);
      if (containerRef.current) {
        resizeObserver.observe(containerRef.current);
      }
    }

    // Fallback for older browsers or test environments
    const handleResize = () => updateDimensions();
    window.addEventListener('resize', handleResize);

    return () => {
      if (resizeObserver) {
        resizeObserver.disconnect();
      }
      window.removeEventListener('resize', handleResize);
    };
  }, [containerRef]);

  return { dimensions };
};

// Utility function to determine if data is suitable for a specific chart type
export const isDataSuitableForChart = (
  data: any[],
  columns: any[],
  chartType: 'bar' | 'line' | 'pie' | 'scatter'
): boolean => {
  if (!data || data.length === 0 || !columns || columns.length === 0) {
    return false;
  }

  const numericColumns = columns.filter(col => 
    col.type === 'INTEGER' || col.type === 'FLOAT' || col.type === 'NUMERIC'
  );
  const categoricalColumns = columns.filter(col => 
    col.type === 'STRING' || col.type === 'DATE' || col.type === 'TIMESTAMP'
  );

  switch (chartType) {
    case 'bar':
      // Need at least one categorical and one numeric column
      return categoricalColumns.length >= 1 && numericColumns.length >= 1;
    
    case 'line':
      // Need at least one categorical (for x-axis) and one numeric column
      // Ideally the categorical column should represent time or ordered data
      return categoricalColumns.length >= 1 && numericColumns.length >= 1;
    
    case 'pie':
      // Need exactly one categorical and one numeric column
      // Data should represent parts of a whole
      return categoricalColumns.length >= 1 && numericColumns.length >= 1 && data.length <= 20;
    
    case 'scatter':
      // Need at least two numeric columns
      return numericColumns.length >= 2;
    
    default:
      return false;
  }
};

// Utility function to generate chart colors
export const generateChartColors = (count: number, opacity: number = 1): string[] => {
  const colors: string[] = [];
  const hueStep = 360 / count;
  
  for (let i = 0; i < count; i++) {
    const hue = i * hueStep;
    const saturation = 70;
    const lightness = 50;
    colors.push(`hsla(${hue}, ${saturation}%, ${lightness}%, ${opacity})`);
  }
  
  return colors;
};

// Utility function to format numbers for display
export const formatNumber = (value: number, decimals: number = 2): string => {
  if (Math.abs(value) >= 1e9) {
    return (value / 1e9).toFixed(decimals) + 'B';
  } else if (Math.abs(value) >= 1e6) {
    return (value / 1e6).toFixed(decimals) + 'M';
  } else if (Math.abs(value) >= 1e3) {
    return (value / 1e3).toFixed(decimals) + 'K';
  } else {
    return value.toLocaleString(undefined, { 
      minimumFractionDigits: 0, 
      maximumFractionDigits: decimals 
    });
  }
};

// Utility function to detect mobile devices
export const isMobileDevice = (): boolean => {
  return window.innerWidth <= 768 || /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);
};

// Utility function to get responsive chart options
export const getResponsiveOptions = (baseOptions: any): any => {
  const isMobile = isMobileDevice();
  
  return {
    ...baseOptions,
    plugins: {
      ...baseOptions.plugins,
      legend: {
        ...baseOptions.plugins?.legend,
        position: isMobile ? 'bottom' : (baseOptions.plugins?.legend?.position || 'top'),
        labels: {
          ...baseOptions.plugins?.legend?.labels,
          padding: isMobile ? 10 : 20,
          font: {
            ...baseOptions.plugins?.legend?.labels?.font,
            size: isMobile ? 10 : 12,
          },
        },
      },
      title: {
        ...baseOptions.plugins?.title,
        font: {
          ...baseOptions.plugins?.title?.font,
          size: isMobile ? 14 : 16,
        },
        padding: isMobile ? 10 : 20,
      },
    },
    scales: baseOptions.scales ? {
      ...baseOptions.scales,
      x: {
        ...baseOptions.scales.x,
        ticks: {
          ...baseOptions.scales.x?.ticks,
          font: {
            ...baseOptions.scales.x?.ticks?.font,
            size: isMobile ? 10 : 12,
          },
          maxRotation: isMobile ? 90 : 45,
        },
        title: {
          ...baseOptions.scales.x?.title,
          font: {
            ...baseOptions.scales.x?.title?.font,
            size: isMobile ? 12 : 14,
          },
        },
      },
      y: {
        ...baseOptions.scales.y,
        ticks: {
          ...baseOptions.scales.y?.ticks,
          font: {
            ...baseOptions.scales.y?.ticks?.font,
            size: isMobile ? 10 : 12,
          },
        },
        title: {
          ...baseOptions.scales.y?.title,
          font: {
            ...baseOptions.scales.y?.title?.font,
            size: isMobile ? 12 : 14,
          },
        },
      },
    } : undefined,
  };
};