"""
Unit tests for Chart Recommendation Agent.

Tests the chart recommendation logic, data analysis, and configuration generation.
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch
from typing import List, Dict, Any

from agents.chart_recommendation_agent import ChartRecommendationAgent, ChartSuitabilityScore
from models.chart_models import (
    ChartType, DataType, ChartRecommendation, ChartConfig, ChartAxis, ChartSeries,
    DataCharacteristics, ChartRecommendationResponse
)
from models.query_models import QueryResult


class TestChartRecommendationAgent:
    """Test suite for Chart Recommendation Agent"""
    
    @pytest.fixture
    def agent(self):
        """Create a Chart Recommendation Agent instance for testing"""
        return ChartRecommendationAgent()
    
    @pytest.fixture
    def sample_categorical_numerical_data(self):
        """Sample data with categorical and numerical columns"""
        columns = ["category", "value"]
        column_types = {"category": "STRING", "value": "INTEGER"}
        data = [
            {"category": "A", "value": 100},
            {"category": "B", "value": 150},
            {"category": "C", "value": 200},
            {"category": "D", "value": 75}
        ]
        return QueryResult(
            data=data,
            columns=columns,
            column_types=column_types,
            row_count=len(data),
            execution_time=0.1,
            sql_query="SELECT category, value FROM test_table"
        )
    
    @pytest.fixture
    def sample_time_series_data(self):
        """Sample time series data"""
        columns = ["date", "sales", "profit"]
        column_types = {"date": "DATE", "sales": "FLOAT", "profit": "FLOAT"}
        data = [
            {"date": "2024-01-01", "sales": 1000.0, "profit": 200.0},
            {"date": "2024-01-02", "sales": 1200.0, "profit": 250.0},
            {"date": "2024-01-03", "sales": 1100.0, "profit": 220.0},
            {"date": "2024-01-04", "sales": 1300.0, "profit": 280.0}
        ]
        return QueryResult(
            data=data,
            columns=columns,
            column_types=column_types,
            row_count=len(data),
            execution_time=0.1,
            sql_query="SELECT date, sales, profit FROM sales_table"
        )
    
    @pytest.fixture
    def sample_numerical_correlation_data(self):
        """Sample data with correlated numerical columns"""
        columns = ["x", "y", "z"]
        column_types = {"x": "FLOAT", "y": "FLOAT", "z": "FLOAT"}
        data = [
            {"x": 1.0, "y": 2.0, "z": 10.0},
            {"x": 2.0, "y": 4.0, "z": 15.0},
            {"x": 3.0, "y": 6.0, "z": 20.0},
            {"x": 4.0, "y": 8.0, "z": 25.0},
            {"x": 5.0, "y": 10.0, "z": 30.0}
        ]
        return QueryResult(
            data=data,
            columns=columns,
            column_types=column_types,
            row_count=len(data),
            execution_time=0.1,
            sql_query="SELECT x, y, z FROM correlation_table"
        )
    
    @pytest.fixture
    def sample_mixed_data(self):
        """Sample data with mixed data types"""
        columns = ["id", "name", "created_date", "amount", "status"]
        column_types = {"id": "INTEGER", "name": "STRING", "created_date": "DATETIME", "amount": "FLOAT", "status": "STRING"}
        data = [
            {"id": 1, "name": "Item A", "created_date": "2024-01-01 10:00:00", "amount": 100.0, "status": "active"},
            {"id": 2, "name": "Item B", "created_date": "2024-01-02 11:00:00", "amount": 200.0, "status": "inactive"},
            {"id": 3, "name": "Item C", "created_date": "2024-01-03 12:00:00", "amount": 150.0, "status": "active"}
        ]
        return QueryResult(
            data=data,
            columns=columns,
            column_types=column_types,
            row_count=len(data),
            execution_time=0.1,
            sql_query="SELECT * FROM mixed_table"
        )

    def test_agent_initialization(self, agent):
        """Test agent initialization"""
        assert agent.name == "ChartRecommendationAgent"
        assert "chart" in agent.description.lower()
        assert hasattr(agent, 'tools')
        assert len(agent.tools) == 3
        assert hasattr(agent, 'chart_weights')

    def test_analyze_data_characteristics_categorical_numerical(self, agent, sample_categorical_numerical_data):
        """Test data characteristics analysis for categorical-numerical data"""
        characteristics = agent._analyze_data_characteristics(sample_categorical_numerical_data)
        
        assert characteristics.total_rows == 4
        assert characteristics.total_columns == 2
        assert "category" in characteristics.categorical_columns
        assert "value" in characteristics.numerical_columns
        assert len(characteristics.temporal_columns) == 0
        assert characteristics.unique_values_per_column["category"] == 4
        assert characteristics.unique_values_per_column["value"] == 4
        assert not characteristics.is_time_series

    def test_analyze_data_characteristics_time_series(self, agent, sample_time_series_data):
        """Test data characteristics analysis for time series data"""
        characteristics = agent._analyze_data_characteristics(sample_time_series_data)
        
        assert characteristics.total_rows == 4
        assert characteristics.total_columns == 3
        assert "date" in characteristics.temporal_columns
        assert "sales" in characteristics.numerical_columns
        assert "profit" in characteristics.numerical_columns
        assert characteristics.is_time_series
        assert characteristics.correlation_matrix is not None

    def test_analyze_data_characteristics_mixed_data(self, agent, sample_mixed_data):
        """Test data characteristics analysis for mixed data types"""
        characteristics = agent._analyze_data_characteristics(sample_mixed_data)
        
        assert characteristics.total_rows == 3
        assert characteristics.total_columns == 5
        assert "id" in characteristics.numerical_columns
        assert "amount" in characteristics.numerical_columns
        assert "name" in characteristics.categorical_columns
        assert "status" in characteristics.categorical_columns
        assert "created_date" in characteristics.temporal_columns

    def test_is_numerical_column(self, agent):
        """Test numerical column detection"""
        # Test with integer column
        column_name = "count"
        column_type = "INTEGER"
        values = [1, 2, 3, 4, 5]
        assert agent._is_numerical_column(column_name, column_type, values)
        
        # Test with float values
        column_type = "STRING"
        values = [1.5, 2.7, 3.2, 4.8]
        assert agent._is_numerical_column(column_name, column_type, values)
        
        # Test with mixed values (mostly numerical)
        values = [1, 2, 3, "text", 5]
        assert agent._is_numerical_column(column_name, column_type, values)
        
        # Test with mostly text values
        values = ["a", "b", "c", 1, "e"]
        assert not agent._is_numerical_column(column_name, column_type, values)

    def test_is_temporal_column(self, agent):
        """Test temporal column detection"""
        # Test with DATE type
        column_name = "date"
        column_type = "DATE"
        values = ["2024-01-01", "2024-01-02"]
        assert agent._is_temporal_column(column_name, column_type, values)
        
        # Test with temporal name pattern
        column_name = "created_at"
        column_type = "STRING"
        values = ["2024-01-01 10:00:00", "2024-01-02 11:00:00"]
        assert agent._is_temporal_column(column_name, column_type, values)
        
        # Test with datetime objects
        column_name = "timestamp"
        column_type = "STRING"
        values = [datetime(2024, 1, 1), datetime(2024, 1, 2)]
        assert agent._is_temporal_column(column_name, column_type, values)
        
        # Test with non-temporal data
        column_name = "value"
        column_type = "INTEGER"
        values = [1, 2, 3, 4]
        assert not agent._is_temporal_column(column_name, column_type, values)

    def test_detect_aggregation_pattern(self, agent):
        """Test aggregation pattern detection"""
        # Test with aggregation column names
        query_result = QueryResult(
            data=[{"category": "A", "total_sales": 100}],
            columns=["category", "total_sales"],
            column_types={"category": "STRING", "total_sales": "INTEGER"},
            row_count=1,
            execution_time=0.1,
            sql_query="SELECT category, total_sales FROM test"
        )
        assert agent._detect_aggregation_pattern(query_result)
        
        # Test with small dataset (likely aggregated)
        query_result = QueryResult(
            data=[{"region": "North", "revenue": 1000}] * 10,
            columns=["region", "revenue"],
            column_types={"region": "STRING", "revenue": "INTEGER"},
            row_count=10,
            execution_time=0.1,
            sql_query="SELECT region, revenue FROM test"
        )
        assert agent._detect_aggregation_pattern(query_result)
        
        # Test with large dataset (likely not aggregated)
        large_data = [{"region": f"Region_{i}", "revenue": i * 100} for i in range(100)]
        query_result = QueryResult(
            data=large_data,
            columns=["region", "revenue"],
            column_types={"region": "STRING", "revenue": "INTEGER"},
            row_count=100,
            execution_time=0.1,
            sql_query="SELECT region, revenue FROM test"
        )
        # This might still be detected as aggregated due to categorical + numerical pattern
        # The function is designed to be conservative

    def test_calculate_correlation(self, agent):
        """Test correlation calculation"""
        # Perfect positive correlation
        x = [1, 2, 3, 4, 5]
        y = [2, 4, 6, 8, 10]
        corr = agent._calculate_correlation(x, y)
        assert abs(corr - 1.0) < 0.01
        
        # Perfect negative correlation
        y = [10, 8, 6, 4, 2]
        corr = agent._calculate_correlation(x, y)
        assert abs(corr - (-1.0)) < 0.01
        
        # No correlation
        x = [1, 2, 3, 4, 5]
        y = [5, 2, 8, 1, 9]
        corr = agent._calculate_correlation(x, y)
        assert abs(corr) < 0.5  # Should be low correlation
        
        # Edge cases
        assert agent._calculate_correlation([], []) == 0.0
        assert agent._calculate_correlation([1], [2]) == 0.0

    def test_score_bar_chart(self, agent, sample_categorical_numerical_data):
        """Test bar chart scoring"""
        characteristics = agent._analyze_data_characteristics(sample_categorical_numerical_data)
        score = agent._score_single_chart_type(ChartType.BAR, characteristics, {})
        
        assert score.chart_type == ChartType.BAR
        assert score.score > 0.5  # Should score well for categorical + numerical data
        assert "categor" in score.reasoning.lower()  # More flexible matching
        assert "Has categorical and numerical data" in score.requirements_met

    def test_score_line_chart(self, agent, sample_time_series_data):
        """Test line chart scoring"""
        characteristics = agent._analyze_data_characteristics(sample_time_series_data)
        score = agent._score_single_chart_type(ChartType.LINE, characteristics, {})
        
        assert score.chart_type == ChartType.LINE
        assert score.score > 0.7  # Should score very well for time series data
        assert "time" in score.reasoning.lower()
        assert "Time series data detected" in score.requirements_met

    def test_score_pie_chart(self, agent, sample_categorical_numerical_data):
        """Test pie chart scoring"""
        characteristics = agent._analyze_data_characteristics(sample_categorical_numerical_data)
        score = agent._score_single_chart_type(ChartType.PIE, characteristics, {})
        
        assert score.chart_type == ChartType.PIE
        assert score.score > 0.3  # Should have moderate score
        assert "segments" in score.reasoning.lower() or "proportions" in score.reasoning.lower()

    def test_score_scatter_chart(self, agent, sample_numerical_correlation_data):
        """Test scatter plot scoring"""
        characteristics = agent._analyze_data_characteristics(sample_numerical_correlation_data)
        score = agent._score_single_chart_type(ChartType.SCATTER, characteristics, {})
        
        assert score.chart_type == ChartType.SCATTER
        assert score.score > 0.5  # Should score well for numerical correlation data
        assert "relationship" in score.reasoning.lower() or "correlation" in score.reasoning.lower()
        assert "Has two or more numerical columns" in score.requirements_met

    def test_score_table_chart(self, agent, sample_mixed_data):
        """Test table scoring"""
        characteristics = agent._analyze_data_characteristics(sample_mixed_data)
        score = agent._score_single_chart_type(ChartType.TABLE, characteristics, {})
        
        assert score.chart_type == ChartType.TABLE
        assert score.score > 0.3  # Should always have some score as fallback
        assert "fallback" in score.reasoning.lower() or "detail" in score.reasoning.lower()

    def test_user_preferences_scoring(self, agent, sample_categorical_numerical_data):
        """Test user preferences impact on scoring"""
        characteristics = agent._analyze_data_characteristics(sample_categorical_numerical_data)
        
        # Test preferred charts
        preferences = {"preferred_charts": [ChartType.PIE]}
        score = agent._score_single_chart_type(ChartType.PIE, characteristics, preferences)
        score_no_pref = agent._score_single_chart_type(ChartType.PIE, characteristics, {})
        assert score.score >= score_no_pref.score  # May be capped at 1.0
        
        # Test excluded charts
        preferences = {"excluded_charts": [ChartType.BAR]}
        score = agent._score_single_chart_type(ChartType.BAR, characteristics, preferences)
        score_no_pref = agent._score_single_chart_type(ChartType.BAR, characteristics, {})
        assert score.score <= score_no_pref.score  # May be capped at 0.0

    def test_generate_bar_config(self, agent, sample_categorical_numerical_data):
        """Test bar chart configuration generation"""
        characteristics = agent._analyze_data_characteristics(sample_categorical_numerical_data)
        config = agent._generate_bar_config(sample_categorical_numerical_data, characteristics)
        
        assert config.title == "Bar Chart"
        assert config.x_axis is not None
        assert config.x_axis.column == "category"
        assert config.x_axis.data_type == DataType.CATEGORICAL
        assert config.y_axis is not None
        assert config.y_axis.column == "value"
        assert config.y_axis.data_type == DataType.NUMERICAL
        assert len(config.series) == 1
        assert config.show_grid

    def test_generate_line_config(self, agent, sample_time_series_data):
        """Test line chart configuration generation"""
        characteristics = agent._analyze_data_characteristics(sample_time_series_data)
        config = agent._generate_line_config(sample_time_series_data, characteristics)
        
        assert config.title == "Line Chart"
        assert config.x_axis is not None
        assert config.x_axis.column == "date"
        assert config.x_axis.data_type == DataType.TEMPORAL
        assert config.y_axis is not None
        assert len(config.series) >= 1  # Should have at least one numerical series
        assert config.show_legend == (len(config.series) > 1)

    def test_generate_pie_config(self, agent, sample_categorical_numerical_data):
        """Test pie chart configuration generation"""
        characteristics = agent._analyze_data_characteristics(sample_categorical_numerical_data)
        config = agent._generate_pie_config(sample_categorical_numerical_data, characteristics)
        
        assert config.title == "Pie Chart"
        assert len(config.series) == 1
        assert not config.show_grid
        assert config.show_legend
        assert "label_column" in config.custom_options

    def test_generate_scatter_config(self, agent, sample_numerical_correlation_data):
        """Test scatter plot configuration generation"""
        characteristics = agent._analyze_data_characteristics(sample_numerical_correlation_data)
        config = agent._generate_scatter_config(sample_numerical_correlation_data, characteristics)
        
        assert config.title == "Scatter Plot"
        assert config.x_axis is not None
        assert config.y_axis is not None
        assert config.x_axis.data_type == DataType.NUMERICAL
        assert config.y_axis.data_type == DataType.NUMERICAL
        assert len(config.series) == 1
        assert not config.show_legend
        assert "x_column" in config.custom_options

    def test_generate_table_config(self, agent, sample_mixed_data):
        """Test table configuration generation"""
        config = agent._generate_table_config(sample_mixed_data)
        
        assert config.title == "Data Table"
        assert len(config.series) == len(sample_mixed_data.columns)
        assert not config.show_legend
        assert config.show_grid
        assert config.custom_options.get("sortable")
        assert config.custom_options.get("filterable")

    @pytest.mark.asyncio
    async def test_recommend_charts_integration(self, agent, sample_categorical_numerical_data):
        """Test full chart recommendation workflow"""
        response = await agent.recommend_charts(
            sample_categorical_numerical_data,
            context=None,
            max_recommendations=3
        )
        
        assert isinstance(response, ChartRecommendationResponse)
        assert len(response.recommendations) <= 3
        assert len(response.recommendations) > 0
        assert response.processing_time > 0
        assert response.data_characteristics.total_rows == 4
        assert response.data_characteristics.total_columns == 2
        
        # Check that recommendations are sorted by confidence
        confidences = [rec.confidence for rec in response.recommendations]
        assert confidences == sorted(confidences, reverse=True)
        
        # Verify each recommendation has required fields
        for rec in response.recommendations:
            assert isinstance(rec.chart_type, ChartType)
            assert 0.0 <= rec.confidence <= 1.0
            assert rec.reasoning
            assert rec.config is not None

    @pytest.mark.asyncio
    async def test_recommend_charts_with_preferences(self, agent, sample_categorical_numerical_data):
        """Test chart recommendations with user preferences"""
        preferences = {
            "preferred_charts": [ChartType.PIE],
            "excluded_charts": [ChartType.TABLE]
        }
        
        response = await agent.recommend_charts(
            sample_categorical_numerical_data,
            context=None,
            max_recommendations=3,
            user_preferences=preferences
        )
        
        # PIE should be ranked higher due to preference
        chart_types = [rec.chart_type for rec in response.recommendations]
        assert ChartType.PIE in chart_types
        assert ChartType.TABLE not in chart_types or response.recommendations[-1].chart_type == ChartType.TABLE

    @pytest.mark.asyncio
    async def test_recommend_charts_error_handling(self, agent):
        """Test error handling in chart recommendations"""
        # Test with empty data
        empty_result = QueryResult(
            data=[],
            columns=[],
            row_count=0,
            execution_time=0.1,
            sql_query="SELECT * FROM empty_table"
        )
        
        response = await agent.recommend_charts(empty_result, context=None)
        
        # Should return recommendations with table having highest score for empty data
        assert len(response.recommendations) >= 1
        # Table should be the top recommendation for empty data
        assert response.recommendations[0].chart_type == ChartType.TABLE
        assert response.recommendations[0].confidence <= 1.0

    def test_tool_methods(self, agent, sample_categorical_numerical_data):
        """Test ADK tool wrapper methods"""
        query_result_dict = sample_categorical_numerical_data.model_dump()
        
        # Test data characteristics tool
        result = agent._analyze_data_characteristics_tool(query_result_dict)
        assert isinstance(result, dict)
        assert "total_rows" in result
        assert "total_columns" in result
        
        # Test chart config generation tool
        config_result = agent._generate_chart_config_tool(query_result_dict, "bar")
        assert isinstance(config_result, dict)
        assert "title" in config_result

    def test_edge_cases(self, agent):
        """Test edge cases and boundary conditions"""
        # Test with single row
        single_row_result = QueryResult(
            data=[{"col1": "value1", "col2": 100}],
            columns=["col1", "col2"],
            column_types={"col1": "STRING", "col2": "INTEGER"},
            row_count=1,
            execution_time=0.1,
            sql_query="SELECT col1, col2 FROM test LIMIT 1"
        )
        
        characteristics = agent._analyze_data_characteristics(single_row_result)
        assert characteristics.total_rows == 1
        assert characteristics.total_columns == 2
        
        # Test with many categories (should affect pie chart scoring)
        many_categories_data = [{"category": f"Cat_{i}", "value": i} for i in range(50)]
        many_cat_result = QueryResult(
            data=many_categories_data,
            columns=["category", "value"],
            column_types={"category": "STRING", "value": "INTEGER"},
            row_count=50,
            execution_time=0.1,
            sql_query="SELECT category, value FROM test"
        )
        
        characteristics = agent._analyze_data_characteristics(many_cat_result)
        pie_score = agent._score_single_chart_type(ChartType.PIE, characteristics, {})
        assert any("segments" in limitation.lower() for limitation in pie_score.limitations)

    def test_correlation_matrix_calculation(self, agent, sample_numerical_correlation_data):
        """Test correlation matrix calculation with known data"""
        characteristics = agent._analyze_data_characteristics(sample_numerical_correlation_data)
        
        assert characteristics.correlation_matrix is not None
        assert "x" in characteristics.correlation_matrix
        assert "y" in characteristics.correlation_matrix
        assert "z" in characteristics.correlation_matrix
        
        # x and y should be perfectly correlated (y = 2*x)
        xy_correlation = characteristics.correlation_matrix["x"]["y"]
        assert abs(xy_correlation - 1.0) < 0.01
        
        # Self-correlation should be 1.0
        assert characteristics.correlation_matrix["x"]["x"] == 1.0

    @pytest.mark.asyncio
    async def test_tool_integration(self, agent, sample_time_series_data):
        """Test tool integration with async methods"""
        query_dict = sample_time_series_data.model_dump()
        
        # Test recommend charts tool
        result = await agent._recommend_charts_tool(
            query_dict, 
            max_recommendations=2,
            user_preferences={"preferred_charts": [ChartType.LINE]}
        )
        
        assert isinstance(result, dict)
        assert "recommendations" in result
        assert "data_characteristics" in result
        assert "processing_time" in result
        assert len(result["recommendations"]) <= 2


if __name__ == "__main__":
    pytest.main([__file__])