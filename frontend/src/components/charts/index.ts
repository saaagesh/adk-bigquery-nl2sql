// Export all chart components
export { default as BarChart } from './BarChart';
export { default as LineChart } from './LineChart';
export { default as PieChart } from './PieChart';
export { default as ScatterPlot } from './ScatterPlot';

// Export chart utilities
export * from './chartUtils';

// Export chart types
export interface ChartComponentProps {
  data: any;
  recommendation: any;
  height?: number;
  onDataPointClick?: (dataPoint: any, index: number) => void;
  onExport?: (format: 'png' | 'svg', data: string | null) => void;
}