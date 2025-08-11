import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { AppProvider } from './context/AppContext';
import ErrorBoundary from './components/ErrorBoundary';
import Layout from './components/Layout';
import QueryPage from './pages/QueryPage';
import TracePage from './pages/TracePage';
import ConfigPage from './pages/ConfigPage';
import './App.css';

function App() {
  return (
    <ErrorBoundary>
      <AppProvider>
        <Router>
          <div className="App">
            <Layout>
              <Routes>
                <Route path="/" element={<QueryPage />} />
                <Route path="/trace" element={<TracePage />} />
                <Route path="/config" element={<ConfigPage />} />
                <Route path="*" element={
                  <div className="not-found">
                    <h2>Page Not Found</h2>
                    <p>The page you're looking for doesn't exist.</p>
                  </div>
                } />
              </Routes>
            </Layout>
          </div>
        </Router>
      </AppProvider>
    </ErrorBoundary>
  );
}

export default App;
