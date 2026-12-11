
import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Activity, AlertTriangle, Bell, ChevronDown, CircleHelp,
  CreditCard, LayoutDashboard, Search, Send, ShieldCheck,
  Users, WalletCards, Zap, RefreshCw
} from 'lucide-react'

const API = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')

type RequestItem = {
  id: string
  text: string
  category: string
  priority: string
  status: string
  confidence?: number
  humanReview: boolean
  possibleFraud: boolean
  securityFlags: string[]
  createdAt: string
  classificationNote: string
}

type Analytics = {
  total_requests: number
  pending_reviews: number
  potential_fraud_requests: number
  priorities: Record<string, number>
  categories: Record<string, number>
}

const emptyAnalytics: Analytics = {
  total_requests: 0,
  pending_reviews: 0,
  potential_fraud_requests: 0,
  priorities: {},
  categories: {},
}

function mapRequest(item: any): RequestItem {
  const rawStatus = String(item.review_status || 'pending').toLowerCase()

  const statusMap: Record<string, string> = {
    pending: 'Needs review',
    approved: 'Approved',
    resolved: 'Resolved',
    escalated: 'Escalated',
  }

  return {
    id: String(item.request_id || item.id),
    text: String(item.request_text || ''),
    category: String(item.category || 'Unclassified'),
    priority: String(item.priority || 'Low'),
    status: statusMap[rawStatus] || rawStatus,
    confidence: Number.isFinite(Number(item.confidence))
      ? Number(item.confidence)
      : undefined,
    humanReview: rawStatus === 'pending' || rawStatus === 'escalated',
    possibleFraud: Boolean(item.possible_fraud),
    securityFlags: Array.isArray(item.security_flags) ? item.security_flags : [],
    createdAt: item.created_at || '',
    classificationNote: item.classification_note || '',
  }
}

function formatDate(value: string) {
  if (!value) return '—'

  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value

  return date.toLocaleString(undefined, {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function App() {
  const [items, setItems] = useState<RequestItem[]>([])
  const [analytics, setAnalytics] = useState<Analytics>(emptyAnalytics)
  const [text, setText] = useState('')
  const [loading, setLoading] = useState(false)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [online, setOnline] = useState(false)
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState('All requests')
  const [lastResult, setLastResult] = useState<any>(null)
  const [updatingId, setUpdatingId] = useState('')

  const loadDashboard = useCallback(async () => {
    setRefreshing(true)

    try {
      const [healthResponse, requestsResponse, analyticsResponse] =
        await Promise.all([
          fetch(`${API}/api/health`),
          fetch(`${API}/api/requests`),
          fetch(`${API}/api/analytics`),
        ])

      if (!healthResponse.ok) {
        throw new Error('Backend health check failed')
      }

      if (!requestsResponse.ok) {
        throw new Error('Could not load requests')
      }

      if (!analyticsResponse.ok) {
        throw new Error('Could not load analytics')
      }

      const requestsData = await requestsResponse.json()
      const analyticsData = await analyticsResponse.json()

      const requestList = Array.isArray(requestsData)
        ? requestsData
        : Array.isArray(requestsData.value)
          ? requestsData.value
          : []

      setItems(requestList.map(mapRequest))
      setAnalytics(analyticsData)
      setOnline(true)
      setError('')
    } catch (err: any) {
      setOnline(false)
      setError(err.message || 'Unable to connect to the API')
    } finally {
      setRefreshing(false)
    }
  }, [])

  useEffect(() => {
    loadDashboard()
  }, [loadDashboard])

  const visible = useMemo(() => {
    return items.filter(item => {
      const matchesFilter =
        filter === 'All requests' ||
        (filter === 'Needs review' && item.humanReview) ||
        (filter === 'Fraud concern' && item.possibleFraud) ||
        item.priority === filter

      const searchText =
        `${item.id} ${item.text} ${item.category}`.toLowerCase()

      return matchesFilter && searchText.includes(query.toLowerCase())
    })
  }, [items, filter, query])

  async function submit(e: React.FormEvent) {
    e.preventDefault()

    if (!text.trim()) return

    setLoading(true)
    setError('')
    setNotice('')
    setLastResult(null)

    try {
      const response = await fetch(`${API}/api/requests`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ request_text: text.trim() }),
      })

      const data = await response.json().catch(() => ({}))

      if (!response.ok) {
        throw new Error(data.detail || `API returned ${response.status}`)
      }

      setLastResult(data)
      setText('')
      setNotice('Request submitted successfully.')
      await loadDashboard()
    } catch (err: any) {
      setError(err.message || 'Request submission failed')
    } finally {
      setLoading(false)
    }
  }

  async function updateReview(id: string, status: string) {
    setUpdatingId(id)
    setError('')
    setNotice('')

    try {
      const response = await fetch(
        `${API}/api/requests/${encodeURIComponent(id)}/review`,
        {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ review_status: status }),
        }
      )

      const data = await response.json().catch(() => ({}))

      if (!response.ok) {
        throw new Error(data.detail || `API returned ${response.status}`)
      }

      setNotice(`Request ${id} updated to ${status}.`)
      await loadDashboard()
    } catch (err: any) {
      setError(err.message || 'Could not update review status')
    } finally {
      setUpdatingId('')
    }
  }

  const high = (analytics.priorities?.High || 0) +
    (analytics.priorities?.Critical || 0)

  const today = new Date().toLocaleDateString(undefined, {
    weekday: 'long',
    day: '2-digit',
    month: 'long',
    year: 'numeric',
  })

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brandmark"><WalletCards size={22} /></div>
          <div>
            <b>BankOps</b>
            <small>OPERATIONS INTELLIGENCE</small>
          </div>
        </div>

        <div className="navlabel">WORKSPACE</div>
        <a className="nav active"><LayoutDashboard size={18} /> Overview</a>
        <a className="nav" href="#requests">
          <Activity size={18} /> Request queue
          <span className="navcount">{analytics.total_requests}</span>
        </a>
        <a className="nav" href="#submit"><Send size={18} /> New request</a>

        <div className="navlabel">MANAGEMENT</div>
        <a className="nav"><Users size={18} /> Customers</a>
        <a className="nav"><ShieldCheck size={18} /> Risk &amp; compliance</a>
        <a className="nav"><CreditCard size={18} /> Cards &amp; payments</a>

        <div className="sidebar-bottom">
          <div className="secure">
            <ShieldCheck size={17} />
            <div>
              <b>Controlled environment</b>
              <small>Human review enabled</small>
            </div>
          </div>
          <div className="profile">
            <div className="avatar">BO</div>
            <div>
              <b>Operations team</b>
              <small>Administrator</small>
            </div>
            <ChevronDown size={15} />
          </div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="crumb">Workspace <span>/</span> Overview</div>
          <div className="top-actions">
            <div className={`connection ${online ? 'good' : 'bad'}`}>
              <i />
              {online ? 'API connected' : 'API disconnected'}
            </div>
            <button className="iconbtn" aria-label="Notifications">
              <Bell size={18} /><em />
            </button>
            <div className="date">{today}</div>
          </div>
        </header>

        <section className="content">
          <div className="welcome">
            <div>
              <div className="eyebrow">OPERATIONS OVERVIEW</div>
              <h1>Good afternoon</h1>
              <p>Monitor incoming banking requests and review priority cases.</p>
            </div>
            <button className="outline" onClick={loadDashboard} disabled={refreshing}>
              <RefreshCw size={15} />
              {refreshing ? 'Refreshing...' : 'Refresh data'}
            </button>
          </div>

          {error && <div className="alert error">{error}</div>}
          {notice && <div className="alert success">{notice}</div>}

          <div className="metrics">
            <Metric
              icon={<Activity />}
              label="Total requests"
              value={analytics.total_requests.toLocaleString()}
              foot="Records from SQLite database"
              tone="blue"
            />
            <Metric
              icon={<AlertTriangle />}
              label="High priority"
              value={String(high)}
              foot="High and critical requests"
              tone="orange"
            />
            <Metric
              icon={<ShieldCheck />}
              label="Pending reviews"
              value={String(analytics.pending_reviews)}
              foot="Awaiting staff review"
              tone="purple"
            />
            <Metric
              icon={<Zap />}
              label="Potential fraud"
              value={String(analytics.potential_fraud_requests)}
              foot="Flagged for human attention"
              tone="green"
            />
          </div>

          <div className="gridmain">
            <section className="panel submitpanel" id="submit">
              <div className="panelhead">
                <div>
                  <h2>Submit a banking request</h2>
                  <p>Enter a customer message for ML-assisted classification.</p>
                </div>
                <span className="tag">NEW REQUEST</span>
              </div>

              <form onSubmit={submit}>
                <label htmlFor="request">CUSTOMER MESSAGE</label>
                <textarea
                  id="request"
                  value={text}
                  onChange={e => setText(e.target.value)}
                  placeholder="Example: I noticed an unauthorized transaction on my account..."
                  rows={4}
                  maxLength={2000}
                />
                <div className="formfoot">
                  <span>{text.length} characters</span>
                  <button className="primary" disabled={loading || !text.trim() || !online}>
                    {loading ? 'Classifying...' : <>Classify request <Send size={15} /></>}
                  </button>
                </div>
              </form>

              {lastResult && (
                <div className="result">
                  <b>API response</b>
                  <pre>{JSON.stringify(lastResult, null, 2)}</pre>
                </div>
              )}

              <div className="disclaimer">
                <ShieldCheck size={16} />
                <span>
                  Classification is decision support only. High-risk requests
                  must be reviewed by an authorised human. No banking actions
                  are executed.
                </span>
              </div>
            </section>

            <section className="panel modelpanel">
              <div className="panelhead">
                <div>
                  <h2>Model insights</h2>
                  <p>Current evaluation snapshot</p>
                </div>
                <span className="modelicon"><Zap size={18} /></span>
              </div>

              <div className="accuracy">
                <strong>93.3%</strong>
                <span>Holdout accuracy</span>
              </div>
              <div className="bar"><i /></div>

              <div className="modelstats">
                <div><span>Macro F1 score</span><b>0.933</b></div>
                <div><span>Evaluation set</span><b>30 samples</b></div>
                <div><span>Method</span><b>TF-IDF + Logistic Regression</b></div>
              </div>

              <div className="note">
                <CircleHelp size={15} />
                Synthetic test data only; this is not evidence of real-world
                banking accuracy.
              </div>
            </section>
          </div>

          <section className="panel queue" id="requests">
            <div className="panelhead queuehead">
              <div>
                <h2>Recent requests</h2>
                <p>Live records retrieved from the connected API.</p>
              </div>
              <button className="outline" onClick={loadDashboard} disabled={refreshing}>
                <RefreshCw size={15} /> Refresh
              </button>
            </div>

            <div className="toolbar">
              <div className="search">
                <Search size={17} />
                <input
                  value={query}
                  onChange={e => setQuery(e.target.value)}
                  placeholder="Search requests..."
                />
              </div>

              <select value={filter} onChange={e => setFilter(e.target.value)}>
                <option>All requests</option>
                <option>Needs review</option>
                <option>Fraud concern</option>
                <option>Critical</option>
                <option>High</option>
                <option>Medium</option>
                <option>Low</option>
              </select>
            </div>

            <div className="tablewrap">
              <table>
                <thead>
                  <tr>
                    <th>REQUEST</th>
                    <th>CATEGORY</th>
                    <th>PRIORITY</th>
                    <th>STATUS</th>
                    <th>CONFIDENCE</th>
                    <th>RECEIVED</th>
                    <th>REVIEW ACTION</th>
                  </tr>
                </thead>
                <tbody>
                  {visible.map(item => (
                    <tr key={item.id}>
                      <td>
                        <b className="reqid">{item.id}</b>
                        <span className="reqtext">{item.text}</span>
                        {item.securityFlags.length > 0 && (
                          <span className="reqtext">
                            Security flags: {item.securityFlags.join(', ')}
                          </span>
                        )}
                      </td>
                      <td>{item.category}</td>
                      <td>
                        <span className={`priority ${item.priority.toLowerCase()}`}>
                          {item.priority}
                        </span>
                      </td>
                      <td>
                        <span className={`status ${
                          item.humanReview ? 'review' :
                          item.status === 'Resolved' ? 'resolved' : 'open'
                        }`}>
                          {item.status}
                        </span>
                      </td>
                      <td>
                        {item.confidence !== undefined
                          ? `${(item.confidence * 100).toFixed(1)}%`
                          : '—'}
                      </td>
                      <td className="muted">{formatDate(item.createdAt)}</td>
                      <td>
                        <select
                          className="review-select"
                          value={
                            item.status === 'Needs review' ? 'pending' :
                            item.status.toLowerCase()
                          }
                          disabled={updatingId === item.id}
                          onChange={e => updateReview(item.id, e.target.value)}
                          aria-label={`Update review status for ${item.id}`}
                        >
                          <option value="pending">Pending</option>
                          <option value="approved">Approve</option>
                          <option value="resolved">Resolve</option>
                          <option value="escalated">Escalate</option>
                        </select>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {visible.length === 0 && (
                <div className="empty">
                  {refreshing ? 'Loading requests...' : 'No matching requests found.'}
                </div>
              )}
            </div>

            <div className="tablefoot">
              Showing {visible.length} of {items.length} database requests
              <span>Live API data · Human-in-the-loop</span>
            </div>

            <footer>
              BankOps Operations Intelligence
              <span>Prototype · Synthetic data · Human-in-the-loop</span>
            </footer>
          </section>
        </section>
      </main>
    </div>
  )
}

function Metric({
  icon,
  label,
  value,
  foot,
  tone,
}: {
  icon: React.ReactNode
  label: string
  value: string
  foot: string
  tone: string
}) {
  return (
    <div className="metric">
      <div className={`metricicon ${tone}`}>{icon}</div>
      <div className="metriclabel">{label}</div>
      <div className="metricvalue">{value}</div>
      <div className="metricfoot">{foot}</div>
    </div>
  )
}

export default App
