import { useState } from "react";
import { Headset, Loader2, ShieldCheck, UserRound, Users } from "lucide-react";
import { clearAuthSession, login, registerCustomer } from "../services/api";

export default function Auth({ onAuthenticated }) {
  const [audience, setAudience] = useState("customer");
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  function chooseAudience(nextAudience) {
    setAudience(nextAudience);
    setMode("login");
    setError("");
    setPassword("");
  }

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (audience === "customer" && mode === "register") {
        const user = await registerCustomer({ name, email, password });
        onAuthenticated(user);
        return;
      }
      const user = await login({ email, password });
      const expectedRole = audience === "staff" ? ["support", "admin"] : ["customer"];
      if (!expectedRole.includes(user.role)) {
        clearAuthSession();
        throw new Error(audience === "staff"
          ? "This is a customer account. Use the Customer sign-in tab."
          : "This is a staff account. Use the Staff sign-in tab.");
      }
      onAuthenticated(user);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-100 px-4 py-10">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <div className="mb-7 flex items-center gap-3">
          <div className="rounded-xl bg-indigo-600 p-3 text-white"><Headset size={24} /></div>
          <div><h1 className="text-xl font-bold">AI SupportOps</h1><p className="text-sm text-slate-500">Customer support workspace</p></div>
        </div>
        <div className="mb-5 grid grid-cols-2 gap-2 rounded-lg bg-slate-100 p-1">
          <button type="button" onClick={() => chooseAudience("customer")} className={`flex items-center justify-center gap-2 rounded-md py-2 text-sm font-semibold ${audience === "customer" ? "bg-white shadow-sm" : "text-slate-500"}`}><UserRound size={16} />Customer</button>
          <button type="button" onClick={() => chooseAudience("staff")} className={`flex items-center justify-center gap-2 rounded-md py-2 text-sm font-semibold ${audience === "staff" ? "bg-white shadow-sm" : "text-slate-500"}`}><Users size={16} />Staff</button>
        </div>
        {audience === "customer" && <div className="mb-5 flex rounded-lg border border-slate-200 p-1">
          <button type="button" onClick={() => { setMode("login"); setError(""); }} className={`flex-1 rounded-md py-2 text-sm font-semibold ${mode === "login" ? "bg-indigo-50 text-indigo-700" : "text-slate-500"}`}>Sign in</button>
          <button type="button" onClick={() => { setMode("register"); setError(""); }} className={`flex-1 rounded-md py-2 text-sm font-semibold ${mode === "register" ? "bg-indigo-50 text-indigo-700" : "text-slate-500"}`}>Create account</button>
        </div>}
        <div className="mb-5">
          <h2 className="font-semibold">{audience === "staff" ? "Staff sign in" : mode === "register" ? "Create your customer account" : "Customer sign in"}</h2>
          <p className="mt-1 text-xs leading-5 text-slate-500">{audience === "staff" ? "For authorized support agents and administrators. Staff accounts are created by an administrator; public staff registration is disabled." : mode === "register" ? "Create an account to submit and track your support requests." : "Sign in to view and manage your support requests."}</p>
        </div>
        <form onSubmit={submit} className="space-y-4">
          {audience === "customer" && mode === "register" && <label className="block text-sm font-medium">Full name<input required minLength={2} value={name} onChange={e => setName(e.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-3" autoComplete="name" /></label>}
          <label className="block text-sm font-medium">Work email<input required type="email" value={email} onChange={e => setEmail(e.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-3" autoComplete="email" /></label>
          <label className="block text-sm font-medium">Password<input required minLength={audience === "customer" && mode === "register" ? 10 : 1} type="password" value={password} onChange={e => setPassword(e.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-3" autoComplete={audience === "customer" && mode === "register" ? "new-password" : "current-password"} /></label>
          {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
          <button disabled={busy} className="flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-3 font-semibold text-white disabled:opacity-60">
            {busy ? <Loader2 size={17} className="animate-spin" /> : audience === "staff" ? <ShieldCheck size={17} /> : mode === "register" ? <UserRound size={17} /> : <ShieldCheck size={17} />}
            {busy ? "Please wait..." : audience === "customer" && mode === "register" ? "Create customer account" : audience === "staff" ? "Sign in to staff workspace" : "Sign in"}
          </button>
        </form>
        {audience === "staff" && <div className="mt-5 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs leading-5 text-amber-900"><strong>Need a staff account?</strong><br />Contact your AI SupportOps administrator. The first admin is provisioned during server setup; admins create support-agent accounts from the Team Management page.</div>}
        {audience === "customer" && <p className="mt-5 text-xs leading-5 text-slate-500">Customer accounts can be created here. Staff accounts cannot be self-registered.</p>}
      </div>
    </div>
  );
}
