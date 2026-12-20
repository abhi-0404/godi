import Link from "../components/Link.jsx";
import { Logo, MotherIcon, AshaIcon } from "../components/Icons.jsx";
import { Term, useLang } from "../lang.jsx";
import "../styles/home-mother.css";

export default function Home() {
  const { en, tx } = useLang();
  return (
    <div className="home page-home">
      <section className="hero">
        <Logo size={84} />
        <h1>{en ? "Godi" : "गोदी"}</h1>
        {en && <p className="hi-line" lang="hi">गोदी: माँ की गोद</p>}
        <p className="hero-sub">{tx("आज रात कोई नवजात ठंडा न रहे", "No newborn left cold tonight")}</p>
        {en ? (
          <p className="eng">A cold-night early warning for newborns in rural India.</p>
        ) : (
          <p className="eng">No newborn left cold tonight</p>
        )}
      </section>

      <ol className="how" aria-label={tx("गोदी कैसे काम करता है (How it works)", "How it works")}>
        <li>
          <span className="how-n">1</span>
          <span>{tx("शाम 6 बजे गोदी हर नवजात के लिए आज रात का पूर्वानुमान देखता है", "6 PM: Godi checks tonight's forecast for every newborn")}</span>
        </li>
        <li>
          <span className="how-n">2</span>
          <span>{tx("माँ 3 सवालों के जवाब देती है, बोलकर या टैप करके", "The mother answers 3 questions, by voice or tap")}</span>
        </li>
        <li>
          <span className="how-n">3</span>
          <span>
            {en ? (
              <>The <Term k="asha">ASHA</Term> sees who to visit first. RED alerts escalate</>
            ) : (
              "आशा दीदी को दिखता है पहले किसके पास जाना है। लाल चेतावनी आगे बढ़ती है"
            )}
          </span>
        </li>
      </ol>

      <h2 className="who">{tx("आप कौन हैं? एक चुनिए", "Who are you? Pick one")}</h2>
      <section className="entry-cards" aria-label={tx("आप कौन हैं? (Who are you?)", "Who are you?")}>
        <Link to="/mother/B01" className="entry mother">
          <MotherIcon size={64} />
          <span className="entry-title">{en ? "Mother" : "माँ"}</span>
          <span className="entry-sub">{en ? <span lang="hi">माँ</span> : "Mother"}</span>
          <span className="entry-help">{tx("बच्चे की आज रात की जांच करें", "Check your baby tonight, by voice or taps")}</span>
        </Link>
        <Link to="/asha" className="entry asha">
          <AshaIcon size={64} />
          <span className="entry-title">{en ? "ASHA worker" : "आशा दीदी"}</span>
          <span className="entry-sub">{en ? <span lang="hi">आशा दीदी</span> : "ASHA worker"}</span>
          <span className="entry-help">{tx("आज रात किस बच्चे को पहले देखना है", "See which baby to visit first tonight")}</span>
        </Link>
      </section>

      <nav className="more" aria-label={tx("और देखिए (More)", "More")}>
        <Link to="/replay">
          <b>{tx("पिछली सर्दी फिर से देखें", "Replay last winter")}</b>
          <small>{tx("तब गोदी होता तो क्या होता", "What Godi would have caught")}</small>
        </Link>
        <Link to="/district">
          <b>{tx("जिला डैशबोर्ड", "District dashboard")}</b>
          <small>{tx("स्वास्थ्य अधिकारियों के लिए", "For health officers")}</small>
        </Link>
        <Link to="/quality">
          <b>{tx("भरोसा", "Trust")}</b>
          <small>{tx("गोदी की जाँच कैसे होती है", "How Godi is tested")}</small>
        </Link>
      </nav>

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
