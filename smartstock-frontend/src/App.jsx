import { useState, useEffect } from "react";
import {
  LineChart, Line, XAxis, YAxis, Tooltip,
  ResponsiveContainer, Legend, CartesianGrid
} from "recharts";

const API = "http://localhost:8000";

export default function App() {
  const [products, setProducts] = useState([]);
  const [inventory, setInventory] = useState([]);
  const [forecast, setForecast] = useState([]);
  const [recs, setRecs] = useState([]);
  const [summary, setSummary] = useState({});
  const [selected, setSelected] = useState(1);
  const [selName, setSelName] = useState("Whole Milk");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([
      fetch(`${API}/products`).then(r => r.json()),
      fetch(`${API}/inventory`).then(r => r.json()),
      fetch(`${API}/recommendations`).then(r => r.json()),
      fetch(`${API}/summary`).then(r => r.json()),
    ])
      .then(([p, inv, rec, sum]) => {
        setProducts(p);
        setInventory(inv);
        setRecs(rec);
        setSummary(sum);
        setLoading(false);
      })
      .catch(err => {
        setError("Cannot connect to API. Make sure uvicorn is running on port 8000.");
        setLoading(false);
      });
  }, []);

  useEffect(() => {
    fetch(`${API}/forecast/${selected}`)
      .then(r => r.json())
      .then(d => setForecast(d.forecast || []));
  }, [selected]);

  const statusColor = {
    critical: "#E24B4A",
    warning: "#F59E0B",
    overstock: "#10B981",
    ok: "#3B82F6"
  };

  const urgencyIcon = {
    critical: "🚨",
    high: "⚠️",
    low: "💡",
    normal: "✅"
  };

  if (loading) return (
    <div style={{
      display: "flex", alignItems: "center", justifyContent: "center",
      height: "100vh", flexDirection: "column", gap: "12px",
      fontFamily: "sans-serif", background: "#0f172a", color: "white"
    }}>
      <div style={{ fontSize: "32px" }}>🧠</div>
      <div style={{ fontSize: "18px", fontWeight: "600" }}>Loading SmartStock AI...</div>
      <div style={{ fontSize: "13px", color: "#94a3b8" }}>Connecting to backend</div>
    </div>
  );

  if (error) return (
    <div style={{
      display: "flex", alignItems: "center", justifyContent: "center",
      height: "100vh", flexDirection: "column", gap: "12px",
      fontFamily: "sans-serif", background: "#0f172a", color: "white"
    }}>
      <div style={{ fontSize: "32px" }}>❌</div>
      <div style={{ fontSize: "18px", fontWeight: "600", color: "#E24B4A" }}>Connection Error</div>
      <div style={{ fontSize: "13px", color: "#94a3b8", maxWidth: "400px", textAlign: "center" }}>{error}</div>
      <code style={{
        background: "#1e293b", padding: "8px 16px", borderRadius: "8px",
        fontSize: "12px", color: "#7dd3fc"
      }}>
        uvicorn api.main:app --reload --port 8000
      </code>
    </div>
  );

  return (
    <div style={{
      fontFamily: "'Segoe UI', sans-serif", background: "#0f172a",
      minHeight: "100vh", color: "white", padding: "24px"
    }}>
      <div style={{ maxWidth: "1100px", margin: "0 auto" }}>

        {/* ── Header ── */}
        <div style={{
          display: "flex", justifyContent: "space-between",
          alignItems: "center", marginBottom: "28px", flexWrap: "wrap", gap: "12px"
        }}>
          <div>
            <h1 style={{
              fontSize: "26px", fontWeight: "700", margin: 0,
              background: "linear-gradient(90deg,#60a5fa,#a78bfa)",
              WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent"
            }}>
              SmartStock AI
            </h1>
            <p style={{ color: "#94a3b8", margin: "4px 0 0", fontSize: "13px" }}>
              AI-based demand forecasting · Retail Inventory Optimization
            </p>
          </div>
          <div style={{
            background: "#1e293b", padding: "6px 14px", borderRadius: "20px",
            fontSize: "12px", color: "#4ade80", border: "1px solid #166534"
          }}>
            ● Live · {new Date().toLocaleDateString()}
          </div>
        </div>

        {/* ── Summary Cards ── */}
        <div style={{
          display: "grid", gridTemplateColumns: "repeat(4,1fr)",
          gap: "12px", marginBottom: "24px"
        }}>
          {[
            { label: "Total Products", value: summary.total_products, color: "#60a5fa", icon: "📦" },
            { label: "Critical", value: summary.critical, color: "#f87171", icon: "🚨" },
            { label: "Warnings", value: summary.warning, color: "#fbbf24", icon: "⚠️" },
            { label: "Overstock", value: summary.overstock, color: "#34d399", icon: "📈" },
          ].map(c => (
            <div key={c.label}
              style={{
                background: "#1e293b", borderRadius: "12px", padding: "18px",
                borderLeft: `4px solid ${c.color}`
              }}>
              <div style={{
                fontSize: "11px", color: "#94a3b8", textTransform: "uppercase",
                letterSpacing: "0.05em", marginBottom: "6px"
              }}>
                {c.icon} {c.label}
              </div>
              <div style={{ fontSize: "30px", fontWeight: "700", color: c.color }}>
                {c.value ?? "—"}
              </div>
            </div>
          ))}
        </div>

        {/* ── Forecast Chart ── */}
        <div style={{
          background: "#1e293b", borderRadius: "14px",
          padding: "20px", marginBottom: "20px"
        }}>
          <div style={{
            display: "flex", justifyContent: "space-between",
            alignItems: "center", marginBottom: "16px", flexWrap: "wrap", gap: "10px"
          }}>
            <h2 style={{ fontSize: "15px", fontWeight: "600", margin: 0 }}>
              📊 7-Day Demand Forecast — <span style={{ color: "#60a5fa" }}>{selName}</span>
            </h2>
            <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
              {products.map(p => (
                <button key={p.id} onClick={() => { setSelected(p.id); setSelName(p.name); }}
                  style={{
                    padding: "5px 14px", borderRadius: "20px", border: "none",
                    cursor: "pointer", fontSize: "12px", transition: "all 0.2s",
                    background: selected === p.id ? "#3b82f6" : "#334155",
                    color: selected === p.id ? "white" : "#94a3b8",
                    fontWeight: selected === p.id ? "600" : "400"
                  }}>
                  {p.name}
                </button>
              ))}
            </div>
          </div>
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={forecast}
              margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#94a3b8" }} />
              <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} />
              <Tooltip
                contentStyle={{
                  background: "#0f172a", border: "1px solid #334155",
                  borderRadius: "8px", fontSize: "12px"
                }}
                labelStyle={{ color: "#e2e8f0" }} />
              <Legend wrapperStyle={{ fontSize: "12px", color: "#94a3b8" }} />
              <Line type="monotone" dataKey="predicted" stroke="#60a5fa"
                strokeWidth={2.5} dot={{ r: 4 }} name="AI Forecast" />
              <Line type="monotone" dataKey="upper" stroke="#fbbf24"
                strokeDasharray="5 4" dot={false} strokeWidth={1.5} name="Upper bound" />
              <Line type="monotone" dataKey="lower" stroke="#fbbf24"
                strokeDasharray="5 4" dot={false} strokeWidth={1.5} name="Lower bound" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* ── Bottom Grid ── */}
        <div style={{
          display: "grid", gridTemplateColumns: "1fr 1fr",
          gap: "16px"
        }}>

          {/* Inventory Table */}
          <div style={{ background: "#1e293b", borderRadius: "14px", padding: "20px" }}>
            <h2 style={{ fontSize: "15px", fontWeight: "600", margin: "0 0 14px" }}>
              🗃️ Inventory Status
            </h2>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "13px" }}>
              <thead>
                <tr>
                  {["Product", "Stock", "Days", "Status"].map(h => (
                    <th key={h} style={{
                      textAlign: "left", padding: "6px 8px",
                      color: "#64748b", fontWeight: "500",
                      borderBottom: "1px solid #334155",
                      fontSize: "11px", textTransform: "uppercase"
                    }}>
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {inventory.map(item => (
                  <tr key={item.product_id}
                    style={{
                      borderBottom: "1px solid #1e293b",
                      cursor: "pointer"
                    }}
                    onClick={() => { setSelected(item.product_id); setSelName(item.name); }}>
                    <td style={{ padding: "10px 8px", fontWeight: "500" }}>{item.name}</td>
                    <td style={{ padding: "10px 8px", color: "#94a3b8" }}>
                      {item.stock} {item.unit}
                    </td>
                    <td style={{ padding: "10px 8px", color: "#94a3b8" }}>
                      {item.days_remaining}d
                    </td>
                    <td style={{ padding: "10px 8px" }}>
                      <span style={{
                        padding: "3px 10px", borderRadius: "99px",
                        fontSize: "11px", fontWeight: "600",
                        background: (statusColor[item.status] || "#3b82f6") + "22",
                        color: statusColor[item.status] || "#3b82f6"
                      }}>
                        {item.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p style={{ fontSize: "11px", color: "#475569", marginTop: "10px" }}>
              💡 Click a row to view its forecast
            </p>
          </div>

          {/* Recommendations */}
          <div style={{ background: "#1e293b", borderRadius: "14px", padding: "20px" }}>
            <h2 style={{ fontSize: "15px", fontWeight: "600", margin: "0 0 14px" }}>
              🤖 AI Recommendations
            </h2>
            {recs.length === 0 ? (
              <div style={{
                textAlign: "center", padding: "30px 0",
                color: "#4ade80", fontSize: "14px"
              }}>
                ✅ All products are well stocked!
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                {recs.map((r, i) => (
                  <div key={i} style={{
                    padding: "12px 14px", borderRadius: "10px",
                    background: "#0f172a", fontSize: "13px",
                    borderLeft: `4px solid ${statusColor[r.urgency] || "#60a5fa"}`
                  }}>
                    <div style={{ fontWeight: "600", marginBottom: "4px", fontSize: "13px" }}>
                      {urgencyIcon[r.urgency] || "📌"} {r.product}
                      <span style={{
                        marginLeft: "8px", fontSize: "10px", padding: "2px 8px",
                        borderRadius: "99px", fontWeight: "500",
                        background: (statusColor[r.urgency] || "#60a5fa") + "22",
                        color: statusColor[r.urgency] || "#60a5fa"
                      }}>
                        {r.urgency}
                      </span>
                    </div>
                    <div style={{ color: "#94a3b8", lineHeight: "1.5" }}>{r.reason}</div>
                    {r.action === "reorder" && r.quantity > 0 && (
                      <div style={{
                        marginTop: "8px", color: "#60a5fa",
                        fontWeight: "600", fontSize: "12px"
                      }}>
                        → Order {r.quantity} units
                      </div>
                    )}
                    {r.action === "markdown" && (
                      <div style={{
                        marginTop: "8px", color: "#34d399",
                        fontWeight: "600", fontSize: "12px"
                      }}>
                        → Apply 15–20% markdown today
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* ── Footer ── */}
        <div style={{
          textAlign: "center", marginTop: "24px",
          color: "#475569", fontSize: "12px"
        }}>
          SmartStock AI · XGBoost demand forecasting · Built with FastAPI + React
        </div>
      </div>
    </div>
  );
}