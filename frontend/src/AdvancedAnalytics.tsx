import { useEffect, useMemo, useState } from 'react'

import {
  ResponsiveContainer,
  AreaChart, Area,
  BarChart, Bar,
  PieChart, Pie, Cell,
  XAxis, YAxis, Tooltip,
  CartesianGrid, Legend,
} from 'recharts'

import {
  RefreshCw, Download, Wallet,
  Activity, ArrowLeftRight, ShieldCheck,
} from 'lucide-react'

import { api, errorMessage } from './api'

interface Transaction {
  id: string
  account_id: string
  amount: string | number
  currency: string
  status: string
  payment_method?: string
  merchant_category?: string
  transaction_timestamp: string
  is_fraud?: boolean | null
}

const money = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  maximumFractionDigits: 2,
})

const number = new Intl.NumberFormat('en-IN')

const colors = [
  '#22d3ee', '#818cf8', '#34d399',
  '#fbbf24', '#fb7185', '#a78bfa',
]

const tooltip = {
  background: '#172337',
  border: '1px solid #334155',
  borderRadius: 8,
  color: '#e2e8f0',
}

function Metric({ label, value, icon: Icon }: any) {
  return (
    <article className="metric">
      <div className="metric-top">
        <span>{label}</span>
        <Icon size={21} />
      </div>
      <strong>{value}</strong>
    </article>
  )
}

export default function AdvancedAnalytics() {
  const [rows, setRows] = useState<Transaction[]>([])
  const [days, setDays] = useState(30)
  const [loading, setLoading] = useState(false)
  const [loaded, setLoaded] = useState(false)
  const [error, setError] = useState('')
  const [partial, setPartial] = useState(false)
  const [updated, setUpdated] = useState('')

  async function load() {
    setLoading(true)
    setError('')

    try {
      const collected: Transaction[] = []
      let expected = 0

      for (let page = 1; page <= 100; page++) {
        const response = await api.get('/transactions', {
          params: {
            page,
            page_size: 100,
            currency: 'INR',
          },
        })

        const batch = response.data.transactions

        if (!Array.isArray(batch)) {
          throw new Error('Unexpected transaction response')
        }

        expected = Number(response.data.total)

        if (!Number.isFinite(expected)) {
          throw new Error('Transaction total unavailable')
        }

        collected.push(...batch)

        if (
          batch.length === 0 ||
          collected.length >= expected
        ) break
      }

      const unique = Array.from(
        new Map(collected.map(row => [row.id, row])).values()
      )

      setRows(unique)
      setPartial(unique.length < expected)
      setUpdated(new Date().toLocaleString('en-IN'))
      setLoaded(true)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load()
  }, [])

  const filtered = useMemo(() => {
    const now = Date.now()
    const cutoff = now - days * 86400000

    return rows.filter(row => {
      const timestamp = new Date(
        row.transaction_timestamp
      ).getTime()

      return row.currency === 'INR' &&
        timestamp >= cutoff &&
        timestamp <= now
    })
  }, [rows, days])

  const stats = useMemo(() => {
    const daily: Record<string, {
      date: string
      volume: number
      count: number
    }> = {}

    const statuses: Record<string, number> = {}
    const methods: Record<string, number> = {}
    const categories: Record<string, number> = {}

    let volume = 0
    let completed = 0
    let classified = 0
    let fraud = 0

    for (const row of filtered) {
      const amount = Number(row.amount)

      if (!Number.isFinite(amount)) continue

      volume += amount

      if (row.status === 'completed') completed++

      if (typeof row.is_fraud === 'boolean') {
        classified++
        if (row.is_fraud) fraud++
      }

      const date = new Date(
        row.transaction_timestamp
      ).toISOString().slice(0, 10)

      if (!daily[date]) {
        daily[date] = { date, volume: 0, count: 0 }
      }

      daily[date].volume += amount
      daily[date].count++

      const status = row.status || 'unknown'
      const method = row.payment_method || 'unknown'
      const category = row.merchant_category || 'unknown'

      statuses[status] = (statuses[status] || 0) + 1
      methods[method] = (methods[method] || 0) + 1
      categories[category] =
        (categories[category] || 0) + amount
    }

    const entries = (data: Record<string, number>) =>
      Object.entries(data).map(([name, value]) => ({
        name, value,
      }))

    return {
      volume,
      completed,
      classified,
      fraud,
      daily: Object.values(daily).sort(
        (a, b) => a.date.localeCompare(b.date)
      ),
      statuses: entries(statuses),
      methods: entries(methods),
      categories: entries(categories).sort(
        (a, b) => b.value - a.value
      ),
    }
  }, [filtered])

  function exportCSV() {
    const columns = [
      'id',
      'account_id',
      'amount',
      'currency',
      'status',
      'payment_method',
      'merchant_category',
      'transaction_timestamp',
      'is_fraud',
    ] as const

    function escape(value: unknown) {
      let text = String(value ?? '')

      // Prevent spreadsheet formula injection.
      if (/^[\s]*[=+\-@]/.test(text)) {
        text = "'" + text
      }

      return '"' + text.replaceAll('"', '""') + '"'
    }

    const csv = [
      columns.join(','),
      ...filtered.map(row =>
        columns.map(column => escape(row[column])).join(',')
      ),
    ].join('\r\n')

    const blob = new Blob([csv], {
      type: 'text/csv;charset=utf-8;',
    })

    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')

    anchor.href = url
    anchor.download = `finguard-transactions-${days}days.csv`
    anchor.click()

    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  const completionRate = filtered.length
    ? `${(stats.completed / filtered.length * 100).toFixed(1)}%`
    : 'N/A'

  return (
    <div className="advanced-analytics">

      <div className="page-heading">
        <div>
          <div className="eyebrow">FINANCIAL ANALYTICS</div>
          <h1>Transaction intelligence</h1>
          <p>Financial activity and operational risk insights.</p>
        </div>

        <div className="analytics-actions">
          <button
            className="secondary"
            onClick={load}
            disabled={loading}
          >
            <RefreshCw
              size={17}
              className={loading ? 'spinner' : ''}
            />
            Refresh
          </button>

          <button
            className="secondary"
            onClick={exportCSV}
            disabled={!filtered.length || loading}
          >
            <Download size={17} />
            Export CSV
          </button>
        </div>
      </div>

      <div className="analytics-toolbar">
        <div className="periods">
          {[7, 14, 30, 90].map(period => (
            <button
              key={period}
              className={`period-button ${
                days === period ? 'selected' : ''
              }`}
              onClick={() => setDays(period)}
            >
              {period} days
            </button>
          ))}
        </div>

        <small className="muted">
          {updated ? `Updated: ${updated}` : 'Not loaded'}
        </small>
      </div>

      <div className="demo-notice">
        Development environment: includes synthetic
        demonstration transactions, not actual customer funds.
        Daily charts use UTC dates.
      </div>

      {error && <div className="error">{error}</div>}

      {partial && (
        <div className="error">
          Partial dataset: analytics and exports cover
          only the retrieved records.
        </div>
      )}

      {!loaded ? (
        <div className="empty">
          {loading ? 'Loading financial data...' : 'Data unavailable'}
        </div>
      ) : (
        <>
          <div className="metrics">
            <Metric
              label="Transactions"
              value={number.format(filtered.length)}
              icon={ArrowLeftRight}
            />

            <Metric
              label="Gross transaction volume"
              value={money.format(stats.volume)}
              icon={Wallet}
            />

            <Metric
              label="Completion rate"
              value={completionRate}
              icon={Activity}
            />

            <Metric
              label="Fraud among classified records"
              value={stats.classified ? stats.fraud : 'Not classified'}
              icon={ShieldCheck}
            />
          </div>

          <section className="panel">
            <h2>Daily transaction volume</h2>
            <p className="muted">
              Gross INR amounts, including all transaction statuses.
            </p>

            <ResponsiveContainer width="100%" height={320}>
              <AreaChart data={stats.daily}>
                <defs>
                  <linearGradient
                    id="analyticsFill"
                    x1="0" y1="0" x2="0" y2="1"
                  >
                    <stop
                      offset="5%"
                      stopColor="#22d3ee"
                      stopOpacity={0.4}
                    />
                    <stop
                      offset="95%"
                      stopColor="#22d3ee"
                      stopOpacity={0.02}
                    />
                  </linearGradient>
                </defs>

                <CartesianGrid
                  stroke="#263449"
                  strokeDasharray="3 3"
                />

                <XAxis
                  dataKey="date"
                  stroke="#94a3b8"
                  tick={{ fontSize: 11 }}
                />

                <YAxis stroke="#94a3b8" />

                <Tooltip
                  contentStyle={tooltip}
                  formatter={value => money.format(Number(value))}
                />

                <Area
                  type="monotone"
                  dataKey="volume"
                  name="Gross volume"
                  stroke="#22d3ee"
                  strokeWidth={2}
                  fill="url(#analyticsFill)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </section>

          <div className="analytics-grid">

            <section className="panel">
              <h2>Transaction status distribution</h2>

              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={stats.statuses}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={65}
                    outerRadius={100}
                    paddingAngle={3}
                  >
                    {stats.statuses.map((entry, index) => (
                      <Cell
                        key={entry.name}
                        fill={colors[index % colors.length]}
                      />
                    ))}
                  </Pie>

                  <Tooltip contentStyle={tooltip} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </section>

            <section className="panel">
              <h2>Payment method distribution</h2>

              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={stats.methods}>
                  <CartesianGrid
                    stroke="#263449"
                    strokeDasharray="3 3"
                  />

                  <XAxis
                    dataKey="name"
                    stroke="#94a3b8"
                    tick={{ fontSize: 10 }}
                  />

                  <YAxis
                    stroke="#94a3b8"
                    allowDecimals={false}
                  />

                  <Tooltip contentStyle={tooltip} />

                  <Bar
                    dataKey="value"
                    name="Transactions"
                    fill="#818cf8"
                    radius={[5, 5, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </section>

          </div>

          <section className="panel">
            <h2>Volume by merchant category</h2>

            <ResponsiveContainer width="100%" height={400}>
              <BarChart
                data={stats.categories}
                layout="vertical"
              >
                <CartesianGrid
                  stroke="#263449"
                  strokeDasharray="3 3"
                />

                <XAxis type="number" stroke="#94a3b8" />

                <YAxis
                  type="category"
                  dataKey="name"
                  width={110}
                  stroke="#94a3b8"
                  tick={{ fontSize: 11 }}
                />

                <Tooltip
                  contentStyle={tooltip}
                  formatter={value => money.format(Number(value))}
                />

                <Bar
                  dataKey="value"
                  name="Gross volume"
                  fill="#34d399"
                  radius={[0, 5, 5, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </section>

          <section className="panel">
            <h2>Daily transaction activity</h2>

            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={stats.daily}>
                <CartesianGrid
                  stroke="#263449"
                  strokeDasharray="3 3"
                />

                <XAxis
                  dataKey="date"
                  stroke="#94a3b8"
                  tick={{ fontSize: 10 }}
                />

                <YAxis
                  stroke="#94a3b8"
                  allowDecimals={false}
                />

                <Tooltip contentStyle={tooltip} />

                <Bar
                  dataKey="count"
                  name="Transactions"
                  fill="#22d3ee"
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </section>

          <section className="panel">
            <h2>Fraud classification coverage</h2>

            <div className="result-grid">

              <div className="result-field">
                <small>Classified transactions</small>
                <strong>{stats.classified}</strong>
              </div>

              <div className="result-field">
                <small>Unclassified transactions</small>
                <strong>
                  {filtered.length - stats.classified}
                </strong>
              </div>

              <div className="result-field">
                <small>Classification coverage</small>
                <strong>
                  {filtered.length
                    ? `${(
                        stats.classified /
                        filtered.length * 100
                      ).toFixed(2)}%`
                    : 'N/A'}
                </strong>
              </div>

              <div className="result-field">
                <small>Fraud rate among classified</small>
                <strong>
                  {stats.classified
                    ? `${(
                        stats.fraud /
                        stats.classified * 100
                      ).toFixed(2)}%`
                    : 'Unavailable'}
                </strong>
              </div>

            </div>

            <p className="muted" style={{ marginTop: 20 }}>
              Unclassified transactions are not assumed
              to be legitimate.
            </p>
          </section>
        </>
      )}

    </div>
  )
}