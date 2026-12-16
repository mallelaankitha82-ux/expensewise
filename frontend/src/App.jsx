import { useState, useEffect, useCallback } from "react";
import { api, money } from "./api.js";
import Auth from "./Auth.jsx";
import Charts from "./Charts.jsx";
import AddPanel from "./AddPanel.jsx";
import Insights from "./Insights.jsx";
import Transactions from "./Transactions.jsx";

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("token") || "");
  const [month, setMonth] = useState(new Date().toISOString().slice(0, 7));
  const [dash, setDash] = useState(null);
  const [txs, setTxs] = useState([]);
  const [cats, setCats] = useState([]);
  const [budget, setBudget] = useState("");

  const login = (t) => {
    localStorage.setItem("token", t);
    setToken(t);
  };
  const logout = () => {
    localStorage.removeItem("token");
    setToken("");
  };

  const load = useCallback(async () => {
    try {
      const [d, t, c] = await Promise.all([
        api(`/dashboard/${month}`, token),
        api(`/transactions?month=${month}`, token),
        api("/categories", token),
      ]);
      setDash(d);
      setTxs(t);
      setCats(c);
      setBudget(d.budget || "");
    } catch (e) {
      if (e.message.includes("token")) logout();
    }
  }, [month, token]);

  useEffect(() => {
    if (token) load();
  }, [token, load]);

  if (!token) return <Auth onToken={login} />;

  const delTx = async (id) => {
    await api(`/transactions/${id}`, token, "DELETE");
    load();
  };
  const saveBudget = async () => {
    await api(`/budget/${month}`, token, "PUT", { amount: +budget || 0 });
    load();
  };

  const pct = dash?.budget ? Math.min(100, (dash.expense / dash.budget) * 100) : 0;

  return (
    <div className="wrap">
      <div className="bar">
        <h2 style={{ margin: 0 }}>ExpenseWise</h2>
        <div className="row" style={{ margin: 0 }}>
          <input type="month" value={month} onChange={(e) => setMonth(e.target.value)} />
          <button className="ghost" onClick={logout}>Log out</button>
        </div>
      </div>

      {dash && (
        <>
          <div className="grid g4">
            <div className="card">
              <div className="mute">Income</div>
              <div className="big inc">{money(dash.income)}</div>
            </div>
            <div className="card">
              <div className="mute">Expenses</div>
              <div className="big exp">{money(dash.expense)}</div>
            </div>
            <div className="card">
              <div className="mute">Balance</div>
              <div className="big">{money(dash.balance)}</div>
            </div>
            <div className="card">
              <div className="mute">Monthly budget</div>
              <div className="row" style={{ margin: "6px 0 0" }}>
                <input
                  type="number"
                  placeholder="Set budget"
                  value={budget}
                  onChange={(e) => setBudget(e.target.value)}
                />
                <button onClick={saveBudget}>Save</button>
              </div>
              {dash.budget > 0 && (
                <>
                  <div className="prog">
                    <div
                      style={{
                        width: pct + "%",
                        background: pct >= 100 ? "var(--bad)" : undefined,
                      }}
                    />
                  </div>
                  <div className="mute">{pct.toFixed(0)}% used</div>
                </>
              )}
            </div>
          </div>
          <Charts dash={dash} />
        </>
      )}

      <div className="grid g2" style={{ marginTop: 16 }}>
        <AddPanel token={token} cats={cats} reload={load} />
        <Insights token={token} month={month} />
      </div>

      <Transactions txs={txs} onDelete={delTx} />
    </div>
  );
}