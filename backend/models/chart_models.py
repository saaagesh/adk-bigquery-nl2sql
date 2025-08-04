"""
Data models for chart recommendations and visualizations
"""
from datetime import datetime
from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class ChartType(str, Enum):
    """Supported chart types"""
    BAR = "bar"
    LINE = "line"
    PIE = "pie"
    SCATTER = "scatter"
    TABLE = "table"
    HISTOGRAM = "histogram"
    AREA = "area"
    DONUT = "donut"
    HEATMAP = "heatmap"
    BOX_PLOT = "box_plot"
    TREEMAP = "treemap"
    GAUGE = "gauge"


class DataType(str, Enum):
    """Data types for chart configuration"""
    CATEGORICAL = "categorical"
    NUMERICAL = "numerical"
    TEMPORAL = "temporal"
    BOOLEAN = "boolean"
    TEXT = "text"


class ChartAxis(BaseModel):
    """Configuration for chart axis"""
    column: str = Field(..., description="Column name for this axis")
    label: Optional[str] = Field(None, description="Display label for axis")
    data_type: DataType = Field(..., description="Data type of the column")
    format: Optional[str] = Field(None, description="Format string for values")
    scale: Optional[str] = Field(None, description="Scale type (linear, log, etc.)")
    
    @field_validator('column')
    @classmethod
    def validate_column(cls, v):
        if not v or not v.strip():
            raise ValueError("Column name cannot be empty")
        return v.strip()


class ChartSeries(BaseModel):
    """Configuration for chart data series"""
    name: str = Field(..., description="Series name")
    column: str = Field(..., description="Column name for series data")
    color: Optional[str] = Field(None, description="Color for this series")
    aggregation: Optional[str] = Field(None, description="Aggregation function if needed")
    
    @field_validator('name', 'column')
    @classmethod
    def validate_non_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("Name and column cannot be empty")
        return v.strip()


class ChartConfig(BaseModel):
    """Configuration for chart rendering"""
    title: Optional[str] = Field(None, description="Chart title")
    x_axis: Optional[ChartAxis] = Field(None, description="X-axis configuration")
    y_axis: Optional[ChartAxis] = Field(None, description="Y-axis configuration")
    series: List[ChartSeries] = Field(default_factory=list, description="Data series configuration")
    colors: List[str] = Field(default_factory=list, description="Color palette")
    width: Optional[int] = Field(None, description="Chart width in pixels")
    height: Optional[int] = Field(None, description="Chart height in pixels")
    show_legend: bool = Field(default=True, description="Whether to show legend")
    show_grid: bool = Field(default=True, description="Whether to show grid lines")
    interactive: bool = Field(default=True, description="Whether chart should be interactive")
    custom_options: Dict[str, Any] = Field(default_factory=dict, description="Chart-specific options")
    
    @field_validator('width', 'height')
    @classmethod
    def validate_dimensions(cls, v):
        if v is not None and v <= 0:
            raise ValueError("Width and height must be positive")
        return v


class DataCharacteristics(BaseModel):
    """Analysis of data characteristics for chart recommendation"""
    total_rows: int = Field(..., description="Total number of data rows", ge=0)
    total_columns: int = Field(..., description="Total number of columns", ge=0)
    numerical_columns: List[str] = Field(default_factory=list, description="Numerical column names")
    categorical_columns: List[str] = Field(default_factory=list, description="Categorical column names")
    temporal_columns: List[str] = Field(default_factory=list, description="Date/time column names")
    unique_values_per_column: Dict[str, int] = Field(default_factory=dict, description="Unique value counts")
    null_counts_per_column: Dict[str, int] = Field(default_factory=dict, description="Null value counts")
    has_aggregation: bool = Field(default=False, description="Whether data contains aggregated values")
    is_time_series: bool = Field(default=False, description="Whether data represents time series")
    correlation_matrix: Optional[Dict[str, Dict[str, float]]] = Field(None, description="Correlation between numerical columns")
    
    @field_validator('total_rows', 'total_columns')
    @classmethod
    def validate_positive(cls, v):
        if v < 0:
            raise ValueError("Row and column counts must be non-negative")
        return v


class ChartRecommendation(BaseModel):
    """Recommendation for chart type and configuration"""
    chart_type: ChartType = Field(..., description="Recommended chart type")
    confidence: float = Field(..., description="Confidence score for recommendation", ge=0.0, le=1.0)
    reasoning: str = Field(..., description="Explanation for why this chart type was recommended")
    config: ChartConfig = Field(..., description="Chart configuration")
    suitability_score: float = Field(..., description="How suitable this chart is for the data", ge=0.0, le=1.0)
    data_requirements: List[str] = Field(default_factory=list, description="Data requirements for this chart")
    limitations: List[str] = Field(default_factory=list, description="Limitations or caveats")
    alternatives: List[ChartType] = Field(default_factory=list, description="Alternative chart types")
    
    @field_validator('reasoning')
    @classmethod
    def validate_reasoning(cls, v):
        if not v or not v.strip():
            raise ValueError("Reasoning cannot be empty")
        return v.strip()


class ChartRecommendationRequest(BaseModel):
    """Request for chart recommendations"""
    data_sample: List[Dict[str, Any]] = Field(..., description="Sample of the data to analyze")
    column_types: Dict[str, str] = Field(..., description="Column name to type mapping")
    user_preferences: Optional[Dict[str, Any]] = Field(default_factory=dict, description="User chart preferences")
    max_recommendations: int = Field(default=3, description="Maximum number of recommendations", ge=1, le=10)
    exclude_chart_types: List[ChartType] = Field(default_factory=list, description="Chart types to exclude")
    
    @field_validator('data_sample')
    @classmethod
    def validate_data_sample(cls, v):
        if not v:
            raise ValueError("Data sample cannot be empty")
        if len(v) > 1000:
            raise ValueError("Data sample too large (max 1000 rows)")
        return v


class ChartRecommendationResponse(BaseModel):
    """Response containing chart recommendations"""
    recommendations: List[ChartRecommendation] = Field(..., description="List of chart recommendations")
    data_characteristics: DataCharacteristics = Field(..., description="Analysis of the input data")
    processing_time: float = Field(..., description="Time taken to generate recommendations", ge=0.0)
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")
    
    @field_validator('recommendations')
    @classmethod
    def validate_recommendations(cls, v):
        if not v:
            raise ValueError("Must provide at least one recommendation")
        # Sort by confidence score descending
        return sorted(v, key=lambda x: x.confidence, reverse=True)


class ChartRenderingError(BaseModel):
    """Error information for chart rendering failures"""
    error_type: str = Field(..., description="Type of rendering error")
    error_message: str = Field(..., description="Detailed error message")
    chart_type: ChartType = Field(..., description="Chart type that failed to render")
    suggested_fallback: Optional[ChartType] = Field(None, description="Suggested fallback chart type")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Error timestamp")
    
    @field_validator('error_type', 'error_message')
    @classmethod
    def validate_non_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("Error type and message cannot be empty")
        return v.strip()


class ChartExportOptions(BaseModel):
    """Options for exporting charts"""
    format: str = Field(..., description="Export format (png, svg, pdf, etc.)")
    width: Optional[int] = Field(None, description="Export width in pixels")
    height: Optional[int] = Field(None, description="Export height in pixels")
    dpi: Optional[int] = Field(None, description="DPI for raster formats")
    background_color: Optional[str] = Field(None, description="Background color")
    include_title: bool = Field(default=True, description="Whether to include chart title")
    include_legend: bool = Field(default=True, description="Whether to include legend")
    
    @field_validator('format')
    @classmethod
    def validate_format(cls, v):
        valid_formats = ["png", "svg", "pdf", "jpeg", "webp"]
        if v.lower() not in valid_formats:
            raise ValueError(f"Format must be one of {valid_formats}")
        return v.lower()
    
    @field_validator('width', 'height', 'dpi')
    @classmethod
    def validate_positive_dimensions(cls, v):
        if v is not None and v <= 0:
            raise ValueError("Dimensions and DPI must be positive")
        return v