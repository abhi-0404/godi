import { useEffect } from "react";
import { MOCK } from "./api.js";
import { usePath } from "./hooks.js";
import Link from "./components/Link.jsx";
import { Logo } from "./components/Icons.jsx";
import Home from "./pages/Home.jsx";
import Mother from "./pages/Mother.jsx";
import Asha from "./pages/Asha.jsx";
import Replay from "./pages/Replay.jsx";
import District from "./pages/District.jsx";
import Quality from "./pages/Quality.jsx";
import { LangToggle, Term, useLang } from "./lang.jsx";

function route(path) {
  const clean = path.replace(/\/+$/, "") || "/";
  const m = clean.match(/^\/mother(?:\/([^/]+))?$/);
  if (m) return { name: "mother", babyId: decodeURIComponent(m[1] || "B01") };
  if (clean === "/asha") return { name: "asha" };
  if (clean === "/replay") return { name: "replay" };
  if (clean === "/district") return { name: "district" };
  if (clean === "/quality") return { name: "quality" };
  return { name: "home" };
}

// Browser tab title per route: [Hindi, English].
const TITLES = {
  home: ["गोदी | ठंडी रात में नवजात की सुरक्षा", "Godi | Newborn safety on cold nights"],
  mother: ["गोदी | माँ की आज रात की जांच", "Godi | Mother's check tonight"],
  asha: ["गोदी | आशा दीदी, आज रात", "Godi | ASHA tonight"],
  replay: ["गोदी | पिछली सर्दी का रिप्ले", "Godi | Last winter replay"],
  district: ["गोदी | जिला डैशबोर्ड", "Godi | District dashboard"],
  quality: ["गोदी | भरोसा", "Godi | Trust"],
};

export default function App() {
  const r = route(usePath());
  const { en, tx } = useLang();
  useEffect(() => {
    const [hi, enTitle] = TITLES[r.name];
    document.title = en ? enTitle : hi;
  }, [r.name, en]);
  // English mode: English label with the Hindi word small underneath; Hindi mode: today's look.
  const tab = (to, hi, enLabel, active) => (
    <Link to={to} className={`tab${active ? " active" : ""}`} aria-current={active ? "page" : undefined}>
      <span>{tx(hi, enLabel)}</span>
      <small lang={en ? "hi" : undefined}>{en ? hi : enLabel}</small>
    </Link>
  );
  return (
    <div className={`app page-${r.name}`}>
      <a className="skip" href="#main">{tx("मुख्य भाग पर जाएँ", "Skip to main content")}</a>
      <header className="topbar">
        <Link to="/" className="brand" aria-label={tx("गोदी होम (Godi home)", "Godi home")}>
          <Logo size={40} />
          <span className="brand-text">
            <strong>{en ? "Godi" : "गोदी"}</strong>
            <small lang={en ? "hi" : undefined}>{en ? "गोदी" : "Godi"}</small>
          </span>
        </Link>
        <nav className="tabs" aria-label={tx("मुख्य मेनू", "Main menu")}>
          {tab("/mother/B01", "माँ", "Mother", r.name === "mother")}
          {tab("/asha", "आशा दीदी", "ASHA", r.name === "asha")}
          {tab("/replay", "पिछली सर्दी", "Replay", r.name === "replay")}
          {tab("/district", "जिला", "District", r.name === "district")}
          {tab("/quality", "भरोसा", "Trust", r.name === "quality")}
        </nav>
        <div className="badges">
          <LangToggle />
          <span className="badge demo" title="All people and data in this app are fictional">
            {en ? <>Demo data, fictional <small lang="hi">डेमो डेटा, काल्पनिक</small></> : <>डेमो डेटा, काल्पनिक <small>Demo data, fictional</small></>}
          </span>
          {MOCK && <span className="badge mock" title="No VITE_API_URL set: running on the built-in offline mock">MOCK</span>}
        </div>
      </header>
      <main id="main">
        {r.name === "home" && <Home />}
        {r.name === "mother" && <Mother key={r.babyId} babyId={r.babyId} />}
        {r.name === "asha" && <Asha />}
        {r.name === "replay" && <Replay />}
        {r.name === "district" && <District />}
        {r.name === "quality" && <Quality />}
      </main>
      <footer className="foot">
        {en ? (
          <>
            <span>Not medical advice. If you are worried, call your ASHA didi or <Term k="108">108</Term>.</span>
            <small>Follows <Term k="imnci">IMNCI</Term> danger signs; a person always decides. <span lang="hi">यह डॉक्टर की सलाह नहीं है।</span></small>
          </>
        ) : (
          <>
            <span>यह डॉक्टर की सलाह नहीं है। कोई भी चिंता हो तो आशा दीदी या 108 को बुलाइए।</span>
            <small>Not medical advice. Follows <Term k="imnci">IMNCI</Term> danger signs; a person always decides.</small>
          </>
        )}
      </footer>
    </div>
  );
}
