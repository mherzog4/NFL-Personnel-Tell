import { useEffect, useState, type MouseEvent } from "react";
import { App } from "../App";
import { loadManifest } from "../data";
import type { AttributionBlock } from "../types";
import { trackCtaClick } from "./analytics";
import { requestOpenTell, scrollToTells, tellAnalysisHref } from "./openTell";
import { useLandingMeasure } from "./useLandingMeasure";
import { useLandingMotion } from "./useLandingMotion";

const AHA_TELL = {
  snapshot: "2026-w16-partial",
  tell: "CAR|2026|formation_PISTOL|early_down|rpo|high",
} as const;

function onAhaClick(event: MouseEvent<HTMLAnchorElement>) {
  trackCtaClick("hero_aha");
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
    return;
  }
  event.preventDefault();
  requestOpenTell(AHA_TELL);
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
            <a href="#tells">Live tells</a>
            <a href="#faq">FAQ</a>
            <a
              href="https://github.com/mherzog4/NFL-Personnel-Tell"
              target="_blank"
              rel="noopener noreferrer"
            >
              GitHub
            </a>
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
              <p className="hero-lede" data-reveal="load">
                Filters out small-sample flukes and obvious league habits across all 32 teams, with
                exact <code>game_id</code> and <code>play_id</code> citations for All-22.
              </p>
              <div className="hero-cta-row" data-reveal="load">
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
              <p className="lp-next-to">Free, MIT open source, no login required.</p>
            </div>
            <a
              className="aha-card"
              href={tellAnalysisHref(AHA_TELL)}
              onClick={onAhaClick}
              data-reveal="load"
            >
              <div className="aha-card-top">
                <span className="aha-label">2026 Top Tell · Carolina Panthers</span>
                <span className="vis-pill is-accent">+39.2 pts</span>
              </div>
              <p className="aha-takeaway">
                In pistol on early downs, Carolina runs an RPO 51.4% of the time vs 12.2% NFL avg
                (+39.2 pts).
              </p>
              <div className="aha-bars">
                <div className="aha-bar-row">
                  <div className="aha-bar-meta">
                    <span>51.4% CAR shrunk</span>
                    <strong>51.4%</strong>
                  </div>
                  <div className="vis-bar-track" aria-hidden="true">
                    <div className="vis-bar-fill" style={{ width: "51.4%" }} />
                  </div>
                </div>
                <div className="aha-bar-row">
                  <div className="aha-bar-meta">
                    <span>12.2% NFL avg</span>
                    <strong>12.2%</strong>
                  </div>
                  <div className="vis-bar-track" aria-hidden="true">
                    <div className="vis-bar-fill is-nfl" style={{ width: "12.2%" }} />
                  </div>
                </div>
              </div>
              <div className="aha-cite">
                <code>2026_02_CAR_ATL #309</code>
                <span>counter #911</span>
              </div>
              <span className="aha-action">Inspect Tell Analysis</span>
            </a>
          </div>
        </section>

        <section id="tells" className="explorer-section" data-flow="grid" data-bg="background">
          <div className="lp-container">
            <div className="explorer-head">
              <h2 className="explorer-h2">Live 32-team explorer</h2>
              <p className="explorer-sub">
                2026 formation, motion, and RPO tells, plus 2025 personnel splits.
              </p>
            </div>
            <div className="lp-frame explorer-stage">
              <div className="explorer-embed">
                <App embedded />
              </div>
            </div>
          </div>
        </section>

        <section id="how-it-works" className="trust-section" data-flow="grid" data-bg="surface">
          <div className="lp-container">
            <h2 className="trust-h2">Why trust it</h2>
            <div className="trust-grid" data-reveal-row="">
              <article className="trust-card">
                <h3>Real outliers only</h3>
                <p>
                  5,720 2026 splits tested, then 244 real tells shown after Bayesian shrinkage,
                  BH-FDR <code>q {"<="} 0.05</code>, <code>n {">="} 20</code>, and hiding obvious
                  structural habits like shotgun on 3rd-and-long.
                </p>
              </article>
              <article className="trust-card">
                <h3>Exact plays for All-22</h3>
                <p>
                  Every tell cites exact <code>game_id</code> and <code>play_id</code> plays plus
                  counter-examples across 240+ games, exportable to CSV or JSON in one click.
                </p>
              </article>
              <article className="trust-card">
                <h3>Honest scope, $0 MIT</h3>
                <p>
                  Live 2026 Weeks 1-16 formation/motion/RPO tells separated cleanly from full 2025
                  11-man personnel and player on/off splits, built strictly on public{" "}
                  <code>nflverse</code> data.
                </p>
              </article>
            </div>
          </div>
        </section>

        <section id="faq" className="faq-section" data-flow="center" data-bg="surface">
          <div className="lp-container">
            <div className="faq-inner">
              <h2 className="faq-h2">FAQ</h2>
              <div className="faq-list">
                <details className="faq-item">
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
