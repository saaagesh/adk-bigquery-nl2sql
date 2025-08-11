import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import ConfigPanel from './ConfigPanel';
import { AppProvider } from '../context/AppContext';
import { BigQueryConfig } from '../types';

// Mock fetch globally
const mockFetch = jest.fn();
global.fetch = mockFetch;

// Mock data
const mockConfig: BigQueryConfig = {
  project_id: 'test-project',
  location: 'US',
  datasets: [
    {
      dataset_id: 'test_dataset',
      description: 'Test dataset',
      tables: [
        {
          table_id: 'test_table',
          description: 'Test table',
          columns: [
            { name: 'id', type: 'INTEGER', description: 'Primary key' },
            { name: 'name', type: 'STRING', description: 'Name field' }
          ],
          sample_queries: ['SELECT * FROM test_table LIMIT 10']
        }
      ]
    }
  ],
  credentials_path: ''
};

const mockConnectionStatus = {
  is_connected: true,
  project_id: 'test-project',
  error_message: null,
  last_checked: '2024-01-01T12:00:00Z',
  available_datasets: ['test_dataset']
};

const mockDiscoveredDatasets = [
  {
    dataset_id: 'discovered_dataset',
    project_id: 'test-project',
    location: 'US',
    description: 'Discovered dataset',
    table_count: 5,
    creation_time: '2024-01-01T10:00:00Z',
    last_modified: '2024-01-01T11:00:00Z'
  }
];

// Helper function to render component with context
const renderWithContext = (component: React.ReactElement) => {
  return render(
    <AppProvider>
      {component}
    </AppProvider>
  );
};

describe('ConfigPanel', () => {
  beforeEach(() => {
    mockFetch.mockClear();
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  describe('Component Rendering', () => {
    it('renders the configuration panel with header', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'success',
          config: { project_id: '', location: 'US', datasets: [] },
          connection_status: { is_connected: false, available_datasets: [], last_checked: '2024-01-01T12:00:00Z' },
          discovered_datasets: []
        })
      });

      renderWithContext(<ConfigPanel />);
      
      expect(screen.getByText('BigQuery Configuration')).toBeInTheDocument();
      expect(screen.getByText('Configure your BigQuery connection and manage datasets')).toBeInTheDocument();
    });

    it('renders connection settings form elements', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'success',
          config: { project_id: '', location: 'US', datasets: [] },
          connection_status: { is_connected: false, available_datasets: [], last_checked: '2024-01-01T12:00:00Z' },
          discovered_datasets: []
        })
      });

      renderWithContext(<ConfigPanel />);
      
      await waitFor(() => {
        expect(screen.getByLabelText(/Project ID/)).toBeInTheDocument();
        expect(screen.getByLabelText(/Location/)).toBeInTheDocument();
        expect(screen.getByText('Test Connection')).toBeInTheDocument();
        expect(screen.getByText('Save Configuration')).toBeInTheDocument();
      });
    });

    it('loads and displays existing configuration', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'success',
          config: mockConfig,
          connection_status: mockConnectionStatus,
          discovered_datasets: mockDiscoveredDatasets
        })
      });

      renderWithContext(<ConfigPanel />);

      await waitFor(() => {
        expect(screen.getByDisplayValue('test-project')).toBeInTheDocument();
        expect(screen.getByText('test_dataset')).toBeInTheDocument();
        expect(screen.getByText('Connected')).toBeInTheDocument();
      });
    });
  });

  describe('Configuration Management', () => {
    it('displays discovered datasets when available', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'success',
          config: mockConfig,
          connection_status: mockConnectionStatus,
          discovered_datasets: mockDiscoveredDatasets
        })
      });

      renderWithContext(<ConfigPanel />);

      await waitFor(() => {
        expect(screen.getByText('Available Datasets')).toBeInTheDocument();
        expect(screen.getByText('discovered_dataset')).toBeInTheDocument();
        expect(screen.getByText('Tables: 5')).toBeInTheDocument();
      });
    });

    it('displays configured datasets', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'success',
          config: mockConfig,
          connection_status: mockConnectionStatus,
          discovered_datasets: mockDiscoveredDatasets
        })
      });

      renderWithContext(<ConfigPanel />);

      await waitFor(() => {
        expect(screen.getByText('Configured Datasets')).toBeInTheDocument();
        expect(screen.getByText('test_dataset')).toBeInTheDocument();
        expect(screen.getByText('1 tables')).toBeInTheDocument();
      });
    });

    it('allows adding datasets from discovered list', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'success',
          config: { project_id: 'test-project', location: 'US', datasets: [] },
          connection_status: mockConnectionStatus,
          discovered_datasets: mockDiscoveredDatasets
        })
      });

      renderWithContext(<ConfigPanel />);

      await waitFor(() => {
        expect(screen.getByText('discovered_dataset')).toBeInTheDocument();
      });

      const addButton = screen.getByText('Add Dataset');
      await userEvent.click(addButton);

      expect(screen.getByText('Added dataset: discovered_dataset')).toBeInTheDocument();
      expect(addButton).toHaveTextContent('Added');
      expect(addButton).toBeDisabled();
    });

    it('allows removing configured datasets', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'success',
          config: mockConfig,
          connection_status: mockConnectionStatus,
          discovered_datasets: mockDiscoveredDatasets
        })
      });

      renderWithContext(<ConfigPanel />);

      await waitFor(() => {
        expect(screen.getByText('test_dataset')).toBeInTheDocument();
      });

      const removeButton = screen.getByText('Remove');
      await userEvent.click(removeButton);

      expect(screen.queryByText('test_dataset')).not.toBeInTheDocument();
      expect(screen.getByText('No datasets configured. Add datasets from the available list above or test your connection to discover datasets.')).toBeInTheDocument();
    });
  });

  describe('Schema Browsing', () => {
    it('displays table schema when dataset is expanded', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'success',
          config: mockConfig,
          connection_status: mockConnectionStatus,
          discovered_datasets: mockDiscoveredDatasets
        })
      });

      renderWithContext(<ConfigPanel />);

      await waitFor(() => {
        expect(screen.getByText('test_dataset')).toBeInTheDocument();
      });

      // Expand dataset
      const datasetExpandButton = screen.getAllByText('▶')[0];
      await userEvent.click(datasetExpandButton);

      await waitFor(() => {
        expect(screen.getByDisplayValue('Test dataset')).toBeInTheDocument();
        expect(screen.getByText('Tables')).toBeInTheDocument();
      });

      // Expand table
      const tableExpandButton = screen.getAllByText('▶')[0];
      await userEvent.click(tableExpandButton);

      await waitFor(() => {
        expect(screen.getByText('Columns')).toBeInTheDocument();
        expect(screen.getByText('id')).toBeInTheDocument();
        expect(screen.getByText('INTEGER')).toBeInTheDocument();
        expect(screen.getByText('Primary key')).toBeInTheDocument();
        expect(screen.getByText('name')).toBeInTheDocument();
        expect(screen.getByText('STRING')).toBeInTheDocument();
        expect(screen.getByText('Name field')).toBeInTheDocument();
      });
    });

    it('displays sample queries for tables', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'success',
          config: mockConfig,
          connection_status: mockConnectionStatus,
          discovered_datasets: mockDiscoveredDatasets
        })
      });

      renderWithContext(<ConfigPanel />);

      await waitFor(() => {
        expect(screen.getByText('test_dataset')).toBeInTheDocument();
      });

      // Expand dataset
      const datasetExpandButton = screen.getAllByText('▶')[0];
      await userEvent.click(datasetExpandButton);

      // Expand table
      await waitFor(() => {
        const tableExpandButton = screen.getAllByText('▶')[0];
        userEvent.click(tableExpandButton);
      });

      await waitFor(() => {
        expect(screen.getByText('Sample Queries')).toBeInTheDocument();
        expect(screen.getByText('SELECT * FROM test_table LIMIT 10')).toBeInTheDocument();
      });
    });
  });

  describe('Connection Status Display', () => {
    it('displays connected status when connection is successful', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'success',
          config: mockConfig,
          connection_status: mockConnectionStatus,
          discovered_datasets: mockDiscoveredDatasets
        })
      });

      renderWithContext(<ConfigPanel />);

      await waitFor(() => {
        expect(screen.getByText('Connected')).toBeInTheDocument();
        expect(screen.getByText('Project:')).toBeInTheDocument();
        expect(screen.getByText('test-project')).toBeInTheDocument();
      });
    });

    it('displays disconnected status when connection fails', async () => {
      const failedConnectionStatus = {
        is_connected: false,
        project_id: null,
        error_message: 'Authentication failed',
        last_checked: '2024-01-01T12:00:00Z',
        available_datasets: []
      };

      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'success',
          config: { project_id: 'test-project', location: 'US', datasets: [] },
          connection_status: failedConnectionStatus,
          discovered_datasets: []
        })
      });

      renderWithContext(<ConfigPanel />);

      await waitFor(() => {
        expect(screen.getByText('Disconnected')).toBeInTheDocument();
        expect(screen.getByText('Authentication failed')).toBeInTheDocument();
      });
    });
  });

  describe('Error Handling', () => {
    it('displays error message when API call fails', async () => {
      mockFetch.mockRejectedValueOnce(new Error('Network error'));

      renderWithContext(<ConfigPanel />);

      await waitFor(() => {
        expect(screen.getByText('Network error')).toBeInTheDocument();
      });
    });

    it('allows clearing error messages', async () => {
      mockFetch.mockRejectedValueOnce(new Error('Network error'));

      renderWithContext(<ConfigPanel />);

      await waitFor(() => {
        expect(screen.getByText('Network error')).toBeInTheDocument();
      });

      const closeButton = screen.getByText('×');
      await userEvent.click(closeButton);

      expect(screen.queryByText('Network error')).not.toBeInTheDocument();
    });
  });

  describe('Accessibility', () => {
    it('has proper labels for form inputs', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'success',
          config: { project_id: '', location: 'US', datasets: [] },
          connection_status: { is_connected: false, available_datasets: [], last_checked: '2024-01-01T12:00:00Z' },
          discovered_datasets: []
        })
      });

      renderWithContext(<ConfigPanel />);

      await waitFor(() => {
        expect(screen.getByLabelText(/Project ID/)).toBeInTheDocument();
        expect(screen.getByLabelText(/Location/)).toBeInTheDocument();
      });
    });

    it('has proper button roles and states', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'success',
          config: { project_id: '', location: 'US', datasets: [] },
          connection_status: { is_connected: false, available_datasets: [], last_checked: '2024-01-01T12:00:00Z' },
          discovered_datasets: []
        })
      });

      renderWithContext(<ConfigPanel />);

      await waitFor(() => {
        const testButton = screen.getByRole('button', { name: /Test Connection/ });
        const saveButton = screen.getByRole('button', { name: /Save Configuration/ });

        expect(testButton).toBeInTheDocument();
        expect(saveButton).toBeInTheDocument();
      });
    });
  });

  describe('API Integration', () => {
    it('calls the correct API endpoint on mount', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'success',
          config: mockConfig,
          connection_status: mockConnectionStatus,
          discovered_datasets: mockDiscoveredDatasets
        })
      });

      renderWithContext(<ConfigPanel />);

      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalledWith('/api/config', {
          method: 'GET',
          headers: {
            'Content-Type': 'application/json',
          },
        });
      });
    });
  });
});