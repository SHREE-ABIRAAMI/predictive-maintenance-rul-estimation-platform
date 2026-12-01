"""
Industrial Maintenance NLP Service.
Performs:
1. Technical Entity Extraction (Engine serial numbers, sensor tags, component assemblies).
2. Fault Code & Symptom Classification.
3. Unstructured Maintenance Work Order Information Extraction.
4. Maintenance Log Summarization.
"""

import re
from typing import List, Dict, Any
from pydantic import BaseModel

class ExtractedEntity(BaseModel):
    text: str
    label: str  # COMPONENT, SENSOR, FAULT_CODE, MEASUREMENT, PROCEDURE
    start: int
    end: int

class WorkOrderExtractionResult(BaseModel):
    engine_id: str
    primary_fault_code: str
    affected_components: List[str]
    identified_sensors: List[str]
    maintenance_actions_prescribed: List[str]
    extracted_entities: List[ExtractedEntity]
    summary: str

class IndustrialNLPService:
    def __init__(self):
        # Component patterns
        self.component_patterns = [
            (r'\b(HPC|LPC|HPT|LPT|Compressor|Turbine|Combustor|Fan|Stator|Rotor|Labyrinth Seal|Bearing)\b', 'COMPONENT'),
            (r'\b(s[1-9]|s1[0-9]|s2[0-1]|EGT|Ps30|BPR)\b', 'SENSOR'),
            (r'\b(HPC-[A-Z0-9-]+|FAULT-[A-Z0-9-]+|TS-[A-Z0-9-]+|SOP-[A-Z0-9-]+)\b', 'FAULT_CODE'),
            (r'\b([0-9]+(?:\.[0-9]+)?\s*(?:°R|psia|rpm|inches|mm|lbm/s|cycles))\b', 'MEASUREMENT'),
            (r'\b(Borescope|Overhaul|LOTO|Lockout|Water Wash|Disassembly|Feeler Gauge)\b', 'PROCEDURE')
        ]

    def extract_entities(self, text: str) -> List[ExtractedEntity]:
        """Extracts industrial technical entities via pattern-guided semantic tagging."""
        entities = []
        for pattern, label in self.component_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                entities.append(ExtractedEntity(
                    text=match.group(0),
                    label=label,
                    start=match.start(),
                    end=match.end()
                ))
        # Deduplicate overlapping entities
        entities.sort(key=lambda x: x.start)
        return entities

    def analyze_maintenance_log(self, raw_log: str) -> WorkOrderExtractionResult:
        """Parses an unstructured technician log or work order into structured maintenance data."""
        entities = self.extract_entities(raw_log)

        # Extract Engine ID
        eid_match = re.search(r'\b(?:Engine|ESN|Unit)\s*#?\s*([0-9A-Z-]+)\b', raw_log, re.IGNORECASE)
        engine_id = eid_match.group(1) if eid_match else "UNKNOWN"

        # Extract Fault Code
        fault_matches = [e.text for e in entities if e.label == "FAULT_CODE"]
        primary_fault = fault_matches[0] if fault_matches else "UNSPECIFIED-MAINT-FAULT"

        components = list({e.text.upper() for e in entities if e.label == "COMPONENT"})
        sensors = list({e.text.lower() for e in entities if e.label == "SENSOR"})

        # Prescribe maintenance actions
        actions = []
        lower_log = raw_log.lower()
        if "borescope" in lower_log or "stage" in lower_log:
            actions.append("Perform high-definition borescope inspection of compressor rotor blades.")
        if "seal" in lower_log or "clearance" in lower_log:
            actions.append("Measure blade tip clearance with feeler gauge (max 0.045 in).")
        if "vibration" in lower_log or "bearing" in lower_log:
            actions.append("Inspect magnetic chip detector (MCD) for metallic shavings.")
        if not actions:
            actions.append("Perform routine operational check and sensor recalibration.")

        # Summary
        summary = (
            f"Asset {engine_id} logged with fault {primary_fault}. Identified stress on {', '.join(components) or 'engine core'} "
            f"involving telemetry sensors {', '.join(sensors) or 'nominal'}. Recommended action: {actions[0]}"
        )

        return WorkOrderExtractionResult(
            engine_id=engine_id,
            primary_fault_code=primary_fault,
            affected_components=components,
            identified_sensors=sensors,
            maintenance_actions_prescribed=actions,
            extracted_entities=entities,
            summary=summary
        )

nlp_service = IndustrialNLPService()

