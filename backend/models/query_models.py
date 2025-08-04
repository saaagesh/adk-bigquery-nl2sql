"""
Data models for natural language query processing and SQL generation
"""
from datetime import datetime
from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field, field_validator, model_validator
from enum import Enum


class QueryIntentType(str, Enum):
    """Types of query intents"""
    AGGREGATION = "aggregation"
    FILTER = "filter"
    JOIN = "join"
    SORT = "sort"
    GROUP_BY = "group_by"
    COUNT = "count"
    SUM = "sum"
    AVERAGE = "average"
    MIN_MAX = "min_max"
    DISTINCT = "distinct"
    TIME_SERIES = "time_series"
    COMPARISON = "comparison"
    UNKNOWN = "unknown"


class FilterOperator(str, Enum):
    """Filter operators for query conditions"""
    EQUALS = "="
    NOT_EQUALS = "!="
    GREATER_THAN = ">"
    GREATER_THAN_EQUAL = ">="
    LESS_THAN = "<"
    LESS_THAN_EQUAL = "<="
    LIKE = "LIKE"
    IN = "IN"
    NOT_IN = "NOT IN"
    IS_NULL = "IS NULL"
    IS_NOT_NULL = "IS NOT NULL"
    BETWEEN = "BETWEEN"


class QueryFilter(BaseModel):
    """Represents a filter condition in a query"""
    column: str = Field(..., description="Column name to filter on")
    operator: FilterOperator = Field(..., description="Filter operator")
    value: Optional[Union[str, int, float, List[Any]]] = Field(None, description="Filter value(s)")
    
    @model_validator(mode='after')
    def validate_value_for_operator(self):
        operator = self.operator
        value = self.value
        
        if operator in [FilterOperator.IS_NULL, FilterOperator.IS_NOT_NULL] and value is not None:
            raise ValueError(f"Operator {operator} should not have a value")
        if operator in [FilterOperator.IN, FilterOperator.NOT_IN] and not isinstance(value, list):
            raise ValueError(f"Operator {operator} requires a list value")
        if operator == FilterOperator.BETWEEN and (not isinstance(value, list) or len(value) != 2):
            raise ValueError("BETWEEN operator requires exactly 2 values")
        return self


class QueryAggregation(BaseModel):
    """Represents an aggregation in a query"""
    function: str = Field(..., description="Aggregation function (COUNT, SUM, AVG, MIN, MAX)")
    column: Optional[str] = Field(None, description="Column to aggregate (None for COUNT(*))")
    alias: Optional[str] = Field(None, description="Alias for the aggregation result")
    
    @field_validator('function')
    @classmethod
    def validate_function(cls, v):
        valid_functions = ["COUNT", "SUM", "AVG", "MIN", "MAX", "STDDEV", "VARIANCE"]
        if v.upper() not in valid_functions:
            raise ValueError(f"Function must be one of {valid_functions}")
        return v.upper()


class NLQuery(BaseModel):
    """Natural language query input from user"""
    text: str = Field(..., description="Natural language query text", min_length=1)
    user_id: str = Field(..., description="User identifier")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Query timestamp")
    context: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional context")
    session_id: Optional[str] = Field(None, description="Session identifier for conversation tracking")
    
    @field_validator('text')
    @classmethod
    def validate_text(cls, v):
        if not v or not v.strip():
            raise ValueError("Query text cannot be empty")
        return v.strip()
    
    @field_validator('user_id')
    @classmethod
    def validate_user_id(cls, v):
        if not v or not v.strip():
            raise ValueError("User ID cannot be empty")
        return v.strip()


class QueryIntent(BaseModel):
    """Parsed intent from natural language query"""
    intent_type: QueryIntentType = Field(..., description="Primary intent type")
    entities: List[str] = Field(default_factory=list, description="Extracted entities")
    tables: List[str] = Field(default_factory=list, description="Required tables")
    columns: List[str] = Field(default_factory=list, description="Required columns")
    filters: List[QueryFilter] = Field(default_factory=list, description="Filter conditions")
    aggregations: List[QueryAggregation] = Field(default_factory=list, description="Aggregation functions")
    group_by_columns: List[str] = Field(default_factory=list, description="GROUP BY columns")
    order_by_columns: List[str] = Field(default_factory=list, description="ORDER BY columns")
    limit: Optional[int] = Field(None, description="LIMIT clause value")
    confidence: float = Field(..., description="Confidence score for intent parsing", ge=0.0, le=1.0)
    ambiguities: List[str] = Field(default_factory=list, description="Detected ambiguities requiring clarification")
    
    @field_validator('limit')
    @classmethod
    def validate_limit(cls, v):
        if v is not None and v <= 0:
            raise ValueError("Limit must be positive")
        return v


class SQLQuery(BaseModel):
    """Generated SQL query with metadata"""
    sql: str = Field(..., description="Generated SQL query", min_length=1)
    explanation: str = Field(..., description="Human-readable explanation of the query")
    confidence: float = Field(..., description="Confidence score for SQL generation", ge=0.0, le=1.0)
    tables_used: List[str] = Field(default_factory=list, description="Tables referenced in the query")
    columns_used: List[str] = Field(default_factory=list, description="Columns referenced in the query")
    query_type: QueryIntentType = Field(..., description="Type of query generated")
    estimated_cost: Optional[float] = Field(None, description="Estimated query cost in bytes processed")
    
    @field_validator('sql')
    @classmethod
    def validate_sql(cls, v):
        if not v or not v.strip():
            raise ValueError("SQL query cannot be empty")
        # Basic SQL validation - should start with SELECT, WITH, or CREATE
        sql_upper = v.strip().upper()
        valid_starts = ["SELECT", "WITH", "CREATE"]
        if not any(sql_upper.startswith(start) for start in valid_starts):
            raise ValueError("SQL query must start with SELECT, WITH, or CREATE")
        return v.strip()


class QueryExecutionStatus(str, Enum):
    """Status of query execution"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class QueryResult(BaseModel):
    """Results from executing a SQL query"""
    data: List[Dict[str, Any]] = Field(default_factory=list, description="Query result data")
    columns: List[str] = Field(default_factory=list, description="Column names in result")
    column_types: Dict[str, str] = Field(default_factory=dict, description="Column name to type mapping")
    row_count: int = Field(default=0, description="Number of rows returned", ge=0)
    execution_time: float = Field(..., description="Query execution time in seconds", ge=0.0)
    bytes_processed: Optional[int] = Field(None, description="Bytes processed by BigQuery")
    bytes_billed: Optional[int] = Field(None, description="Bytes billed by BigQuery")
    sql_query: str = Field(..., description="The SQL query that was executed")
    job_id: Optional[str] = Field(None, description="BigQuery job ID")
    status: QueryExecutionStatus = Field(default=QueryExecutionStatus.COMPLETED, description="Execution status")
    error_message: Optional[str] = Field(None, description="Error message if execution failed")
    cache_hit: bool = Field(default=False, description="Whether result was served from cache")
    
    @model_validator(mode='after')
    def validate_consistency(self):
        # Validate data length matches row_count
        if len(self.data) != self.row_count:
            raise ValueError("Data length must match row_count")
        
        # Validate column_types keys match columns
        if set(self.column_types.keys()) != set(self.columns):
            raise ValueError("Column types keys must match columns list")
        
        return self


class QueryValidationResult(BaseModel):
    """Result of query validation"""
    is_valid: bool = Field(..., description="Whether the query is valid")
    errors: List[str] = Field(default_factory=list, description="Validation errors")
    warnings: List[str] = Field(default_factory=list, description="Validation warnings")
    suggestions: List[str] = Field(default_factory=list, description="Improvement suggestions")
    estimated_cost: Optional[float] = Field(None, description="Estimated query cost")
    
    @model_validator(mode='after')
    def validate_errors_if_invalid(self):
        if not self.is_valid and not self.errors:
            raise ValueError("Invalid queries must have at least one error")
        return self