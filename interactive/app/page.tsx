import results from "@/data/results.json";
import { BASE, media } from "@/explorer/media";
import { STRATEGIES, STRATEGY_COUNT } from "@/explorer/strategies";
import { CopyBlock } from "./components/CopyBlock";
import { Explorer } from "./components/Explorer";
import { Gateway } from "./components/Gateway";
import { HeroDemo } from "./components/HeroDemo";
import { Loop } from "./components/Loop";
import { Results } from "./components/Results";

const REPO = "https://github.com/jasperan/agent-reasoning";

const INSTALL = `pip install "agent-reasoning[server]"
agent-reasoning-server --port 8080`;

const REQUEST = `curl http://localhost:8080/api/generate -d '{
  "model": "qwen3.5:4b+auto",
  "prompt": "What is 15% of 240?",
  "stream": false
}'`;

const SCORED = new Set(Object.values(results).flatMap((rows) => rows.map((row) => row.id)));
const MEASURED = STRATEGIES.filter(({ id }) => id !== "standard" && SCORED.has(id)).length;

export default function Home() {
  const loop = media("loop.mp4");
  const terminal = [
    { src: media("tui-wide.mp4"), poster: media("tui-wide.png") ?? undefined, shape: "hidden sm:block aspect-[1184/972]" },
    { src: media("tui-narrow.mp4"), poster: media("tui-narrow.png") ?? undefined, shape: "sm:hidden aspect-[896/992]" },
  ];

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
              strategies to choose from, and an app that chats through Ollama&apos;s or OpenAI&apos;s API keeps its code.
            </p>
            <p className="mt-4 max-w-xl leading-7 sm:text-lg sm:leading-8">
              With <code>+auto</code>, qwen3.5:4b is as accurate as with its own thinking and uses 47% fewer tokens: 88.0% against
              87.2% on <a className="link" href="#results">1,000 short questions</a>.
            </p>
            <div className="mt-8 space-y-4">
              <CopyBlock code={INSTALL} title="Install and start, with Ollama running" />
              <CopyBlock code={REQUEST} title="Ask through the gateway">
                {REQUEST.split("+auto")[0]}
                <span className="text-accent">+auto</span>
                {REQUEST.split("+auto")[1]}
              </CopyBlock>
            </div>
          </div>
          <HeroDemo />
        </section>

        {loop && (
          <section id="loop" className="band">
            <div className="wrap grid gap-x-14 gap-y-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
              <div>
                <h2 className="section-title">One question, four names</h2>
                <p className="leading-7 text-fg-2">
                  The suffix decides the route to the answer, and the bill. Here all four names reach 11, with 1 to 16 model
                  calls and 590 to 8,881 tokens.
                </p>
                <p className="mt-4 text-sm leading-6 text-fg-2">
                  Recorded runs, with the step texts shortened. The plain name is the middle one of ten runs by tokens; nine of
                  the ten answered 11, and one ran out of room before it answered. The others ran once each, with 1.2.0 + fixes,
                  47f8f7c.
                </p>
              </div>
              <Loop
                src={loop}
                poster={media("loop.png") ?? undefined}
                label="Silent loop. The name qwen3.5:4b gains +cot, +consistency and +tot, and the route from question to answer changes each time: straight, five steps, five parallel attempts, a tree."
              />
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
              Every prompt, reply, score and vote here was recorded from <code>qwen3.5:4b</code>, mistakes included. The model&apos;s
              own thinking is off, as it is by default when you add a suffix: the strategy does that work instead. The notes
              are ours, and nothing runs in your browser.
            </p>
            <Explorer />
          </div>
        </section>

        <section id="results" className="band">
          <div className="wrap">
            <h2 className="section-title">+auto is as accurate as the model&apos;s own thinking, with 47% fewer tokens</h2>
            <p className="section-lead !mb-4">
              Thinking is what you have before you install anything: <code>qwen3.5:4b</code> does it by default. It got 87.2%
              right at 2,353 tokens per question, and <code>+auto</code> got 88.0% at 1,239. No strategy clearly beats it. Our own
              test uses short questions and covers {MEASURED} of the {STRATEGY_COUNT}.
            </p>
            <p className="section-lead">
              One caveat: 23 of the 1,000 thinking replies did not finish within 15,900 tokens and count as wrong. Where thinking
              did finish, on 977 questions, <code>+auto</code> is about a point behind, within noise, and used 41% fewer tokens:
              1,207 against 2,031.
            </p>
            <Results />
          </div>
        </section>

        {terminal.every((cut) => cut.src) && (
          <section id="terminal" className="band">
            <div className="wrap">
              <h2 className="section-title">Watch it happen in your terminal</h2>
              <p className="section-lead">
                The terminal app in the repository draws the trees, votes and scores while the model works.
              </p>
              <figure className="max-w-4xl">
                {terminal.map(({ src, poster, shape }) => (
                  <video
                    key={src}
                    className={`${shape} w-full rounded-lg border border-border`}
                    controls
                    muted
                    playsInline
                    preload="none"
                    poster={poster}
                    src={src ?? undefined}
                    aria-label="Recording of the terminal app: Tree of Thoughts scores ten steps for a water jug puzzle, drops four, and answers from the best path. No sound."
                  />
                ))}
                <figcaption className="mt-4 text-sm leading-6 text-fg-2">
                  A real run of <code>qwen3.5:4b+tot</code>, sped up: the model worked for 211 seconds on a graphics card it
                  shared with other jobs, and the recording lasts 17. The clock at the bottom of the recording shows the real time.
                  <span className="sm:hidden"> Cropped to the main pane to fit this screen.</span>
                </figcaption>
              </figure>
            </div>
          </section>
        )}

        <section className="band">
          <div className="wrap grid gap-10 lg:grid-cols-[minmax(0,1fr)_440px]">
            <div>
              <h2 className="section-title">Start with +auto</h2>
              <p className="max-w-xl leading-7 text-fg-2">
                For questions with a short answer, it answers, checks itself once, and spends more calls only when the two disagree. Then ask your own questions
                under the bare name, where the model thinks for itself, and under +standard, where it does not. Keep the one
                that earns its tokens. For writing, use +cot.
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
          <a className="link" href={`${BASE}/slides/`}>Slides</a>
          <a className="link" href={`${REPO}/blob/main/benchmarks/SMALL_MODELS.md`}>Which small model to use</a>
          <a className="link" href={`${REPO}/blob/main/LICENSE`}>MIT license</a>
        </div>
      </footer>
    </>
  );
}
