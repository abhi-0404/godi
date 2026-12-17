import Link from "../components/Link.jsx";
import { Logo, MotherIcon, AshaIcon } from "../components/Icons.jsx";

export default function Home() {
  return (
    <div className="home">
      <section className="hero">
        <Logo size={84} />
        <h1>गोदी</h1>
        <p className="hero-sub">आज रात कोई नवजात ठंडा न रहे</p>
        <p className="eng">No newborn left cold tonight</p>
      </section>

      <section className="entry-cards" aria-label="आप कौन हैं? (Who are you?)">
        <Link to="/mother/B01" className="entry mother">
          <MotherIcon size={72} />
          <span className="entry-title">माँ</span>
          <span className="entry-sub">Mother</span>
          <span className="entry-help">बच्चे की आज रात की जांच करें</span>
        </Link>
        <Link to="/asha" className="entry asha">
          <AshaIcon size={72} />
          <span className="entry-title">आशा दीदी</span>
          <span className="entry-sub">ASHA worker</span>
          <span className="entry-help">आज रात किस बच्चे को पहले देखना है</span>
        </Link>
      </section>

      <p className="replay-link">
        <Link to="/replay">पिछली सर्दी फिर से देखें <small>Replay last winter</small></Link>
        <Link to="/district">जिला डैशबोर्ड <small>District dashboard (for health officers)</small></Link>
      </p>

      <p className="note">
        रामपुर (डेमो), बहराइच, उत्तर प्रदेश। सभी माँ और बच्चे काल्पनिक हैं।
        <br />
        <small>Rampur (demo), Bahraich, UP. All mothers and babies are fictional.</small>
      </p>
    </div>
  );
}
