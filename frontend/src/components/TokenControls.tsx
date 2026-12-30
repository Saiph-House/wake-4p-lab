interface TokenControlsProps {
  datasets: string[];
  datasetName: string;
  epochs: number;
  learningRate: number;
  steps: number;
  running: boolean;
  onDatasetChange: (value: string) => void;
  onEpochsChange: (value: number) => void;
  onLearningRateChange: (value: number) => void;
  onStepsChange: (value: number) => void;
  onRun: () => void;
}

export function TokenControls({
  datasets,
  datasetName,
  epochs,
  learningRate,
  steps,
  running,
  onDatasetChange,
  onEpochsChange,
  onLearningRateChange,
  onStepsChange,
  onRun,
}: TokenControlsProps) {
  return (
    <section className="panel" aria-labelledby="controls-heading">
      <h2 id="controls-heading">Run Controls</h2>
      <div className="controls-grid">
        <label htmlFor="dataset-select">
          Dataset
          <select
            id="dataset-select"
            value={datasetName}
            onChange={(e) => onDatasetChange(e.target.value)}
          >
            {datasets.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </label>

        <label htmlFor="epochs-input">
          Epochs ({epochs})
          <input
            id="epochs-input"
            type="range"
            min={1}
            max={100}
            value={epochs}
            onChange={(e) => onEpochsChange(Number(e.target.value))}
          />
        </label>

        <label htmlFor="lr-input">
          Learning Rate
          <input
            id="lr-input"
            type="number"
            min={0.05}
            max={5}
            step={0.05}
            value={learningRate}
            onChange={(e) => onLearningRateChange(Number(e.target.value))}
          />
        </label>

        <label htmlFor="steps-input">
          Generation Steps
          <input
            id="steps-input"
            type="number"
            min={1}
            max={25}
            step={1}
            value={steps}
            onChange={(e) => onStepsChange(Number(e.target.value))}
          />
        </label>
      </div>

      <button type="button" onClick={onRun} disabled={running || datasets.length === 0}>
        {running ? "Running 4-Channel Pipeline..." : "Run Wake-Mux Pipeline"}
      </button>
    </section>
  );
}
