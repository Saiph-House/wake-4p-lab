export interface ChannelEvent {
  channel: string;
  role: string;
  status: string;
  timestamp: string;
  detail: Record<string, unknown>;
}

export interface EpochSnapshot {
  epoch: number;
  avg_loss: number;
  weights: {
    alp: number;
    hce: number;
    shem: number;
    shaun: number;
  };
  p_tick_to_tock: number;
  p_tock_to_tick: number;
}

export interface PipelineResult {
  status: "VERIFIED" | "HALTED_HCE" | "QUARANTINED_SHEM";
  config: {
    dataset_name: string;
    epochs: number;
    learning_rate: number;
    start_token: number;
    steps: number;
  };
  trace: ChannelEvent[];
  generated: string | null;
  final_weights: {
    alp: number;
    hce: number;
    shem: number;
    shaun: number;
  } | null;
  final_loss: number | null;
  history: EpochSnapshot[];
  flags: string[];
}

export interface RunResponse {
  run_id: string;
  result: PipelineResult;
}
