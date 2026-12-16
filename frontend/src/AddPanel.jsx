import { useState } from "react";
import { api } from "./api.js";

const today = () => new Date().toISOString().slice(0, 10);

export default function AddPanel({ token, cats, reload }) {
  const [form, setForm] = useState({
    type: "expense", amount: "", description: "", date: today(), category_id: "",
  });
  const [newCat, setNewCat] = useState("");
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const addTx = async () => {
    if (!form.amount) return;
    const body = {
      ...form,
      amount: +form.amount,
      category_id: form.category_id ? +form.category_id : null,
    };
    await api("/transactions", token, "POST", body);
    setForm({ ...form, amount: "", description: "" });
    reload();
  };

  const addCat = async () => {
    if (!newCat) return;
    await api("/categories", token, "POST", { name: newCat });
    setNewCat("");
    reload();
  };

  const delCat = async (id) => {
    await api(`/categories/${id}`, token, "DELETE");
    reload();
  };

  return (
    <div className="card">
      <h3>Add transaction</h3>
      <div className="row">
        <select value={form.type} onChange={set("type")}>
          <option>expense</option>
          <option>income</option>
        </select>
        <input type="number" placeholder="Amount" value={form.amount} onChange={set("amount")} />
      </div>
      <div className="row">
        <input type="date" value={form.date} onChange={set("date")} />
        <select value={form.category_id} onChange={set("category_id")}>
          <option value="">Category</option>
          {cats.map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </select>
      </div>
      <div className="row">
        <input placeholder="Description" value={form.description} onChange={set("description")} />
        <button onClick={addTx}>Add</button>
      </div>

      <h3 style={{ marginTop: 16 }}>Categories</h3>
      <div className="row">
        <input placeholder="New category" value={newCat} onChange={(e) => setNewCat(e.target.value)} />
        <button onClick={addCat}>Add</button>
      </div>
      <div className="row">
        {cats.map((c) => (
          <span key={c.id} className="mute">
            {c.name}{" "}
            <a href="#" onClick={(e) => { e.preventDefault(); delCat(c.id); }}>×</a>
          </span>
        ))}
      </div>
    </div>
  );
}