import React, { createContext, useContext, useReducer, ReactNode } from 'react';
import { AppState, NLQuery, QueryResult, ChartRecommendation, AgentStep, BigQueryConfig } from '../types';

// Action types
type AppAction =
  | { type: 'SET_CURRENT_QUERY'; payload: string }
  | { type: 'ADD_TO_HISTORY'; payload: NLQuery }
  | { type: 'SET_RESULT'; payload: QueryResult }
  | { type: 'SET_CHART_RECOMMENDATIONS'; payload: ChartRecommendation[] }
  | { type: 'SET_TRACE'; payload: AgentStep[] }
  | { type: 'SET_CONFIG'; payload: BigQueryConfig }
  | { type: 'SET_LOADING'; payload: boolean }
  | { type: 'SET_ERROR'; payload: string | undefined }
  | { type: 'CLEAR_RESULT' }
  | { type: 'RESET_STATE' };

// Initial state
const initialState: AppState = {
  currentQuery: '',
  queryHistory: [],
  currentResult: undefined,
  chartRecommendations: [],
  currentTrace: [],
  config: undefined,
  isLoading: false,
  error: undefined,
};

// Reducer function
function appReducer(state: AppState, action: AppAction): AppState {
  switch (action.type) {
    case 'SET_CURRENT_QUERY':
      return { ...state, currentQuery: action.payload };
    
    case 'ADD_TO_HISTORY':
      return { 
        ...state, 
        queryHistory: [action.payload, ...state.queryHistory.slice(0, 9)] // Keep last 10 queries
      };
    
    case 'SET_RESULT':
      return { ...state, currentResult: action.payload };
    
    case 'SET_CHART_RECOMMENDATIONS':
      return { ...state, chartRecommendations: action.payload };
    
    case 'SET_TRACE':
      return { ...state, currentTrace: action.payload };
    
    case 'SET_CONFIG':
      return { ...state, config: action.payload };
    
    case 'SET_LOADING':
      return { ...state, isLoading: action.payload };
    
    case 'SET_ERROR':
      return { ...state, error: action.payload };
    
    case 'CLEAR_RESULT':
      return { 
        ...state, 
        currentResult: undefined, 
        chartRecommendations: [], 
        currentTrace: [],
        error: undefined 
      };
    
    case 'RESET_STATE':
      return initialState;
    
    default:
      return state;
  }
}

// Context type
interface AppContextType {
  state: AppState;
  dispatch: React.Dispatch<AppAction>;
}

// Create context
const AppContext = createContext<AppContextType | undefined>(undefined);

// Provider component
interface AppProviderProps {
  children: ReactNode;
}

export function AppProvider({ children }: AppProviderProps) {
  const [state, dispatch] = useReducer(appReducer, initialState);

  return (
    <AppContext.Provider value={{ state, dispatch }}>
      {children}
    </AppContext.Provider>
  );
}

// Custom hook to use the context
export function useAppContext() {
  const context = useContext(AppContext);
  if (context === undefined) {
    throw new Error('useAppContext must be used within an AppProvider');
  }
  return context;
}