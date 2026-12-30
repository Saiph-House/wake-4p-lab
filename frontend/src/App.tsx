import { useEffect, useState } from "react";
import { ChannelTrace } from "./components/ChannelTrace";
import { MatrixInspector } from "./components/MatrixInspector";
import { TokenControls } from "./components/TokenControls";
import type { RunResponse } from "./types";

export function App() {
  const [datasets, setDatasets] = useState<string[]>([]);
  const [datasetName, setDatasetName] = useState<string>("tick_tock");
  const [epochs, setEpochs] = useState<number>(20);
  const [learningRate, setLearningRate] = useState<number>(0.5);
  const [steps, setSteps] = useState<number>(5);
  const [running, setRunning] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [runData, setRunData] = useState<RunResponse | null>(null);
  const [copyStatus, setCopyStatus] = useState<"idle" | "copied" | "failed">("idle");

  useEffect(() => {
    fetch("/api/datasets")
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status} loading datasets`);
        return res.json() as Promise<{ datasets: string[] }>;
      })
      .then((payload) => {
        setDatasets(payload.datasets);
        if (payload.datasets.length > 0 && !payload.datasets.includes("tick_tock")) {
          setDatasetName(payload.datasets[0]);
        }
      })
      .catch((err: Error) => {
        setError(`Could not reach local API (/api/datasets): ${err.message}`);
      });
  }, []);

  async function handleRun() {
    setRunning(true);
    setError(null);
    setCopyStatus("idle");
    try {
      const res = await fetch("/api/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          dataset_name: datasetName,
          epochs,
          learning_rate: learningRate,
          start_token: 0,
          steps,
        }),
      });
      if (!res.ok) {
        const body = await res.text();
        throw new Error(`HTTP ${res.status}: ${body}`);
      }
      const data = (await res.json()) as RunResponse;
      setRunData(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unexpected error executing run.");
    } finally {
      setRunning(false);
    }
  }

  async function handleCopyResults() {
    if (!runData) return;
    const text = JSON.stringify(runData, null, 2);

    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
      } else {
        const textarea = document.createElement("textarea");
        textarea.value = text;
        textarea.setAttribute("readonly", "");
        textarea.style.position = "absolute";
        textarea.style.left = "-9999px";
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand("copy");
        document.body.removeChild(textarea);
      }
      setCopyStatus("copied");
      window.setTimeout(() => setCopyStatus("idle"), 2000);
    } catch {
      setCopyStatus("failed");
      window.setTimeout(() => setCopyStatus("idle"), 2500);
    }
  }

  const result = runData?.result ?? null;

  return (
    <div className="layout">
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>

      <header>
        <h1>wake-4p-lab</h1>
        <p className="muted">
          4-Parameter Bigram LLM (alp, hce, shem, shaun) inside a 4-Channel Finnegans Wake
          Multiplexer (CH 00 ALP → CH 01 HCE → CH 02 Shem → CH 03 Shaun).
        </p>
      </header>

      <main id="main-content">
        <TokenControls
          datasets={datasets}
          datasetName={datasetName}
          epochs={epochs}
          learningRate={learningRate}
          steps={steps}
          running={running}
          onDatasetChange={setDatasetName}
          onEpochsChange={setEpochs}
          onLearningRateChange={setLearningRate}
          onStepsChange={setSteps}
          onRun={handleRun}
        />

        {error && (
          <section className="panel" role="alert">
            <strong>Error:</strong> {error}
          </section>
        )}

        <section className="panel" aria-labelledby="output-heading" aria-live="polite">
          <div className="output-header">
            <h2 id="output-heading">Generated Output &amp; Status</h2>
            {runData && (
              <button
                type="button"
                className="btn-secondary"
                onClick={handleCopyResults}
                aria-label="Copy full run results as JSON to clipboard"
              >
                {copyStatus === "copied"
                  ? "Copied JSON!"
                  : copyStatus === "failed"
                    ? "Copy failed"
                    : "Copy Results (JSON)"}
              </button>
            )}
          </div>
          {result ? (
            <>
              <p>
                Run ID: <code>{runData?.run_id}</code>{" "}
                <span
                  className={
                    result.status === "VERIFIED"
                      ? "status-badge status-ok"
                      : result.status === "HALTED_HCE"
                        ? "status-badge status-warn"
                        : "status-badge status-err"
                  }
                >
                  {result.status}
                </span>
              </p>
              <div className="output-box">
                {result.generated ?? "(No tokens generated — halted or quarantined upstream.)"}
              </div>
              {result.flags.length > 0 && (
                <ul>
                  {result.flags.map((flag) => (
                    <li key={flag}>{flag}</li>
                  ))}
                </ul>
              )}
            </>
          ) : (
            <p className="muted">Waiting for first run.</p>
          )}
        </section>

        <MatrixInspector
          weights={result?.final_weights ?? null}
          finalLoss={result?.final_loss ?? null}
        />

        <ChannelTrace trace={result?.trace ?? []} />
      </main>

      <footer>
        Localhost-only sandbox (127.0.0.1). CH 03 (Shaun) performs stateless word math with zero
        disk or network privileges.
      </footer>
    </div>
  );
}
