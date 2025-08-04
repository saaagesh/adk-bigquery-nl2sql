"""
Unit tests for chart data models
"""
import pytest
from datetime import datetime
from pydantic import ValidationError

from models.chart_models import (
    ChartType, DataType, ChartAxis, ChartSeries, ChartConfig,
    DataCharacteristics, ChartRecommendation, ChartRecommendationRequest,
    ChartRecommendationResponse, ChartRenderingError, ChartExportOptions
)


class TestChartAxis:
    """Test ChartAxis model"""
    
    def test_valid_axis_creation(self):
        """Test creating valid chart axis"""
        axis = ChartAxis(
            column="sales",
            label="Sales Amount",
            data_type=DataType.NUMERICAL,
            format="$,.2f"
        )
        assert axis.column == "sales"
        assert axis.label == "Sales Amount"
        assert axis.data_type == DataType.NUMERICAL
        assert axis.format == "$,.2f"
    
    def test_empty_column_validation(self):
        """Test that empty column name is rejected"""
        with pytest.raises(ValidationError, match="Column name cannot be empty"):
            ChartAxis(
                column="",
                data_type=DataType.NUMERICAL
            )
        
        with pytest.raises(ValidationError, match="Column name cannot be empty"):
            ChartAxis(
                column="   ",
                data_type=DataType.NUMERICAL
            )
    
    def test_column_trimming(self):
        """Test that column name is trimmed"""
        axis = ChartAxis(
            column="  sales  ",
            data_type=DataType.NUMERICAL
        )
        assert axis.column == "sales"


class TestChartSeries:
    """Test ChartSeries model"""
    
    def test_valid_series_creation(self):
        """Test creating valid chart series"""
        series = ChartSeries(
            name="Revenue",
            column="revenue",
            color="#FF5733",
            aggregation="SUM"
        )
        assert series.name == "Revenue"
        assert series.column == "revenue"
        assert series.color == "#FF5733"
        assert series.aggregation == "SUM"
    
    def test_empty_fields_validation(self):
        """Test that empty name and column are rejected"""
        with pytest.raises(ValidationError, match="Name and column cannot be empty"):
            ChartSeries(name="", column="revenue")
        
        with pytest.raises(ValidationError, match="Name and column cannot be empty"):
            ChartSeries(name="Revenue", column="")
    
    def test_field_trimming(self):
        """Test that fields are trimmed"""
        series = ChartSeries(
            name="  Revenue  ",
            column="  revenue  "
        )
        assert series.name == "Revenue"
        assert series.column == "revenue"


class TestChartConfig:
    """Test ChartConfig model"""
    
    def test_valid_config_creation(self):
        """Test creating valid chart config"""
        x_axis = ChartAxis(column="date", data_type=DataType.TEMPORAL)
        y_axis = ChartAxis(column="sales", data_type=DataType.NUMERICAL)
        series = [ChartSeries(name="Sales", column="sales")]
        
        config = ChartConfig(
            title="Sales Over Time",
            x_axis=x_axis,
            y_axis=y_axis,
            series=series,
            width=800,
            height=600
        )
        assert config.title == "Sales Over Time"
        assert config.width == 800
        assert config.height == 600
        assert len(config.series) == 1
    
    def test_dimension_validation(self):
        """Test width and height validation"""
        # Valid dimensions
        config = ChartConfig(width=800, height=600)
        assert config.width == 800
        assert config.height == 600
        
        # Invalid dimensions
        with pytest.raises(ValidationError, match="Width and height must be positive"):
            ChartConfig(width=0)
        
        with pytest.raises(ValidationError, match="Width and height must be positive"):
            ChartConfig(height=-100)
    
    def test_default_values(self):
        """Test default values"""
        config = ChartConfig()
        assert config.show_legend is True
        assert config.show_grid is True
        assert config.interactive is True
        assert config.series == []
        assert config.colors == []
        assert config.custom_options == {}


class TestDataCharacteristics:
    """Test DataCharacteristics model"""
    
    def test_valid_characteristics_creation(self):
        """Test creating valid data characteristics"""
        chars = DataCharacteristics(
            total_rows=1000,
            total_columns=5,
            numerical_columns=["age", "salary"],
            categorical_columns=["department", "status"],
            temporal_columns=["hire_date"],
            unique_values_per_column={"department": 10, "status": 3},
            null_counts_per_column={"age": 5, "salary": 2}
        )
        assert chars.total_rows == 1000
        assert chars.total_columns == 5
        assert len(chars.numerical_columns) == 2
        assert len(chars.categorical_columns) == 2
    
    def test_negative_counts_validation(self):
        """Test that negative counts are rejected"""
        with pytest.raises(ValidationError, match="Input should be greater than or equal to 0"):
            DataCharacteristics(total_rows=-1, total_columns=5)
        
        with pytest.raises(ValidationError, match="Input should be greater than or equal to 0"):
            DataCharacteristics(total_rows=100, total_columns=-1)
    
    def test_zero_counts_allowed(self):
        """Test that zero counts are allowed"""
        chars = DataCharacteristics(total_rows=0, total_columns=0)
        assert chars.total_rows == 0
        assert chars.total_columns == 0


class TestChartRecommendation:
    """Test ChartRecommendation model"""
    
    def test_valid_recommendation_creation(self):
        """Test creating valid chart recommendation"""
        config = ChartConfig(title="Test Chart")
        recommendation = ChartRecommendation(
            chart_type=ChartType.BAR,
            confidence=0.85,
            reasoning="Bar chart is suitable for categorical data comparison",
            config=config,
            suitability_score=0.9
        )
        assert recommendation.chart_type == ChartType.BAR
        assert recommendation.confidence == 0.85
        assert recommendation.suitability_score == 0.9
        assert "categorical data" in recommendation.reasoning
    
    def test_confidence_validation(self):
        """Test confidence score validation"""
        config = ChartConfig()
        
        # Valid confidence
        recommendation = ChartRecommendation(
            chart_type=ChartType.LINE,
            confidence=0.5,
            reasoning="Test reasoning",
            config=config,
            suitability_score=0.7
        )
        assert recommendation.confidence == 0.5
        
        # Invalid confidence
        with pytest.raises(ValidationError):
            ChartRecommendation(
                chart_type=ChartType.LINE,
                confidence=1.5,
                reasoning="Test reasoning",
                config=config,
                suitability_score=0.7
            )
    
    def test_empty_reasoning_validation(self):
        """Test that empty reasoning is rejected"""
        config = ChartConfig()
        
        with pytest.raises(ValidationError, match="Reasoning cannot be empty"):
            ChartRecommendation(
                chart_type=ChartType.PIE,
                confidence=0.8,
                reasoning="",
                config=config,
                suitability_score=0.7
            )
    
    def test_reasoning_trimming(self):
        """Test that reasoning is trimmed"""
        config = ChartConfig()
        recommendation = ChartRecommendation(
            chart_type=ChartType.SCATTER,
            confidence=0.8,
            reasoning="  Good for correlation analysis  ",
            config=config,
            suitability_score=0.7
        )
        assert recommendation.reasoning == "Good for correlation analysis"


class TestChartRecommendationRequest:
    """Test ChartRecommendationRequest model"""
    
    def test_valid_request_creation(self):
        """Test creating valid recommendation request"""
        data_sample = [
            {"name": "John", "age": 30, "salary": 50000},
            {"name": "Jane", "age": 25, "salary": 60000}
        ]
        column_types = {"name": "STRING", "age": "INTEGER", "salary": "FLOAT"}
        
        request = ChartRecommendationRequest(
            data_sample=data_sample,
            column_types=column_types,
            max_recommendations=5
        )
        assert len(request.data_sample) == 2
        assert request.max_recommendations == 5
        assert request.exclude_chart_types == []
    
    def test_empty_data_validation(self):
        """Test that empty data sample is rejected"""
        with pytest.raises(ValidationError, match="Data sample cannot be empty"):
            ChartRecommendationRequest(
                data_sample=[],
                column_types={}
            )
    
    def test_large_data_validation(self):
        """Test that overly large data samples are rejected"""
        large_data = [{"id": i} for i in range(1001)]
        
        with pytest.raises(ValidationError, match="Data sample too large"):
            ChartRecommendationRequest(
                data_sample=large_data,
                column_types={"id": "INTEGER"}
            )
    
    def test_max_recommendations_validation(self):
        """Test max_recommendations validation"""
        data_sample = [{"id": 1}]
        column_types = {"id": "INTEGER"}
        
        # Valid range
        request = ChartRecommendationRequest(
            data_sample=data_sample,
            column_types=column_types,
            max_recommendations=5
        )
        assert request.max_recommendations == 5
        
        # Too low
        with pytest.raises(ValidationError):
            ChartRecommendationRequest(
                data_sample=data_sample,
                column_types=column_types,
                max_recommendations=0
            )
        
        # Too high
        with pytest.raises(ValidationError):
            ChartRecommendationRequest(
                data_sample=data_sample,
                column_types=column_types,
                max_recommendations=11
            )


class TestChartRecommendationResponse:
    """Test ChartRecommendationResponse model"""
    
    def test_valid_response_creation(self):
        """Test creating valid recommendation response"""
        config = ChartConfig()
        recommendations = [
            ChartRecommendation(
                chart_type=ChartType.BAR,
                confidence=0.9,
                reasoning="Best for categorical data",
                config=config,
                suitability_score=0.9
            ),
            ChartRecommendation(
                chart_type=ChartType.LINE,
                confidence=0.7,
                reasoning="Good for trends",
                config=config,
                suitability_score=0.7
            )
        ]
        
        characteristics = DataCharacteristics(total_rows=100, total_columns=3)
        
        response = ChartRecommendationResponse(
            recommendations=recommendations,
            data_characteristics=characteristics,
            processing_time=0.5
        )
        assert len(response.recommendations) == 2
        assert response.processing_time == 0.5
        # Should be sorted by confidence descending
        assert response.recommendations[0].confidence >= response.recommendations[1].confidence
    
    def test_empty_recommendations_validation(self):
        """Test that empty recommendations are rejected"""
        characteristics = DataCharacteristics(total_rows=100, total_columns=3)
        
        with pytest.raises(ValidationError, match="Must provide at least one recommendation"):
            ChartRecommendationResponse(
                recommendations=[],
                data_characteristics=characteristics,
                processing_time=0.1
            )
    
    def test_recommendations_sorting(self):
        """Test that recommendations are sorted by confidence"""
        config = ChartConfig()
        recommendations = [
            ChartRecommendation(
                chart_type=ChartType.LINE,
                confidence=0.6,
                reasoning="Lower confidence",
                config=config,
                suitability_score=0.6
            ),
            ChartRecommendation(
                chart_type=ChartType.BAR,
                confidence=0.9,
                reasoning="Higher confidence",
                config=config,
                suitability_score=0.9
            )
        ]
        
        characteristics = DataCharacteristics(total_rows=100, total_columns=3)
        
        response = ChartRecommendationResponse(
            recommendations=recommendations,
            data_characteristics=characteristics,
            processing_time=0.1
        )
        
        # Should be sorted by confidence descending
        assert response.recommendations[0].confidence == 0.9
        assert response.recommendations[1].confidence == 0.6


class TestChartRenderingError:
    """Test ChartRenderingError model"""
    
    def test_valid_error_creation(self):
        """Test creating valid rendering error"""
        error = ChartRenderingError(
            error_type="DATA_FORMAT_ERROR",
            error_message="Invalid data format for pie chart",
            chart_type=ChartType.PIE,
            suggested_fallback=ChartType.TABLE
        )
        assert error.error_type == "DATA_FORMAT_ERROR"
        assert error.chart_type == ChartType.PIE
        assert error.suggested_fallback == ChartType.TABLE
        assert isinstance(error.timestamp, datetime)
    
    def test_empty_fields_validation(self):
        """Test that empty error type and message are rejected"""
        with pytest.raises(ValidationError, match="Error type and message cannot be empty"):
            ChartRenderingError(
                error_type="",
                error_message="Test message",
                chart_type=ChartType.BAR
            )
        
        with pytest.raises(ValidationError, match="Error type and message cannot be empty"):
            ChartRenderingError(
                error_type="TEST_ERROR",
                error_message="",
                chart_type=ChartType.BAR
            )
    
    def test_field_trimming(self):
        """Test that fields are trimmed"""
        error = ChartRenderingError(
            error_type="  DATA_ERROR  ",
            error_message="  Invalid data  ",
            chart_type=ChartType.LINE
        )
        assert error.error_type == "DATA_ERROR"
        assert error.error_message == "Invalid data"


class TestChartExportOptions:
    """Test ChartExportOptions model"""
    
    def test_valid_export_options_creation(self):
        """Test creating valid export options"""
        options = ChartExportOptions(
            format="png",
            width=1200,
            height=800,
            dpi=300,
            background_color="#FFFFFF"
        )
        assert options.format == "png"
        assert options.width == 1200
        assert options.height == 800
        assert options.dpi == 300
    
    def test_format_validation(self):
        """Test format validation"""
        # Valid format
        options = ChartExportOptions(format="PNG")
        assert options.format == "png"  # Should be lowercase
        
        # Invalid format
        with pytest.raises(ValidationError, match="Format must be one of"):
            ChartExportOptions(format="invalid")
    
    def test_dimension_validation(self):
        """Test dimension validation"""
        # Valid dimensions
        options = ChartExportOptions(
            format="png",
            width=800,
            height=600,
            dpi=150
        )
        assert options.width == 800
        assert options.height == 600
        assert options.dpi == 150
        
        # Invalid dimensions
        with pytest.raises(ValidationError, match="Dimensions and DPI must be positive"):
            ChartExportOptions(format="png", width=0)
        
        with pytest.raises(ValidationError, match="Dimensions and DPI must be positive"):
            ChartExportOptions(format="png", height=-100)
        
        with pytest.raises(ValidationError, match="Dimensions and DPI must be positive"):
            ChartExportOptions(format="png", dpi=0)
    
    def test_default_values(self):
        """Test default values"""
        options = ChartExportOptions(format="svg")
        assert options.include_title is True
        assert options.include_legend is True
        assert options.width is None
        assert options.height is None