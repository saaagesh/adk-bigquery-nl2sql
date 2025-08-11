import React, { ReactNode } from 'react';
import { Link, useLocation } from 'react-router-dom';

interface LayoutProps {
  children: ReactNode;
}

const Layout: React.FC<LayoutProps> = ({ children }) => {
  const location = useLocation();

  const isActive = (path: string) => {
    return location.pathname === path ? 'nav-link active' : 'nav-link';
  };

  return (
    <div className="app-layout">
      <header className="app-header">
        <div className="header-content">
          <div className="logo">
            <h1>BigQuery NL2SQL</h1>
            <span className="subtitle">Natural Language to SQL Agent</span>
          </div>
          
          <nav className="main-nav">
            <Link to="/" className={isActive('/')}>
              Query
            </Link>
            <Link to="/trace" className={isActive('/trace')}>
              Trace
            </Link>
            <Link to="/config" className={isActive('/config')}>
              Configuration
            </Link>
          </nav>
        </div>
      </header>

      <main className="app-main">
        <div className="main-content">
          {children}
        </div>
      </main>

      <footer className="app-footer">
        <div className="footer-content">
          <p>&copy; 2024 BigQuery NL2SQL Agent. Powered by Google Agent Development Kit.</p>
        </div>
      </footer>
    </div>
  );
};

export default Layout;