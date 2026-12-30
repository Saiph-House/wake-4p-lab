interface MatrixInspectorProps {
  weights: {
    alp: number;
    hce: number;
    shem: number;
    shaun: number;
  } | null;
  finalLoss: number | null;
}

const WEIGHT_META: Array<{ key: "alp" | "hce" | "shem" | "shaun"; edge: string }> = [
  { key: "alp", edge: "token 0 → token 0" },
  { key: "hce", edge: "token 0 → token 1" },
  { key: "shem", edge: "token 1 → token 0" },
  { key: "shaun", edge: "token 1 → token 1" },
];

export function MatrixInspector({ weights, finalLoss }: MatrixInspectorProps) {
  const active = weights ?? { alp: 0.1, hce: -0.1, shem: -0.1, shaun: 0.1 };

  return (
    <section className="panel" aria-labelledby="matrix-heading">
      <h2 id="matrix-heading">Weight Matrix Inspector (2×2)</h2>
      <p className="muted">
        {finalLoss !== null
          ? `Final average cross-entropy loss: ${finalLoss.toFixed(6)}`
          : "Showing initial baseline weights prior to training."}
      </p>
      <div className="matrix-grid">
        {WEIGHT_META.map(({ key, edge }) => {
          const val = active[key];
          const clampedPct = Math.max(0, Math.min(100, Math.round(((val + 5) / 10) * 100)));
          return (
            <article key={key} className="weight-card" aria-label={`${key} weight`}>
              <div className="weight-label">{key}</div>
              <div className="muted">{edge}</div>
              <div className="weight-value">{val.toFixed(6)}</div>
              <div
                className="bar-track"
                role="progressbar"
                aria-label={`${key} magnitude`}
                aria-valuemin={-5}
                aria-valuemax={5}
                aria-valuenow={Number(val.toFixed(3))}
              >
                <div className="bar-fill" style={{ width: `${clampedPct}%` }} />
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
