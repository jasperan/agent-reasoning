import { BASE, media } from "@/explorer/media";
import { STRATEGY_COUNT } from "@/explorer/strategies";
import { CopyBlock } from "./components/CopyBlock";
import { Explorer } from "./components/Explorer";
import { Gateway } from "./components/Gateway";
import { HeroDemo } from "./components/HeroDemo";
import { Results } from "./components/Results";

const REPO = "https://github.com/jasperan/agent-reasoning";

const INSTALL = `pip install "agent-reasoning[server]"
agent-reasoning-server --port 8080`;

const REQUEST = `curl http://localhost:8080/api/generate -d '{
  "model": "qwen3.5:4b+consistency",
  "prompt": "What is 4,817 * 36? Reply with the number only.",
  "stream": false
}'`;

export default function Home() {
  const film = media("film.mp4");
  const poster = media("film-poster.jpg", "film-poster.png") ?? undefined;
  const terminal = media("tui.png", "tui.webp", "tui.svg");

  return (
    <>
      <a href="#main" className="skip-link">Skip to content</a>
      <header className="sticky top-0 z-50 border-b border-border bg-background">
        <div className="wrap flex h-14 items-center justify-between gap-6">
          <a href="#top" className="shrink-0">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={`${BASE}/wordmark.svg`} alt="agent-reasoning" width={157} height={22} />
          </a>
          <nav aria-label="Page" className="flex items-center gap-1 text-sm">
            <a className="nav-link max-sm:hidden" href="#gateway">Gateway</a>
            <a className="nav-link max-sm:hidden" href="#strategies">Strategies</a>
            <a className="nav-link max-sm:hidden" href="#results">Results</a>
            <a className="nav-link" href={REPO}>GitHub</a>
          </nav>
        </div>
      </header>

      <main id="main">
        <section id="top" className="wrap grid items-start gap-x-14 gap-y-10 pb-20 pt-10 lg:grid-cols-[minmax(0,1fr)_440px] lg:pt-14">
          <div className="min-w-0">
            <h1 className="text-balance text-[32px] font-medium leading-[1.1] tracking-[-0.025em] sm:text-5xl">
              Add a reasoning strategy to any Ollama model by changing its name
            </h1>
            <p className="mt-4 max-w-xl leading-7 text-fg-2 sm:mt-5 sm:text-lg sm:leading-8">
              Point your app at the gateway instead of Ollama and put a suffix on the model. There are {STRATEGY_COUNT}{" "}
              strategies to choose from, and your app&apos;s code stays as it is.
            </p>
            <div className="mt-8 space-y-4">
              <CopyBlock code={INSTALL} title="Install and start, with Ollama running" />
              <CopyBlock code={REQUEST} title="Ask through the gateway">
                {REQUEST.split("+consistency")[0]}
                <span className="text-accent">+consistency</span>
                {REQUEST.split("+consistency")[1]}
              </CopyBlock>
            </div>
          </div>
          <HeroDemo />
        </section>

        {film && (
          <section className="band">
            <div className="wrap">
              <video className="w-full rounded-lg border border-border" controls playsInline preload="metadata" poster={poster}>
                <source src={film} type="video/mp4" />
              </video>
            </div>
          </section>
        )}

        <section id="gateway" className="band">
          <div className="wrap">
            <h2 className="section-title">What the gateway does with a name</h2>
            <p className="section-lead">
              It speaks the Ollama and OpenAI chat formats. Type any model name to see where the request goes.
            </p>
            <Gateway />
          </div>
        </section>

        <section id="strategies" className="band">
          <div className="wrap">
            <h2 className="section-title">Read what each strategy did</h2>
            <p className="section-lead">
              Every prompt, reply, score and vote here was recorded from <code>qwen3.5:4b</code>, mistakes included. Each
              run names the version it came from. The notes beside them are ours. Nothing runs in your browser.
            </p>
            <Explorer />
          </div>
        </section>

        <section id="results" className="band">
          <div className="wrap">
            <h2 className="section-title">Most strategies do not beat a direct answer</h2>
            <p className="section-lead">
              That is what our own test of short questions shows. Use a strategy when you want the working, the tools or a
              second opinion, and check the bill.
            </p>
            <Results />
          </div>
        </section>

        {terminal && (
          <section id="terminal" className="band">
            <div className="wrap">
              <h2 className="section-title">Watch it happen in your terminal</h2>
              <p className="section-lead">
                The terminal app in the repository draws the trees, votes and scores while the model works.
              </p>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={terminal} alt="The terminal app showing a strategy at work" className="w-full rounded-lg border border-border" loading="lazy" />
            </div>
          </section>
        )}

        <section className="band">
          <div className="wrap grid gap-10 lg:grid-cols-[minmax(0,1fr)_440px]">
            <div>
              <h2 className="section-title">Start with +auto</h2>
              <p className="max-w-xl leading-7 text-fg-2">
                It answers, checks itself once, and spends more calls only when the two disagree. If the answer does not
                change, go back to the bare model name and keep the tokens.
              </p>
            </div>
            <CopyBlock code={`ollama pull qwen3.5:4b\n${INSTALL}`} title="From nothing to a running gateway" />
          </div>
        </section>
      </main>

      <footer className="border-t border-border py-8 text-sm text-fg-2">
        <div className="wrap flex flex-wrap gap-x-6 gap-y-3">
          <a className="link" href={REPO}>GitHub</a>
          <a className="link" href="https://pypi.org/project/agent-reasoning/">PyPI</a>
          <a className="link" href={`${REPO}/blob/main/benchmarks/SMALL_MODELS.md`}>Which small model to use</a>
          <a className="link" href={`${REPO}/blob/main/LICENSE`}>MIT license</a>
        </div>
      </footer>
    </>
  );
}
