import React from 'react';
import ConfigPanel from '../components/ConfigPanel';
import { BigQueryConfig } from '../types';

const ConfigPage: React.FC = () => {
  const handleConfigUpdate = (config: BigQueryConfig) => {
    // Handle configuration updates if needed
    console.log('Configuration updated:', config);
  };

  return (
    <div className="config-page">
      <ConfigPanel onConfigUpdate={handleConfigUpdate} />
    </div>
  );
};

export default ConfigPage;