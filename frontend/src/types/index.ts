// Core data types for the application
export interface NLQuery {
  text: string;
  user_id: string;
  timestamp: Date;
  context?: Record<string, any>;
}

export interface QueryResult {
  data: Record<string, any>[];
  columns: ColumnInfo[];
  row_count: number;
  execution_time: number;
  sql_query: string;
}

export interface SQLQuery {
  sql: string;
  explanation: string;
  confidence: number;
  tables_used: string[];
}

export interface SQLValidationResult {
  isValid: boolean;
  errors: string[];
  warnings: string[];
}

export interface ColumnInfo {
  name: string;
  type: string;
  description?: string;
}

export interface ChartRecommendation {
  chart_type: 'bar' | 'line' | 'pie' | 'scatter' | 'table' | 'metric';
  confidence: number;
  reasoning: string;
  config: Record<string, any>;
}

export interface AgentStep {
  step_id: string;
  agent_name: string;
  agent_type: 'root_nl2sql' | 'nl_understanding' | 'sql_generation' | 'query_execution' | 'chart_recommendation' | 'trace_collection';
  step_type: 'input_processing' | 'intent_extraction' | 'sql_generation' | 'sql_validation' | 'query_execution' | 'result_processing' | 'chart_analysis' | 'chart_recommendation' | 'error_handling' | 'orchestration';
  status: 'pending' | 'running' | 'completed' | 'failed' | 'skipped' | 'cancelled';
  start_time: string;
  end_time?: string;
  execution_time?: number;
  input_data: Record<string, any>;
  output_data: Record<string, any>;
  reasoning: string;
  confidence?: number;
  error_message?: string;
  metadata: Record<string, any>;
  parent_step_id?: string;
}

export interface AgentTrace {
  trace_id: string;
  query_id: string;
  user_id: string;
  session_id?: string;
  start_time: string;
  end_time?: string;
  total_execution_time?: number;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'skipped' | 'cancelled';
  steps: AgentStep[];
  root_agent: string;
  query_text: string;
  final_result?: Record<string, any>;
  error_summary?: string;
  performance_metrics: Record<string, any>;
}

export interface QueryResponse {
  query_id: string;
  status: 'success' | 'error' | 'processing';
  result?: QueryResult;
  chart_recommendations: ChartRecommendation[];
  trace: AgentStep[];
  error_message?: string;
}

export interface BigQueryConfig {
  project_id: string;
  datasets: DatasetConfig[];
  credentials_path: string;
  location: string;
}

export interface DatasetConfig {
  dataset_id: string;
  tables: TableConfig[];
  description: string;
}

export interface TableConfig {
  table_id: string;
  description: string;
  columns: ColumnInfo[];
  sample_queries: string[];
}

export interface AppState {
  currentQuery: string;
  queryHistory: NLQuery[];
  currentResult?: QueryResult;
  chartRecommendations: ChartRecommendation[];
  currentTrace: AgentStep[];
  config?: BigQueryConfig;
  isLoading: boolean;
  error?: string;
}