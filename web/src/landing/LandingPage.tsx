import { useEffect, useState, type CSSProperties, type MouseEvent } from "react";
import { App } from "../App";
import { loadManifest } from "../data";
import type { AttributionBlock } from "../types";
import { trackCtaClick } from "./analytics";
import { requestOpenTell, scrollToTells, tellAnalysisHref } from "./openTell";
import { publicUrl } from "./publicUrl";
import { useLandingMeasure } from "./useLandingMeasure";
import { useLandingMotion } from "./useLandingMotion";

const SHOWCASE_TELLS = [
  {
    snapshot: "2026-w16-partial",
    tell: "CAR|2026|formation_PISTOL|early_down|rpo|high",
  },
  {
    snapshot: "2025-w22",
    tell: "ATL|2025|player_off:00-0036970:Kyle Pitts|personnel_11|early_down|pass|low",
  },
  {
    snapshot: "2025-w22",
    tell: "TB|2025|personnel_21|early_down|rpo|high",
  },
] as const;

function delay(ms: number): CSSProperties {
  return { ["--reveal-delay" as string]: `${ms}ms` };
}

function Check() {
  return <span className="hero-check">✓</span>;
}

function FeatureCheck() {
  return <span className="features-check">✓</span>;
}

function Dots() {
  return (
    <span className="vis-dots" aria-hidden="true">
      <i />
      <i />
      <i />
    </span>
  );
}

function onShowcaseClick(
  event: MouseEvent<HTMLAnchorElement>,
  snapshot: string,
  tell: string,
) {
  trackCtaClick("showcase");
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
    return;
  }
  event.preventDefault();
  requestOpenTell({ snapshot, tell });
}

export function LandingPage() {
  const [attribution, setAttribution] = useState<AttributionBlock | null>(null);
  useLandingMotion();
  useLandingMeasure();

  useEffect(() => {
    let cancelled = false;
    loadManifest()
      .then((payload) => {
        if (!cancelled) setAttribution(payload.attribution);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get("tell") || window.location.hash === "#tells") {
      window.setTimeout(() => scrollToTells(), 80);
    }
  }, []);

  return (
    <>
      <header id="nav" className="nav-topbar">
        <div className="lp-container nav-inner">
          <a className="lp-brand" href="#hero">
            <span className="lp-brand-mark" aria-hidden="true" />
            <span>NFL Personnel Tell</span>
          </a>
          <nav className="nav-links" aria-label="Main">
            <a href="#how-it-works">How it works</a>
            <a href="#faq">FAQ</a>
          </nav>
          <a href="#tells" className="lp-btn-main" onClick={() => trackCtaClick("nav")}>
            Explore 2026 tells
          </a>
        </div>
      </header>
      <main>
        <section id="hero" className="hero-section" data-flow="visual-right" data-bg="background">
          <div className="lp-container hero-grid">
            <div className="hero-copy">
              <h1 className="hero-h1" data-reveal="load">
                Film verified NFL play calling tells
              </h1>
              <p className="hero-lede" data-reveal="load" style={delay(70)}>
                For coaches, football analysts, and sports-tech engineers. Find the NFL personnel
                packages, formations, and motions that give away a team's next call.
              </p>
              <ul className="hero-points" data-reveal="load" style={delay(130)}>
                <li>
                  <Check /> Measured against what the NFL does in that same situation
                </li>
                <li>
                  <Check /> Small samples and league-wide habits filtered out
                </li>
                <li>
                  <Check /> Game and play IDs behind every tell
                </li>
              </ul>
              <div className="hero-cta-row" data-reveal="load" style={delay(190)}>
                <a href="#tells" className="lp-btn-main" onClick={() => trackCtaClick("hero")}>
                  Explore 2026 tells
                </a>
                <a
                  href="https://github.com/mherzog4/NFL-Personnel-Tell"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="lp-secondary-link"
                  onClick={() => trackCtaClick("hero_github")}
                >
                  View GitHub repo
                </a>
              </div>
              <p className="lp-next-to">No account or login needed.</p>
            </div>
            <figure className="lp-frame hero-product" data-reveal="load" style={delay(120)}>
              <div className="vis-chrome">
                <div className="vis-chrome-left">
                  <Dots />
                  <span className="vis-url">mattherzog.xyz/nfl-personnel-tells/</span>
                </div>
                <span className="vis-pill is-accent">2026 Wks 1-16</span>
              </div>
              <div className="vis-shot">
                <img
                  src={publicUrl("images/league-top-tells-2026.webp")}
                  width={1200}
                  height={750}
                  fetchPriority="high"
                  decoding="async"
                  alt="2026 League Top Tells ranked against NFL"
                />
              </div>
              <figcaption className="hero-proof">
                Carolina, 2026: RPO on 40 of 74 early-down pistol snaps
              </figcaption>
            </figure>
          </div>
        </section>

        <section id="trust-line" className="trust-line-strip" data-flow="center" data-bg="surface">
          <div className="lp-container">
            <p>
              As of 2027-01-01: <strong>32</strong> NFL teams · <strong>5,700+</strong> 2026 splits
              filtered to <strong>244</strong> default tells · <strong>112,000+</strong> 2025 splits
              filtered to <strong>1,158</strong> default tells · MIT open-source
            </p>
          </div>
        </section>

        <section
          id="live-interactive-explorer"
          className="lp-section explorer-section"
          data-flow="grid"
          data-bg="background"
        >
          <div id="tells" className="lp-container">
            <div className="explorer-head" data-reveal="">
              <div className="explorer-head-copy">
                <h2 className="lp-h2">Scout your team or Sunday's opponent</h2>
                <p className="lp-subhead">
                  Start with the 25 sharpest 2026 tells across the league, or pick one of the 32
                  teams and filter down to red-zone plays.
                </p>
              </div>
              <div className="explorer-head-meta">
                <span className="lp-badge explorer-badge-active">2026 Live (Wks 1-16)</span>
                <span className="lp-badge">32 NFL Teams</span>
              </div>
            </div>

            <div className="lp-frame explorer-stage">
              <div className="vis-chrome">
                <div className="vis-chrome-left">
                  <Dots />
                  <span className="vis-url">mattherzog.xyz/nfl-personnel-tells/#tells</span>
                </div>
                <span className="vis-pill is-accent">244 default tells</span>
              </div>
              <div className="explorer-embed">
                <App embedded />
              </div>
            </div>
          </div>
        </section>

        <section id="how-it-works" className="lp-section how-section" data-flow="center" data-bg="surface">
          <div className="lp-container">
            <div className="lp-section-head is-center" data-reveal="">
              <h2 className="lp-h2">Using NFL Personnel Tell</h2>
            </div>

            <div className="how-grid">
              <article className="how-card">
                <div className="how-visual">
                  <div className="how-vis-head">
                    <span>CAR Pistol RPO vs NFL</span>
                    <span className="vis-pill is-accent how-visual-delta">+39.2 pts</span>
                  </div>
                  <div className="how-vis-rows">
                    <div className="how-vis-row">
                      <div className="how-vis-row-top">
                        <strong>CAR shrunk rate</strong>
                        <span>51.4%</span>
                      </div>
                      <div className="how-vis-bar" aria-hidden="true">
                        <div className="how-vis-fill how-visual-bar-anim" style={{ width: "51.4%" }} />
                        <span className="how-vis-tick" style={{ left: "12.2%" }} title="NFL baseline 12.2%" />
                      </div>
                    </div>
                    <div className="how-vis-row">
                      <div className="how-vis-row-top">
                        <strong>NFL pistol baseline</strong>
                        <span>12.2%</span>
                      </div>
                      <div className="how-vis-bar" aria-hidden="true">
                        <div className="vis-bar-fill is-nfl" style={{ width: "12.2%" }} />
                      </div>
                    </div>
                  </div>
                </div>
                <div className="how-step-num">Step 1</div>
                <h3>Scan the 2026 League Top Tells</h3>
                <p>
                  Open the 2026 list and start at the top. Those are the teams whose play calling
                  differs most from the NFL in the same formation or motion.
                </p>
              </article>

              <article className="how-card">
                <div className="how-visual">
                  <div className="how-vis-head">
                    <span>Season Snapshot</span>
                    <span className="vis-pill">32 Teams</span>
                  </div>
                  <div className="how-visual-switch" aria-hidden="true">
                    <span className="how-visual-switch-bg" />
                    <span className="how-visual-switch-opt is-a">2026 Wks 1-16</span>
                    <span className="how-visual-switch-opt is-b">2025 Wk 22</span>
                  </div>
                  <div className="how-visual-team-row">
                    <strong>CAR · ATL · TB</strong>
                    <span>Self-Scout / Opponent</span>
                  </div>
                </div>
                <div className="how-step-num">Step 2</div>
                <h3>Switch seasons or pick a team</h3>
                <p>
                  Switch to 2025 to see full personnel and player on/off splits. Choose your own team
                  in Team Self-Scout, or pick another club in Opponent Tells.
                </p>
              </article>

              <article className="how-card">
                <div className="how-visual">
                  <div className="how-vis-head">
                    <span>Cited Plays</span>
                    <span className="vis-pill is-accent how-visual-export-pill">Export CSV / JSON</span>
                  </div>
                  <div className="how-vis-rows">
                    <div className="how-vis-code how-visual-cite-active">
                      <strong>2026_02_CAR_ATL #309</strong>
                      <span>RPO</span>
                    </div>
                    <div className="how-vis-code">
                      <strong>2026_02_CAR_ATL #911</strong>
                      <span>Counter</span>
                    </div>
                  </div>
                </div>
                <div className="how-step-num">Step 3</div>
                <h3>Open a tell and pull its plays</h3>
                <p>
                  Click a row to check the stats behind it. You'll find the exact <code>game_id</code>{" "}
                  and <code>play_id</code> for each snap there, and you can download the plays as CSV
                  or JSON.
                </p>
              </article>
            </div>
          </div>
        </section>

        <section id="promise-strip" className="promise-section" data-flow="grid" data-bg="background">
          <div className="lp-container">
            <div className="promise-grid" data-reveal-row="">
              <div className="promise-item">
                <div className="promise-dot" aria-hidden="true" />
                <h3>At least 20 snaps behind every tell</h3>
                <p>
                  Those snaps have to come from at least 3 games. We also correct for testing
                  thousands of splits and only keep tells with q {"<="} 0.05.
                </p>
              </div>
              <div className="promise-item">
                <div className="promise-dot" aria-hidden="true" />
                <h3>Obvious league habits stay hidden</h3>
                <p>
                  Passing from an empty backfield or from shotgun only shows up when a team is at
                  least 12 percentage points off the NFL rate.
                </p>
              </div>
              <div className="promise-item">
                <div className="promise-dot" aria-hidden="true" />
                <h3>Every tell lists its plays</h3>
                <p>
                  Look up its game and play IDs on your own All-22. We include counter-examples when
                  there are any.
                </p>
              </div>
              <div className="promise-item">
                <div className="promise-dot" aria-hidden="true" />
                <h3>$0, with no login</h3>
                <p>
                  You can use the explorer and the MIT open-source code without an account or a
                  credit card.
                </p>
              </div>
            </div>
          </div>
        </section>

        <section id="features" className="lp-section features-section" data-flow="visual-right" data-bg="surface">
          <div className="lp-container">
            <div className="lp-section-head is-center" data-reveal="">
              <h2 className="lp-h2">What survives the filter</h2>
            </div>

            <div className="features-list">
              <article className="features-chapter">
                <div className="features-copy">
                  <span className="features-eyebrow">League Top Tells explorer</span>
                  <h3 className="features-h3">
                    <span className="features-num">01</span> A 6-for-7 streak won't make the list
                  </h3>
                  <p className="features-subhead">
                    In League Top Tells, the top rows are the teams that differ most from the NFL in
                    that same look. Empirical-Bayes shrinkage pulls down rates based on small
                    samples, and Benjamini-Hochberg false discovery rate (FDR) control accounts for
                    testing so many splits.
                  </p>
                  <ul className="features-points">
                    <li>
                      <FeatureCheck /> At most 3 tells per team and 4 per cue family, so one offense
                      can't take over the list
                    </li>
                    <li>
                      <FeatureCheck /> League-in-cue surprise ranking and structural-prior suppression
                      hide the habits most teams share
                    </li>
                    <li>
                      <FeatureCheck /> Filter to the red zone or search for a specific call, then send
                      a teammate the URL to open the same view
                    </li>
                  </ul>
                </div>
                <div className="lp-frame features-media features-filter-card">
                  <div className="vis-chrome">
                    <div className="vis-chrome-left">
                      <Dots />
                      <span className="vis-url">Statistical Filter · 2026 Wks 1-16</span>
                    </div>
                    <span className="vis-pill is-accent">244 kept</span>
                  </div>
                  <div className="features-visual-funnel">
                    <div className="features-visual-stage is-s1">
                      <div className="features-visual-stage-head">
                        <span>5,720 splits tested</span>
                        <span className="vis-pill">Raw scan</span>
                      </div>
                      <p className="features-visual-stage-sub">
                        All 32 teams across formation, motion, and situation cues.
                      </p>
                      <div className="features-visual-stage-bar" aria-hidden="true">
                        <div className="features-visual-stage-fill" style={{ width: "100%" }} />
                      </div>
                    </div>
                    <div className="features-visual-stage is-s2">
                      <div className="features-visual-stage-head">
                        <span>{"700 pass FDR (q <= 0.05)"}</span>
                        <span className="vis-pill">Shrinkage + BH</span>
                      </div>
                      <p className="features-visual-stage-sub">
                        20-snap and 3-game floor removes small-sample 6-for-7 flukes.
                      </p>
                      <div className="features-visual-stage-bar" aria-hidden="true">
                        <div className="features-visual-stage-fill" style={{ width: "42%" }} />
                      </div>
                    </div>
                    <div className="features-visual-stage is-s3">
                      <div className="features-visual-stage-head">
                        <span>456 obvious habits hidden</span>
                        <span className="vis-pill">Suppressed</span>
                      </div>
                      <p className="features-visual-stage-sub">
                        Empty backfield and shotgun pass habits within 12 pts of NFL baseline.
                      </p>
                      <div className="features-visual-stage-bar" aria-hidden="true">
                        <div className="features-visual-stage-fill" style={{ width: "28%" }} />
                      </div>
                    </div>
                    <div className="features-visual-stage is-s4">
                      <div className="features-visual-stage-head">
                        <span>244 real tells surfaced</span>
                        <span className="vis-pill is-accent">Kept</span>
                      </div>
                      <p className="features-visual-stage-sub">
                        Led by Carolina early-down pistol RPO: 51.4% shrunk vs 12.2% NFL.
                      </p>
                      <div className="features-visual-stage-bar" aria-hidden="true">
                        <div className="features-visual-stage-fill" style={{ width: "18%" }} />
                      </div>
                    </div>
                  </div>
                </div>
              </article>

              <article className="features-chapter is-flip">
                <div className="features-copy">
                  <span className="features-eyebrow">
                    Clickable Tell Analysis view with film citations
                  </span>
                  <h3 className="features-h3">
                    <span className="features-num">02</span> Bring the counter-examples to the meeting
                  </h3>
                  <p className="features-subhead">
                    Tell Analysis shows the team's adjusted rate beside the NFL rate for that look,
                    along with the 95% interval and q-value. The cited plays include
                    counter-examples when available, and you can share a link to the page.
                  </p>
                  <ul className="features-points">
                    <li>
                      <FeatureCheck /> Search the citation table by <code>game_id</code> or{" "}
                      <code>play_id</code>, and copy just the plays you need
                    </li>
                    <li>
                      <FeatureCheck /> Export the plays as CSV or JSON. All 74 Carolina plays behind
                      its top 2026 tell download either way
                    </li>
                  </ul>
                </div>
                <figure className="lp-frame features-media">
                  <div className="vis-chrome">
                    <div className="vis-chrome-left">
                      <Dots />
                      <span className="vis-url">Tell Analysis · Carolina Pistol RPO</span>
                    </div>
                    <span className="vis-pill is-accent">74 plays cited</span>
                  </div>
                  <img
                    src={publicUrl("images/tell-analysis-citations.webp")}
                    width={1100}
                    height={1482}
                    loading="lazy"
                    decoding="async"
                    alt="Carolina Tell Analysis with statistics and citations"
                  />
                </figure>
              </article>

              <article className="features-chapter">
                <div className="features-copy">
                  <span className="features-eyebrow">
                    Season snapshot switcher for 2026 Live and 2025 Full Personnel
                  </span>
                  <h3 className="features-h3">
                    <span className="features-num">03</span> See what changes when a player sits
                  </h3>
                  <p className="features-subhead">
                    Use the season switcher to change years. The 2026 snapshot covers formation,
                    motion, and RPO tells through Week 16. The full 2025 season covers 11-man
                    personnel and shows how calls change with a particular player on or off the
                    field.
                  </p>
                  <ul className="features-points">
                    <li>
                      <FeatureCheck /> Check what your own offense is tipping in Team Self-Scout, then
                      look at the other side in Opponent Tells
                    </li>
                    <li>
                      <FeatureCheck /> We're holding back 2026 personnel and player splits until
                      nflverse publishes that season's participation data
                    </li>
                  </ul>
                </div>
                <figure className="lp-frame features-media">
                  <div className="vis-chrome">
                    <div className="vis-chrome-left">
                      <Dots />
                      <span className="vis-url">2025 Full Personnel &amp; Player On/Off</span>
                    </div>
                    <span className="vis-pill is-accent">2025 Wk 22</span>
                  </div>
                  <img
                    src={publicUrl("images/snapshot-2025-personnel.webp")}
                    width={1100}
                    height={688}
                    loading="lazy"
                    decoding="async"
                    alt="2025 full personnel and player on/off snapshot"
                  />
                </figure>
              </article>

              <article className="features-chapter is-flip">
                <div className="features-copy">
                  <span className="features-eyebrow">32-team tell scanner</span>
                  <h3 className="features-h3">
                    <span className="features-num">04</span> Run the same scan on your machine
                  </h3>
                  <p className="features-subhead">
                    You can rerun the 32-team tell scanner yourself on public nflverse data. The
                    Python and TypeScript code is public if you want to check the math.
                  </p>
                  <ul className="features-points">
                    <li>
                      <FeatureCheck /> Generate a one-page PDF scouting brief from the command line,
                      with your self-scout and opponent tells on the same page
                    </li>
                    <li>
                      <FeatureCheck /> The X visual card generator makes a shareable image and a draft
                      caption. It never posts for you
                    </li>
                  </ul>
                </div>
                <figure className="lp-frame features-media">
                  <div className="vis-chrome">
                    <div className="vis-chrome-left">
                      <Dots />
                      <span className="vis-url">github.com/mherzog4/NFL-Personnel-Tell</span>
                    </div>
                    <span className="vis-pill is-accent">MIT License</span>
                  </div>
                  <img
                    src={publicUrl("images/github-repo-mit.webp")}
                    width={1100}
                    height={1069}
                    loading="lazy"
                    decoding="async"
                    alt="Public GitHub repository showing MIT license"
                  />
                </figure>
              </article>
            </div>

            <div className="features-cta">
              <a href="#tells" className="lp-btn-main" onClick={() => trackCtaClick("features")}>
                Explore 2026 tells
              </a>
            </div>
          </div>
        </section>

        <section id="showcase" className="lp-section showcase-section" data-flow="grid" data-bg="background">
          <div className="lp-container">
            <div className="lp-section-head is-center" data-reveal="">
              <h2 className="lp-h2">Three tells worth pulling up on tape</h2>
            </div>

            <div className="showcase-grid" data-reveal-row="">
              <article className="showcase-card">
                <div className="showcase-vis">
                  <div className="showcase-vis-top">
                    <span className="showcase-team-badge">Carolina Panthers</span>
                    <span className="vis-pill is-accent">+39.2 pts vs NFL</span>
                  </div>
                  <div className="showcase-bars">
                    <div className="showcase-bar-row">
                      <div className="showcase-bar-meta">
                        <span>Carolina adjusted RPO rate</span>
                        <strong>51.4%</strong>
                      </div>
                      <div className="vis-bar-track">
                        <div className="vis-bar-fill" style={{ width: "51.4%" }} />
                      </div>
                    </div>
                    <div className="showcase-bar-row">
                      <div className="showcase-bar-meta">
                        <span>NFL average in pistol</span>
                        <strong>12.2%</strong>
                      </div>
                      <div className="vis-bar-track">
                        <div className="vis-bar-fill is-nfl" style={{ width: "12.2%" }} />
                      </div>
                    </div>
                  </div>
                  <div className="showcase-visual-cite">
                    <span>2026 · Early downs</span>
                    <code>2026_02_CAR_ATL #309</code>
                  </div>
                </div>
                <h3>Carolina, 2026: pistol on early downs</h3>
                <p>
                  Carolina called a run-pass option on 40 of 74 early-down pistol snaps (54.1%,
                  adjusted to 51.4%). Across the NFL, that look produced an RPO 12.2% of the time.
                  See 2026_02_CAR_ATL #309, and #911 from the same game for a counter-example.
                </p>
                <div className="showcase-card-foot">
                  <a
                    href={tellAnalysisHref(SHOWCASE_TELLS[0])}
                    className="showcase-card-link"
                    onClick={(event) =>
                      onShowcaseClick(event, SHOWCASE_TELLS[0].snapshot, SHOWCASE_TELLS[0].tell)
                    }
                  >
                    Open Tell Analysis →
                  </a>
                </div>
              </article>

              <article className="showcase-card">
                <div className="showcase-vis">
                  <div className="showcase-vis-top">
                    <span className="showcase-team-badge">Atlanta Falcons</span>
                    <span className="vis-pill is-accent">+32.9 pts vs NFL</span>
                  </div>
                  <div className="showcase-bars">
                    <div className="showcase-bar-row">
                      <div className="showcase-bar-meta">
                        <span>Atlanta adjusted run rate</span>
                        <strong>69.3%</strong>
                      </div>
                      <div className="vis-bar-track">
                        <div className="vis-bar-fill" style={{ width: "69.3%" }} />
                      </div>
                    </div>
                    <div className="showcase-bar-row">
                      <div className="showcase-bar-meta">
                        <span>NFL average in 11 personnel</span>
                        <strong>36.4%</strong>
                      </div>
                      <div className="vis-bar-track">
                        <div className="vis-bar-fill is-nfl" style={{ width: "36.4%" }} />
                      </div>
                    </div>
                  </div>
                  <div className="showcase-visual-cite">
                    <span>2025 · 11 personnel</span>
                    <code>2025_01_TB_ATL #457</code>
                  </div>
                </div>
                <h3>Atlanta, 2025: Kyle Pitts off the field</h3>
                <p>
                  With Kyle Pitts off the field in 11 personnel, Atlanta ran on 40 of 55 early downs
                  (72.7%, adjusted to 69.3%), compared with 36.4% across the NFL. Check
                  2025_01_TB_ATL #457 and counter-example #427.
                </p>
                <div className="showcase-card-foot">
                  <a
                    href={tellAnalysisHref(SHOWCASE_TELLS[1])}
                    className="showcase-card-link"
                    onClick={(event) =>
                      onShowcaseClick(event, SHOWCASE_TELLS[1].snapshot, SHOWCASE_TELLS[1].tell)
                    }
                  >
                    Open Tell Analysis →
                  </a>
                </div>
              </article>

              <article className="showcase-card">
                <div className="showcase-vis">
                  <div className="showcase-vis-top">
                    <span className="showcase-team-badge">Tampa Bay Buccaneers</span>
                    <span className="vis-pill is-accent">+27.7 pts vs NFL</span>
                  </div>
                  <div className="showcase-bars">
                    <div className="showcase-bar-row">
                      <div className="showcase-bar-meta">
                        <span>Tampa Bay adjusted RPO rate</span>
                        <strong>33.2%</strong>
                      </div>
                      <div className="vis-bar-track">
                        <div className="vis-bar-fill" style={{ width: "33.2%" }} />
                      </div>
                    </div>
                    <div className="showcase-bar-row">
                      <div className="showcase-bar-meta">
                        <span>NFL average in 21 personnel</span>
                        <strong>5.5%</strong>
                      </div>
                      <div className="vis-bar-track">
                        <div className="vis-bar-fill is-nfl" style={{ width: "5.5%" }} />
                      </div>
                    </div>
                  </div>
                  <div className="showcase-visual-cite">
                    <span>2025 · 21 personnel</span>
                    <code>2025_01_TB_ATL #211</code>
                  </div>
                </div>
                <h3>Tampa Bay, 2025: 21 personnel</h3>
                <p>
                  Tampa Bay called an RPO on 17 of 48 early downs in 21 personnel (35.4%, adjusted to
                  33.2%). The NFL average was 5.5%. See 2025_01_TB_ATL #211 and counter-example
                  2025_02_TB_HOU #365.
                </p>
                <div className="showcase-card-foot">
                  <a
                    href={tellAnalysisHref(SHOWCASE_TELLS[2])}
                    className="showcase-card-link"
                    onClick={(event) =>
                      onShowcaseClick(event, SHOWCASE_TELLS[2].snapshot, SHOWCASE_TELLS[2].tell)
                    }
                  >
                    Open Tell Analysis →
                  </a>
                </div>
              </article>
            </div>
          </div>
        </section>

        <section id="numbers" className="lp-section numbers-section" data-flow="center" data-bg="dark">
          <div className="lp-container">
            <div className="lp-section-head is-center" data-reveal="">
              <h2 className="lp-h2">Inside the two season snapshots</h2>
              <p className="lp-subhead">Snapshots generated 2026-12-31 and checked 2027-01-01.</p>
            </div>

            <ul className="numbers-grid" data-reveal-row="">
              <li className="numbers-item">
                <div className="numbers-val">29,284</div>
                <p className="numbers-label">eligible offensive snaps scanned in 2026 Weeks 1-16</p>
              </li>
              <li className="numbers-item">
                <div className="numbers-val">34,404</div>
                <p className="numbers-label">eligible offensive snaps scanned in the full 2025 season</p>
              </li>
              <li className="numbers-item">
                <div className="numbers-val">240</div>
                <p className="numbers-label">2026 games represented in film citations</p>
              </li>
              <li className="numbers-item">
                <div className="numbers-val">285</div>
                <p className="numbers-label">2025 games represented in film citations</p>
              </li>
            </ul>
          </div>
        </section>

        <section id="comparison" className="lp-section comparison-section" data-flow="grid" data-bg="background">
          <div className="lp-container">
            <div className="lp-section-head is-center" data-reveal="">
              <h2 className="lp-h2">Raw tables, hand charting, and DIY scripts</h2>
            </div>

            <div className="comparison-wrap">
              <table className="comparison-table">
                <thead>
                  <tr>
                    <th scope="col" className="col-topic">
                      Workflow
                    </th>
                    <th scope="col" className="col-with">
                      With NFL Personnel Tell
                    </th>
                    <th scope="col" className="col-without">
                      Without
                    </th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td className="col-topic">Getting a list</td>
                    <td className="col-with" data-label="With NFL Personnel Tell">
                      Start with a filtered shortlist for all 32 teams.
                    </td>
                    <td className="col-without" data-label="Without">
                      Tag clips by hand, read through raw tendency tables, or write and maintain your
                      own nflverse scripts.
                    </td>
                  </tr>
                  <tr>
                    <td className="col-topic">Telling noise from a real tendency</td>
                    <td className="col-with" data-label="With NFL Personnel Tell">
                      We shrink small samples, run a Fisher exact test, and correct for testing many
                      splits.
                    </td>
                    <td className="col-without" data-label="Without">
                      A percentage from a handful of snaps can look as convincing as a season-long
                      pattern.
                    </td>
                  </tr>
                  <tr>
                    <td className="col-topic">League context</td>
                    <td className="col-with" data-label="With NFL Personnel Tell">
                      You see each team next to the NFL rate for the exact same cue.
                    </td>
                    <td className="col-without" data-label="Without">
                      Passing out of empty backfields can show up as a tendency, even when most teams
                      do it.
                    </td>
                  </tr>
                  <tr>
                    <td className="col-topic">Checking the film</td>
                    <td className="col-with" data-label="With NFL Personnel Tell">
                      Open a tell and download its game and play IDs.
                    </td>
                    <td className="col-without" data-label="Without">
                      You stay close to the tape when you chart by hand, but mapping a game that way
                      takes at least twice as long as the game itself. With a raw table, you still
                      have to find the plays.
                    </td>
                  </tr>
                  <tr>
                    <td className="col-topic">Missing in-season personnel data</td>
                    <td className="col-with" data-label="With NFL Personnel Tell">
                      You can scout 2026 formations and motion now and switch to 2025 for personnel.
                    </td>
                    <td className="col-without" data-label="Without">
                      With a DIY script, you handle the season-end delay in participation data
                      yourself.
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </section>

        <section id="faq" className="lp-section faq-section" data-flow="center" data-bg="surface">
          <div className="lp-container">
            <div className="faq-inner">
              <div className="lp-section-head is-center" data-reveal="">
                <h2 className="lp-h2">FAQ about the data and the stats</h2>
              </div>

              <div className="faq-list">
                <details className="faq-item" open>
                  <summary>
                    <span>
                      What are the different personnel packages in football, and what do 11, 12, 13,
                      and 21 personnel mean?
                    </span>
                    <span className="faq-icon" aria-hidden="true" />
                  </summary>
                  <div className="faq-body">
                    <p>
                      Personnel packages describe the skill players an offense sends onto the field.
                      In NFL personnel groupings, the first digit counts running backs and the second
                      counts tight ends. Wide receivers usually fill the remaining spots.
                    </p>
                    <div className="faq-table-wrap">
                      <table className="faq-table">
                        <thead>
                          <tr>
                            <th scope="col">Package</th>
                            <th scope="col">Running backs</th>
                            <th scope="col">Tight ends</th>
                            <th scope="col">Wide receivers</th>
                          </tr>
                        </thead>
                        <tbody>
                          <tr>
                            <td>11</td>
                            <td>1</td>
                            <td>1</td>
                            <td>3</td>
                          </tr>
                          <tr>
                            <td>12</td>
                            <td>1</td>
                            <td>2</td>
                            <td>2</td>
                          </tr>
                          <tr>
                            <td>13</td>
                            <td>1</td>
                            <td>3</td>
                            <td>1</td>
                          </tr>
                          <tr>
                            <td>21</td>
                            <td>2 (usually a fullback and a running back)</td>
                            <td>1</td>
                            <td>2</td>
                          </tr>
                        </tbody>
                      </table>
                    </div>
                  </div>
                </details>

                <details className="faq-item">
                  <summary>
                    <span>
                      Can I use this for a weekly self-scout instead of charting every clip by hand?
                    </span>
                    <span className="faq-icon" aria-hidden="true" />
                  </summary>
                  <div className="faq-body">
                    <p>
                      Yes, if you use it to decide which clips to watch. Team Self-Scout shows where
                      your offense differs from the league, and the command-line tool makes a
                      one-page weekly brief. You'll still need to watch those clips yourself, and the
                      tool can't analyze your own team-only video. The public explorer also doesn't
                      update automatically after each game; it shows published snapshots.
                    </p>
                  </div>
                </details>

                <details className="faq-item">
                  <summary>
                    <span>
                      How do you tell a real tendency from a cherry-picked small sample or p-hacking?
                    </span>
                    <span className="faq-icon" aria-hidden="true" />
                  </summary>
                  <div className="faq-body">
                    <p>
                      Every split gets the same test. Bayesian shrinkage moves extreme rates,
                      especially from small samples, closer to the league and team baseline. We
                      compare each cue with the team's other plays using a Fisher exact test, then
                      apply the Benjamini-Hochberg correction to keep the false discovery rate at q
                      {"<="} 0.05. A tell needs at least 20 snaps across at least 3 games. A team can
                      still change its play calling after we publish a snapshot.
                    </p>
                  </div>
                </details>

                <details className="faq-item">
                  <summary>
                    <span>
                      Why don't obvious habits like passing from shotgun or an empty backfield flood
                      the list?
                    </span>
                    <span className="faq-icon" aria-hidden="true" />
                  </summary>
                  <div className="faq-body">
                    <p>
                      They're hidden by default when a team behaves like the rest of the league. If a
                      team is at least 12 percentage points away from the NFL rate for that look, its
                      tell appears. In 2026, this hides 456 of 700 tells, and you can turn the filter
                      off to see them.
                    </p>
                  </div>
                </details>

                <details className="faq-item">
                  <summary>
                    <span>
                      How can I check a tell on All-22 film instead of trusting a black-box stat?
                    </span>
                    <span className="faq-icon" aria-hidden="true" />
                  </summary>
                  <div className="faq-body">
                    <p>
                      Open the tell and find its <code>game_id</code> and <code>play_id</code> entries
                      in your own All-22. Watch the counter-examples too, when there are any, before
                      you build a game plan around the tendency. We don't host film.
                    </p>
                  </div>
                </details>

                <details className="faq-item">
                  <summary>
                    <span>
                      Why does 2026 show formation, motion, and RPO tells, while full personnel and
                      player on/off splits are in 2025?
                    </span>
                    <span className="faq-icon" aria-hidden="true" />
                  </summary>
                  <div className="faq-body">
                    <p>
                      nflverse hasn't released its 2026 participation data, which records who was on
                      the field for every snap. That data usually comes out after the season. For
                      2026 Weeks 1-16, we use play-by-play and FTN charting and leave the missing
                      personnel data out instead of guessing. You can switch to 2025 for full
                      personnel and player on/off splits.
                    </p>
                  </div>
                </details>

                <details className="faq-item">
                  <summary>
                    <span>
                      Is this free to use without an account or subscription, and what data and
                      license does it use?
                    </span>
                    <span className="faq-icon" aria-hidden="true" />
                  </summary>
                  <div className="faq-body">
                    <p>
                      Yes. It's free, with no account, subscription, or credit card. The software is
                      MIT licensed, and the data comes only from public nflverse tables. Derived data
                      is shared under CC-BY-SA 4.0 with attribution to nflverse and FTN.
                    </p>
                  </div>
                </details>

                <details className="faq-item">
                  <summary>
                    <span>Can I export the exact plays for film review, or run the analysis myself?</span>
                    <span className="faq-icon" aria-hidden="true" />
                  </summary>
                  <div className="faq-body">
                    <p>
                      Yes to both. In Tell Analysis, download the plays as CSV or JSON. If you want
                      to rerun the analysis, the open-source Python pipeline on GitHub writes JSON,
                      CSV, and Markdown reports, though you'll need a few extra system libraries to
                      make PDF briefs.
                    </p>
                  </div>
                </details>
              </div>
            </div>
          </div>
        </section>

        <section id="final-cta" className="lp-section final-cta-section" data-flow="visual-right" data-bg="dark">
          <div className="lp-container final-cta-grid">
            <div data-reveal="">
              <h2 className="lp-h2">Who are you scouting this week?</h2>
              <p className="lp-subhead">
                Find the plays where that offense tends to tip its call, and check them on film.
              </p>
              <div className="final-cta-actions">
                <a href="#tells" className="lp-btn-main" onClick={() => trackCtaClick("final-cta")}>
                  Explore 2026 tells
                </a>
                <span className="final-cta-note">No account or login.</span>
              </div>
            </div>

            <div className="final-cta-visual" data-reveal="" style={delay(100)}>
              <div className="vis-chrome">
                <div className="vis-chrome-left">
                  <Dots />
                  <span className="vis-url">mattherzog.xyz/nfl-personnel-tells/</span>
                </div>
                <span className="vis-pill is-accent">2026 Top Tells</span>
              </div>
              <div className="final-cta-rows">
                <div className="final-cta-row">
                  <div>
                    <div className="final-cta-row-title">Carolina Panthers · Pistol on early downs</div>
                    <div className="final-cta-row-sub">RPO 51.4% adjusted vs 12.2% NFL baseline</div>
                    <div className="vis-bar-track final-cta-visual-bar" aria-hidden="true">
                      <div className="vis-bar-fill" style={{ width: "51.4%" }} />
                      <span className="vis-bar-tick" style={{ left: "12.2%" }} />
                    </div>
                  </div>
                  <div className="final-cta-row-pct">51.4%</div>
                </div>
                <div className="final-cta-row">
                  <div>
                    <div className="final-cta-row-title">
                      Arizona Cardinals · Under center in neutral situations
                    </div>
                    <div className="final-cta-row-sub">
                      Play-action 57.5% adjusted vs 80.9% NFL baseline
                    </div>
                    <div className="vis-bar-track final-cta-visual-bar" aria-hidden="true">
                      <div className="vis-bar-fill" style={{ width: "57.5%" }} />
                      <span className="vis-bar-tick" style={{ left: "80.9%" }} />
                    </div>
                  </div>
                  <div className="final-cta-row-pct">57.5%</div>
                </div>
                <div className="final-cta-row">
                  <div>
                    <div className="final-cta-row-title">
                      San Francisco 49ers · Under center on early downs
                    </div>
                    <div className="final-cta-row-sub">
                      Play-action 58.6% adjusted vs 81.1% NFL baseline
                    </div>
                    <div className="vis-bar-track final-cta-visual-bar" aria-hidden="true">
                      <div className="vis-bar-fill" style={{ width: "58.6%" }} />
                      <span className="vis-bar-tick" style={{ left: "81.1%" }} />
                    </div>
                  </div>
                  <div className="final-cta-row-pct">58.6%</div>
                </div>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer id="footer" className="footer-bar">
        <div className="lp-container">
          <div className="footer-top">
            <a href="#hero" className="lp-brand">
              <span className="lp-brand-mark" aria-hidden="true" />
              NFL Personnel Tell
            </a>
            <div className="footer-links">
              <a
                href="https://github.com/mherzog4/NFL-Personnel-Tell"
                target="_blank"
                rel="noopener noreferrer"
                onClick={() => trackCtaClick("footer_github")}
              >
                GitHub
              </a>
              <a href="https://x.com/mattherzogx" target="_blank" rel="noopener noreferrer">
                Matt Herzog on X
              </a>
              <a
                href="https://www.linkedin.com/in/mtmherzog"
                target="_blank"
                rel="noopener noreferrer"
              >
                LinkedIn
              </a>
            </div>
          </div>
          <p className="footer-legal">
            Software licensed under MIT. Data from nflverse, including FTN charting and participation
            data; derived data licensed under CC-BY-SA 4.0.
          </p>
          {attribution ? (
            <div className="footer-attribution">
              <p>{attribution.statement}</p>
              <p>{attribution.modifications}</p>
              <p>
                <a href="https://github.com/nflverse/nflverse-data">nflverse data</a>
                {" · "}
                {attribution.licenses.map((license, index) => (
                  <span key={license.id}>
                    {index > 0 ? " · " : ""}
                    <a href={license.url}>{license.name}</a>
                  </span>
                ))}
                {" · "}
                <a href={attribution.repo_url}>Source</a>
              </p>
            </div>
          ) : null}
        </div>
      </footer>
    </>
  );
}
