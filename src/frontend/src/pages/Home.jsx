import Link from "../components/Link.jsx";
import { Logo, MotherIcon, AshaIcon } from "../components/Icons.jsx";
import { B, Gloss, Term, useLang } from "../lang.jsx";

export default function Home() {
  const { en, tx } = useLang();
  return (
    <div className="home">
      <section className="hero">
        <Logo size={84} />
        <h1>{en ? "Godi" : "गोदी"}</h1>
        {en && <p className="hi-line" lang="hi">गोदी: माँ की गोद</p>}
        <p className="hero-sub">{tx("आज रात कोई नवजात ठंडा न रहे", "No newborn left cold tonight")}</p>
        {en ? (
          <p className="eng">Winter warning for newborns in rural India: the mother checks in by voice, the ASHA worker sees who needs her first.</p>
        ) : (
          <p className="eng">No newborn left cold tonight</p>
        )}
      </section>

      <section className="entry-cards" aria-label={tx("आप कौन हैं? (Who are you?)", "Who are you?")}>
        <Link to="/mother/B01" className="entry mother">
          <MotherIcon size={72} />
          <span className="entry-title">{en ? "Mother" : "माँ"}</span>
          <span className="entry-sub">{en ? <span lang="hi">माँ</span> : "Mother"}</span>
          <span className="entry-help">{tx("बच्चे की आज रात की जांच करें", "Check your baby tonight, by voice or taps")}</span>
        </Link>
        <Link to="/asha" className="entry asha">
          <AshaIcon size={72} />
          <span className="entry-title">{en ? "ASHA worker" : "आशा दीदी"}</span>
          <span className="entry-sub">{en ? <span lang="hi">आशा दीदी</span> : "ASHA worker"}</span>
          <span className="entry-help">{tx("आज रात किस बच्चे को पहले देखना है", "See which baby to visit first tonight")}</span>
          <Gloss k="asha" />
        </Link>
      </section>

      <p className="replay-link">
        <Link to="/replay"><B hi="पिछली सर्दी फिर से देखें" en="Replay last winter" /></Link>
        <Link to="/district">
          {en ? (
            <>District dashboard <small>for health officers</small></>
          ) : (
            <>जिला डैशबोर्ड <small>District dashboard (for health officers)</small></>
          )}
        </Link>
      </p>

      <p className="note">
        {en ? (
          <>
            Rampur (demo), <Term k="district">Bahraich district</Term>, Uttar Pradesh. All mothers and babies are fictional.
            <br />
            <small lang="hi">रामपुर (डेमो), बहराइच, उत्तर प्रदेश। सभी माँ और बच्चे काल्पनिक हैं।</small>
          </>
        ) : (
          <>
            रामपुर (डेमो), बहराइच, उत्तर प्रदेश। सभी माँ और बच्चे काल्पनिक हैं।
            <br />
            <small>Rampur (demo), Bahraich, UP. All mothers and babies are fictional.</small>
          </>
        )}
      </p>
    </div>
  );
}
