import { useState } from "react";
import { API, api } from "./api.js";

export default function Auth({ onToken }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");

  const submit = async () => {
    setErr("");
    try {
      if (mode === "register") {
        const r = await api("/auth/register", null, "POST", { email, password });
        onToken(r.access_token);
      } else {
        const res = await fetch(API + "/auth/login", {
          method: "POST",
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
          body: new URLSearchParams({ username: email, password }),
        });
        if (!res.ok) throw new Error("Wrong email or password");
        onToken((await res.json()).access_token);
      }
    } catch (e) {
      setErr(e.message);
    }
  };

  const onEnter = (e) => e.key === "Enter" && submit();
  const toggle = (e) => {
    e.preventDefault();
    setMode(mode === "login" ? "register" : "login");
  };
  const isLogin = mode === "login";

  return (
    <div className="login-page">
      <div className="login-brand">
        <h1>💰 ExpenseWise</h1>
        <p>Smart money management, powered by AI.</p>
        <ul>
          <li>📊 Visual dashboards of your spending</li>
          <li>🎯 Monthly budgets with live progress</li>
          <li>🤖 AI insights and saving tips</li>
          <li>🔒 Secure, private, JWT-protected</li>
        </ul>
      </div>
      <div className="login-card">
        <h2>{isLogin ? "Welcome back" : "Create your account"}</h2>
        <p className="mute">
          {isLogin ? "Log in to continue" : "Start tracking in under a minute"}
        </p>
        <input
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          onKeyDown={onEnter}
        />
        <input
          type="password"
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          onKeyDown={onEnter}
        />
        {err && <p className="err">{err}</p>}
        <button className="login-btn" onClick={submit}>
          {isLogin ? "Log in" : "Create account"}
        </button>
        <a href="#" className="switch" onClick={toggle}>
          {isLogin ? "Need an account?" : "Have an account?"}
        </a>
      </div>
    </div>
  );
}