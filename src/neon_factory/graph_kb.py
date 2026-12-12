from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class GraphNode:
    id: str
    label: str
    node_type: str
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass
class GraphEdge:
    source: str
    target: str
    relation: str
    confidence: str = "EXTRACTED"
    evidence: str = ""


class NeonExperimentGraph:
    SCHEMA_VERSION = "neon-graph-1.0"

    def __init__(self, graph_dir: Path):
        self.graph_dir = graph_dir
        self.graph_dir.mkdir(parents=True, exist_ok=True)
        self.graph_path = self.graph_dir / "experiment_graph.json"
        self.report_path = self.graph_dir / "GRAPH_REPORT.md"
        self.nodes: dict[str, GraphNode] = {}
        self.edges: list[GraphEdge] = []
        if self.graph_path.exists():
            self._load()

    def _load(self) -> None:
        raw = json.loads(self.graph_path.read_text(encoding="utf-8"))
        self.nodes = {
            n["id"]: GraphNode(n["id"], n["label"], n["node_type"], n.get("properties", {}))
            for n in raw.get("nodes", [])
        }
        self.edges = [
            GraphEdge(e["source"], e["target"], e["relation"], e.get("confidence", "EXTRACTED"), e.get("evidence", ""))
            for e in raw.get("links", [])
        ]

    def save(self) -> None:
        payload = {
            "schema_version": self.SCHEMA_VERSION,
            "compatible_with": "Graphify-Labs/graphify",
            "updated_at_utc": datetime.now(timezone.utc).isoformat(),
            "stats": {"node_count": len(self.nodes), "edge_count": len(self.edges)},
            "nodes": [
                {"id": n.id, "label": n.label, "node_type": n.node_type, "properties": n.properties}
                for n in sorted(self.nodes.values(), key=lambda x: x.id)
            ],
            "links": [
                {
                    "source": e.source,
                    "target": e.target,
                    "relation": e.relation,
                    "confidence": e.confidence,
                    "evidence": e.evidence,
                }
                for e in self.edges
            ],
        }
        self.graph_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        self._write_markdown_report()

    def upsert_node(self, node: GraphNode) -> None:
        if node.id in self.nodes:
            merged = {**self.nodes[node.id].properties, **node.properties}
            self.nodes[node.id] = GraphNode(node.id, node.label, node.node_type, merged)
        else:
            self.nodes[node.id] = node

    def add_edge(self, edge: GraphEdge) -> None:
        for existing in self.edges:
            if existing.source == edge.source and existing.target == edge.target and existing.relation == edge.relation:
                existing.evidence = edge.evidence or existing.evidence
                existing.confidence = edge.confidence
                return
        self.edges.append(edge)

    def ingest_run(self, run_dir: Path) -> dict[str, int]:
        state_file = run_dir / "state.json"
        art_dir = run_dir / "artifacts"
        if not state_file.exists():
            raise FileNotFoundError(f"Missing state.json in {run_dir}")

        state = json.loads(state_file.read_text(encoding="utf-8"))
        run_id = state["run_id"]
        run_node_id = f"Run:{run_id}"
        self.upsert_node(
            GraphNode(
                run_node_id,
                run_id,
                "Run",
                {
                    "phase": state.get("phase"),
                    "outcome": state.get("outcome"),
                    "spend_usd": state.get("spend_usd", 0.0),
                    "decision_threshold": state.get("decision_threshold", 0.5),
                },
            )
        )

        use_case = "unknown"
        modality = "tabular"
        pf_path = art_dir / "problem_framing.json"
        if pf_path.exists():
            pf = json.loads(pf_path.read_text(encoding="utf-8"))
            use_case = pf.get("use_case", "unknown")
            modality = pf.get("modality", "tabular")
            uc_id = f"UseCase:{use_case}"
            self.upsert_node(
                GraphNode(uc_id, use_case, "UseCase", {"modality": modality, "primary_metric": pf.get("primary_metric")})
            )
            self.add_edge(GraphEdge(run_node_id, uc_id, "ADDRESSES_USE_CASE", "EXTRACTED", "problem_framing.json"))

        rp_path = art_dir / "research_plan.json"
        if rp_path.exists():
            rp = json.loads(rp_path.read_text(encoding="utf-8"))
            if use_case == "unknown" and rp.get("use_case"):
                use_case = rp["use_case"]
            for ref in rp.get("cited_knowledge_refs", []):
                pb_id = f"Playbook:{ref}"
                self.upsert_node(GraphNode(pb_id, Path(ref).name, "Playbook", {"path": ref}))
                self.add_edge(GraphEdge(run_node_id, pb_id, "CITES_PLAYBOOK", "EXTRACTED", "research_plan.json"))

            for hyp in rp.get("hypotheses", []):
                h_id = f"Hypothesis:{use_case}:{hyp['id']}"
                self.upsert_node(
                    GraphNode(
                        h_id,
                        f"{hyp['id']} ({use_case})",
                        "Hypothesis",
                        {
                            "use_case": use_case,
                            "statement": hyp.get("statement", ""),
                            "expected_lift": hyp.get("expected_metric_lift", ""),
                            "falsification_criterion": hyp.get("falsification_criterion", ""),
                        },
                    )
                )
                self.add_edge(GraphEdge(run_node_id, h_id, "PROPOSED_HYPOTHESIS", "EXTRACTED", "research_plan.json"))

            for fm in rp.get("fmea_register", []):
                fm_node_id = f"FMEARisk:{use_case}:{fm['fm_id']}"
                self.upsert_node(
                    GraphNode(
                        fm_node_id,
                        f"{fm['fm_id']}: {fm.get('failure_mode', '')[:60]}",
                        "FMEARisk",
                        {
                            "use_case": use_case,
                            "stage": fm.get("stage"),
                            "failure_mode": fm.get("failure_mode"),
                            "severity": fm.get("severity"),
                            "occurrence": fm.get("occurrence"),
                            "detection": fm.get("detection"),
                            "rpn": fm.get("rpn"),
                            "mitigation_control": fm.get("mitigation_control"),
                            "automated_gate_ref": fm.get("automated_gate_ref"),
                        },
                    )
                )
                self.add_edge(GraphEdge(run_node_id, fm_node_id, "IDENTIFIED_FMEA_RISK", "EXTRACTED", "research_plan.json"))

            for exp in rp.get("ablation_matrix", []):
                exp_id = f"Experiment:{run_id}:{exp['exp_id']}"
                fs_id = f"FeatureSet:{use_case}:{exp['feature_set_ref']}"
                self.upsert_node(
                    GraphNode(
                        exp_id,
                        f"{run_id}/{exp['exp_id']} ({exp['model_family']})",
                        "Experiment",
                        {
                            "run_id": run_id,
                            "exp_code": exp["exp_id"],
                            "model_family": exp["model_family"],
                            "is_baseline": bool(exp.get("is_baseline", False)),
                            "use_case": use_case,
                        },
                    )
                )
                self.upsert_node(
                    GraphNode(fs_id, exp["feature_set_ref"], "FeatureSet", {"use_case": use_case, "modality": modality})
                )
                self.add_edge(GraphEdge(run_node_id, exp_id, "EXECUTED_EXPERIMENT", "EXTRACTED", "research_plan.json"))
                self.add_edge(GraphEdge(exp_id, fs_id, "USES_FEATURES", "EXTRACTED", "research_plan.json"))
                for hid in exp.get("hypothesis_ids", []):
                    self.add_edge(
                        GraphEdge(exp_id, f"Hypothesis:{use_case}:{hid}", "TESTS_HYPOTHESIS", "EXTRACTED", "research_plan.json")
                    )

        aa_path = art_dir / "architect_approval.json"
        if aa_path.exists():
            aa = json.loads(aa_path.read_text(encoding="utf-8"))
            aa_id = f"ArchitectDecision:{run_id}:{aa.get('target_phase', 'UNKNOWN')}"
            self.upsert_node(
                GraphNode(
                    aa_id,
                    f"Architect {aa.get('verdict')} ({aa.get('target_phase')})",
                    "ArchitectDecision",
                    {
                        "use_case": use_case,
                        "reviewer_agent": aa.get("reviewer_agent"),
                        "target_phase": aa.get("target_phase"),
                        "verdict": aa.get("verdict"),
                        "architectural_guidance": aa.get("architectural_guidance"),
                        "bar_raiser_checks": aa.get("faang_bar_raiser_checks", {}),
                    },
                )
            )
            self.add_edge(GraphEdge(run_node_id, aa_id, "REVIEWED_BY_ARCHITECT", "EXTRACTED", "architect_approval.json"))

        tm_path = art_dir / "training_manifest.json"
        selected_exp_node: str | None = None
        if tm_path.exists():
            tm = json.loads(tm_path.read_text(encoding="utf-8"))
            sel = tm.get("selected_exp")
            if sel:
                selected_exp_node = f"Experiment:{run_id}:{sel}"
                if selected_exp_node in self.nodes:
                    self.nodes[selected_exp_node].properties["selected_for_holdout"] = True

        ev_path = art_dir / "evaluation_report.json"
        if ev_path.exists():
            ev = json.loads(ev_path.read_text(encoding="utf-8"))
            verdict = ev.get("verdict", "UNKNOWN")
            metrics = ev.get("metrics", {})
            target_node = selected_exp_node or run_node_id
            if target_node in self.nodes:
                self.nodes[target_node].properties["holdout_verdict"] = verdict
                self.nodes[target_node].properties["holdout_metrics"] = metrics

            for edge in list(self.edges):
                if edge.source == target_node and edge.relation == "TESTS_HYPOTHESIS":
                    rel = "VALIDATED_HYPOTHESIS" if verdict == "PASS" else "FALSIFIED_HYPOTHESIS"
                    self.add_edge(
                        GraphEdge(target_node, edge.target, rel, "INFERRED", f"Holdout verdict={verdict}")
                    )
                    if edge.target in self.nodes:
                        self.nodes[edge.target].properties["last_status"] = (
                            "VALIDATED" if verdict == "PASS" else "FALSIFIED"
                        )

            for idx, viol in enumerate(ev.get("violations", [])):
                v_id = f"Violation:{run_id}:eval:{idx}"
                self.upsert_node(
                    GraphNode(v_id, viol[:80], "Violation", {"gate": "evaluation_holdout", "detail": viol, "use_case": use_case})
                )
                self.add_edge(GraphEdge(target_node, v_id, "TRIGGERED_VIOLATION", "EXTRACTED", "evaluation_report.json"))

        lk_path = art_dir / "leakage_audit.json"
        if lk_path.exists():
            lk = json.loads(lk_path.read_text(encoding="utf-8"))
            for idx, viol in enumerate(lk.get("violations", [])):
                v_id = f"Violation:{run_id}:leakage:{idx}"
                self.upsert_node(
                    GraphNode(v_id, viol[:80], "Violation", {"gate": "leakage_guard", "detail": viol, "use_case": use_case})
                )
                self.add_edge(GraphEdge(run_node_id, v_id, "TRIGGERED_VIOLATION", "EXTRACTED", "leakage_audit.json"))

        mrm_path = art_dir / "mrm_verdict.json"
        if mrm_path.exists():
            mrm = json.loads(mrm_path.read_text(encoding="utf-8"))
            for idx, fnd in enumerate(mrm.get("findings", [])):
                f_id = f"MRMFinding:{run_id}:{idx}"
                self.upsert_node(
                    GraphNode(f_id, f"[{fnd.get('severity')}] {fnd.get('category')}", "MRMFinding", {**fnd, "use_case": use_case})
                )
                self.add_edge(GraphEdge(run_node_id, f_id, "HAS_MRM_FINDING", "EXTRACTED", "mrm_verdict.json"))

        self.save()
        return {"nodes": len(self.nodes), "edges": len(self.edges)}

    def explain(self, node_id: str) -> dict[str, Any]:
        if node_id not in self.nodes:
            raise KeyError(f"Node '{node_id}' not found")
        node = self.nodes[node_id]
        return {
            "id": node.id,
            "label": node.label,
            "node_type": node.node_type,
            "properties": node.properties,
            "outgoing": [{"relation": e.relation, "target": e.target, "confidence": e.confidence} for e in self.edges if e.source == node_id],
            "incoming": [{"relation": e.relation, "source": e.source, "confidence": e.confidence} for e in self.edges if e.target == node_id],
        }

    def shortest_path(self, start_id: str, end_id: str) -> list[dict[str, str]]:
        if start_id not in self.nodes or end_id not in self.nodes:
            return []
        adj: dict[str, list[tuple[str, GraphEdge, str]]] = {nid: [] for nid in self.nodes}
        for e in self.edges:
            adj[e.source].append((e.target, e, "->"))
            adj[e.target].append((e.source, e, "<-"))
        queue: deque[tuple[str, list[dict[str, str]]]] = deque([(start_id, [])])
        visited = {start_id}
        while queue:
            curr, path = queue.popleft()
            if curr == end_id:
                return path
            for nxt, edge, direction in adj.get(curr, []):
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append((nxt, path + [{"from": curr, "direction": direction, "relation": edge.relation, "to": nxt}]))
        return []

    def recommend_for_use_case(self, use_case: str) -> dict[str, Any]:
        validated, falsified, winners, violations, fmea_controls, architect_decisions = [], [], [], [], [], []
        for n in self.nodes.values():
            if n.node_type == "Hypothesis" and n.properties.get("use_case") == use_case:
                item = {"id": n.id, "statement": n.properties.get("statement"), "status": n.properties.get("last_status", "UNTESTED")}
                if item["status"] == "VALIDATED":
                    validated.append(item)
                elif item["status"] == "FALSIFIED":
                    falsified.append(item)
            elif n.node_type == "Experiment" and n.properties.get("use_case") == use_case and n.properties.get("holdout_verdict") == "PASS":
                winners.append({"id": n.id, "model_family": n.properties.get("model_family"), "metrics": n.properties.get("holdout_metrics", {})})
            elif n.node_type == "Violation" and n.properties.get("use_case") == use_case:
                violations.append({"gate": n.properties.get("gate"), "detail": n.properties.get("detail")})
            elif n.node_type == "FMEARisk" and n.properties.get("use_case") == use_case:
                fmea_controls.append({
                    "id": n.id,
                    "failure_mode": n.properties.get("failure_mode"),
                    "rpn": n.properties.get("rpn"),
                    "automated_gate_ref": n.properties.get("automated_gate_ref"),
                })
            elif n.node_type == "ArchitectDecision" and n.properties.get("use_case") == use_case:
                architect_decisions.append({
                    "id": n.id,
                    "target_phase": n.properties.get("target_phase"),
                    "verdict": n.properties.get("verdict"),
                    "guidance": n.properties.get("architectural_guidance"),
                })
        return {
            "use_case": use_case,
            "validated_hypotheses": validated,
            "falsified_hypotheses": falsified,
            "winning_experiments": winners,
            "recurring_violations": violations,
            "known_fmea_risks": fmea_controls,
            "architect_decisions": architect_decisions,
        }

    def _write_markdown_report(self) -> None:
        lines = [
            "# Neon Experiment & Lineage Knowledge Graph Report",
            "",
            f"- **Schema:** `{self.SCHEMA_VERSION}` (Graphify-Labs/graphify compatible)",
            f"- **Nodes:** {len(self.nodes)} | **Edges:** {len(self.edges)}",
        ]
        self.report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="neon-graph")
    p.add_argument("--graph-dir", default=".neon/graph")
    sub = p.add_subparsers(dest="cmd", required=True)
    p_ing = sub.add_parser("ingest")
    p_ing.add_argument("--run-dir", required=True)
    p_exp = sub.add_parser("explain")
    p_exp.add_argument("node_id")
    p_path = sub.add_parser("path")
    p_path.add_argument("source_id")
    p_path.add_argument("target_id")
    p_rec = sub.add_parser("recommend")
    p_rec.add_argument("--use-case", required=True)
    args = p.parse_args(argv)
    kg = NeonExperimentGraph(Path(args.graph_dir))
    if args.cmd == "ingest":
        print(json.dumps(kg.ingest_run(Path(args.run_dir)), indent=2))
        return 0
    if args.cmd == "explain":
        print(json.dumps(kg.explain(args.node_id), indent=2))
        return 0
    if args.cmd == "path":
        print(json.dumps(kg.shortest_path(args.source_id, args.target_id), indent=2))
        return 0
    if args.cmd == "recommend":
        print(json.dumps(kg.recommend_for_use_case(args.use_case), indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
