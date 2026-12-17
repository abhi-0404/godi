import { MOCK } from "./api.js";
import { usePath } from "./hooks.js";
import Link from "./components/Link.jsx";
import { Logo } from "./components/Icons.jsx";
import Home from "./pages/Home.jsx";
import Mother from "./pages/Mother.jsx";
import Asha from "./pages/Asha.jsx";
import Replay from "./pages/Replay.jsx";
import District from "./pages/District.jsx";

function route(path) {
  const clean = path.replace(/\/+$/, "") || "/";
  const m = clean.match(/^\/mother(?:\/([^/]+))?$/);
  if (m) return { name: "mother", babyId: decodeURIComponent(m[1] || "B01") };
  if (clean === "/asha") return { name: "asha" };
  if (clean === "/replay") return { name: "replay" };
  if (clean === "/district") return { name: "district" };
  return { name: "home" };
}

export default function App() {
  const r = route(usePath());
  const tab = (to, label, sub, active) => (
    <Link to={to} className={`tab${active ? " active" : ""}`} aria-current={active ? "page" : undefined}>
      <span>{label}</span>
      <small>{sub}</small>
    </Link>
  );
  return (
    <div className={`app page-${r.name}`}>
      <a className="skip" href="#main">मुख्य भाग पर जाएँ</a>
      <header className="topbar">
        <Link to="/" className="brand" aria-label="गोदी होम (Godi home)">
          <Logo size={40} />
          <span className="brand-text">
            <strong>गोदी</strong>
            <small>Godi</small>
          </span>
        </Link>
        <nav className="tabs" aria-label="मुख्य मेनू">
          {tab("/mother/B01", "माँ", "Mother", r.name === "mother")}
          {tab("/asha", "आशा दीदी", "ASHA", r.name === "asha")}
          {tab("/replay", "पिछली सर्दी", "Replay", r.name === "replay")}
          {tab("/district", "जिला", "District", r.name === "district")}
        </nav>
        <div className="badges">
          <span className="badge demo" title="All people and data in this app are fictional">डेमो डेटा, काल्पनिक <small>Demo data, fictional</small></span>
          {MOCK && <span className="badge mock" title="No VITE_API_URL set: running on the built-in offline mock">MOCK</span>}
        </div>
      </header>
      <main id="main">
        {r.name === "home" && <Home />}
        {r.name === "mother" && <Mother key={r.babyId} babyId={r.babyId} />}
        {r.name === "asha" && <Asha />}
        {r.name === "replay" && <Replay />}
        {r.name === "district" && <District />}
      </main>
      <footer className="foot">
        <span>यह डॉक्टर की सलाह नहीं है। कोई भी चिंता हो तो आशा दीदी या 108 को बुलाइए।</span>
        <small>Not medical advice. Follows IMNCI danger signs; a person always decides.</small>
      </footer>
    </div>
  );
}
