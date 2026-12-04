import React, { useState, useEffect } from 'react';
import './App.css';

function App() {
  const [events, setEvents] = useState([]);
  const [status, setStatus] = useState('Disconnected');

  useEffect(() => {
    const ws = new WebSocket('ws://localhost:8766');

    ws.onopen = () => setStatus('Connected (Live Stream)');
    ws.onclose = () => setStatus('Disconnected');

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setEvents((prevEvents) => [data, ...prevEvents.slice(0, 9)]); // Keep last 10 events
    };

    return () => ws.close();
  }, []);

  return (
    <div style={{ backgroundColor: '#0f172a', color: '#f8fafc', minHeight: '100vh', padding: '20px', fontFamily: 'monospace' }}>
      <header style={{ borderBottom: '1px solid #334155', paddingBottom: '10px', marginBottom: '20px' }}>
        <h1>PhantomNet // Security Analyst Dashboard</h1>
        <p>Status: <span style={{ color: status.includes('Connected') ? '#4ade80' : '#f87171' }}>{status}</span></p>
      </header>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
        {/* Live Event Stream Panel */}
        <div style={{ backgroundColor: '#1e293b', padding: '15px', borderRadius: '8px', border: '1px solid #334155' }}>
          <h3>Live Telemetry Stream</h3>
          {events.length === 0 ? (
            <p style={{ color: '#94a3b8' }}>Waiting for incoming telemetry packets...</p>
          ) : (
            events.map((evt, index) => (
              <div key={index} style={{ backgroundColor: '#0f172a', padding: '10px', margin: '10px 0', borderRadius: '4px', borderLeft: '4px solid #38bdf8' }}>
                <p><strong>Session:</strong> {evt.session_id}</p>
                <p><strong>Command:</strong> <span style={{ color: '#f43f5e' }}>{evt.command}</span></p>
                <p><strong>SQL Query:</strong> <span style={{ color: '#fbbf24' }}>{evt.sql_query}</span></p>
                <p><strong>Risk Level:</strong> <span style={{ color: '#f87171' }}>{evt.suspicious_indicator}</span></p>
              </div>
            ))
          )}
        </div>

        {/* Behavioral Analysis & AI Assessment Panel */}
        <div style={{ backgroundColor: '#1e293b', padding: '15px', borderRadius: '8px', border: '1px solid #334155' }}>
          <h3>Behavioral Analysis (AI Assessment)</h3>
          {events.length === 0 ? (
            <p style={{ color: '#94a3b8' }}>Awaiting session behavioral data...</p>
          ) : (
            <div style={{ backgroundColor: '#0f172a', padding: '10px', borderRadius: '4px', borderLeft: '4px solid #a855f7' }}>
              <p>{events[0].behavioral_assessment}</p>
              <p style={{ fontSize: '12px', color: '#94a3b8', marginTop: '10px' }}>*Note: AI-estimated metric for defensive deception analysis only.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;