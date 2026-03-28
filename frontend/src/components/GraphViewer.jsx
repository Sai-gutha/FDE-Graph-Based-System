import { useEffect, useRef, useState } from 'react'
import cytoscape from 'cytoscape'
import fcose from 'cytoscape-fcose'

cytoscape.use(fcose)

const NODE_TYPES = [
  { type: 'sales_order',      color: '#4A90E2', label: 'Sales Order' },
  { type: 'billing_document', color: '#E67E22', label: 'Billing Doc' },
  { type: 'delivery',         color: '#27AE60', label: 'Delivery' },
  { type: 'customer',         color: '#9B59B6', label: 'Customer' },
  { type: 'product',          color: '#E74C3C', label: 'Product' },
  { type: 'plant',            color: '#1ABC9C', label: 'Plant' },
  { type: 'journal_entry',    color: '#F5A623', label: 'Journal Entry' },
  { type: 'payment',          color: '#2ECC71', label: 'Payment' },
]

const STATUS_MAP = {
  A: 'Not Started',
  B: 'Partial',
  C: 'Complete',
}

export default function GraphViewer({ onNodeSelect, highlightIds }) {
  const containerRef = useRef(null)
  const cyRef = useRef(null)
  const [loading, setLoading] = useState(true)
  const [graphData, setGraphData] = useState(null)
  const [selectedNode, setSelectedNode] = useState(null)
  const [hiddenTypes, setHiddenTypes] = useState(new Set())
  const [stats, setStats] = useState(null)

  useEffect(() => {
    fetch('/api/graph')
      .then(r => r.json())
      .then(data => {
        setGraphData(data)
        setStats(data.stats)
        setLoading(false)
      })
      .catch(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (!graphData || !containerRef.current) return

    const cy = cytoscape({
      container: containerRef.current,
      elements: [...graphData.nodes, ...graphData.edges],
      style: [
        {
          selector: 'node',
          style: {
            'background-color': 'data(color)',
            'label': 'data(label)',
            'color': '#e2e8f0',
            'font-size': '9px',
            'text-valign': 'bottom',
            'text-halign': 'center',
            'text-margin-y': '4px',
            'text-outline-color': '#0d1117',
            'text-outline-width': '2px',
            'width': '20px',
            'height': '20px',
            'border-width': '1.5px',
            'border-color': '#2d3748',
            'shape': 'data(shape)',
            'transition-property': 'background-color, border-color, width, height',
            'transition-duration': '0.15s',
          },
        },
        {
          selector: 'node.selected',
          style: {
            'border-color': '#ffffff',
            'border-width': '2.5px',
            'width': '28px',
            'height': '28px',
            'z-index': 999,
          },
        },
        {
          selector: 'node.highlighted',
          style: {
            'border-color': '#FFD700',
            'border-width': '3px',
            'width': '28px',
            'height': '28px',
          },
        },
        {
          selector: 'node.dimmed',
          style: {
            'opacity': 0.15,
          },
        },
        {
          selector: 'node[type = "customer"]',
          style: {
            'width': '28px',
            'height': '28px',
            'font-size': '10px',
          },
        },
        {
          selector: 'edge',
          style: {
            'width': 1,
            'line-color': '#2d3748',
            'target-arrow-color': '#2d3748',
            'target-arrow-shape': 'triangle',
            'curve-style': 'bezier',
            'label': 'data(label)',
            'font-size': '8px',
            'color': '#4a5568',
            'text-rotation': 'autorotate',
            'text-outline-color': '#0d1117',
            'text-outline-width': '1px',
            'opacity': 0.6,
          },
        },
        {
          selector: 'edge.highlighted',
          style: {
            'line-color': '#FFD700',
            'target-arrow-color': '#FFD700',
            'opacity': 1,
            'width': 2,
          },
        },
        {
          selector: 'edge.dimmed',
          style: { 'opacity': 0.05 },
        },
      ],
      layout: {
        name: 'fcose',
        quality: 'default',
        randomize: true,
        animate: true,
        animationDuration: 800,
        fit: true,
        padding: 30,
        nodeDimensionsIncludeLabels: false,
        uniformNodeDimensions: false,
        packComponents: true,
        nodeRepulsion: 4500,
        idealEdgeLength: 50,
        edgeElasticity: 0.45,
        nestingFactor: 0.1,
        gravity: 0.25,
        numIter: 2500,
        tile: true,
        tilingPaddingVertical: 10,
        tilingPaddingHorizontal: 10,
      },
    })

    // Node click → show details
    cy.on('tap', 'node', evt => {
      const node = evt.target
      const data = node.data()
      setSelectedNode(data)
      if (onNodeSelect) onNodeSelect(data)

      cy.elements().removeClass('selected dimmed highlighted')
      node.addClass('selected')

      const connected = node.closedNeighborhood()
      cy.elements().not(connected).addClass('dimmed')
      connected.edges().addClass('highlighted')
    })

    // Background click → deselect
    cy.on('tap', evt => {
      if (evt.target === cy) {
        cy.elements().removeClass('selected dimmed highlighted')
        setSelectedNode(null)
        if (onNodeSelect) onNodeSelect(null)
      }
    })

    cyRef.current = cy
    return () => cy.destroy()
  }, [graphData])

  // Highlight nodes referenced by chat responses
  useEffect(() => {
    const cy = cyRef.current
    if (!cy || !highlightIds) return
    cy.elements().removeClass('highlighted dimmed')
    if (highlightIds.length === 0) return
    const highlighted = cy.nodes().filter(n => highlightIds.includes(n.id()))
    cy.elements().addClass('dimmed')
    highlighted.removeClass('dimmed').addClass('highlighted')
    highlighted.closedNeighborhood().edges().addClass('highlighted')
    if (highlighted.length > 0) {
      cy.animate({ fit: { eles: highlighted, padding: 60 }, duration: 600 })
    }
  }, [highlightIds])

  // Toggle node type visibility
  const toggleType = type => {
    const cy = cyRef.current
    if (!cy) return
    setHiddenTypes(prev => {
      const next = new Set(prev)
      if (next.has(type)) {
        next.delete(type)
        cy.nodes(`[type = "${type}"]`).style('display', 'element')
        cy.edges().connectedTo(cy.nodes(`[type = "${type}"]`)).style('display', 'element')
      } else {
        next.add(type)
        cy.nodes(`[type = "${type}"]`).style('display', 'none')
        cy.edges().connectedTo(cy.nodes(`[type = "${type}"]`)).style('display', 'none')
      }
      return next
    })
  }

  const fitGraph = () => cyRef.current?.fit(undefined, 30)
  const resetLayout = () => {
    if (!cyRef.current) return
    cyRef.current.layout({
      name: 'fcose',
      quality: 'default',
      randomize: true,
      animate: true,
      animationDuration: 600,
      nodeRepulsion: 4500,
      idealEdgeLength: 50,
    }).run()
  }

  const showOrderFlow = () => {
    if (!selectedNode || selectedNode.type !== 'sales_order') return
    const soId = selectedNode.salesOrder
    fetch(`/api/graph/flow/${soId}`)
      .then(r => r.json())
      .then(data => {
        const cy = cyRef.current
        if (!cy) return
        const flowIds = new Set(data.nodes.map(n => n.data.id))
        cy.elements().removeClass('highlighted dimmed')
        cy.elements().addClass('dimmed')
        cy.nodes().filter(n => flowIds.has(n.id())).removeClass('dimmed').addClass('highlighted')
        cy.edges().filter(e => flowIds.has(e.source().id()) && flowIds.has(e.target().id()))
          .removeClass('dimmed').addClass('highlighted')
        cy.fit(cy.nodes().filter(n => flowIds.has(n.id())), 60)
      })
  }

  const formatVal = val => {
    if (val === null || val === undefined) return '—'
    if (typeof val === 'number') return val.toLocaleString()
    if (val === 'A') return 'A (Not Started)'
    if (val === 'B') return 'B (Partial)'
    if (val === 'C') return 'C (Complete)'
    return String(val)
  }

  const detailFields = node => {
    if (!node) return []
    const exclude = ['id', 'label', 'type', 'color', 'shape']
    return Object.entries(node)
      .filter(([k]) => !exclude.includes(k) && node[k] != null && node[k] !== '')
      .map(([k, v]) => ({ key: k, val: formatVal(v) }))
  }

  return (
    <div className="graph-panel">
      {loading && (
        <div className="graph-loading">
          <div className="spinner" />
          <span>Building graph…</span>
        </div>
      )}

      <div ref={containerRef} style={{ width: '100%', height: '100%' }} />

      {/* Toolbar */}
      <div className="graph-toolbar">
        <button onClick={fitGraph}>⊞ Fit</button>
        <button onClick={resetLayout}>↺ Re-layout</button>
        {selectedNode?.type === 'sales_order' && (
          <button onClick={showOrderFlow} className="active">🔍 Show O2C Flow</button>
        )}
      </div>

      {/* Legend / type filter */}
      <div className="legend">
        <div className="legend-title">Node Types</div>
        {NODE_TYPES.map(({ type, color, label }) => (
          <div
            key={type}
            className="legend-item"
            style={{ cursor: 'pointer', opacity: hiddenTypes.has(type) ? 0.35 : 1 }}
            onClick={() => toggleType(type)}
            title={`Click to ${hiddenTypes.has(type) ? 'show' : 'hide'} ${label} nodes`}
          >
            <div className="legend-dot" style={{ background: color }} />
            <span>{label}</span>
            {stats?.node_types?.[type] != null && (
              <span style={{ color: '#4a5568', marginLeft: 'auto', paddingLeft: 8 }}>
                {stats.node_types[type]}
              </span>
            )}
          </div>
        ))}
      </div>

      {/* Node detail panel */}
      {selectedNode && (
        <div className="node-detail">
          <h3>
            {selectedNode.label}
            <span
              className="node-type-badge"
              style={{ background: NODE_TYPES.find(t => t.type === selectedNode.type)?.color || '#666' }}
            >
              {selectedNode.type?.replace(/_/g, ' ')}
            </span>
          </h3>
          {detailFields(selectedNode).map(({ key, val }) => (
            <div key={key} className="node-detail-row">
              <span className="key">{key}</span>
              <span className="val">{val}</span>
            </div>
          ))}
          {selectedNode.type === 'sales_order' && (
            <div className="node-detail-actions">
              <button onClick={showOrderFlow}>Show O2C Flow</button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
