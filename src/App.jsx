import { useState, useEffect } from "react";
import {
    LineChart, Line, XAxis, YAxis, Tooltip,
    ResponsiveContainer, ReferenceLine, Legend
} from "recharts";

const API = "http://localhost:8000";

export default function App() {
    const [products, setProducts] = useState([]);
    const [inventory, setInventory] = useState([]);
    const [forecast, setForecast] = useState([]);
    const [recs, setRecs] = useState([]);
    const [summary, setSummary] = useState({});
    const [selected, setSelected] = useState(1);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        Promise.all([
            fetch(`${API}/products`).then(r => r.json()),
            fetch(`${API}/inventory`).then(r => r.json()),
            fetch(`${API}/recommendations`).then(r => r.json()),
            fetch(`${API}/summary`).then(r => r.json()),
        ]).then(([p, inv, rec, sum]) => {
            setProducts(p);
            setInventory(inv);
            setRecs(rec);
            setSummary(sum);
            setLoading(false);
        });
    }, []);

    useEffect(() => {
        fetch(`${API}/forecast/${selected}`)
            .then(r => r.json())
            .then(d => setForecast(d.forecast || []));
    }, [selected]);

    const statusColor = {
        critical: "#E24B4A", warning: "#F59E0B",
        overstock: "#10B981", ok: "#3B82F6"
    };

    if (loading) return (
        <div style={{
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            height: '100vh', fontSize: '18px'
        }}>
            Loading SmartStock AI...
        </div>
    );

    return (
        <div style={{
            fontFamily: 'sans-serif', padding: '24px',
            maxWidth: '1100px', margin: '0 auto'
        }}>

            {/* Header */}
            <div style={{ marginBottom: '24px' }}>
                <h1 style={{ fontSize: '24px', fontWeight: '600', margin: 0 }}>
                    SmartStock AI 🧠
                </h1>
                <p style={{ color: '#666', margin: '4px 0 0' }}>
                    AI-based demand forecasting for retail inventory
                </p>
            </div>

            {/* Summary cards */}
            <div style={{
                display: 'grid', gridTemplateColumns: 'repeat(4,1fr)',
                gap: '12px', marginBottom: '24px'
            }}>
                {[
                    { label: 'Total Products', value: summary.total_products, color: '#3B82F6' },
                    { label: 'Critical', value: summary.critical, color: '#E24B4A' },
                    { label: 'Warnings', value: summary.warning, color: '#F59E0B' },
                    { label: 'Overstock', value: summary.overstock, color: '#10B981' },
                ].map(c => (
                    <div key={c.label} style={{
                        background: '#f8f9fa', borderRadius: '10px',
                        padding: '16px', borderLeft: `4px solid ${c.color}`
                    }}>
                        <div style={{ fontSize: '28px', fontWeight: '700', color: c.color }}>
                            {c.value}
                        </div>
                        <div style={{ fontSize: '13px', color: '#666' }}>{c.label}</div>
                    </div>
                ))}
            </div>

            {/* Forecast chart */}
            <div style={{
                background: '#f8f9fa', borderRadius: '12px',
                padding: '20px', marginBottom: '24px'
            }}>
                <h2 style={{ fontSize: '16px', marginBottom: '12px' }}>
                    7-Day Demand Forecast
                </h2>
                <div style={{
                    display: 'flex', gap: '8px', marginBottom: '16px',
                    flexWrap: 'wrap'
                }}>
                    {products.map(p => (
                        <button key={p.id} onClick={() => setSelected(p.id)}
                            style={{
                                padding: '6px 14px', borderRadius: '20px', border: 'none',
                                cursor: 'pointer', fontSize: '13px',
                                background: selected === p.id ? '#3B82F6' : '#e2e8f0',
                                color: selected === p.id ? 'white' : '#333'
                            }}>
                            {p.name}
                        </button>
                    ))}
                </div>
                <ResponsiveContainer width="100%" height={250}>
                    <LineChart data={forecast}>
                        <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Legend />
                        <Line type="monotone" dataKey="predicted"
                            stroke="#3B82F6" strokeWidth={2} dot={true} name="Forecast" />
                        <Line type="monotone" dataKey="upper"
                            stroke="#F59E0B" strokeDasharray="4 4"
                            dot={false} name="Upper bound" />
                        <Line type="monotone" dataKey="lower"
                            stroke="#F59E0B" strokeDasharray="4 4"
                            dot={false} name="Lower bound" />
                    </LineChart>
                </ResponsiveContainer>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>

                {/* Inventory table */}
                <div style={{ background: '#f8f9fa', borderRadius: '12px', padding: '20px' }}>
                    <h2 style={{ fontSize: '16px', marginBottom: '12px' }}>Inventory Status</h2>
                    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
                        <thead>
                            <tr style={{ borderBottom: '2px solid #e2e8f0' }}>
                                {['Product', 'Stock', 'Days left', 'Status'].map(h => (
                                    <th key={h} style={{
                                        textAlign: 'left', padding: '6px 8px',
                                        color: '#666', fontWeight: '500'
                                    }}>{h}</th>
                                ))}
                            </tr>
                        </thead>
                        <tbody>
                            {inventory.map(item => (
                                <tr key={item.product_id}
                                    style={{ borderBottom: '1px solid #e2e8f0' }}>
                                    <td style={{ padding: '8px' }}>{item.name}</td>
                                    <td style={{ padding: '8px' }}>{item.stock} {item.unit}</td>
                                    <td style={{ padding: '8px' }}>{item.days_remaining}d</td>
                                    <td style={{ padding: '8px' }}>
                                        <span style={{
                                            padding: '2px 10px', borderRadius: '99px',
                                            fontSize: '11px', fontWeight: '600',
                                            background: statusColor[item.status] + '22',
                                            color: statusColor[item.status]
                                        }}>
                                            {item.status}
                                        </span>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>

                {/* Recommendations */}
                <div style={{ background: '#f8f9fa', borderRadius: '12px', padding: '20px' }}>
                    <h2 style={{ fontSize: '16px', marginBottom: '12px' }}>
                        AI Recommendations
                    </h2>
                    {recs.length === 0
                        ? <p style={{ color: '#666', fontSize: '13px' }}>
                            All products are well stocked ✅
                        </p>
                        : recs.map((r, i) => (
                            <div key={i} style={{
                                padding: '12px', marginBottom: '8px',
                                borderRadius: '8px', fontSize: '13px',
                                borderLeft: `4px solid ${statusColor[r.urgency] || '#3B82F6'}`,
                                background: 'white'
                            }}>
                                <div style={{ fontWeight: '600', marginBottom: '4px' }}>
                                    {r.urgency === 'critical' ? '🚨' :
                                        r.urgency === 'high' ? '⚠️' : '💡'} {r.product}
                                </div>
                                <div style={{ color: '#555' }}>{r.reason}</div>
                                {r.action === 'reorder' && r.quantity > 0 && (
                                    <div style={{ marginTop: '6px', color: '#3B82F6', fontWeight: '500' }}>
                                        → Order {r.quantity} units
                                    </div>
                                )}
                            </div>
                        ))}
                </div>
            </div>
        </div>
    );
}