import { useEffect, useRef, useState } from 'react'

const SUGGESTIONS = [
  'Which products are in the most billing documents?',
  'Trace the full flow of a billing document',
  'Which sales orders are delivered but not billed?',
  'Show me the top customers by total order amount',
  'Which plants handle the most deliveries?',
  'What is the total payment amount received?',
]

function TypingIndicator() {
  return (
    <div className="typing-indicator">
      <div className="typing-dot" />
      <div className="typing-dot" />
      <div className="typing-dot" />
    </div>
  )
}

function SqlBlock({ sql }) {
  const [expanded, setExpanded] = useState(false)
  return (
    <div className="sql-block">
      <div className="sql-block-header">
        <span>SQL</span>
        <button
          onClick={() => setExpanded(e => !e)}
          style={{ background: 'none', border: 'none', color: '#718096', cursor: 'pointer', fontSize: '10px' }}
        >
          {expanded ? '▲ Hide' : '▼ Show'}
        </button>
      </div>
      {expanded && <code>{sql}</code>}
    </div>
  )
}

function Message({ msg }) {
  if (msg.role === 'user') {
    return (
      <div className="message user">
        <div className="message-bubble">{msg.content}</div>
      </div>
    )
  }

  const { data } = msg
  if (!data) {
    return (
      <div className="message assistant">
        <div className="message-bubble">{msg.content}</div>
      </div>
    )
  }

  if (data.type === 'off_topic') {
    return (
      <div className="message assistant off-topic">
        <div className="message-bubble">
          🚫 {data.message}
        </div>
      </div>
    )
  }

  if (data.type === 'error') {
    return (
      <div className="message assistant error">
        <div className="message-bubble">
          ⚠️ {data.message}
          {data.sql && <SqlBlock sql={data.sql} />}
        </div>
      </div>
    )
  }

  if (data.type === 'info') {
    return (
      <div className="message assistant">
        <div className="message-bubble">ℹ️ {data.message}</div>
      </div>
    )
  }

  if (data.type === 'data') {
    return (
      <div className="message assistant">
        <div className="message-bubble">
          {data.answer}
          {data.sql && <SqlBlock sql={data.sql} />}
          {data.row_count != null && (
            <div className="result-count">{data.row_count} row{data.row_count !== 1 ? 's' : ''} returned</div>
          )}
        </div>
      </div>
    )
  }

  return (
    <div className="message assistant">
      <div className="message-bubble">{JSON.stringify(data)}</div>
    </div>
  )
}

export default function ChatInterface({ onHighlightNodes }) {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: 'Hi! I can answer questions about your SAP Order-to-Cash data — sales orders, deliveries, billing documents, payments, customers, and products. What would you like to know?',
    },
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [showSuggestions, setShowSuggestions] = useState(true)
  const bottomRef = useRef(null)
  const textareaRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const buildHistory = () =>
    messages
      .reduce((acc, m, i, arr) => {
        if (m.role === 'user' && arr[i + 1]?.role === 'assistant') {
          acc.push({ user: m.content, assistant: arr[i + 1].data?.answer || arr[i + 1].content || '' })
        }
        return acc
      }, [])
      .slice(-4)

  const send = async (text) => {
    const msg = (text || input).trim()
    if (!msg || loading) return

    setInput('')
    setShowSuggestions(false)
    setMessages(prev => [...prev, { role: 'user', content: msg }])
    setLoading(true)

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: msg, history: buildHistory() }),
      })
      const data = await res.json()

      setMessages(prev => [...prev, { role: 'assistant', data }])

      // Highlight nodes if SQL results contain IDs
      if (data.type === 'data' && data.results?.length > 0 && onHighlightNodes) {
        const ids = extractNodeIds(data.results)
        onHighlightNodes(ids)
      }
    } catch (err) {
      setMessages(prev => [
        ...prev,
        { role: 'assistant', data: { type: 'error', message: 'Network error. Is the backend running?' } },
      ])
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = e => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send()
    }
  }

  return (
    <div className="chat-panel">
      <div className="chat-header">
        <h2>Chat with Graph</h2>
        <p>Ask questions in natural language</p>
      </div>

      <div className="chat-messages">
        {messages.map((m, i) => <Message key={i} msg={m} />)}
        {loading && (
          <div className="message assistant">
            <TypingIndicator />
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {showSuggestions && (
        <div className="suggestions">
          <div className="suggestions-label">Try asking…</div>
          {SUGGESTIONS.map((s, i) => (
            <button key={i} className="suggestion-btn" onClick={() => send(s)}>
              {s}
            </button>
          ))}
        </div>
      )}

      <div className="chat-input-area">
        <div className="chat-input-row">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about sales orders, billing, deliveries…"
            disabled={loading}
            rows={1}
          />
          <button className="send-btn" onClick={() => send()} disabled={loading || !input.trim()}>
            ➤
          </button>
        </div>
      </div>
    </div>
  )
}

function extractNodeIds(results) {
  const ids = []
  for (const row of results) {
    if (row.salesOrder) ids.push(`so_${row.salesOrder}`)
    if (row.billingDocument) ids.push(`bd_${row.billingDocument}`)
    if (row.deliveryDocument) ids.push(`del_${row.deliveryDocument}`)
    if (row.customer) ids.push(`bp_${row.customer}`)
    if (row.product) ids.push(`prod_${row.product}`)
    if (row.material) ids.push(`prod_${row.material}`)
    if (row.plant) ids.push(`plant_${row.plant}`)
  }
  return [...new Set(ids)]
}
