"""
Unit tests for configuration file parser
"""
import pytest
import json
import os
import tempfile
from pathlib import Path

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.config_parser import ConfigParser
from models.config_models import (
    BigQueryConfig, DatasetConfig, TableConfig, ColumnInfo, ColumnType
)


class TestConfigParser:
    """Test ConfigParser class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        """Clean up test fixtures"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def create_test_config_dict(self):
        """Create test configuration dictionary"""
        return {
            "project_id": "test-project",
            "location": "US",
            "query_timeout": 300,
            "max_results": 10000,
            "credentials_path": "/path/to/credentials.json",
            "datasets": [
                {
                    "dataset_id": "test_dataset",
                    "description": "Test dataset",
                    "location": "US",
                    "labels": {"env": "test"},
                    "tables": [
                        {
                            "table_id": "test_table",
                            "description": "Test table",
                            "sample_queries": ["SELECT * FROM test_table"],
                            "columns": [
                                {
                                    "name": "id",
                                    "type": "INTEGER",
                                    "mode": "REQUIRED",
                                    "description": "Primary key"
                                },
                                {
                                    "name": "name",
                                    "type": "STRING",
                                    "mode": "NULLABLE",
                                    "description": "Name field"
                                }
                            ]
                        }
                    ]
                }
            ]
        }
    
    def create_test_dataset_dict(self):
        """Create test dataset dictionary"""
        return {
            "dataset_id": "test_dataset",
            "description": "Test dataset",
            "location": "EU",
            "labels": {"team": "data", "env": "prod"},
            "tables": [
                {
                    "table_id": "users",
                    "description": "User table",
                    "sample_queries": [
                        "SELECT * FROM users",
                        "SELECT COUNT(*) FROM users"
                    ],
                    "columns": [
                        {
                            "name": "user_id",
                            "type": "INTEGER",
                            "mode": "REQUIRED"
                        },
                        {
                            "name": "email",
                            "type": "STRING",
                            "mode": "REQUIRED"
                        },
                        {
                            "name": "created_at",
                            "type": "TIMESTAMP",
                            "mode": "NULLABLE"
                        }
                    ]
                }
            ]
        }
    
    def test_parse_json_config(self):
        """Test parsing JSON configuration file"""
        config_dict = self.create_test_config_dict()
        config_file = os.path.join(self.temp_dir, 'config.json')
        
        # Write test configuration to file
        with open(config_file, 'w') as f:
            json.dump(config_dict, f)
        
        # Parse configuration
        config = ConfigParser.parse_json_config(config_file)
        
        assert isinstance(config, BigQueryConfig)
        assert config.project_id == "test-project"
        assert config.location == "US"
        assert config.query_timeout == 300
        assert config.max_results == 10000
        assert len(config.datasets) == 1
        
        dataset = config.datasets[0]
        assert dataset.dataset_id == "test_dataset"
        assert dataset.description == "Test dataset"
        assert len(dataset.tables) == 1
        
        table = dataset.tables[0]
        assert table.table_id == "test_table"
        assert len(table.columns) == 2
        assert table.columns[0].name == "id"
        assert table.columns[0].type == ColumnType.INTEGER
    
    def test_parse_json_config_nonexistent_file(self):
        """Test parsing nonexistent JSON file"""
        with pytest.raises(FileNotFoundError):
            ConfigParser.parse_json_config("/nonexistent/file.json")
    
    def test_parse_json_config_invalid_json(self):
        """Test parsing invalid JSON file"""
        config_file = os.path.join(self.temp_dir, 'invalid.json')
        
        with open(config_file, 'w') as f:
            f.write('{"invalid": json}')
        
        with pytest.raises(ValueError, match="Invalid JSON"):
            ConfigParser.parse_json_config(config_file)
    
    def test_parse_dataset_definition(self):
        """Test parsing dataset definition file"""
        dataset_dict = self.create_test_dataset_dict()
        dataset_file = os.path.join(self.temp_dir, 'dataset.json')
        
        # Write test dataset to file
        with open(dataset_file, 'w') as f:
            json.dump(dataset_dict, f)
        
        # Parse dataset
        dataset = ConfigParser.parse_dataset_definition(dataset_file)
        
        assert isinstance(dataset, DatasetConfig)
        assert dataset.dataset_id == "test_dataset"
        assert dataset.description == "Test dataset"
        assert dataset.location == "EU"
        assert dataset.labels == {"team": "data", "env": "prod"}
        assert len(dataset.tables) == 1
        
        table = dataset.tables[0]
        assert table.table_id == "users"
        assert len(table.columns) == 3
        assert table.columns[0].name == "user_id"
        assert table.columns[2].type == ColumnType.TIMESTAMP
    
    def test_parse_dataset_definition_nonexistent_file(self):
        """Test parsing nonexistent dataset file"""
        with pytest.raises(FileNotFoundError):
            ConfigParser.parse_dataset_definition("/nonexistent/dataset.json")
    
    def test_parse_multiple_configs(self):
        """Test parsing multiple configuration files"""
        # Create multiple config files
        for i in range(3):
            config_dict = self.create_test_config_dict()
            config_dict["project_id"] = f"test-project-{i}"
            config_file = os.path.join(self.temp_dir, f'config_{i}.json')
            
            with open(config_file, 'w') as f:
                json.dump(config_dict, f)
        
        # Parse all configurations
        configs = ConfigParser.parse_multiple_configs(self.temp_dir)
        
        assert len(configs) == 3
        project_ids = [config.project_id for config in configs]
        assert "test-project-0" in project_ids
        assert "test-project-1" in project_ids
        assert "test-project-2" in project_ids
    
    def test_parse_multiple_configs_nonexistent_directory(self):
        """Test parsing from nonexistent directory"""
        with pytest.raises(FileNotFoundError):
            ConfigParser.parse_multiple_configs("/nonexistent/directory")
    
    def test_parse_multiple_configs_with_invalid_files(self):
        """Test parsing multiple configs with some invalid files"""
        # Create valid config
        config_dict = self.create_test_config_dict()
        valid_file = os.path.join(self.temp_dir, 'valid.json')
        with open(valid_file, 'w') as f:
            json.dump(config_dict, f)
        
        # Create invalid config
        invalid_file = os.path.join(self.temp_dir, 'invalid.json')
        with open(invalid_file, 'w') as f:
            f.write('{"invalid": json}')
        
        # Parse configurations (should skip invalid ones)
        configs = ConfigParser.parse_multiple_configs(self.temp_dir)
        
        assert len(configs) == 1
        assert configs[0].project_id == "test-project"
    
    def test_parse_config_dict(self):
        """Test parsing configuration from dictionary"""
        config_dict = self.create_test_config_dict()
        config = ConfigParser._parse_config_dict(config_dict)
        
        assert isinstance(config, BigQueryConfig)
        assert config.project_id == "test-project"
        assert len(config.datasets) == 1
    
    def test_parse_dataset_dict(self):
        """Test parsing dataset from dictionary"""
        dataset_dict = self.create_test_dataset_dict()
        dataset = ConfigParser._parse_dataset_dict(dataset_dict)
        
        assert isinstance(dataset, DatasetConfig)
        assert dataset.dataset_id == "test_dataset"
        assert len(dataset.tables) == 1
    
    def test_parse_table_dict(self):
        """Test parsing table from dictionary"""
        table_dict = {
            "table_id": "test_table",
            "description": "Test table",
            "sample_queries": ["SELECT * FROM test_table"],
            "row_count": 1000,
            "columns": [
                {
                    "name": "id",
                    "type": "INTEGER",
                    "mode": "REQUIRED"
                }
            ]
        }
        
        table = ConfigParser._parse_table_dict(table_dict)
        
        assert isinstance(table, TableConfig)
        assert table.table_id == "test_table"
        assert table.row_count == 1000
        assert len(table.columns) == 1
    
    def test_parse_column_dict(self):
        """Test parsing column from dictionary"""
        column_dict = {
            "name": "test_column",
            "type": "STRING",
            "mode": "NULLABLE",
            "description": "Test column"
        }
        
        column = ConfigParser._parse_column_dict(column_dict)
        
        assert isinstance(column, ColumnInfo)
        assert column.name == "test_column"
        assert column.type == ColumnType.STRING
        assert column.mode == "NULLABLE"
        assert column.description == "Test column"
    
    def test_parse_column_dict_unknown_type(self):
        """Test parsing column with unknown type"""
        column_dict = {
            "name": "test_column",
            "type": "UNKNOWN_TYPE"
        }
        
        column = ConfigParser._parse_column_dict(column_dict)
        
        assert column.type == ColumnType.STRING  # Should default to STRING
    
    def test_export_config_to_json(self):
        """Test exporting configuration to JSON file"""
        config_dict = self.create_test_config_dict()
        config = ConfigParser._parse_config_dict(config_dict)
        
        output_file = os.path.join(self.temp_dir, 'exported_config.json')
        result = ConfigParser.export_config_to_json(config, output_file)
        
        assert result is True
        assert os.path.exists(output_file)
        
        # Verify exported content
        with open(output_file, 'r') as f:
            exported_data = json.load(f)
        
        assert exported_data['project_id'] == "test-project"
        assert len(exported_data['datasets']) == 1
    
    def test_export_dataset_definition(self):
        """Test exporting dataset definition to JSON file"""
        dataset_dict = self.create_test_dataset_dict()
        dataset = ConfigParser._parse_dataset_dict(dataset_dict)
        
        output_file = os.path.join(self.temp_dir, 'exported_dataset.json')
        result = ConfigParser.export_dataset_definition(dataset, output_file)
        
        assert result is True
        assert os.path.exists(output_file)
        
        # Verify exported content
        with open(output_file, 'r') as f:
            exported_data = json.load(f)
        
        assert exported_data['dataset_id'] == "test_dataset"
        assert len(exported_data['tables']) == 1
    
    def test_validate_config_format_valid(self):
        """Test validating valid configuration format"""
        config_dict = self.create_test_config_dict()
        config_file = os.path.join(self.temp_dir, 'config.json')
        
        with open(config_file, 'w') as f:
            json.dump(config_dict, f)
        
        result = ConfigParser.validate_config_format(config_file)
        
        assert result['valid'] is True
        assert result['errors'] == []
    
    def test_validate_config_format_missing_file(self):
        """Test validating nonexistent configuration file"""
        result = ConfigParser.validate_config_format("/nonexistent/file.json")
        
        assert result['valid'] is False
        assert any("File not found" in error for error in result['errors'])
    
    def test_validate_config_format_invalid_json(self):
        """Test validating invalid JSON format"""
        config_file = os.path.join(self.temp_dir, 'invalid.json')
        
        with open(config_file, 'w') as f:
            f.write('{"invalid": json}')
        
        result = ConfigParser.validate_config_format(config_file)
        
        assert result['valid'] is False
        assert any("Invalid JSON format" in error for error in result['errors'])
    
    def test_validate_config_format_missing_required_fields(self):
        """Test validating configuration missing required fields"""
        config_dict = {"location": "US"}  # Missing project_id
        config_file = os.path.join(self.temp_dir, 'incomplete.json')
        
        with open(config_file, 'w') as f:
            json.dump(config_dict, f)
        
        result = ConfigParser.validate_config_format(config_file)
        
        assert result['valid'] is False
        assert any("Missing required field: project_id" in error for error in result['errors'])
    
    def test_validate_config_format_invalid_datasets_structure(self):
        """Test validating configuration with invalid datasets structure"""
        config_dict = {
            "project_id": "test-project",
            "datasets": "not_a_list"  # Should be a list
        }
        config_file = os.path.join(self.temp_dir, 'invalid_datasets.json')
        
        with open(config_file, 'w') as f:
            json.dump(config_dict, f)
        
        result = ConfigParser.validate_config_format(config_file)
        
        assert result['valid'] is False
        assert any("'datasets' must be a list" in error for error in result['errors'])
    
    def test_minimal_config_parsing(self):
        """Test parsing minimal configuration"""
        minimal_config = {
            "project_id": "minimal-project"
        }
        
        config = ConfigParser._parse_config_dict(minimal_config)
        
        assert config.project_id == "minimal-project"
        assert config.datasets == []
        assert config.location == "US"
        assert config.query_timeout == 300
        assert config.max_results == 10000
    
    def test_minimal_dataset_parsing(self):
        """Test parsing minimal dataset"""
        minimal_dataset = {
            "dataset_id": "minimal_dataset"
        }
        
        dataset = ConfigParser._parse_dataset_dict(minimal_dataset)
        
        assert dataset.dataset_id == "minimal_dataset"
        assert dataset.tables == []
        assert dataset.location == "US"
        assert dataset.labels == {}
    
    def test_minimal_table_parsing(self):
        """Test parsing minimal table"""
        minimal_table = {
            "table_id": "minimal_table"
        }
        
        table = ConfigParser._parse_table_dict(minimal_table)
        
        assert table.table_id == "minimal_table"
        assert table.columns == []
        assert table.sample_queries == []
        assert table.description is None