"""
Configuration file parser for JSON-based dataset definitions
"""
import json
import os
from typing import Dict, Any, List, Optional
from pathlib import Path
import logging

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.config_models import (
    BigQueryConfig, DatasetConfig, TableConfig, ColumnInfo, ColumnType
)

logger = logging.getLogger(__name__)


class ConfigParser:
    """Parser for BigQuery configuration files"""
    
    @staticmethod
    def parse_json_config(file_path: str) -> BigQueryConfig:
        """
        Parse BigQuery configuration from JSON file
        
        Args:
            file_path: Path to JSON configuration file
            
        Returns:
            BigQueryConfig: Parsed configuration
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If JSON is invalid or configuration is malformed
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Configuration file not found: {file_path}")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
            
            return ConfigParser._parse_config_dict(config_data)
            
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in configuration file {file_path}: {e}")
        except Exception as e:
            raise ValueError(f"Error parsing configuration file {file_path}: {e}")
    
    @staticmethod
    def parse_dataset_definition(file_path: str) -> DatasetConfig:
        """
        Parse dataset definition from JSON file
        
        Args:
            file_path: Path to dataset definition file
            
        Returns:
            DatasetConfig: Parsed dataset configuration
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If JSON is invalid or dataset definition is malformed
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Dataset definition file not found: {file_path}")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                dataset_data = json.load(f)
            
            return ConfigParser._parse_dataset_dict(dataset_data)
            
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in dataset definition file {file_path}: {e}")
        except Exception as e:
            raise ValueError(f"Error parsing dataset definition file {file_path}: {e}")
    
    @staticmethod
    def parse_multiple_configs(directory_path: str, pattern: str = "*.json") -> List[BigQueryConfig]:
        """
        Parse multiple configuration files from a directory
        
        Args:
            directory_path: Path to directory containing configuration files
            pattern: File pattern to match (default: "*.json")
            
        Returns:
            List[BigQueryConfig]: List of parsed configurations
            
        Raises:
            FileNotFoundError: If directory doesn't exist
        """
        if not os.path.exists(directory_path):
            raise FileNotFoundError(f"Directory not found: {directory_path}")
        
        configs = []
        directory = Path(directory_path)
        
        for file_path in directory.glob(pattern):
            try:
                config = ConfigParser.parse_json_config(str(file_path))
                configs.append(config)
                logger.info(f"Successfully parsed configuration from {file_path}")
            except Exception as e:
                logger.error(f"Failed to parse configuration from {file_path}: {e}")
                # Continue parsing other files
        
        return configs
    
    @staticmethod
    def _parse_config_dict(config_data: Dict[str, Any]) -> BigQueryConfig:
        """
        Parse configuration from dictionary
        
        Args:
            config_data: Configuration data dictionary
            
        Returns:
            BigQueryConfig: Parsed configuration
        """
        # Parse datasets
        datasets = []
        if 'datasets' in config_data:
            for dataset_data in config_data['datasets']:
                dataset = ConfigParser._parse_dataset_dict(dataset_data)
                datasets.append(dataset)
        
        # Create BigQuery configuration
        config_dict = {
            'project_id': config_data.get('project_id', ''),
            'datasets': datasets,
            'credentials_path': config_data.get('credentials_path'),
            'location': config_data.get('location', 'US'),
            'query_timeout': config_data.get('query_timeout', 300),
            'max_results': config_data.get('max_results', 10000)
        }
        
        return BigQueryConfig(**config_dict)
    
    @staticmethod
    def _parse_dataset_dict(dataset_data: Dict[str, Any]) -> DatasetConfig:
        """
        Parse dataset configuration from dictionary
        
        Args:
            dataset_data: Dataset data dictionary
            
        Returns:
            DatasetConfig: Parsed dataset configuration
        """
        # Parse tables
        tables = []
        if 'tables' in dataset_data:
            for table_data in dataset_data['tables']:
                table = ConfigParser._parse_table_dict(table_data)
                tables.append(table)
        
        # Create dataset configuration
        dataset_dict = {
            'dataset_id': dataset_data.get('dataset_id', ''),
            'description': dataset_data.get('description'),
            'location': dataset_data.get('location', 'US'),
            'tables': tables,
            'labels': dataset_data.get('labels', {})
        }
        
        return DatasetConfig(**dataset_dict)
    
    @staticmethod
    def _parse_table_dict(table_data: Dict[str, Any]) -> TableConfig:
        """
        Parse table configuration from dictionary
        
        Args:
            table_data: Table data dictionary
            
        Returns:
            TableConfig: Parsed table configuration
        """
        # Parse columns
        columns = []
        if 'columns' in table_data:
            for column_data in table_data['columns']:
                column = ConfigParser._parse_column_dict(column_data)
                columns.append(column)
        
        # Create table configuration
        table_dict = {
            'table_id': table_data.get('table_id', ''),
            'description': table_data.get('description'),
            'columns': columns,
            'sample_queries': table_data.get('sample_queries', []),
            'row_count': table_data.get('row_count'),
            'size_bytes': table_data.get('size_bytes')
        }
        
        # Handle last_modified if present
        if 'last_modified' in table_data:
            table_dict['last_modified'] = table_data['last_modified']
        
        return TableConfig(**table_dict)
    
    @staticmethod
    def _parse_column_dict(column_data: Dict[str, Any]) -> ColumnInfo:
        """
        Parse column information from dictionary
        
        Args:
            column_data: Column data dictionary
            
        Returns:
            ColumnInfo: Parsed column information
        """
        # Handle column type
        column_type_str = column_data.get('type', 'STRING').upper()
        try:
            column_type = ColumnType(column_type_str)
        except ValueError:
            logger.warning(f"Unknown column type '{column_type_str}', defaulting to STRING")
            column_type = ColumnType.STRING
        
        # Create column information
        column_dict = {
            'name': column_data.get('name', ''),
            'type': column_type,
            'mode': column_data.get('mode', 'NULLABLE'),
            'description': column_data.get('description')
        }
        
        return ColumnInfo(**column_dict)
    
    @staticmethod
    def export_config_to_json(config: BigQueryConfig, file_path: str, indent: int = 2) -> bool:
        """
        Export BigQuery configuration to JSON file
        
        Args:
            config: Configuration to export
            file_path: Output file path
            indent: JSON indentation (default: 2)
            
        Returns:
            bool: True if exported successfully
            
        Raises:
            IOError: If file cannot be written
        """
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            # Convert to dictionary and export
            config_dict = config.dict()
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(config_dict, f, indent=indent, default=str, ensure_ascii=False)
            
            logger.info(f"Configuration exported to {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting configuration to {file_path}: {e}")
            raise IOError(f"Could not export configuration: {e}")
    
    @staticmethod
    def export_dataset_definition(dataset: DatasetConfig, file_path: str, indent: int = 2) -> bool:
        """
        Export dataset definition to JSON file
        
        Args:
            dataset: Dataset configuration to export
            file_path: Output file path
            indent: JSON indentation (default: 2)
            
        Returns:
            bool: True if exported successfully
            
        Raises:
            IOError: If file cannot be written
        """
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            # Convert to dictionary and export
            dataset_dict = dataset.dict()
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(dataset_dict, f, indent=indent, default=str, ensure_ascii=False)
            
            logger.info(f"Dataset definition exported to {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting dataset definition to {file_path}: {e}")
            raise IOError(f"Could not export dataset definition: {e}")
    
    @staticmethod
    def validate_config_format(file_path: str) -> Dict[str, Any]:
        """
        Validate configuration file format without full parsing
        
        Args:
            file_path: Path to configuration file
            
        Returns:
            Dict[str, Any]: Validation result with 'valid' boolean and 'errors' list
        """
        result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        try:
            if not os.path.exists(file_path):
                result['valid'] = False
                result['errors'].append(f"File not found: {file_path}")
                return result
            
            with open(file_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
            
            # Check required fields
            required_fields = ['project_id']
            for field in required_fields:
                if field not in config_data:
                    result['errors'].append(f"Missing required field: {field}")
            
            # Check datasets structure if present
            if 'datasets' in config_data:
                if not isinstance(config_data['datasets'], list):
                    result['errors'].append("'datasets' must be a list")
                else:
                    for i, dataset in enumerate(config_data['datasets']):
                        if not isinstance(dataset, dict):
                            result['errors'].append(f"Dataset {i} must be an object")
                        elif 'dataset_id' not in dataset:
                            result['errors'].append(f"Dataset {i} missing required field: dataset_id")
            
            # Set overall validity
            result['valid'] = len(result['errors']) == 0
            
        except json.JSONDecodeError as e:
            result['valid'] = False
            result['errors'].append(f"Invalid JSON format: {e}")
        except Exception as e:
            result['valid'] = False
            result['errors'].append(f"Validation error: {e}")
        
        return result