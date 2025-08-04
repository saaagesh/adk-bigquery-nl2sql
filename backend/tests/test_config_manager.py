"""
Unit tests for ConfigManager class
"""
import pytest
import json
import os
import tempfile
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.config_manager import ConfigManager
from models.config_models import (
    BigQueryConfig, DatasetConfig, TableConfig, ColumnInfo, ColumnType,
    ConnectionStatus, DatasetInfo, ConfigValidationResult
)


class TestConfigManager:
    """Test ConfigManager class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_file = os.path.join(self.temp_dir, 'test_config.json')
        self.config_manager = ConfigManager(self.config_file)
    
    def teardown_method(self):
        """Clean up test fixtures"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def create_test_config(self) -> BigQueryConfig:
        """Create a test configuration"""
        columns = [
            ColumnInfo(name="id", type=ColumnType.INTEGER, mode="REQUIRED"),
            ColumnInfo(name="name", type=ColumnType.STRING)
        ]
        
        table = TableConfig(
            table_id="test_table",
            description="Test table",
            columns=columns,
            sample_queries=["SELECT * FROM test_table"]
        )
        
        dataset = DatasetConfig(
            dataset_id="test_dataset",
            description="Test dataset",
            tables=[table]
        )
        
        return BigQueryConfig(
            project_id="test-project",
            datasets=[dataset],
            location="US"
        )
    
    def test_get_default_config_path(self):
        """Test getting default configuration path"""
        manager = ConfigManager()
        path = manager._get_default_config_path()
        assert path.endswith('bigquery_config.json')
    
    def test_create_default_config(self):
        """Test creating default configuration"""
        with patch.dict(os.environ, {'BIGQUERY_PROJECT_ID': 'test-project'}):
            config = self.config_manager._create_default_config()
            
            assert config.project_id == 'test-project'
            assert config.datasets == []
            assert config.location == 'US'
    
    def test_save_and_load_config(self):
        """Test saving and loading configuration"""
        test_config = self.create_test_config()
        
        # Save configuration
        result = self.config_manager.save_config(test_config)
        assert result is True
        assert os.path.exists(self.config_file)
        
        # Load configuration
        loaded_config = self.config_manager.load_config()
        assert loaded_config.project_id == test_config.project_id
        assert len(loaded_config.datasets) == 1
        assert loaded_config.datasets[0].dataset_id == "test_dataset"
    
    def test_load_nonexistent_config(self):
        """Test loading configuration when file doesn't exist"""
        with patch.object(self.config_manager, '_create_default_config') as mock_create:
            mock_config = self.create_test_config()
            mock_create.return_value = mock_config
            
            config = self.config_manager.load_config()
            assert config == mock_config
            mock_create.assert_called_once()
    
    def test_load_invalid_json(self):
        """Test loading configuration with invalid JSON"""
        # Write invalid JSON to file
        with open(self.config_file, 'w') as f:
            f.write('{"invalid": json}')
        
        with pytest.raises(ValueError, match="Invalid JSON"):
            self.config_manager.load_config()
    
    def test_validate_config_valid(self):
        """Test validating valid configuration"""
        test_config = self.create_test_config()
        result = self.config_manager.validate_config(test_config)
        
        assert result.is_valid is True
        assert result.errors == []
    
    def test_validate_config_duplicate_datasets(self):
        """Test validating configuration with duplicate datasets"""
        dataset1 = DatasetConfig(dataset_id="duplicate")
        dataset2 = DatasetConfig(dataset_id="duplicate")
        
        config = BigQueryConfig(
            project_id="test-project",
            datasets=[dataset1, dataset2]
        )
        
        result = self.config_manager.validate_config(config)
        assert result.is_valid is False
        assert any("Duplicate dataset ID" in error for error in result.errors)
    
    def test_validate_config_duplicate_tables(self):
        """Test validating configuration with duplicate tables"""
        table1 = TableConfig(table_id="duplicate")
        table2 = TableConfig(table_id="duplicate")
        
        dataset = DatasetConfig(
            dataset_id="test_dataset",
            tables=[table1, table2]
        )
        
        config = BigQueryConfig(
            project_id="test-project",
            datasets=[dataset]
        )
        
        result = self.config_manager.validate_config(config)
        assert result.is_valid is False
        assert any("Duplicate table ID" in error for error in result.errors)
    
    def test_validate_config_missing_credentials(self):
        """Test validating configuration with missing credentials file"""
        config = BigQueryConfig(
            project_id="test-project",
            credentials_path="/nonexistent/path.json"
        )
        
        result = self.config_manager.validate_config(config)
        assert result.is_valid is False
        assert any("Credentials file not found" in error for error in result.errors)
    
    @patch('google.cloud.bigquery.Client')
    def test_validate_connection_success(self, mock_client_class):
        """Test successful connection validation"""
        # Mock BigQuery client
        mock_client = Mock()
        mock_dataset = Mock()
        mock_dataset.dataset_id = "test_dataset"
        mock_client.list_datasets.return_value = [mock_dataset]
        mock_client_class.return_value = mock_client
        
        # Create test configuration
        test_config = self.create_test_config()
        self.config_manager._config = test_config
        
        status = self.config_manager.validate_connection()
        
        assert status.is_connected is True
        assert status.project_id == "test-project"
        assert "test_dataset" in status.available_datasets
        assert status.error_message is None
    
    @patch('google.cloud.bigquery.Client')
    def test_validate_connection_failure(self, mock_client_class):
        """Test failed connection validation"""
        # Mock BigQuery client to raise exception
        mock_client_class.side_effect = Exception("Connection failed")
        
        # Create test configuration
        test_config = self.create_test_config()
        self.config_manager._config = test_config
        
        status = self.config_manager.validate_connection()
        
        assert status.is_connected is False
        assert "Connection failed" in status.error_message
    
    @patch('google.cloud.bigquery.Client')
    def test_get_available_datasets(self, mock_client_class):
        """Test getting available datasets"""
        # Mock BigQuery client and datasets
        mock_client = Mock()
        mock_dataset = Mock()
        mock_dataset.dataset_id = "test_dataset"
        mock_dataset.project = "test-project"
        
        mock_dataset_ref = Mock()
        mock_dataset_ref.location = "US"
        mock_dataset_ref.description = "Test dataset"
        mock_dataset_ref.created = datetime.utcnow()
        mock_dataset_ref.modified = datetime.utcnow()
        mock_dataset_ref.labels = {"env": "test"}
        
        mock_table = Mock()
        mock_client.list_datasets.return_value = [mock_dataset]
        mock_client.get_dataset.return_value = mock_dataset_ref
        mock_client.list_tables.return_value = [mock_table]
        
        self.config_manager._client = mock_client
        
        datasets = self.config_manager.get_available_datasets()
        
        assert len(datasets) == 1
        assert datasets[0].dataset_id == "test_dataset"
        assert datasets[0].project_id == "test-project"
        assert datasets[0].table_count == 1
    
    def test_get_available_datasets_not_connected(self):
        """Test getting available datasets when not connected"""
        with pytest.raises(ConnectionError):
            self.config_manager.get_available_datasets()
    
    @patch('google.cloud.bigquery.Client')
    def test_discover_schema(self, mock_client_class):
        """Test schema discovery"""
        # Mock BigQuery client and table
        mock_client = Mock()
        mock_table = Mock()
        mock_table.description = "Test table"
        mock_table.num_rows = 1000
        mock_table.num_bytes = 50000
        mock_table.modified = datetime.utcnow()
        
        # Mock schema fields
        mock_field = Mock()
        mock_field.name = "test_column"
        mock_field.field_type = "STRING"
        mock_field.mode = "NULLABLE"
        mock_field.description = "Test column"
        mock_table.schema = [mock_field]
        
        mock_client.dataset.return_value.table.return_value = "table_ref"
        mock_client.get_table.return_value = mock_table
        
        self.config_manager._client = mock_client
        
        table_config = self.config_manager.discover_schema("test_dataset", "test_table")
        
        assert table_config.table_id == "test_table"
        assert table_config.description == "Test table"
        assert len(table_config.columns) == 1
        assert table_config.columns[0].name == "test_column"
        assert table_config.row_count == 1000
    
    def test_discover_schema_not_connected(self):
        """Test schema discovery when not connected"""
        with pytest.raises(ConnectionError):
            self.config_manager.discover_schema("dataset", "table")
    
    def test_update_bigquery_config(self):
        """Test updating BigQuery configuration"""
        test_config = self.create_test_config()
        
        result = self.config_manager.update_bigquery_config(test_config)
        assert result is True
        
        # Verify configuration was saved
        loaded_config = self.config_manager.get_bigquery_config()
        assert loaded_config.project_id == test_config.project_id
    
    def test_parse_config_file(self):
        """Test parsing configuration from file"""
        test_config = self.create_test_config()
        
        # Save test configuration to file
        with open(self.config_file, 'w') as f:
            json.dump(test_config.dict(), f, default=str)
        
        parsed_config = self.config_manager.parse_config_file(self.config_file)
        assert parsed_config.project_id == test_config.project_id
        assert len(parsed_config.datasets) == 1
    
    def test_parse_nonexistent_file(self):
        """Test parsing nonexistent configuration file"""
        with pytest.raises(FileNotFoundError):
            self.config_manager.parse_config_file("/nonexistent/file.json")
    
    def test_parse_invalid_json_file(self):
        """Test parsing invalid JSON file"""
        with open(self.config_file, 'w') as f:
            f.write('{"invalid": json}')
        
        with pytest.raises(ValueError, match="Invalid JSON"):
            self.config_manager.parse_config_file(self.config_file)
    
    def test_get_bigquery_config_cached(self):
        """Test getting cached BigQuery configuration"""
        test_config = self.create_test_config()
        self.config_manager._config = test_config
        
        config = self.config_manager.get_bigquery_config()
        assert config == test_config
    
    def test_save_config_invalid(self):
        """Test saving invalid configuration"""
        # Create invalid config (empty project_id will be caught by validation)
        with patch.object(self.config_manager, 'validate_config') as mock_validate:
            mock_validate.return_value = ConfigValidationResult(
                is_valid=False,
                errors=["Invalid configuration"]
            )
            
            config = BigQueryConfig(project_id="test")
            
            with pytest.raises(ValueError, match="Configuration validation failed"):
                self.config_manager.save_config(config)