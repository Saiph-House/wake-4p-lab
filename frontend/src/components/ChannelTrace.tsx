import type { ChannelEvent } from "../types";

interface ChannelTraceProps {
  trace: ChannelEvent[];
}

export function ChannelTrace({ trace }: ChannelTraceProps) {
  return (
    <section className="panel" aria-labelledby="trace-heading">
      <h2 id="trace-heading">4-Channel Execution Trace</h2>
      {trace.length === 0 ? (
        <p className="muted">No run executed yet. Select a dataset and run the pipeline.</p>
      ) : (
        trace.map((event, idx) => {
          const badgeClass =
            event.status === "OK"
              ? "status-badge status-ok"
              : event.status === "HALTED"
                ? "status-badge status-warn"
                : "status-badge status-err";
          return (
            <details key={`${event.channel}-${idx}`} className="trace-item" open={idx === trace.length - 1}>
              <summary>
                {event.channel} — {event.role}{" "}
                <span className={badgeClass}>{event.status}</span>
              </summary>
              <p className="muted">Timestamp: {event.timestamp}</p>
              <pre>{JSON.stringify(event.detail, null, 2)}</pre>
            </details>
          );
        })
      )}
    </section>
  );
}
