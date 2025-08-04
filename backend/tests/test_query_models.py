"""
Unit tests for query data models
"""
import pytest
from datetime import datetime
from pydantic import ValidationError

from models.query_models import (
    QueryIntentType, FilterOperator, QueryFilter, QueryAggregation,
    NLQuery, QueryIntent, SQLQuery, QueryExecutionStatus, QueryResult,
    QueryValidationResult
)


class TestQueryFilter:
    """Test QueryFilter model"""
    
    def test_valid_filter_creation(self):
        """Test creating valid filter"""
        filter_obj = QueryFilter(
            column="age",
            operator=FilterOperator.GREATER_THAN,
            value=25
        )
        assert filter_obj.column == "age"
        assert filter_obj.operator == FilterOperator.GREATER_THAN
        assert filter_obj.value == 25
    
    def test_null_operators_validation(self):
        """Test that NULL operators don't accept values"""
        # Should work without value
        filter_obj = QueryFilter(
            column="name",
            operator=FilterOperator.IS_NULL
        )
        assert filter_obj.value is None
        
        # Should fail with value
        with pytest.raises(ValidationError, match="should not have a value"):
            QueryFilter(
                column="name",
                operator=FilterOperator.IS_NULL,
                value="something"
            )
    
    def test_in_operator_validation(self):
        """Test IN operator requires list value"""
        # Should work with list
        filter_obj = QueryFilter(
            column="status",
            operator=FilterOperator.IN,
            value=["active", "pending"]
        )
        assert filter_obj.value == ["active", "pending"]
        
        # Should fail with non-list
        with pytest.raises(ValidationError, match="requires a list value"):
            QueryFilter(
                column="status",
                operator=FilterOperator.IN,
                value="active"
            )
    
    def test_between_operator_validation(self):
        """Test BETWEEN operator requires exactly 2 values"""
        # Should work with 2 values
        filter_obj = QueryFilter(
            column="price",
            operator=FilterOperator.BETWEEN,
            value=[10, 100]
        )
        assert filter_obj.value == [10, 100]
        
        # Should fail with wrong number of values
        with pytest.raises(ValidationError, match="requires exactly 2 values"):
            QueryFilter(
                column="price",
                operator=FilterOperator.BETWEEN,
                value=[10]
            )


class TestQueryAggregation:
    """Test QueryAggregation model"""
    
    def test_valid_aggregation_creation(self):
        """Test creating valid aggregation"""
        agg = QueryAggregation(
            function="SUM",
            column="revenue",
            alias="total_revenue"
        )
        assert agg.function == "SUM"
        assert agg.column == "revenue"
        assert agg.alias == "total_revenue"
    
    def test_function_validation(self):
        """Test aggregation function validation"""
        # Valid function should work
        agg = QueryAggregation(function="count", column="id")
        assert agg.function == "COUNT"  # Should be uppercase
        
        # Invalid function should fail
        with pytest.raises(ValidationError, match="Function must be one of"):
            QueryAggregation(function="INVALID", column="id")
    
    def test_count_without_column(self):
        """Test COUNT(*) without column"""
        agg = QueryAggregation(function="COUNT")
        assert agg.function == "COUNT"
        assert agg.column is None


class TestNLQuery:
    """Test NLQuery model"""
    
    def test_valid_query_creation(self):
        """Test creating valid NL query"""
        query = NLQuery(
            text="Show me sales by region",
            user_id="user123"
        )
        assert query.text == "Show me sales by region"
        assert query.user_id == "user123"
        assert isinstance(query.timestamp, datetime)
        assert query.context == {}
    
    def test_empty_text_validation(self):
        """Test that empty text is rejected"""
        with pytest.raises(ValidationError, match="String should have at least 1 character"):
            NLQuery(text="", user_id="user123")
        
        with pytest.raises(ValidationError, match="Query text cannot be empty"):
            NLQuery(text="   ", user_id="user123")
    
    def test_empty_user_id_validation(self):
        """Test that empty user ID is rejected"""
        with pytest.raises(ValidationError, match="User ID cannot be empty"):
            NLQuery(text="test query", user_id="")
    
    def test_text_trimming(self):
        """Test that text is trimmed"""
        query = NLQuery(text="  test query  ", user_id="user123")
        assert query.text == "test query"


class TestQueryIntent:
    """Test QueryIntent model"""
    
    def test_valid_intent_creation(self):
        """Test creating valid query intent"""
        intent = QueryIntent(
            intent_type=QueryIntentType.AGGREGATION,
            entities=["sales", "region"],
            tables=["sales_data"],
            columns=["revenue", "region"],
            confidence=0.85
        )
        assert intent.intent_type == QueryIntentType.AGGREGATION
        assert intent.entities == ["sales", "region"]
        assert intent.confidence == 0.85
    
    def test_confidence_validation(self):
        """Test confidence score validation"""
        # Valid confidence
        intent = QueryIntent(
            intent_type=QueryIntentType.FILTER,
            confidence=0.5
        )
        assert intent.confidence == 0.5
        
        # Invalid confidence (too low)
        with pytest.raises(ValidationError):
            QueryIntent(
                intent_type=QueryIntentType.FILTER,
                confidence=-0.1
            )
        
        # Invalid confidence (too high)
        with pytest.raises(ValidationError):
            QueryIntent(
                intent_type=QueryIntentType.FILTER,
                confidence=1.1
            )
    
    def test_limit_validation(self):
        """Test limit validation"""
        # Valid limit
        intent = QueryIntent(
            intent_type=QueryIntentType.FILTER,
            confidence=0.8,
            limit=100
        )
        assert intent.limit == 100
        
        # Invalid limit
        with pytest.raises(ValidationError, match="Limit must be positive"):
            QueryIntent(
                intent_type=QueryIntentType.FILTER,
                confidence=0.8,
                limit=0
            )


class TestSQLQuery:
    """Test SQLQuery model"""
    
    def test_valid_sql_creation(self):
        """Test creating valid SQL query"""
        sql = SQLQuery(
            sql="SELECT * FROM users WHERE age > 25",
            explanation="Get all users older than 25",
            confidence=0.9,
            query_type=QueryIntentType.FILTER
        )
        assert sql.sql == "SELECT * FROM users WHERE age > 25"
        assert sql.explanation == "Get all users older than 25"
        assert sql.confidence == 0.9
    
    def test_empty_sql_validation(self):
        """Test that empty SQL is rejected"""
        with pytest.raises(ValidationError, match="String should have at least 1 character"):
            SQLQuery(
                sql="",
                explanation="test",
                confidence=0.8,
                query_type=QueryIntentType.FILTER
            )
    
    def test_sql_start_validation(self):
        """Test SQL must start with valid keywords"""
        # Valid SQL
        valid_sqls = [
            "SELECT * FROM table",
            "WITH cte AS (SELECT * FROM table) SELECT * FROM cte",
            "CREATE TABLE test AS SELECT * FROM table"
        ]
        
        for sql_text in valid_sqls:
            sql = SQLQuery(
                sql=sql_text,
                explanation="test",
                confidence=0.8,
                query_type=QueryIntentType.FILTER
            )
            assert sql.sql == sql_text
        
        # Invalid SQL
        with pytest.raises(ValidationError, match="SQL query must start with"):
            SQLQuery(
                sql="UPDATE table SET col = 1",
                explanation="test",
                confidence=0.8,
                query_type=QueryIntentType.FILTER
            )
    
    def test_sql_trimming(self):
        """Test that SQL is trimmed"""
        sql = SQLQuery(
            sql="  SELECT * FROM table  ",
            explanation="test",
            confidence=0.8,
            query_type=QueryIntentType.FILTER
        )
        assert sql.sql == "SELECT * FROM table"


class TestQueryResult:
    """Test QueryResult model"""
    
    def test_valid_result_creation(self):
        """Test creating valid query result"""
        result = QueryResult(
            data=[{"name": "John", "age": 30}],
            columns=["name", "age"],
            column_types={"name": "STRING", "age": "INTEGER"},
            row_count=1,
            execution_time=0.5,
            sql_query="SELECT name, age FROM users"
        )
        assert len(result.data) == 1
        assert result.columns == ["name", "age"]
        assert result.row_count == 1
        assert result.execution_time == 0.5
    
    def test_data_row_count_consistency(self):
        """Test that data length matches row_count"""
        # Should work when consistent
        result = QueryResult(
            data=[{"id": 1}, {"id": 2}],
            columns=["id"],
            column_types={"id": "INTEGER"},
            row_count=2,
            execution_time=0.1,
            sql_query="SELECT id FROM table"
        )
        assert len(result.data) == result.row_count
        
        # Should fail when inconsistent
        with pytest.raises(ValidationError, match="Data length must match row_count"):
            QueryResult(
                data=[{"id": 1}],
                columns=["id"],
                column_types={"id": "INTEGER"},
                row_count=2,
                execution_time=0.1,
                sql_query="SELECT id FROM table"
            )
    
    def test_column_types_consistency(self):
        """Test that column_types keys match columns"""
        # Should work when consistent
        result = QueryResult(
            data=[],
            columns=["name", "age"],
            column_types={"name": "STRING", "age": "INTEGER"},
            row_count=0,
            execution_time=0.1,
            sql_query="SELECT name, age FROM table"
        )
        assert set(result.column_types.keys()) == set(result.columns)
        
        # Should fail when inconsistent
        with pytest.raises(ValidationError, match="Column types keys must match columns list"):
            QueryResult(
                data=[],
                columns=["name", "age"],
                column_types={"name": "STRING"},  # Missing age
                row_count=0,
                execution_time=0.1,
                sql_query="SELECT name, age FROM table"
            )
    
    def test_negative_values_validation(self):
        """Test that negative values are rejected where appropriate"""
        # Negative row_count should fail
        with pytest.raises(ValidationError):
            QueryResult(
                data=[],
                columns=[],
                column_types={},
                row_count=-1,
                execution_time=0.1,
                sql_query="SELECT 1"
            )
        
        # Negative execution_time should fail
        with pytest.raises(ValidationError):
            QueryResult(
                data=[],
                columns=[],
                column_types={},
                row_count=0,
                execution_time=-0.1,
                sql_query="SELECT 1"
            )


class TestQueryValidationResult:
    """Test QueryValidationResult model"""
    
    def test_valid_validation_result(self):
        """Test creating valid validation result"""
        result = QueryValidationResult(
            is_valid=True,
            errors=[],
            warnings=["Query might be slow"],
            suggestions=["Consider adding an index"]
        )
        assert result.is_valid is True
        assert result.errors == []
        assert len(result.warnings) == 1
    
    def test_invalid_query_must_have_errors(self):
        """Test that invalid queries must have errors"""
        # Should work with errors
        result = QueryValidationResult(
            is_valid=False,
            errors=["Syntax error"],
            warnings=[],
            suggestions=[]
        )
        assert result.is_valid is False
        assert len(result.errors) == 1
        
        # Should fail without errors
        with pytest.raises(ValidationError, match="Invalid queries must have at least one error"):
            QueryValidationResult(
                is_valid=False,
                errors=[],
                warnings=[],
                suggestions=[]
            )