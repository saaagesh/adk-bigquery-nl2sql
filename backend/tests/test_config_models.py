"""
Unit tests for configuration data models
"""
import pytest
from datetime import datetime
from pydantic import ValidationError

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.config_models import (
    ColumnInfo, ColumnType, TableConfig, DatasetConfig, BigQueryConfig,
    ConnectionStatus, DatasetInfo, ConfigValidationResult
)


class TestColumnInfo:
    """Test ColumnInfo model"""
    
    def test_valid_column_info(self):
        """Test creating valid column info"""
        column = ColumnInfo(
            name="test_column",
            type=ColumnType.STRING,
            mode="NULLABLE",
            description="Test column description"
        )
        
        assert column.name == "test_column"
        assert column.type == ColumnType.STRING
        assert column.mode == "NULLABLE"
        assert column.description == "Test column description"
    
    def test_column_info_defaults(self):
        """Test column info with default values"""
        column = ColumnInfo(name="test_column", type=ColumnType.INTEGER)
        
        assert column.name == "test_column"
        assert column.type == ColumnType.INTEGER
        assert column.mode == "NULLABLE"
        assert column.description is None
    
    def test_invalid_mode(self):
        """Test invalid column mode"""
        with pytest.raises(ValidationError):
            ColumnInfo(name="test", type=ColumnType.STRING, mode="INVALID")
    
    def test_all_column_types(self):
        """Test all supported column types"""
        for column_type in ColumnType:
            column = ColumnInfo(name="test", type=column_type)
            assert column.type == column_type


class TestTableConfig:
    """Test TableConfig model"""
    
    def test_valid_table_config(self):
        """Test creating valid table config"""
        columns = [
            ColumnInfo(name="id", type=ColumnType.INTEGER, mode="REQUIRED"),
            ColumnInfo(name="name", type=ColumnType.STRING)
        ]
        
        table = TableConfig(
            table_id="test_table",
            description="Test table",
            columns=columns,
            sample_queries=["SELECT * FROM test_table"],
            row_count=1000,
            size_bytes=50000
        )
        
        assert table.table_id == "test_table"
        assert table.description == "Test table"
        assert len(table.columns) == 2
        assert len(table.sample_queries) == 1
        assert table.row_count == 1000
        assert table.size_bytes == 50000
    
    def test_table_config_defaults(self):
        """Test table config with default values"""
        table = TableConfig(table_id="test_table")
        
        assert table.table_id == "test_table"
        assert table.description is None
        assert table.columns == []
        assert table.sample_queries == []
        assert table.row_count is None
        assert table.size_bytes is None
    
    def test_empty_table_id(self):
        """Test empty table ID validation"""
        with pytest.raises(ValidationError):
            TableConfig(table_id="")
        
        with pytest.raises(ValidationError):
            TableConfig(table_id="   ")
    
    def test_table_id_whitespace_trimming(self):
        """Test table ID whitespace trimming"""
        table = TableConfig(table_id="  test_table  ")
        assert table.table_id == "test_table"


class TestDatasetConfig:
    """Test DatasetConfig model"""
    
    def test_valid_dataset_config(self):
        """Test creating valid dataset config"""
        tables = [
            TableConfig(table_id="table1"),
            TableConfig(table_id="table2")
        ]
        
        dataset = DatasetConfig(
            dataset_id="test_dataset",
            description="Test dataset",
            location="US",
            tables=tables,
            labels={"env": "test", "team": "data"}
        )
        
        assert dataset.dataset_id == "test_dataset"
        assert dataset.description == "Test dataset"
        assert dataset.location == "US"
        assert len(dataset.tables) == 2
        assert dataset.labels == {"env": "test", "team": "data"}
    
    def test_dataset_config_defaults(self):
        """Test dataset config with default values"""
        dataset = DatasetConfig(dataset_id="test_dataset")
        
        assert dataset.dataset_id == "test_dataset"
        assert dataset.description is None
        assert dataset.location == "US"
        assert dataset.tables == []
        assert dataset.labels == {}
    
    def test_empty_dataset_id(self):
        """Test empty dataset ID validation"""
        with pytest.raises(ValidationError):
            DatasetConfig(dataset_id="")
        
        with pytest.raises(ValidationError):
            DatasetConfig(dataset_id="   ")
    
    def test_dataset_id_whitespace_trimming(self):
        """Test dataset ID whitespace trimming"""
        dataset = DatasetConfig(dataset_id="  test_dataset  ")
        assert dataset.dataset_id == "test_dataset"


class TestBigQueryConfig:
    """Test BigQueryConfig model"""
    
    def test_valid_bigquery_config(self):
        """Test creating valid BigQuery config"""
        datasets = [
            DatasetConfig(dataset_id="dataset1"),
            DatasetConfig(dataset_id="dataset2")
        ]
        
        config = BigQueryConfig(
            project_id="test-project",
            datasets=datasets,
            credentials_path="/path/to/credentials.json",
            location="EU",
            query_timeout=600,
            max_results=5000
        )
        
        assert config.project_id == "test-project"
        assert len(config.datasets) == 2
        assert config.credentials_path == "/path/to/credentials.json"
        assert config.location == "EU"
        assert config.query_timeout == 600
        assert config.max_results == 5000
    
    def test_bigquery_config_defaults(self):
        """Test BigQuery config with default values"""
        config = BigQueryConfig(project_id="test-project")
        
        assert config.project_id == "test-project"
        assert config.datasets == []
        assert config.credentials_path is None
        assert config.location == "US"
        assert config.query_timeout == 300
        assert config.max_results == 10000
    
    def test_empty_project_id(self):
        """Test empty project ID validation"""
        with pytest.raises(ValidationError):
            BigQueryConfig(project_id="")
        
        with pytest.raises(ValidationError):
            BigQueryConfig(project_id="   ")
    
    def test_project_id_whitespace_trimming(self):
        """Test project ID whitespace trimming"""
        config = BigQueryConfig(project_id="  test-project  ")
        assert config.project_id == "test-project"
    
    def test_invalid_query_timeout(self):
        """Test invalid query timeout"""
        with pytest.raises(ValidationError):
            BigQueryConfig(project_id="test", query_timeout=0)
        
        with pytest.raises(ValidationError):
            BigQueryConfig(project_id="test", query_timeout=-1)
    
    def test_invalid_max_results(self):
        """Test invalid max results"""
        with pytest.raises(ValidationError):
            BigQueryConfig(project_id="test", max_results=0)
        
        with pytest.raises(ValidationError):
            BigQueryConfig(project_id="test", max_results=-1)


class TestConnectionStatus:
    """Test ConnectionStatus model"""
    
    def test_successful_connection_status(self):
        """Test successful connection status"""
        status = ConnectionStatus(
            is_connected=True,
            project_id="test-project",
            available_datasets=["dataset1", "dataset2"]
        )
        
        assert status.is_connected is True
        assert status.project_id == "test-project"
        assert status.error_message is None
        assert len(status.available_datasets) == 2
        assert isinstance(status.last_checked, datetime)
    
    def test_failed_connection_status(self):
        """Test failed connection status"""
        status = ConnectionStatus(
            is_connected=False,
            error_message="Authentication failed"
        )
        
        assert status.is_connected is False
        assert status.project_id is None
        assert status.error_message == "Authentication failed"
        assert status.available_datasets == []


class TestDatasetInfo:
    """Test DatasetInfo model"""
    
    def test_valid_dataset_info(self):
        """Test creating valid dataset info"""
        creation_time = datetime.utcnow()
        modified_time = datetime.utcnow()
        
        info = DatasetInfo(
            dataset_id="test_dataset",
            project_id="test-project",
            location="US",
            description="Test dataset",
            creation_time=creation_time,
            last_modified=modified_time,
            table_count=5,
            labels={"env": "test"}
        )
        
        assert info.dataset_id == "test_dataset"
        assert info.project_id == "test-project"
        assert info.location == "US"
        assert info.description == "Test dataset"
        assert info.creation_time == creation_time
        assert info.last_modified == modified_time
        assert info.table_count == 5
        assert info.labels == {"env": "test"}
    
    def test_dataset_info_defaults(self):
        """Test dataset info with default values"""
        info = DatasetInfo(
            dataset_id="test_dataset",
            project_id="test-project",
            location="US"
        )
        
        assert info.dataset_id == "test_dataset"
        assert info.project_id == "test-project"
        assert info.location == "US"
        assert info.description is None
        assert info.creation_time is None
        assert info.last_modified is None
        assert info.table_count == 0
        assert info.labels == {}


class TestConfigValidationResult:
    """Test ConfigValidationResult model"""
    
    def test_valid_config_result(self):
        """Test valid configuration result"""
        result = ConfigValidationResult(
            is_valid=True,
            errors=[],
            warnings=["Minor warning"]
        )
        
        assert result.is_valid is True
        assert result.errors == []
        assert result.warnings == ["Minor warning"]
        assert isinstance(result.validated_at, datetime)
    
    def test_invalid_config_result(self):
        """Test invalid configuration result"""
        result = ConfigValidationResult(
            is_valid=False,
            errors=["Missing project_id", "Invalid dataset"],
            warnings=[]
        )
        
        assert result.is_valid is False
        assert len(result.errors) == 2
        assert result.warnings == []
    
    def test_config_result_defaults(self):
        """Test configuration result with default values"""
        result = ConfigValidationResult(is_valid=True)
        
        assert result.is_valid is True
        assert result.errors == []
        assert result.warnings == []
        assert isinstance(result.validated_at, datetime)