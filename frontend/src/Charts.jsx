import {
  PieChart, Pie, Cell, Tooltip, Legend,
  BarChart, Bar, XAxis, YAxis, ResponsiveContainer,
} from "recharts";

const COLORS = ["#4f46e5", "#16a34a", "#f59e0b", "#dc2626", "#0ea5e9", "#a855f7", "#14b8a6"];

export default function Charts({ dash }) {
  return (
    <div className="grid g2" style={{ marginTop: 16 }}>
      <div className="card">
        <h3>Spending by category</h3>
        <ResponsiveContainer width="100%" height={250}>
          <PieChart>
            <Pie data={dash.by_category} dataKey="value" nameKey="name" outerRadius={90} label>
              {dash.by_category.map((_, i) => (
                <Cell key={i} fill={COLORS[i % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip />
            <Legend />
          </PieChart>
        </ResponsiveContainer>
      </div>
      <div className="card">
        <h3>Income vs expenses (6 months)</h3>
        <ResponsiveContainer width="100%" height={250}>
          <BarChart data={dash.trend}>
            <XAxis dataKey="month" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Bar dataKey="income" fill="#16a34a" />
            <Bar dataKey="expense" fill="#dc2626" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}