import { useState } from "react";
import { UserPlus, ShieldCheck } from "lucide-react";
import { createSupportAccount } from "../services/api";

export default function AdminTeam() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [created, setCreated] = useState(null);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setCreated(null);
    try {
      const account = await createSupportAccount({ email, password });
      setCreated(account);
      setEmail("");
      setPassword("");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-2xl space-y-5">
      <div className="rounded-xl border border-slate-200 bg-white p-6">
        <div className="flex items-center gap-3"><div className="rounded-lg bg-indigo-50 p-3 text-indigo-700"><ShieldCheck size={21} /></div><div><h3 className="font-bold">Team Management</h3><p className="text-sm text-slate-500">Create staff accounts for authorized support agents.</p></div></div>
        <form onSubmit={submit} className="mt-6 space-y-4">
          <label className="block text-sm font-medium">Support agent email<input required type="email" value={email} onChange={e => setEmail(e.target.value)} autoComplete="off" className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-3" placeholder="agent@yourcompany.com" /></label>
          <label className="block text-sm font-medium">Temporary password<input required type="password" minLength={10} maxLength={128} value={password} onChange={e => setPassword(e.target.value)} autoComplete="new-password" className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-3" placeholder="At least 10 characters" /></label>
          {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
          {created && <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900"><strong>Support account created.</strong><p className="mt-1">Email: {created.email}</p><p>Role: {created.role}</p><p className="mt-2 text-xs">Share the temporary password with this staff member through a private channel. Do not send it in a public ticket or chat.</p></div>}
          <button disabled={busy} className="flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-3 text-sm font-semibold text-white disabled:opacity-60"><UserPlus size={17} />{busy ? "Creating account..." : "Create support account"}</button>
        </form>
      </div>
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-5 text-sm leading-6 text-amber-950"><strong>Security policy</strong><p className="mt-1">Only administrators can create support accounts. There is no public administrator or support registration. The first administrator is created through the one-time backend bootstrap command.</p></div>
    </div>
  );
}
