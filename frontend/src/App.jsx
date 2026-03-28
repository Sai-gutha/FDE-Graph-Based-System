import { useEffect, useState } from 'react'
import GraphViewer from './components/GraphViewer'
import ChatInterface from './components/ChatInterface'

export default function App() {
  const [highlightIds, setHighlightIds] = useState([])
  const [stats, setStats] = useState(null)

  useEffect(() => {
    fetch('/api/stats')
      .then(r => r.json())
      .then(setStats)
      .catch(() => {})
  }, [])

  return (
    <div id="root" style={{ display: 'flex', flexDirection: 'column', height: '100vh' }}>
      {/* Top bar */}
      <div className="topbar">
        <div className="topbar-left">
          <div className="topbar-logo">G</div>
          <div>
            <div className="topbar-title">SAP O2C Graph Explorer</div>
            <div className="topbar-subtitle">Order-to-Cash · Graph & Chat</div>
          </div>
        </div>
        {stats && (
          <div className="topbar-stats">
            <div className="stat-chip">
              <div className="dot" style={{ background: '#4A90E2' }} />
              {stats.sales_order_headers} Orders
            </div>
            <div className="stat-chip">
              <div className="dot" style={{ background: '#E67E22' }} />
              {stats.billing_document_headers} Billing Docs
            </div>
            <div className="stat-chip">
              <div className="dot" style={{ background: '#27AE60' }} />
              {stats.outbound_delivery_headers} Deliveries
            </div>
            <div className="stat-chip">
              <div className="dot" style={{ background: '#2ECC71' }} />
              {stats.payments} Payments
            </div>
            <div className="stat-chip">
              <div className="dot" style={{ background: '#9B59B6' }} />
              {stats.business_partners} Customers
            </div>
          </div>
        )}
      </div>

      {/* Main layout */}
      <div className="main-layout">
        <GraphViewer
          onNodeSelect={() => {}}
          highlightIds={highlightIds}
        />
        <ChatInterface onHighlightNodes={setHighlightIds} />
      </div>
    </div>
  )
}
