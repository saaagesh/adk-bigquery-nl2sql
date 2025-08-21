"""
ConfigManager class for BigQuery configuration management
"""
import json
import os
from typing import List, Optional, Dict, Any
from pathlib import Path
from google.cloud import bigquery
from google.auth import default
from google.auth.exceptions import DefaultCredentialsError
import logging

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.config_models import (
    BigQueryConfig, DatasetConfig, TableConfig, ColumnInfo, ColumnType,
    ConnectionStatus, DatasetInfo, ConfigValidationResult
)

logger = logging.getLogger(__name__)


class ConfigManager:
    """Manages BigQuery configuration loading, validation, and updates"""
    
    def __init__(self, config_file_path: Optional[str] = None):
        """
        Initialize ConfigManager
        
        Args:
            config_file_path: Path to configuration file. If None, uses default location.
        """
        self.config_file_path = config_file_path or self._get_default_config_path()
        self._config: Optional[BigQueryConfig] = None
        self._client: Optional[bigquery.Client] = None
    
    def _get_default_config_path(self) -> str:
        """Get default configuration file path"""
        return os.path.join(os.path.dirname(__file__), '..', 'config', 'bigquery_config.json')
    
    def get_bigquery_config(self) -> BigQueryConfig:
        """
        Get current BigQuery configuration
        
        Returns:
            BigQueryConfig: Current configuration
            
        Raises:
            FileNotFoundError: If configuration file doesn't exist
            ValueError: If configuration is invalid
        """
        if self._config is None:
            self._config = self.load_config()
        return self._config
    
    def load_config(self) -> BigQueryConfig:
        """
        Load configuration from file
        
        Returns:
            BigQueryConfig: Loaded configuration
            
        Raises:
            FileNotFoundError: If configuration file doesn't exist
            ValueError: If configuration is invalid
        """
        try:
            if not os.path.exists(self.config_file_path):
                # Create default configuration if file doesn't exist
                logger.info(f"Configuration file not found at {self.config_file_path}, creating default")
                return self._create_default_config()
            
            with open(self.config_file_path, 'r') as f:
                config_data = json.load(f)

            # Load table configurations from separate files
            for dataset_config in config_data.get('datasets', []):
                if 'table_config_files' in dataset_config:
                    tables = []
                    for table_file in dataset_config['table_config_files']:
                        table_file_path = os.path.join(os.path.dirname(self.config_file_path), table_file)
                        with open(table_file_path, 'r') as f:
                            table_data = json.load(f)
                            tables.append(table_data)
                    dataset_config['tables'] = tables
            
            config = BigQueryConfig(**config_data)
            logger.info(f"Configuration loaded from {self.config_file_path}")
            return config
            
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in configuration file: {e}")
        except Exception as e:
            raise ValueError(f"Error loading configuration: {e}")
    
    def save_config(self, config: BigQueryConfig) -> bool:
        """
        Save configuration to file
        
        Args:
            config: Configuration to save
            
        Returns:
            bool: True if saved successfully
            
        Raises:
            ValueError: If configuration is invalid
            IOError: If file cannot be written
        """
        try:
            # Validate configuration before saving
            validation_result = self.validate_config(config)
            if not validation_result.is_valid:
                raise ValueError(f"Configuration validation failed: {validation_result.errors}")
            
            # Ensure directory exists
            os.makedirs(os.path.dirname(self.config_file_path), exist_ok=True)
            
            # Save configuration
            with open(self.config_file_path, 'w') as f:
                json.dump(config.dict(), f, indent=2, default=str)
            
            self._config = config
            logger.info(f"Configuration saved to {self.config_file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
            raise
    
    def update_bigquery_config(self, config: BigQueryConfig) -> bool:
        """
        Update BigQuery configuration
        
        Args:
            config: New configuration
            
        Returns:
            bool: True if updated successfully
        """
        return self.save_config(config)
    
    def validate_config(self, config: BigQueryConfig) -> ConfigValidationResult:
        """
        Validate BigQuery configuration
        
        Args:
            config: Configuration to validate
            
        Returns:
            ConfigValidationResult: Validation result
        """
        errors = []
        warnings = []
        
        try:
            # Basic validation is handled by Pydantic model
            # Additional custom validation
            
            # Check if credentials file exists
            if config.credentials_path and not os.path.exists(config.credentials_path):
                errors.append(f"Credentials file not found: {config.credentials_path}")
            
            # Validate dataset configurations
            dataset_ids = set()
            for dataset in config.datasets:
                if dataset.dataset_id in dataset_ids:
                    errors.append(f"Duplicate dataset ID: {dataset.dataset_id}")
                dataset_ids.add(dataset.dataset_id)
                
                # Validate table configurations
                table_ids = set()
                for table in dataset.tables:
                    if table.table_id in table_ids:
                        errors.append(f"Duplicate table ID in dataset {dataset.dataset_id}: {table.table_id}")
                    table_ids.add(table.table_id)
                    
                    # Validate column configurations
                    column_names = set()
                    for column in table.columns:
                        if column.name in column_names:
                            warnings.append(f"Duplicate column name in table {dataset.dataset_id}.{table.table_id}: {column.name}")
                        column_names.add(column.name)
            
            return ConfigValidationResult(
                is_valid=len(errors) == 0,
                errors=errors,
                warnings=warnings
            )
            
        except Exception as e:
            return ConfigValidationResult(
                is_valid=False,
                errors=[f"Validation error: {str(e)}"],
                warnings=warnings
            )
    
    def validate_connection(self) -> ConnectionStatus:
        """
        Validate BigQuery connection
        
        Returns:
            ConnectionStatus: Connection status information
        """
        try:
            config = self.get_bigquery_config()
            
            # Initialize BigQuery client
            if config.credentials_path:
                os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = config.credentials_path
            
            client = bigquery.Client(project=config.project_id, location=config.location)
            
            # Test connection by listing datasets
            datasets = list(client.list_datasets())
            dataset_ids = [dataset.dataset_id for dataset in datasets]
            
            self._client = client
            
            return ConnectionStatus(
                is_connected=True,
                project_id=config.project_id,
                available_datasets=dataset_ids
            )
            
        except DefaultCredentialsError as e:
            return ConnectionStatus(
                is_connected=False,
                error_message=f"Authentication failed: {str(e)}"
            )
        except Exception as e:
            return ConnectionStatus(
                is_connected=False,
                error_message=f"Connection failed: {str(e)}"
            )
    
    def get_available_datasets(self) -> List[DatasetInfo]:
        """
        Get list of available datasets from BigQuery
        
        Returns:
            List[DatasetInfo]: List of available datasets
            
        Raises:
            ConnectionError: If not connected to BigQuery
        """
        if self._client is None:
            connection_status = self.validate_connection()
            if not connection_status.is_connected:
                raise ConnectionError(f"Not connected to BigQuery: {connection_status.error_message}")
        
        try:
            datasets = []
            for dataset in self._client.list_datasets():
                # Get dataset details
                dataset_ref = self._client.get_dataset(dataset.dataset_id)
                
                # Count tables in dataset
                tables = list(self._client.list_tables(dataset_ref))
                
                dataset_info = DatasetInfo(
                    dataset_id=dataset.dataset_id,
                    project_id=dataset.project,
                    location=dataset_ref.location,
                    description=dataset_ref.description,
                    creation_time=dataset_ref.created,
                    last_modified=dataset_ref.modified,
                    table_count=len(tables),
                    labels=dict(dataset_ref.labels) if dataset_ref.labels else {}
                )
                datasets.append(dataset_info)
            
            return datasets
            
        except Exception as e:
            logger.error(f"Error getting available datasets: {e}")
            raise
    
    def discover_schema(self, dataset_id: str, table_id: str) -> TableConfig:
        """
        Discover schema for a specific table
        
        Args:
            dataset_id: Dataset identifier
            table_id: Table identifier
            
        Returns:
            TableConfig: Table configuration with discovered schema
            
        Raises:
            ConnectionError: If not connected to BigQuery
            ValueError: If table doesn't exist
        """
        if self._client is None:
            connection_status = self.validate_connection()
            if not connection_status.is_connected:
                raise ConnectionError(f"Not connected to BigQuery: {connection_status.error_message}")
        
        try:
            table_ref = self._client.dataset(dataset_id).table(table_id)
            table = self._client.get_table(table_ref)
            
            # Convert BigQuery schema to our column info format
            columns = []
            for field in table.schema:
                column_type = ColumnType(field.field_type) if field.field_type in ColumnType.__members__ else ColumnType.STRING
                column = ColumnInfo(
                    name=field.name,
                    type=column_type,
                    mode=field.mode,
                    description=field.description
                )
                columns.append(column)
            
            return TableConfig(
                table_id=table_id,
                description=table.description,
                columns=columns,
                row_count=table.num_rows,
                size_bytes=table.num_bytes,
                last_modified=table.modified
            )
            
        except Exception as e:
            logger.error(f"Error discovering schema for {dataset_id}.{table_id}: {e}")
            raise ValueError(f"Could not discover schema: {str(e)}")
    
    def _create_default_config(self) -> BigQueryConfig:
        """
        Create default configuration
        
        Returns:
            BigQueryConfig: Default configuration
        """
        # Try to get project ID from environment or default credentials
        project_id = os.getenv('BIGQUERY_PROJECT_ID', 'your-project-id')
        
        config = BigQueryConfig(
            project_id=project_id,
            datasets=[],
            location=os.getenv('BIGQUERY_LOCATION', 'US'),
            credentials_path=os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
        )
        
        # Save default configuration
        try:
            self.save_config(config)
        except Exception as e:
            logger.warning(f"Could not save default configuration: {e}")
        
        return config
    
    def parse_config_file(self, file_path: str) -> BigQueryConfig:
        """
        Parse configuration from JSON file
        
        Args:
            file_path: Path to configuration file
            
        Returns:
            BigQueryConfig: Parsed configuration
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file format is invalid
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Configuration file not found: {file_path}")
        
        try:
            with open(file_path, 'r') as f:
                config_data = json.load(f)
            
            return BigQueryConfig(**config_data)
            
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON format: {e}")
        except Exception as e:
            raise ValueError(f"Error parsing configuration: {e}")