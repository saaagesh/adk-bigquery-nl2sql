import React, { useState, useEffect } from 'react';
import { useAppContext } from '../context/AppContext';
import { BigQueryConfig, DatasetConfig, TableConfig, ColumnInfo } from '../types';
import './ConfigPanel.css';

interface ConnectionStatus {
  is_connected: boolean;
  project_id?: string;
  error_message?: string;
  last_checked: string;
  available_datasets: string[];
}

interface ConfigValidationResult {
  is_valid: boolean;
  errors: string[];
  warnings: string[];
}

interface DiscoveredDataset {
  dataset_id: string;
  project_id: string;
  location: string;
  description: string;
  table_count: number;
  creation_time?: string;
  last_modified?: string;
}

interface ConfigPanelProps {
  onConfigUpdate?: (config: BigQueryConfig) => void;
}

const ConfigPanel: React.FC<ConfigPanelProps> = ({ onConfigUpdate }) => {
  const { state, dispatch } = useAppContext();
  
  // Form state
  const [projectId, setProjectId] = useState('');
  const [location, setLocation] = useState('US');
  const [datasets, setDatasets] = useState<DatasetConfig[]>([]);
  
  // UI state
  const [isLoading, setIsLoading] = useState(false);
  const [isTesting, setIsTesting] = useState(false);
  const [isLoadingSchema, setIsLoadingSchema] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState<ConnectionStatus | null>(null);
  const [validationResult, setValidationResult] = useState<ConfigValidationResult | null>(null);
  const [discoveredDatasets, setDiscoveredDatasets] = useState<DiscoveredDataset[]>([]);
  const [expandedDatasets, setExpandedDatasets] = useState<Set<string>>(new Set());
  const [expandedTables, setExpandedTables] = useState<Set<string>>(new Set());
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  // Initialize form with existing config
  useEffect(() => {
    if (state.config) {
      setProjectId(state.config.project_id);
      setLocation(state.config.location);
      setDatasets(state.config.datasets);
    }
    loadCurrentConfig();
  }, [state.config]);

  const loadCurrentConfig = async () => {
    setIsLoading(true);
    setError(null);
    
    try {
      const response = await fetch('/api/config', {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        throw new Error(`Failed to load configuration: ${response.statusText}`);
      }

      const data = await response.json();
      
      if (data.status === 'success') {
        const config = data.config;
        setProjectId(config.project_id);
        setLocation(config.location);
        setDatasets(config.datasets);
        setConnectionStatus(data.connection_status);
        setDiscoveredDatasets(data.discovered_datasets || []);
        
        // Update app state
        dispatch({ type: 'SET_CONFIG', payload: config });
      } else {
        setError(data.error || 'Failed to load configuration');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load configuration');
    } finally {
      setIsLoading(false);
    }
  };

  const testConnection = async () => {
    if (!projectId.trim()) {
      setError('Project ID is required to test connection');
      return;
    }

    setIsTesting(true);
    setError(null);
    setConnectionStatus(null);

    try {
      const testConfig = {
        project_id: projectId,
        location: location,
        datasets: datasets
      };

      const response = await fetch('/api/config', {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(testConfig),
      });

      const data = await response.json();
      
      if (data.status === 'success') {
        setConnectionStatus(data.connection_status);
        setDiscoveredDatasets(data.discovered_datasets || []);
        setSuccessMessage('Connection test successful!');
        
        if (data.validation_warnings && data.validation_warnings.length > 0) {
          setValidationResult({
            is_valid: true,
            errors: [],
            warnings: data.validation_warnings
          });
        }
      } else {
        setError(data.error || 'Connection test failed');
        if (data.validation_errors) {
          setValidationResult({
            is_valid: false,
            errors: data.validation_errors,
            warnings: data.validation_warnings || []
          });
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Connection test failed');
    } finally {
      setIsTesting(false);
    }
  };

  const saveConfiguration = async () => {
    if (!projectId.trim()) {
      setError('Project ID is required');
      return;
    }

    setIsLoading(true);
    setError(null);
    setSuccessMessage(null);

    try {
      const config: BigQueryConfig = {
        project_id: projectId,
        location: location,
        datasets: datasets,
        credentials_path: '' // This will be handled by the backend
      };

      const response = await fetch('/api/config', {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(config),
      });

      const data = await response.json();
      
      if (data.status === 'success') {
        setConnectionStatus(data.connection_status);
        setSuccessMessage('Configuration saved successfully!');
        
        // Update app state
        dispatch({ type: 'SET_CONFIG', payload: config });
        
        // Call callback if provided
        if (onConfigUpdate) {
          onConfigUpdate(config);
        }
        
        if (data.validation_warnings && data.validation_warnings.length > 0) {
          setValidationResult({
            is_valid: true,
            errors: [],
            warnings: data.validation_warnings
          });
        }
      } else {
        setError(data.error || 'Failed to save configuration');
        if (data.validation_errors) {
          setValidationResult({
            is_valid: false,
            errors: data.validation_errors,
            warnings: data.validation_warnings || []
          });
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save configuration');
    } finally {
      setIsLoading(false);
    }
  };

  const addDatasetFromDiscovered = (discoveredDataset: DiscoveredDataset) => {
    const newDataset: DatasetConfig = {
      dataset_id: discoveredDataset.dataset_id,
      description: discoveredDataset.description || `Dataset ${discoveredDataset.dataset_id}`,
      tables: []
    };

    setDatasets(prev => [...prev, newDataset]);
    setSuccessMessage(`Added dataset: ${discoveredDataset.dataset_id}`);
  };

  const removeDataset = (index: number) => {
    setDatasets(prev => prev.filter((_, i) => i !== index));
  };

  const updateDataset = (index: number, updatedDataset: DatasetConfig) => {
    setDatasets(prev => prev.map((dataset, i) => i === index ? updatedDataset : dataset));
  };

  const toggleDatasetExpansion = (datasetId: string) => {
    setExpandedDatasets(prev => {
      const newSet = new Set(prev);
      if (newSet.has(datasetId)) {
        newSet.delete(datasetId);
      } else {
        newSet.add(datasetId);
      }
      return newSet;
    });
  };

  const toggleTableExpansion = (tableKey: string) => {
    setExpandedTables(prev => {
      const newSet = new Set(prev);
      if (newSet.has(tableKey)) {
        newSet.delete(tableKey);
      } else {
        newSet.add(tableKey);
      }
      return newSet;
    });
  };

  const loadTableSchema = async (datasetId: string, tableId: string) => {
    // This would typically call an API endpoint to get table schema
    // For now, we'll simulate this functionality
    setIsLoadingSchema(true);
    
    try {
      // Simulate API call delay
      await new Promise(resolve => setTimeout(resolve, 1000));
      
      // Mock schema data - in real implementation, this would come from BigQuery
      const mockColumns: ColumnInfo[] = [
        { name: 'id', type: 'INTEGER', description: 'Primary key' },
        { name: 'name', type: 'STRING', description: 'Name field' },
        { name: 'created_at', type: 'TIMESTAMP', description: 'Creation timestamp' }
      ];

      // Update the table with schema information
      setDatasets(prev => prev.map(dataset => {
        if (dataset.dataset_id === datasetId) {
          return {
            ...dataset,
            tables: dataset.tables.map(table => {
              if (table.table_id === tableId) {
                return {
                  ...table,
                  columns: mockColumns
                };
              }
              return table;
            })
          };
        }
        return dataset;
      }));
      
    } catch (err) {
      setError('Failed to load table schema');
    } finally {
      setIsLoadingSchema(false);
    }
  };

  const clearMessages = () => {
    setError(null);
    setSuccessMessage(null);
    setValidationResult(null);
  };

  return (
    <div className="config-panel">
      <div className="config-header">
        <h3>BigQuery Configuration</h3>
        <p>Configure your BigQuery connection and manage datasets</p>
      </div>

      {/* Error and Success Messages */}
      {error && (
        <div className="message error-message">
          <span className="message-icon">⚠️</span>
          <span className="message-text">{error}</span>
          <button className="message-close" onClick={clearMessages}>×</button>
        </div>
      )}

      {successMessage && (
        <div className="message success-message">
          <span className="message-icon">✅</span>
          <span className="message-text">{successMessage}</span>
          <button className="message-close" onClick={clearMessages}>×</button>
        </div>
      )}

      {/* Validation Results */}
      {validationResult && (
        <div className="validation-results">
          {validationResult.errors.length > 0 && (
            <div className="validation-errors">
              <h4>Validation Errors:</h4>
              <ul>
                {validationResult.errors.map((error, index) => (
                  <li key={index}>{error}</li>
                ))}
              </ul>
            </div>
          )}
          {validationResult.warnings.length > 0 && (
            <div className="validation-warnings">
              <h4>Warnings:</h4>
              <ul>
                {validationResult.warnings.map((warning, index) => (
                  <li key={index}>{warning}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Connection Settings */}
      <div className="config-section">
        <h4>Connection Settings</h4>
        
        <div className="form-group">
          <label htmlFor="project-id">Project ID *</label>
          <input
            id="project-id"
            type="text"
            value={projectId}
            onChange={(e) => setProjectId(e.target.value)}
            placeholder="your-gcp-project-id"
            disabled={isLoading}
          />
        </div>

        <div className="form-group">
          <label htmlFor="location">Location</label>
          <select
            id="location"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            disabled={isLoading}
          >
            <option value="US">US (United States)</option>
            <option value="EU">EU (European Union)</option>
            <option value="asia-northeast1">Asia Northeast 1 (Tokyo)</option>
            <option value="us-central1">US Central 1</option>
            <option value="us-east1">US East 1</option>
            <option value="us-west1">US West 1</option>
            <option value="europe-west1">Europe West 1</option>
          </select>
        </div>

        <div className="connection-actions">
          <button
            className="btn btn-secondary"
            onClick={testConnection}
            disabled={isTesting || isLoading || !projectId.trim()}
          >
            {isTesting ? 'Testing...' : 'Test Connection'}
          </button>
          
          <button
            className="btn btn-primary"
            onClick={saveConfiguration}
            disabled={isLoading || !projectId.trim()}
          >
            {isLoading ? 'Saving...' : 'Save Configuration'}
          </button>
        </div>

        {/* Connection Status */}
        {connectionStatus && (
          <div className={`connection-status ${connectionStatus.is_connected ? 'connected' : 'disconnected'}`}>
            <div className="status-indicator">
              <span className={`status-dot ${connectionStatus.is_connected ? 'success' : 'error'}`}></span>
              <span className="status-text">
                {connectionStatus.is_connected ? 'Connected' : 'Disconnected'}
              </span>
            </div>
            
            {connectionStatus.project_id && (
              <p><strong>Project:</strong> {connectionStatus.project_id}</p>
            )}
            
            {connectionStatus.error_message && (
              <p className="error-text">{connectionStatus.error_message}</p>
            )}
            
            <p className="status-timestamp">
              Last checked: {new Date(connectionStatus.last_checked).toLocaleString()}
            </p>
          </div>
        )}
      </div>

      {/* Discovered Datasets */}
      {discoveredDatasets.length > 0 && (
        <div className="config-section">
          <h4>Available Datasets</h4>
          <p>Datasets discovered in your BigQuery project:</p>
          
          <div className="discovered-datasets">
            {discoveredDatasets.map((dataset, index) => (
              <div key={index} className="discovered-dataset">
                <div className="dataset-info">
                  <h5>{dataset.dataset_id}</h5>
                  <p>{dataset.description}</p>
                  <div className="dataset-meta">
                    <span>Tables: {dataset.table_count}</span>
                    <span>Location: {dataset.location}</span>
                    {dataset.creation_time && (
                      <span>Created: {new Date(dataset.creation_time).toLocaleDateString()}</span>
                    )}
                  </div>
                </div>
                
                <button
                  className="btn btn-small btn-secondary"
                  onClick={() => addDatasetFromDiscovered(dataset)}
                  disabled={datasets.some(d => d.dataset_id === dataset.dataset_id)}
                >
                  {datasets.some(d => d.dataset_id === dataset.dataset_id) ? 'Added' : 'Add Dataset'}
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Configured Datasets */}
      <div className="config-section">
        <h4>Configured Datasets</h4>
        
        {datasets.length === 0 ? (
          <p className="empty-state">No datasets configured. Add datasets from the available list above or test your connection to discover datasets.</p>
        ) : (
          <div className="configured-datasets">
            {datasets.map((dataset, datasetIndex) => (
              <div key={datasetIndex} className="dataset-config">
                <div className="dataset-header">
                  <button
                    className="expand-button"
                    onClick={() => toggleDatasetExpansion(dataset.dataset_id)}
                  >
                    {expandedDatasets.has(dataset.dataset_id) ? '▼' : '▶'}
                  </button>
                  
                  <div className="dataset-title">
                    <h5>{dataset.dataset_id}</h5>
                    <span className="table-count">{dataset.tables.length} tables</span>
                  </div>
                  
                  <button
                    className="btn btn-small btn-danger"
                    onClick={() => removeDataset(datasetIndex)}
                  >
                    Remove
                  </button>
                </div>

                {expandedDatasets.has(dataset.dataset_id) && (
                  <div className="dataset-details">
                    <div className="form-group">
                      <label>Description</label>
                      <input
                        type="text"
                        value={dataset.description}
                        onChange={(e) => updateDataset(datasetIndex, {
                          ...dataset,
                          description: e.target.value
                        })}
                        placeholder="Dataset description"
                      />
                    </div>

                    {/* Tables */}
                    <div className="tables-section">
                      <h6>Tables</h6>
                      {dataset.tables.length === 0 ? (
                        <p className="empty-state">No tables configured for this dataset.</p>
                      ) : (
                        <div className="tables-list">
                          {dataset.tables.map((table, tableIndex) => {
                            const tableKey = `${dataset.dataset_id}.${table.table_id}`;
                            return (
                              <div key={tableIndex} className="table-config">
                                <div className="table-header">
                                  <button
                                    className="expand-button"
                                    onClick={() => toggleTableExpansion(tableKey)}
                                  >
                                    {expandedTables.has(tableKey) ? '▼' : '▶'}
                                  </button>
                                  
                                  <div className="table-title">
                                    <span className="table-name">{table.table_id}</span>
                                    <span className="column-count">{table.columns.length} columns</span>
                                  </div>
                                  
                                  <button
                                    className="btn btn-small btn-secondary"
                                    onClick={() => loadTableSchema(dataset.dataset_id, table.table_id)}
                                    disabled={isLoadingSchema}
                                  >
                                    {isLoadingSchema ? 'Loading...' : 'Load Schema'}
                                  </button>
                                </div>

                                {expandedTables.has(tableKey) && (
                                  <div className="table-details">
                                    <div className="form-group">
                                      <label>Description</label>
                                      <input
                                        type="text"
                                        value={table.description}
                                        onChange={(e) => {
                                          const updatedDataset = {
                                            ...dataset,
                                            tables: dataset.tables.map((t, i) => 
                                              i === tableIndex ? { ...t, description: e.target.value } : t
                                            )
                                          };
                                          updateDataset(datasetIndex, updatedDataset);
                                        }}
                                        placeholder="Table description"
                                      />
                                    </div>

                                    {/* Columns */}
                                    {table.columns.length > 0 && (
                                      <div className="columns-section">
                                        <h6>Columns</h6>
                                        <div className="columns-table">
                                          <div className="columns-header">
                                            <span>Name</span>
                                            <span>Type</span>
                                            <span>Description</span>
                                          </div>
                                          {table.columns.map((column, columnIndex) => (
                                            <div key={columnIndex} className="column-row">
                                              <span className="column-name">{column.name}</span>
                                              <span className="column-type">{column.type}</span>
                                              <span className="column-description">{column.description || '-'}</span>
                                            </div>
                                          ))}
                                        </div>
                                      </div>
                                    )}

                                    {/* Sample Queries */}
                                    <div className="sample-queries-section">
                                      <h6>Sample Queries</h6>
                                      {table.sample_queries.length === 0 ? (
                                        <p className="empty-state">No sample queries defined.</p>
                                      ) : (
                                        <div className="sample-queries">
                                          {table.sample_queries.map((query, queryIndex) => (
                                            <div key={queryIndex} className="sample-query">
                                              <code>{query}</code>
                                            </div>
                                          ))}
                                        </div>
                                      )}
                                    </div>
                                  </div>
                                )}
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default ConfigPanel;