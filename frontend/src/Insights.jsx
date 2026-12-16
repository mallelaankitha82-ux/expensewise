import { useState, useEffect } from "react";
import { api } from "./api.js";

export default function Insights({ token, month }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setText("");
  }, [month]);

  const run = async () => {
    setBusy(true);
    try {
      const r = await api(`/ai/insights/${month}`, token, "POST");
      setText(r.insights);
    } catch (e) {
      setText(e.message);
    }
    setBusy(false);
  };

  return (
    <div className="card">
      <h3>AI spending insights</h3>
      <button onClick={run} disabled={busy}>
        {busy ? "Analysing..." : "Analyse this month"}
      </button>
      <p className="ai">
        {text || "Get a summary, spending patterns and saving tips powered by Google Gemini."}
      </p>
    </div>
  );
}