"""
Unit tests for Trace Collection Agent
"""
import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any

from agents.trace_collection_agent import (
    TraceCollectionAgent, InMemoryTraceStorage, TraceStorageInterface
)
from models.trace_models import (
    AgentTrace, AgentStep, AgentType, StepType, StepStatus,
    TraceQuery, TraceStatistics, TraceExportOptions
)


class TestInMemoryTraceStorage:
    """Test InMemoryTraceStorage implementation"""
    
    @pytest.fixture
    def storage(self):
        """Create storage instance for testing"""
        return InMemoryTraceStorage()
    
    @pytest.fixture
    def sample_trace(self):
        """Create sample trace for testing"""
        return AgentTrace(
            query_id="test-query-123",
            user_id="test-user",
            query_text="Show me sales by region"
        )
    
    @pytest.fixture
    def sample_step(self):
        """Create sample step for testing"""
        return AgentStep(
            agent_name="Test Agent",
            agent_type=AgentType.NL_UNDERSTANDING,
            step_type=StepType.INTENT_EXTRACTION,
            input_data={"query": "test query"},
            reasoning="Test reasoning"
        )
    
    @pytest.mark.asyncio
    async def test_store_and_retrieve_trace(self, storage, sample_trace):
        """Test storing and retrieving a trace"""
        # Store trace
        success = await storage.store_trace(sample_trace)
        assert success is True
        
        # Retrieve trace
        retrieved = await storage.get_trace(sample_trace.trace_id)
        assert retrieved is not None
        assert retrieved.trace_id == sample_trace.trace_id
        assert retrieved.query_id == sample_trace.query_id
        assert retrieved.user_id == sample_trace.user_id
    
    @pytest.mark.asyncio
    async def test_store_step(self, storage, sample_trace, sample_step):
        """Test storing a step"""
        # First store the trace
        await storage.store_trace(sample_trace)
        
        # Store step
        success = await storage.store_step(sample_trace.trace_id, sample_step)
        assert success is True
        
        # Verify step was added
        retrieved = await storage.get_trace(sample_trace.trace_id)
        assert len(retrieved.steps) == 1
        assert retrieved.steps[0].step_id == sample_step.step_id
    
    @pytest.mark.asyncio
    async def test_store_step_nonexistent_trace(self, storage, sample_step):
        """Test storing step for nonexistent trace"""
        success = await storage.store_step("nonexistent-trace", sample_step)
        assert success is False
    
    @pytest.mark.asyncio
    async def test_query_traces_basic(self, storage):
        """Test basic trace querying"""
        # Create multiple traces
        traces = []
        for i in range(3):
            trace = AgentTrace(
                query_id=f"query-{i}",
                user_id=f"user-{i}",
                query_text=f"Query {i}"
            )
            traces.append(trace)
            await storage.store_trace(trace)
        
        # Query all traces
        query = TraceQuery(limit=10)
        results = await storage.query_traces(query)
        assert len(results) == 3
    
    @pytest.mark.asyncio
    async def test_query_traces_with_filters(self, storage):
        """Test trace querying with filters"""
        # Create traces with different users
        trace1 = AgentTrace(query_id="q1", user_id="user1", query_text="Query 1")
        trace2 = AgentTrace(query_id="q2", user_id="user2", query_text="Query 2")
        trace3 = AgentTrace(query_id="q3", user_id="user1", query_text="Query 3")
        
        await storage.store_trace(trace1)
        await storage.store_trace(trace2)
        await storage.store_trace(trace3)
        
        # Query by user
        query = TraceQuery(user_id="user1", limit=10)
        results = await storage.query_traces(query)
        assert len(results) == 2
        assert all(t.user_id == "user1" for t in results)
    
    @pytest.mark.asyncio
    async def test_query_traces_pagination(self, storage):
        """Test trace querying with pagination"""
        # Create multiple traces
        for i in range(5):
            trace = AgentTrace(
                query_id=f"query-{i}",
                user_id="test-user",
                query_text=f"Query {i}"
            )
            await storage.store_trace(trace)
        
        # Query with pagination
        query = TraceQuery(limit=2, offset=1)
        results = await storage.query_traces(query)
        assert len(results) == 2
    
    @pytest.mark.asyncio
    async def test_get_statistics(self, storage):
        """Test getting trace statistics"""
        # Create traces with different statuses
        now = datetime.utcnow()
        
        # Successful trace
        trace1 = AgentTrace(query_id="q1", user_id="user1", query_text="Query 1")
        trace1.mark_completed({"result": "success"})
        await storage.store_trace(trace1)
        
        # Failed trace
        trace2 = AgentTrace(query_id="q2", user_id="user1", query_text="Query 2")
        trace2.mark_failed("Test error")
        await storage.store_trace(trace2)
        
        # Get statistics
        start_date = now - timedelta(hours=1)
        end_date = now + timedelta(hours=1)
        stats = await storage.get_statistics(start_date, end_date)
        
        assert stats.total_traces == 2
        assert stats.successful_traces == 1
        assert stats.failed_traces == 1
        assert stats.success_rate == 50.0


class TestTraceCollectionAgent:
    """Test TraceCollectionAgent class"""
    
    @pytest.fixture
    def mock_storage(self):
        """Create mock storage for testing"""
        storage = Mock(spec=TraceStorageInterface)
        storage.store_trace = AsyncMock(return_value=True)
        storage.store_step = AsyncMock(return_value=True)
        storage.get_trace = AsyncMock(return_value=None)
        storage.query_traces = AsyncMock(return_value=[])
        storage.get_statistics = AsyncMock()
        return storage
    
    @pytest.fixture
    def agent(self, mock_storage):
        """Create agent instance for testing"""
        return TraceCollectionAgent(storage=mock_storage)
    
    @pytest.fixture
    def real_agent(self):
        """Create agent with real in-memory storage"""
        return TraceCollectionAgent()
    
    @pytest.mark.asyncio
    async def test_start_trace(self, agent, mock_storage):
        """Test starting a new trace"""
        trace = await agent.start_trace(
            query_id="test-query",
            user_id="test-user",
            query_text="Test query"
        )
        
        assert trace.query_id == "test-query"
        assert trace.user_id == "test-user"
        assert trace.query_text == "Test query"
        assert trace.status == StepStatus.PENDING
        
        # Verify storage was called
        mock_storage.store_trace.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_add_step(self, agent, mock_storage):
        """Test adding a step to a trace"""
        # First start a trace
        trace = await agent.start_trace(
            query_id="test-query",
            user_id="test-user",
            query_text="Test query"
        )
        
        # Add a step
        step = await agent.add_step(
            trace_id=trace.trace_id,
            agent_name="Test Agent",
            agent_type=AgentType.NL_UNDERSTANDING,
            step_type=StepType.INTENT_EXTRACTION,
            input_data={"query": "test"},
            reasoning="Test reasoning"
        )
        
        assert step.agent_name == "Test Agent"
        assert step.agent_type == AgentType.NL_UNDERSTANDING
        assert step.step_type == StepType.INTENT_EXTRACTION
        assert step.status == StepStatus.RUNNING
        
        # Verify storage was called (store_trace is called instead of store_step for active traces)
        mock_storage.store_trace.assert_called()
    
    @pytest.mark.asyncio
    async def test_complete_step(self, real_agent):
        """Test completing a step"""
        # Start trace and add step
        trace = await real_agent.start_trace(
            query_id="test-query",
            user_id="test-user",
            query_text="Test query"
        )
        
        step = await real_agent.add_step(
            trace_id=trace.trace_id,
            agent_name="Test Agent",
            agent_type=AgentType.NL_UNDERSTANDING,
            step_type=StepType.INTENT_EXTRACTION,
            input_data={"query": "test"},
            reasoning="Test reasoning"
        )
        
        # Complete the step
        success = await real_agent.complete_step(
            trace_id=trace.trace_id,
            step_id=step.step_id,
            output_data={"result": "success"},
            reasoning="Completed successfully"
        )
        
        assert success is True
        
        # Verify step status
        updated_trace = await real_agent.get_trace(trace.trace_id)
        updated_step = next(s for s in updated_trace.steps if s.step_id == step.step_id)
        assert updated_step.status == StepStatus.COMPLETED
        assert updated_step.output_data["result"] == "success"
    
    @pytest.mark.asyncio
    async def test_fail_step(self, real_agent):
        """Test failing a step"""
        # Start trace and add step
        trace = await real_agent.start_trace(
            query_id="test-query",
            user_id="test-user",
            query_text="Test query"
        )
        
        step = await real_agent.add_step(
            trace_id=trace.trace_id,
            agent_name="Test Agent",
            agent_type=AgentType.NL_UNDERSTANDING,
            step_type=StepType.INTENT_EXTRACTION,
            input_data={"query": "test"},
            reasoning="Test reasoning"
        )
        
        # Fail the step
        success = await real_agent.fail_step(
            trace_id=trace.trace_id,
            step_id=step.step_id,
            error_message="Test error",
            reasoning="Failed for testing"
        )
        
        assert success is True
        
        # Verify step status
        updated_trace = await real_agent.get_trace(trace.trace_id)
        updated_step = next(s for s in updated_trace.steps if s.step_id == step.step_id)
        assert updated_step.status == StepStatus.FAILED
        assert updated_step.error_message == "Test error"
    
    @pytest.mark.asyncio
    async def test_complete_trace(self, real_agent):
        """Test completing a trace"""
        # Start trace
        trace = await real_agent.start_trace(
            query_id="test-query",
            user_id="test-user",
            query_text="Test query"
        )
        
        # Complete the trace
        success = await real_agent.complete_trace(
            trace_id=trace.trace_id,
            final_result={"data": "test result"}
        )
        
        assert success is True
        
        # Verify trace is no longer in active traces
        assert trace.trace_id not in real_agent.active_traces
        
        # Verify trace can still be retrieved from storage
        completed_trace = await real_agent.get_trace(trace.trace_id)
        assert completed_trace.status == StepStatus.COMPLETED
        assert completed_trace.final_result["data"] == "test result"
    
    @pytest.mark.asyncio
    async def test_fail_trace(self, real_agent):
        """Test failing a trace"""
        # Start trace
        trace = await real_agent.start_trace(
            query_id="test-query",
            user_id="test-user",
            query_text="Test query"
        )
        
        # Fail the trace
        success = await real_agent.fail_trace(
            trace_id=trace.trace_id,
            error_summary="Test failure"
        )
        
        assert success is True
        
        # Verify trace is no longer in active traces
        assert trace.trace_id not in real_agent.active_traces
        
        # Verify trace status
        failed_trace = await real_agent.get_trace(trace.trace_id)
        assert failed_trace.status == StepStatus.FAILED
        assert failed_trace.error_summary == "Test failure"
    
    @pytest.mark.asyncio
    async def test_query_traces(self, agent, mock_storage):
        """Test querying traces"""
        query = TraceQuery(user_id="test-user", limit=10)
        await agent.query_traces(query)
        
        mock_storage.query_traces.assert_called_once_with(query)
    
    @pytest.mark.asyncio
    async def test_get_statistics(self, agent, mock_storage):
        """Test getting statistics"""
        start_date = datetime.utcnow() - timedelta(days=7)
        end_date = datetime.utcnow()
        
        await agent.get_statistics(start_date, end_date)
        
        mock_storage.get_statistics.assert_called_once_with(start_date, end_date)
    
    @pytest.mark.asyncio
    async def test_export_traces_json(self, real_agent):
        """Test exporting traces as JSON"""
        # Create a trace with some data
        trace = await real_agent.start_trace(
            query_id="test-query",
            user_id="test-user",
            query_text="Test query"
        )
        await real_agent.complete_trace(trace.trace_id, {"result": "test"})
        
        # Export as JSON
        query = TraceQuery(limit=10)
        options = TraceExportOptions(format="json")
        result = await real_agent.export_traces(query, options)
        
        assert result["format"] == "json"
        assert result["count"] == 1
        assert len(result["data"]) == 1
        assert result["data"][0]["query_id"] == "test-query"
    
    @pytest.mark.asyncio
    async def test_export_traces_csv(self, real_agent):
        """Test exporting traces as CSV"""
        # Create a trace
        trace = await real_agent.start_trace(
            query_id="test-query",
            user_id="test-user",
            query_text="Test query"
        )
        await real_agent.complete_trace(trace.trace_id, {"result": "test"})
        
        # Export as CSV
        query = TraceQuery(limit=10)
        options = TraceExportOptions(format="csv")
        result = await real_agent.export_traces(query, options)
        
        assert result["format"] == "csv"
        assert result["count"] == 1
        assert "trace_id,query_id,user_id" in result["data"]
        assert "test-query" in result["data"]
    
    def test_format_trace_for_visualization(self, real_agent):
        """Test formatting trace for visualization"""
        # Create a trace with steps
        trace = AgentTrace(
            query_id="test-query",
            user_id="test-user",
            query_text="Test query"
        )
        
        step = AgentStep(
            agent_name="Test Agent",
            agent_type=AgentType.NL_UNDERSTANDING,
            step_type=StepType.INTENT_EXTRACTION,
            input_data={"query": "test"},
            reasoning="Test reasoning"
        )
        step.mark_completed({"result": "success"})
        trace.add_step(step)
        
        # Format for visualization
        formatted = real_agent.format_trace_for_visualization(trace)
        
        assert formatted["trace_id"] == trace.trace_id
        assert formatted["query_text"] == "Test query"
        assert len(formatted["timeline"]) == 1
        assert len(formatted["agent_flow"]) == 1
        assert formatted["timeline"][0]["agent_name"] == "Test Agent"
        assert formatted["agent_flow"][0]["agent_type"] == "nl_understanding"
    
    @pytest.mark.asyncio
    async def test_tool_methods(self, real_agent):
        """Test ADK tool wrapper methods"""
        # Test start trace tool
        result = await real_agent._start_trace_tool(
            query_id="test-query",
            user_id="test-user",
            query_text="Test query"
        )
        assert result["status"] == "started"
        trace_id = result["trace_id"]
        
        # Test add step tool
        result = await real_agent._add_step_tool(
            trace_id=trace_id,
            agent_name="Test Agent",
            agent_type="nl_understanding",
            step_type="intent_extraction",
            input_data={"query": "test"},
            reasoning="Test reasoning"
        )
        assert result["status"] == "added"
        
        # Test get trace tool
        result = await real_agent._get_trace_tool(trace_id)
        assert "trace_id" in result
        assert result["query_text"] == "Test query"
        
        # Test complete trace tool
        result = await real_agent._complete_trace_tool(
            trace_id=trace_id,
            final_result={"result": "success"}
        )
        assert result["status"] == "completed"
        
        # Test query traces tool
        result = await real_agent._query_traces_tool(user_id="test-user", limit=5)
        assert "traces" in result
        assert "count" in result
        
        # Test statistics tool
        result = await real_agent._get_statistics_tool(days_back=7)
        assert "total_traces" in result
        assert "success_rate" in result
        
        # Test export tool
        result = await real_agent._export_traces_tool(format="json", limit=10)
        assert result["format"] == "json"


class TestTraceCollectionIntegration:
    """Integration tests for trace collection"""
    
    @pytest.mark.asyncio
    async def test_full_trace_lifecycle(self):
        """Test complete trace lifecycle"""
        agent = TraceCollectionAgent()
        
        # Start trace
        trace = await agent.start_trace(
            query_id="integration-test",
            user_id="test-user",
            query_text="Show me sales data"
        )
        
        # Add multiple steps
        step1 = await agent.add_step(
            trace_id=trace.trace_id,
            agent_name="NL Understanding Agent",
            agent_type=AgentType.NL_UNDERSTANDING,
            step_type=StepType.INTENT_EXTRACTION,
            input_data={"query": "Show me sales data"},
            reasoning="Extracting intent from natural language"
        )
        
        step2 = await agent.add_step(
            trace_id=trace.trace_id,
            agent_name="SQL Generation Agent",
            agent_type=AgentType.SQL_GENERATION,
            step_type=StepType.SQL_GENERATION,
            input_data={"intent": "aggregation"},
            reasoning="Generating SQL from intent"
        )
        
        # Complete steps
        await agent.complete_step(
            trace_id=trace.trace_id,
            step_id=step1.step_id,
            output_data={"intent": "aggregation", "entities": ["sales"]},
            reasoning="Successfully extracted intent"
        )
        
        await agent.complete_step(
            trace_id=trace.trace_id,
            step_id=step2.step_id,
            output_data={"sql": "SELECT SUM(amount) FROM sales"},
            reasoning="Generated SQL query"
        )
        
        # Complete trace
        await agent.complete_trace(
            trace_id=trace.trace_id,
            final_result={"data": [{"sum": 1000}], "row_count": 1}
        )
        
        # Verify final trace
        final_trace = await agent.get_trace(trace.trace_id)
        assert final_trace.status == StepStatus.COMPLETED
        assert len(final_trace.steps) == 2
        assert all(s.status == StepStatus.COMPLETED for s in final_trace.steps)
        assert final_trace.final_result["data"][0]["sum"] == 1000
        
        # Verify performance metrics were calculated
        assert final_trace.performance_metrics["total_steps"] == 2
        assert final_trace.performance_metrics["successful_steps"] == 2
        assert final_trace.performance_metrics["failed_steps"] == 0
    
    @pytest.mark.asyncio
    async def test_concurrent_traces(self):
        """Test handling multiple concurrent traces"""
        agent = TraceCollectionAgent()
        
        # Start multiple traces concurrently
        traces = await asyncio.gather(*[
            agent.start_trace(
                query_id=f"query-{i}",
                user_id=f"user-{i}",
                query_text=f"Query {i}"
            )
            for i in range(5)
        ])
        
        # Add steps to each trace concurrently
        steps = await asyncio.gather(*[
            agent.add_step(
                trace_id=trace.trace_id,
                agent_name="Test Agent",
                agent_type=AgentType.NL_UNDERSTANDING,
                step_type=StepType.INTENT_EXTRACTION,
                input_data={"query": f"Query {i}"},
                reasoning=f"Processing query {i}"
            )
            for i, trace in enumerate(traces)
        ])
        
        # Complete all traces
        await asyncio.gather(*[
            agent.complete_trace(trace.trace_id, {"result": f"Result {i}"})
            for i, trace in enumerate(traces)
        ])
        
        # Verify all traces were processed correctly
        query = TraceQuery(limit=10)
        all_traces = await agent.query_traces(query)
        assert len(all_traces) == 5
        assert all(t.status == StepStatus.COMPLETED for t in all_traces)
    
    @pytest.mark.asyncio
    async def test_error_handling_in_trace(self):
        """Test error handling during trace execution"""
        agent = TraceCollectionAgent()
        
        # Start trace
        trace = await agent.start_trace(
            query_id="error-test",
            user_id="test-user",
            query_text="Invalid query"
        )
        
        # Add step that will fail
        step = await agent.add_step(
            trace_id=trace.trace_id,
            agent_name="SQL Generation Agent",
            agent_type=AgentType.SQL_GENERATION,
            step_type=StepType.SQL_GENERATION,
            input_data={"invalid": "data"},
            reasoning="Attempting to generate SQL"
        )
        
        # Fail the step
        await agent.fail_step(
            trace_id=trace.trace_id,
            step_id=step.step_id,
            error_message="Invalid input data",
            reasoning="Could not parse input"
        )
        
        # Fail the entire trace
        await agent.fail_trace(
            trace_id=trace.trace_id,
            error_summary="SQL generation failed due to invalid input"
        )
        
        # Verify error handling
        final_trace = await agent.get_trace(trace.trace_id)
        assert final_trace.status == StepStatus.FAILED
        assert final_trace.error_summary == "SQL generation failed due to invalid input"
        assert len(final_trace.get_failed_steps()) == 1
        assert final_trace.steps[0].error_message == "Invalid input data"


if __name__ == "__main__":
    pytest.main([__file__])