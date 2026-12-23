import { SiteMap } from "./SiteMap";
import { demoSites } from "./demoSites";
import "./welcome.css";

const quay = demoSites().list()[0];
const steps = [
  ["Monitor", "Check provider timestamps and feed health before interpreting a cyclone count."],
  ["Register assets", "Save authorized sites or explore the synthetic coastal portfolio."],
  ["Assess proximity", "Compare a facility location with reported fixes or a historical track."],
  ["Review evidence", "Inspect source gaps. Compare experimental trajectories with historical observations in Forecast Lab."],
  ["Set screening rules", "Choose a distance threshold and acknowledge matching events in the shared inbox."],
  ["Generate reports", "Download a PDF for review or a CSV for analysis with your team."]
];

export function Welcome(){
  return <main className="welcome">
    <nav aria-label="Product"><strong>CycloneSense</strong><a href="#pilot">Private pilot</a>
      <a href="?view=assets#organization">Sign in</a></nav>
    <section className="intro">
      <div><p className="eyebrow">Tropical cyclone intelligence</p>
        <h1>Which coastal sites need a closer look?</h1>
        <p>Trace a storm update to the facilities near its track. Review the distance, source and observation time together.</p>
        <div className="actions"><a href="?view=assets">Explore demo →</a><a href="?view=overview">Open dashboard</a></div>
      </div>
      <figure><SiteMap site={quay}/><figcaption><strong>Lotus Quay</strong> · Synthetic port<br/>17.7° N, 83.3° E</figcaption></figure>
    </section>
    <section><h2>From a storm update to a site review</h2>
      <ol>{steps.map(([title,copy])=><li key={title}><h3>{title}</h3><p>{copy}</p></li>)}</ol>
    </section>
    <section className="limits"><h2>What distance can tell you</h2>
      <p>Proximity helps prioritize review. It cannot establish safety, damage, surge or financial loss. Historical replay and experimental forecasts are for research. Follow official weather authorities for warnings.</p>
      <p>Saved records require organization membership. Access depends on role and plan. External notifications are disabled.</p>
      <a href="?view=status">Inspect sources and service status →</a>
    </section>
    <section id="pilot"><h2>Private pilot</h2>
      <p>For ports, coastal logistics, industrial facilities, infrastructure operators and insurance research teams. A pilot needs an authorized site list, a regional scope and a designated reviewer. Use synthetic information until permissions are in place.</p>
      <button disabled>Request pilot</button> Submissions are unavailable. No contact details are collected here.
    </section>
  </main>;
}
