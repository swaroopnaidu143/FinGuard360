import AdvancedAnalytics from './AdvancedAnalytics'
import { useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'

import {
  ShieldCheck, LayoutDashboard, ArrowLeftRight,
  BrainCircuit, TriangleAlert, Bell, ClipboardCheck,
  ChartNoAxesCombined, Users, ScrollText, LogOut,
  Menu, RefreshCw, LockKeyhole, Eye, EyeOff,
  UserRound, Database, Activity, Wallet,
  CircleAlert, ChevronRight, LoaderCircle,
} from 'lucide-react'

import {
  ResponsiveContainer, BarChart, Bar,
  XAxis, YAxis, Tooltip, CartesianGrid,
} from 'recharts'

import { api, login, demoLogin, logout, errorMessage } from './api'
import type { User } from './api'
import { getOperations, resolveSchema, parseValue } from './schema'
import type { Operation } from './schema'
import './styles.css'

const navigation = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'transactions', label: 'Transactions', icon: ArrowLeftRight },
  { id: 'fraud', label: 'Fraud Detection', icon: BrainCircuit },
  { id: 'risk', label: 'Risk Assessment', icon: TriangleAlert },
  { id: 'alerts', label: 'Fraud Alerts', icon: Bell },
  { id: 'reconciliation', label: 'Reconciliation', icon: ClipboardCheck },
  { id: 'analytics', label: 'Analytics', icon: ChartNoAxesCombined },
  { id: 'users', label: 'User Management', icon: Users },
  { id: 'audit', label: 'Audit Logs', icon: ScrollText },
]

function visibleKey(key: string) {
  return !/password|token|secret|hash/i.test(key)
}

function safeValue(value: any): any {
  if (Array.isArray(value)) return value.map(safeValue)

  if (value && typeof value === 'object') {
    return Object.fromEntries(
      Object.entries(value)
        .filter(([key]) => visibleKey(key))
        .map(([key, item]) => [key, safeValue(item)])
    )
  }

  return value
}

function formatValue(value: any): string {
  if (value === null || value === undefined) return '-'

  if (typeof value === 'object') {
    return JSON.stringify(safeValue(value))
  }

  return String(value)
}

function DataTable({ rows }: { rows: any[] }) {
  if (!rows.length) {
    return <div className="empty">No records available.</div>
  }

  if (typeof rows[0] !== 'object' || rows[0] === null) {
    return <pre>{JSON.stringify(safeValue(rows), null, 2)}</pre>
  }

  const columns = Array.from(
    new Set(rows.slice(0, 100).flatMap(row => Object.keys(row || {})))
  ).filter(visibleKey)

  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            {columns.map(column => (
              <th key={column}>{column.replaceAll('_', ' ')}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.slice(0, 100).map((row, index) => (
            <tr key={index}>
              {columns.map(column => (
                <td key={column}>{formatValue(row?.[column])}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length > 100 && <p>Showing first 100 returned records.</p>}
    </div>
  )
}

function Result({ data }: { data: any }) {
  if (data === null || data === undefined) return null

  if (Array.isArray(data)) return <DataTable rows={data} />

  if (typeof data !== 'object') {
    return <p>{String(data)}</p>
  }

  const entries = Object.entries(data).filter(([key]) => visibleKey(key))

  return (
    <div className="result">
      <div className="result-grid">
        {entries.filter(([, value]) => !Array.isArray(value)).map(([key, value]) => (
          <div className="result-field" key={key}>
            <small>{key.replaceAll('_', ' ')}</small>
            <strong>{formatValue(value)}</strong>
          </div>
        ))}
      </div>

      {entries.filter(([, value]) => Array.isArray(value)).map(([key, value]) => (
        <div key={key}>
          <h3>{key.replaceAll('_', ' ')}</h3>
          <DataTable rows={value as any[]} />
        </div>
      ))}
    </div>
  )
}

function LoginScreen({ onLogin, notice }: {
  onLogin: (user: User) => void
  notice: string
}) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [show, setShow] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function exploreDemo() {
    setLoading(true)
    setError('')

    try {
      onLogin(await demoLogin())
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setLoading(true)
    setError('')

    try {
      const user = await login(username.trim(), password)
      setPassword('')
      onLogin(user)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="login-layout">
      <section className="brand-panel">
        <div className="brand">
          <div className="brand-icon"><ShieldCheck size={32} /></div>
          <div>
            <strong>FinGuard 360</strong>
            <small>Financial Risk Intelligence</small>
          </div>
        </div>

        <div className="hero">
          <div className="eyebrow">INTELLIGENT FINANCIAL SECURITY</div>
          <h1>Detect threats.<br /><span>Protect transactions.</span></h1>
          <p>
            An integrated financial intelligence platform for transaction
            monitoring, fraud detection, risk assessment and reconciliation.
          </p>

          <div className="feature"><BrainCircuit /> Machine learning fraud detection</div>
          <div className="feature"><Activity /> Financial risk analytics</div>
          <div className="feature"><LockKeyhole /> Role-based access control</div>
          <div className="feature"><Database /> PostgreSQL-backed operations</div>
        </div>

        <small className="muted">FinGuard 360 | v1.0.0</small>
      </section>

      <section className="login-panel">
        <div className="login-card">
          <div className="brand-icon"><LockKeyhole size={28} /></div>
          <h2>Explore FinGuard 360</h2>
          <p className="muted">
            A cloud-hosted financial intelligence portfolio project.
          </p>
          <button
            type="button"
            className="primary full"
            disabled={loading}
            onClick={exploreDemo}
            style={{ marginTop: 16, marginBottom: 12 }}
          >
            <LayoutDashboard size={18} />
            Explore Live Demo
          </button>
          <p className="muted">
            No registration required. Read-only synthetic data.
          </p>
          <hr style={{ opacity: 0.2, margin: '22px 0' }} />
          <h3>Administrator access</h3>
          <p className="muted">Sign in to your financial intelligence workspace.</p>

          {(error || notice) && (
            <div className="error" role="alert">
              <CircleAlert size={18} /> {error || notice}
            </div>
          )}

          <form onSubmit={submit}>
            <label htmlFor="username">Username</label>
            <div className="input-group">
              <UserRound size={18} />
              <input
                id="username"
                value={username}
                onChange={e => setUsername(e.target.value)}
                autoComplete="username"
                placeholder="Enter username"
                disabled={loading}
                required
              />
            </div>

            <label htmlFor="password">Password</label>
            <div className="input-group">
              <LockKeyhole size={18} />
              <input
                id="password"
                type={show ? 'text' : 'password'}
                value={password}
                onChange={e => setPassword(e.target.value)}
                autoComplete="current-password"
                placeholder="Enter password"
                disabled={loading}
                required
              />
              <button
                type="button"
                className="icon-button"
                aria-label={show ? 'Hide password' : 'Show password'}
                onClick={() => setShow(!show)}
              >
                {show ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>

            <button className="primary full" disabled={loading}>
              {loading ? <LoaderCircle className="spinner" size={18} /> : null}
              {loading ? 'Authenticating...' : 'Sign in to workspace'}
            </button>
          </form>

          <p className="security-note">
            Public demo uses synthetic financial data.
          </p>
          <p style={{ textAlign: 'center' }}>
            <a
              href="https://github.com/swaroopnaidu143/FinGuard360"
              target="_blank"
              rel="noopener noreferrer"
              style={{ color: '#38bdf8' }}
            >
              View GitHub Source Code
            </a>
          </p>
          <p className="security-note">
            Developed by Palli Satya Swaroop Naidu
          </p>
        </div>
      </section>
    </div>
  )
}

function Metric({ label, value, icon: Icon }: any) {
  return (
    <article className="metric">
      <div className="metric-top">
        <span>{label}</span>
        <Icon size={21} />
      </div>
      <strong>{value ?? '-'}</strong>
    </article>
  )
}

function Dashboard({ operations, user }: {
  operations: Operation[]
  user: User
}) {
  const [stats, setStats] = useState<any>(null)
  const [transactions, setTransactions] = useState<any[]>([])
  const [total, setTotal] = useState<any>(null)
  const [health, setHealth] = useState<any>(null)
  const [db, setDb] = useState<any>(null)
  const [risk, setRisk] = useState<any>(null)
  const [errors, setErrors] = useState<string[]>([])
  const [loading, setLoading] = useState(false)

  async function load() {
    setLoading(true)
    setErrors([])

    const failures: string[] = []

    async function request(path: string, apply: (value: any) => void) {
      try {
        const response = await api.get(path)
        apply(response.data)
      } catch (err) {
        failures.push(`${path}: ${errorMessage(err)}`)
      }
    }

    const tasks = [
      request('/health', setHealth),
      request('/transactions/statistics?currency=INR', setStats),
      request('/transactions?page=1&page_size=10', data => {
        setTransactions(Array.isArray(data) ? data : data.transactions || [])
        setTotal(data.total ?? null)
      }),
    ]

    if (user.role === 'ADMIN') {
      tasks.push(request('/health/database', setDb))
    }

    const riskEndpoint = operations.find(op =>
      op.method === 'get' &&
      /risk|fraud|alert/i.test(op.path) &&
      /analytics|statistics|summary/i.test(op.path) &&
      !op.path.includes('{') &&
      !op.parameters.some(p => p.required)
    )

    if (riskEndpoint) {
      tasks.push(request(
        riskEndpoint.path.replace(/^\/api\/v1/, ''),
        setRisk
      ))
    }

    await Promise.all(tasks)

    setErrors(failures)
    setLoading(false)
  }

  useEffect(() => {
    void load()
  }, [operations])

  const counts: Record<string, number> = {}

  transactions.forEach(transaction => {
    const status = transaction.status || 'unknown'
    counts[status] = (counts[status] || 0) + 1
  })

  const chartData = Object.entries(counts).map(([name, count]) => ({
    name,
    count,
  }))

  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">FINANCIAL INTELLIGENCE</div>
          <h1>Executive overview</h1>
          <p>Live transaction and operational insights.</p>
        </div>
        <button className="secondary" onClick={load} disabled={loading}>
          <RefreshCw size={17} className={loading ? 'spinner' : ''} />
          Refresh
        </button>
      </div>

      {errors.map(error => <div className="error" key={error}>{error}</div>)}

      <div className="metrics">
        <Metric label="Total transactions" value={stats?.total_transactions ?? total} icon={ArrowLeftRight} />
        <Metric label="Transaction volume (INR)" value={(stats?.total_amount ?? stats?.total_volume) == null ? "-" : new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(Number(stats?.total_amount ?? stats?.total_volume))} icon={Wallet} />
        <Metric label="ML-flagged transactions"
          value={stats?.ml_flagged_transactions ?? "Unavailable"}
          icon={TriangleAlert} />
        <Metric label="Backend status" value={health?.status} icon={Activity} />
      </div>

      <div style={{ marginBottom: "18px", color: "#94a3b8", fontSize: "13px" }}>
        ML assessment coverage: {
          stats?.ml_assessed_transactions == null
            ? "Unavailable"
            : `${stats.ml_assessed_transactions} / ${stats.total_transactions ?? total}`
        }
        {" | "}
        ML flag rate: {
          stats?.ml_flag_rate_percentage == null
            ? "Not assessed"
            : `${Number(stats.ml_flag_rate_percentage).toFixed(2)}%`
        }
        {" | "}
        Confirmed fraud: {
          Number(stats?.classified_transactions ?? 0) === 0
            ? "Not classified"
            : (stats?.fraudulent_transactions ?? "Unavailable")
        }
      </div>
      <div className="dashboard-grid">
        <section className="panel">
          <h2>Recent transaction status</h2>
          <p className="muted">Distribution of the latest returned records.</p>

          {chartData.length ? (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={chartData}>
                <CartesianGrid stroke="#263449" strokeDasharray="3 3" />
                <XAxis dataKey="name" stroke="#94a3b8" />
                <YAxis allowDecimals={false} stroke="#94a3b8" />
                <Tooltip contentStyle={{ background: '#172337', border: '1px solid #334155' }} />
                <Bar dataKey="count" fill="#22d3ee" radius={[5, 5, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : <div className="empty">No transaction chart data available.</div>}
        </section>

        <section className="panel">
          <h2>System health</h2>
          <Result data={health} />

          {db && (
            <>
              <h3>Database connectivity</h3>
              <Result data={db} />
            </>
          )}
        </section>
      </div>

      <section className="panel">
        <h2>Recent transactions</h2>
        <DataTable rows={transactions} />
      </section>

      <section className="panel">
        <h2>Transaction statistics</h2>
        <Result data={stats} />
      </section>

      {risk && (
        <section className="panel">
          <h2>Risk intelligence</h2>
          <Result data={risk} />
        </section>
      )}
    </>
  )
}

function Field({ name, schema, value, required, onChange }: any) {
  const options = schema.enum || (
    schema.type === 'boolean' ? ['true', 'false'] : null
  )

  return (
    <div className="field">
      <label htmlFor={name}>
        {name.replaceAll('_', ' ')} {required ? '*' : ''}
      </label>

      {options ? (
        <select
          id={name}
          value={value || ''}
          onChange={e => onChange(e.target.value)}
          required={required}
        >
          <option value="">Select value</option>
          {options.map((option: any) => (
            <option key={String(option)} value={String(option)}>
              {String(option)}
            </option>
          ))}
        </select>
      ) : schema.type === 'object' || schema.type === 'array' ? (
        <textarea
          id={name}
          value={value || ''}
          onChange={e => onChange(e.target.value)}
          placeholder="Enter valid JSON"
          required={required}
        />
      ) : (
        <input
          id={name}
          type={
            /password|secret|token/i.test(name) ? 'password' :
            schema.type === 'number' || schema.type === 'integer'
              ? 'number' : 'text'
          }
          step={schema.type === 'integer' ? '1' : 'any'}
          value={value || ''}
          onChange={e => onChange(e.target.value)}
          placeholder={schema.format || schema.description || `Enter ${name}`}
          required={required}
        />
      )}
      {schema.description && <small className="muted">{schema.description}</small>}
    </div>
  )
}

function OperationPanel({ operation, root }: {
  operation: Operation
  root: any
}) {
  const [values, setValues] = useState<Record<string, string>>({})
  const [result, setResult] = useState<any>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [expanded, setExpanded] = useState(false)

  const bodySchema = resolveSchema(operation.body, root)
  const properties = Object.entries(bodySchema.properties || {})
  const requiredFields: string[] = bodySchema.required || []

  function update(key: string, value: string) {
    setValues(previous => ({ ...previous, [key]: value }))
  }

  async function execute(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)

    try {
      let path = operation.path.replace(/^\/api\/v1/, '')
      const params: Record<string, any> = {}
      const body: Record<string, any> = {}

      for (const parameter of operation.parameters) {
        const value = values[`param:${parameter.name}`]

        if (value === undefined || value === '') {
          if (parameter.required) {
            throw new Error(`${parameter.name} is required`)
          }
          continue
        }

        const schema = resolveSchema(parameter.schema, root)

        if (parameter.in === 'path') {
          path = path.replace(
            `{${parameter.name}}`,
            encodeURIComponent(value)
          )
        } else if (parameter.in === 'query') {
          params[parameter.name] = parseValue(value, schema)
        }
      }

      for (const [name, field] of properties) {
        const value = values[`body:${name}`]

        if (value === undefined || value === '') {
          if (requiredFields.includes(name)) {
            throw new Error(`${name} is required`)
          }
          continue
        }

        body[name] = parseValue(value, resolveSchema(field, root))
      }

      if (path.includes('{')) {
        throw new Error('Complete all path parameters')
      }

      if (operation.method !== 'get') {
        const approved = window.confirm(
          `${operation.method.toUpperCase()} ${path}\nThis request may modify stored data. Continue?`
        )

        if (!approved) return
      }

      const response = await api.request({
        url: path,
        method: operation.method,
        params,
        data: operation.method === 'get'
          ? undefined
          : properties.length || operation.bodyRequired ? body : undefined,
      })

      setResult(response.data ?? { status: response.status })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="panel operation">
      <button className="operation-heading" onClick={() => setExpanded(!expanded)}>
        <span className={`method ${operation.method}`}>{operation.method.toUpperCase()}</span>
        <div>
          <strong>{operation.title}</strong>
          <small>{operation.path}</small>
        </div>
        <ChevronRight size={19} className={expanded ? 'rotate' : ''} />
      </button>

      {expanded && (
        <div className="operation-content">
          {operation.description && <p className="muted">{operation.description}</p>}

          <form onSubmit={execute}>
            <div className="form-grid">
              {operation.parameters.map(parameter => (
                <Field
                  key={`param:${parameter.name}`}
                  name={parameter.name}
                  schema={resolveSchema(parameter.schema, root)}
                  value={values[`param:${parameter.name}`]}
                  required={parameter.required}
                  onChange={(value: string) => update(`param:${parameter.name}`, value)}
                />
              ))}

              {properties.map(([name, schema]) => (
                <Field
                  key={`body:${name}`}
                  name={name}
                  schema={resolveSchema(schema, root)}
                  value={values[`body:${name}`]}
                  required={requiredFields.includes(name)}
                  onChange={(value: string) => update(`body:${name}`, value)}
                />
              ))}
            </div>

            <button className="primary" disabled={loading}>
              {loading ? 'Processing...' : 'Execute request'}
            </button>
          </form>

          {error && <div className="error" role="alert">{error}</div>}

          {result !== null && (
            <div className="response-panel">
              <h3>API response</h3>
              <Result data={result} />
            </div>
          )}
        </div>
      )}
    </section>
  )
}

function matchesModule(operation: Operation, page: string) {
  const path = operation.path.toLowerCase()

  switch (page) {
    case 'transactions':
      return path.includes('/transactions') && !/statistics|analytics/.test(path)
    case 'fraud':
      return path.includes('/fraud') && !/alert|analytics|statistics/.test(path)
    case 'risk':
      return /risk|assessment/.test(path) && !/alert|reconcil|analytics|statistics/.test(path)
    case 'alerts':
      return path.includes('alert')
    case 'reconciliation':
      return path.includes('reconcil')
    case 'analytics':
      return /analytics|statistics|summary/.test(path)
    case 'users':
      return /\/users|\/register/.test(path)
    case 'audit':
      return path.includes('audit')
    default:
      return false
  }
}

function App() {
  const [user, setUser] = useState<User | null>(null)
  const [page, setPage] = useState('overview')
  const [root, setRoot] = useState<any>(null)
  const [notice, setNotice] = useState('')
  const [schemaError, setSchemaError] = useState('')
  const [mobileOpen, setMobileOpen] = useState(false)

  useEffect(() => {
    function expired() {
      setUser(null)
      setNotice('Your session expired. Please sign in again.')
    }

    window.addEventListener('session-expired', expired)

    return () => window.removeEventListener('session-expired', expired)
  }, [])

  useEffect(() => {
    if (!user) return

    fetch('/openapi.json')
      .then(response => {
        if (!response.ok) throw new Error('Unable to load API schema')
        return response.json()
      })
      .then(data => {
        setRoot(data)
        setSchemaError('')
      })
      .catch(error => setSchemaError(errorMessage(error)))
  }, [user])

  const operations = useMemo(() => getOperations(root), [root])

  async function signOut() {
    try {
      await logout()
      setNotice('')
    } catch {
      setNotice('Local session cleared. Server logout was not confirmed.')
    } finally {
      setUser(null)
      setRoot(null)
      setPage('overview')
    }
  }

  if (!user) {
    return (
      <LoginScreen
        notice={notice}
        onLogin={profile => {
          setUser(profile)
          setNotice('')
          setPage('overview')
        }}
      />
    )
  }

  const allowedNavigation = navigation.filter(item =>
    user.role === 'ADMIN' || !['users', 'audit'].includes(item.id)
  )

  const moduleOperations = operations.filter(operation =>
    matchesModule(operation, page) &&
    (user.role !== 'VIEWER' || operation.method === 'get') &&
    (user.username !== 'recruiter_demo' ||
      [
        '/api/v1/transactions',
        '/api/v1/transactions/statistics',
        '/api/v1/fraud/model-info',
        '/api/v1/risk/assessments',
        '/api/v1/risk/alerts',
        '/api/v1/risk/reconciliations',
        '/api/v1/risk/analytics'
      ].includes(operation.path))
  )

  return (
    <div className="app-layout">
      <aside className={`sidebar ${mobileOpen ? 'open' : ''}`}>
        <div className="brand">
          <div className="brand-icon"><ShieldCheck size={26} /></div>
          <div>
            <strong>FinGuard 360</strong>
            <small>Risk Intelligence</small>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav>
          {allowedNavigation.map(item => (
            <button
              key={item.id}
              className={`nav-item ${page === item.id ? 'active' : ''}`}
              onClick={() => {
                setPage(item.id)
                setMobileOpen(false)
              }}
            >
              <item.icon size={19} />
              {item.label}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="user-profile">
            <UserRound size={22} />
            <div>
              <strong>{user.username === "swaroopnaidu" ? "SwaroopNaidu" : user.username}</strong>
              <small>{user.role}</small>
            </div>
          </div>

          <button className="secondary full" onClick={signOut}>
            <LogOut size={17} /> Sign out
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <button className="mobile-toggle icon-button" onClick={() => setMobileOpen(!mobileOpen)} aria-label="Toggle navigation">
            <Menu />
          </button>

          <span>Workspace / {navigation.find(item => item.id === page)?.label}</span>
          <div className="environment">
            {user.username === 'recruiter_demo'
              ? 'Public Demo'
              : 'FinGuard 360'}
          </div>
        </header>

        <main className="content">
          {schemaError && <div className="error">{schemaError}</div>}

          {page === 'overview' ? (
            <Dashboard operations={operations} user={user} />
          ) : page === 'analytics' ? (
            <AdvancedAnalytics />
          ) : (
            <>
              <div className="page-heading">
                <div>
                  <div className="eyebrow">OPERATIONAL WORKSPACE</div>
                  <h1>{navigation.find(item => item.id === page)?.label}</h1>
                  <p>Execute and inspect live FinGuard 360 API operations.</p>
                </div>
              </div>

              {!root && <div className="empty">Loading API schema...</div>}

              {root && moduleOperations.length === 0 && (
                <div className="empty">
                  No matching operations available for this module and role.
                </div>
              )}

              {moduleOperations.map(operation => (
                <OperationPanel
                  key={`${operation.method}:${operation.path}`}
                  operation={operation}
                  root={root}
                />
              ))}
            </>
          )}
        </main>
      </div>
    </div>
  )
}

export default App