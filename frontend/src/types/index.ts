export interface FleetSummary {
  total_engines: number;
  health_distribution: {
    HEALTHY: number;
    LOW: number;
    MEDIUM: number;
    HIGH: number;
    CRITICAL: number;
  };
  critical_engines_count: number;
  high_risk_engines_count: number;
  average_fleet_health: number;
  average_predicted_rul: number;
  total_estimated_downtime_risk: number;
}

export interface EngineItem {
  id: number;
  engine_id: number;
  fleet_name: string;
  current_cycle: number;
  max_cycles: number;
  health_index: number;
  risk_level: 'HEALTHY' | 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  criticality: string;
  updated_at: string;
}

export interface TelemetryPoint {
  cycle: number;
  setting_1: number;
  setting_2: number;
  setting_3: number;
  s1: number;
  s2: number;
  s3: number;
  s4: number;
  s7: number;
  s8: number;
  s9: number;
  s11: number;
  s12: number;
  s13: number;
  s14: number;
  s15: number;
  s17: number;
  s20: number;
  s21: number;
  [key: string]: number;
}

export interface PredictionData {
  engine_id: number;
  cycle: number;
  predicted_rul: number;
  confidence_lower: number;
  confidence_upper: number;
  model_name: string;
  health_index: number;
  risk_level: string;
  anomaly_score: number;
  is_anomaly: boolean;
  contributing_anomaly_sensors: string[];
}

export interface PriorityItem {
  rank: number;
  engine_id: number;
  priority_score: number;
  risk_level: string;
  predicted_rul: number;
  estimated_downtime_cost: number;
  urgency_reason: string;
  current_cycle: number;
}

export interface SensorSummary {
  mean: number;
  std: number;
  min_val: number;
  max_val: number;
  is_flatline: boolean;
  out_of_range_count: number;
  spike_count: number;
}

export interface DataQualityReport {
  dataset_name: string;
  total_records: number;
  total_engines: number;
  missing_values_count: number;
  duplicate_records_count: number;
  invalid_sequences_count: number;
  flatline_sensors: string[];
  total_out_of_range_count: number;
  total_spikes_count: number;
  sensor_summaries: Record<string, SensorSummary>;
  is_passed: boolean;
  status_summary: string;
}

export interface MLModelInfo {
  id: number;
  name: string;
  algorithm: string;
  rmse: number;
  mae: number;
  nasa_score: number;
  is_active: boolean;
  created_at: string;
}

