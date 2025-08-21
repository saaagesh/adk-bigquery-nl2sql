"""
Configuration data models for BigQuery projects, datasets, and tables
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from enum import Enum


class ColumnType(str, Enum):
    """BigQuery column types"""
    STRING = "STRING"
    INTEGER = "INTEGER"
    FLOAT = "FLOAT"
    BOOLEAN = "BOOLEAN"
    TIMESTAMP = "TIMESTAMP"
    DATE = "DATE"
    TIME = "TIME"
    DATETIME = "DATETIME"
    GEOGRAPHY = "GEOGRAPHY"
    NUMERIC = "NUMERIC"
    BIGNUMERIC = "BIGNUMERIC"
    JSON = "JSON"
    ARRAY = "ARRAY"
    STRUCT = "STRUCT"


class ColumnInfo(BaseModel):
    """Information about a BigQuery table column"""
    name: str = Field(..., description="Column name")
    type: ColumnType = Field(..., description="Column data type")
    mode: str = Field(default="NULLABLE", description="Column mode (NULLABLE, REQUIRED, REPEATED)")
    description: Optional[str] = Field(None, description="Column description")
    
    @validator('mode')
    def validate_mode(cls, v):
        valid_modes = ["NULLABLE", "REQUIRED", "REPEATED"]
        if v not in valid_modes:
            raise ValueError(f"Mode must be one of {valid_modes}")
        return v


class TableConfig(BaseModel):
    """Configuration for a BigQuery table"""
    table_id: str = Field(..., description="Table identifier")
    description: Optional[str] = Field(None, description="Table description")
    columns: List[ColumnInfo] = Field(default_factory=list, description="Table columns")
    sample_queries: List[str] = Field(default_factory=list, description="Example queries for this table")
    row_count: Optional[int] = Field(None, description="Approximate row count")
    size_bytes: Optional[int] = Field(None, description="Table size in bytes")
    last_modified: Optional[datetime] = Field(None, description="Last modification timestamp")
    
    @validator('table_id')
    def validate_table_id(cls, v):
        if not v or not v.strip():
            raise ValueError("Table ID cannot be empty")
        return v.strip()


class DatasetConfig(BaseModel):
    """Configuration for a BigQuery dataset"""
    dataset_id: str = Field(..., description="Dataset identifier")
    description: Optional[str] = Field(None, description="Dataset description")
    location: str = Field(default="US", description="Dataset location")
    tables: List[TableConfig] = Field(default_factory=list, description="Tables in the dataset")
    table_config_files: Optional[List[str]] = Field(None, description="List of table config files")
    labels: Dict[str, str] = Field(default_factory=dict, description="Dataset labels")
    
    @validator('dataset_id')
    def validate_dataset_id(cls, v):
        if not v or not v.strip():
            raise ValueError("Dataset ID cannot be empty")
        return v.strip()
    
    @validator('location')
    def validate_location(cls, v):
        # Common BigQuery locations
        valid_locations = [
            "US", "EU", "asia-east1", "asia-northeast1", "asia-southeast1",
            "australia-southeast1", "europe-north1", "europe-west1", "europe-west2",
            "europe-west3", "europe-west4", "europe-west6", "northamerica-northeast1",
            "southamerica-east1", "us-central1", "us-east1", "us-east4", "us-west1",
            "us-west2", "us-west3", "us-west4"
        ]
        if v not in valid_locations:
            # Allow custom locations but warn
            pass
        return v


class BigQueryConfig(BaseModel):
    """Main BigQuery configuration"""
    project_id: str = Field(..., description="Google Cloud project ID")
    gemini_project_id: Optional[str] = Field(None, description="Google Cloud project ID for Gemini")
    gemini_model: Optional[str] = Field(None, description="Gemini model name")
    datasets: List[DatasetConfig] = Field(default_factory=list, description="Available datasets")
    credentials_path: Optional[str] = Field(None, description="Path to service account credentials")
    gemini_location: str = Field(default="us-central1", description="Default location for Gemini operations")
    query_timeout: int = Field(default=300, description="Query timeout in seconds")
    max_results: int = Field(default=10000, description="Maximum number of results to return")
    
    @validator('project_id')
    def validate_project_id(cls, v):
        if not v or not v.strip():
            raise ValueError("Project ID cannot be empty")
        return v.strip()
    
    @validator('query_timeout')
    def validate_query_timeout(cls, v):
        if v <= 0:
            raise ValueError("Query timeout must be positive")
        return v
    
    @validator('max_results')
    def validate_max_results(cls, v):
        if v <= 0:
            raise ValueError("Max results must be positive")
        return v


class ConnectionStatus(BaseModel):
    """BigQuery connection status"""
    is_connected: bool = Field(..., description="Whether connection is successful")
    project_id: Optional[str] = Field(None, description="Connected project ID")
    error_message: Optional[str] = Field(None, description="Error message if connection failed")
    last_checked: datetime = Field(default_factory=datetime.utcnow, description="Last connection check time")
    available_datasets: List[str] = Field(default_factory=list, description="List of available dataset IDs")


class DatasetInfo(BaseModel):
    """Information about a dataset"""
    dataset_id: str = Field(..., description="Dataset identifier")
    project_id: str = Field(..., description="Project identifier")
    location: str = Field(..., description="Dataset location")
    description: Optional[str] = Field(None, description="Dataset description")
    creation_time: Optional[datetime] = Field(None, description="Dataset creation time")
    last_modified: Optional[datetime] = Field(None, description="Last modification time")
    table_count: int = Field(default=0, description="Number of tables in dataset")
    labels: Dict[str, str] = Field(default_factory=dict, description="Dataset labels")


class ConfigValidationResult(BaseModel):
    """Result of configuration validation"""
    is_valid: bool = Field(..., description="Whether configuration is valid")
    errors: List[str] = Field(default_factory=list, description="List of validation errors")
    warnings: List[str] = Field(default_factory=list, description="List of validation warnings")
    validated_at: datetime = Field(default_factory=datetime.utcnow, description="Validation timestamp")