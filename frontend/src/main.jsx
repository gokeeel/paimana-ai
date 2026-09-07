import React from 'react';
import ReactDOM from 'react-dom/client';
import * as lucide from 'lucide';
import App from './App.jsx';
import './styles.css';

// The Icon component (ported from the Design System) expects the vanilla
// lucide.js browser global (window.lucide.createIcons), not the lucide-react
// component API. Expose it here so <Icon name="..."/> actually renders.
window.lucide = lucide;

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
