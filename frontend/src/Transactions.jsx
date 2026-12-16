import { money } from "./api.js";

export default function Transactions({ txs, onDelete }) {
  return (
    <div className="card" style={{ marginTop: 16, overflowX: "auto" }}>
      <h3>Transactions</h3>
      <table>
        <thead>
          <tr>
            <th>Date</th><th>Category</th><th>Description</th><th>Amount</th><th />
          </tr>
        </thead>
        <tbody>
          {txs.map((t) => (
            <tr key={t.id}>
              <td>{t.date}</td>
              <td>{t.category}</td>
              <td>{t.description}</td>
              <td className={t.type === "income" ? "inc" : "exp"}>
                {t.type === "income" ? "+" : "−"}
                {money(t.amount)}
              </td>
              <td>
                <button className="ghost" onClick={() => onDelete(t.id)}>Delete</button>
              </td>
            </tr>
          ))}
          {!txs.length && (
            <tr><td colSpan="5" className="mute">No transactions this month.</td></tr>
          )}
        </tbody>
      </table>
    </div>
  );
}