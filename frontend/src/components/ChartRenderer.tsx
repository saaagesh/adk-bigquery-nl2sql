import React from 'react';
import { QueryResult, ChartRecommendation } from '../types';
import BarChart from './charts/BarChart';
import PieChart from './charts/PieChart';
import LineChart from './charts/LineChart';
import ScatterPlot from './charts/ScatterPlot';

interface ChartRendererProps {
  queryResult: QueryResult;
  recommendation: ChartRecommendation;
  onDataPointClick?: (dataPoint: any, index: number) => void;
}

const ChartRenderer: React.FC<ChartRendererProps> = ({
  queryResult,
  recommendation,
  onDataPointClick
}) => {
  // For single value results (like count queries), create a simple metric display
  if (recommendation.chart_type === 'metric') {
    const value = queryResult.data[0] ? Object.values(queryResult.data[0])[0] : 'N/A';
    return (
      <div className="metric-chart" style={{
        textAlign: 'center',
        padding: '40px',
        border: '2px solid #e9ecef',
        borderRadius: '8px',
        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
        color: 'white',
        margin: '20px 0'
      }}>
        <div style={{ fontSize: '48px', fontWeight: 'bold', marginBottom: '10px' }}>
          {typeof value === 'number' ? value.toLocaleString() : value}
        </div>
        <div style={{ fontSize: '18px', opacity: 0.9 }}>
          {recommendation.config.title || 'Total Count'}
        </div>
      </div>
    );
  }

  // For table display
  if (recommendation.chart_type === 'table') {
    return (
      <div className="table-chart" style={{ margin: '20px 0' }}>
        <h4>{recommendation.config.title || 'Data Table'}</h4>
        <div style={{ overflowX: 'auto', maxHeight: '400px', border: '1px solid #ddd', borderRadius: '4px' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead style={{ background: '#f8f9fa', position: 'sticky', top: 0 }}>
              <tr>
                {queryResult.columns.map((col, index) => (
                  <th key={index} style={{ padding: '12px', textAlign: 'left', borderBottom: '2px solid #dee2e6' }}>
                    {col.name}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {queryResult.data.map((row, rowIndex) => (
                <tr key={rowIndex} style={{ borderBottom: '1px solid #dee2e6' }}>
                  {queryResult.columns.map((col, colIndex) => (
                    <td key={colIndex} style={{ padding: '12px' }}>
                      {row[col.name] !== null && row[col.name] !== undefined 
                        ? String(row[col.name]) 
                        : 'N/A'}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  // For actual chart components, we need to transform the data
  const chartData = queryResult;
  
  try {
    switch (recommendation.chart_type) {
      case 'bar':
        return (
          <div style={{ margin: '20px 0' }}>
            <BarChart
              data={chartData}
              recommendation={recommendation}
              onDataPointClick={onDataPointClick}
              height={400}
            />
          </div>
        );
      
      case 'pie':
        return (
          <div style={{ margin: '20px 0' }}>
            <PieChart
              data={chartData}
              recommendation={recommendation}
              onDataPointClick={onDataPointClick}
              height={400}
            />
          </div>
        );
      
      case 'line':
        return (
          <div style={{ margin: '20px 0' }}>
            <LineChart
              data={chartData}
              recommendation={recommendation}
              onDataPointClick={onDataPointClick}
              height={400}
            />
          </div>
        );
      
      case 'scatter':
        return (
          <div style={{ margin: '20px 0' }}>
            <ScatterPlot
              data={chartData}
              recommendation={recommendation}
              onDataPointClick={onDataPointClick}
              height={400}
            />
          </div>
        );
      
      default:
        return (
          <div style={{ 
            padding: '20px', 
            border: '1px dashed #ccc', 
            borderRadius: '4px',
            textAlign: 'center',
            color: '#666',
            margin: '20px 0'
          }}>
            Chart type "{recommendation.chart_type}" not yet implemented
          </div>
        );
    }
  } catch (error) {
    console.error('Error rendering chart:', error);
    return (
      <div style={{ 
        padding: '20px', 
        border: '1px solid #f5c6cb', 
        borderRadius: '4px',
        background: '#f8d7da',
        color: '#721c24',
        margin: '20px 0'
      }}>
        Error rendering chart: {error instanceof Error ? error.message : 'Unknown error'}
      </div>
    );
  }
};

export default ChartRenderer;