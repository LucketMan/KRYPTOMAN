#!/usr/bin/env python3
"""Fresh Bybit market validation through MAIN's real analysis/final-gate pipeline.

This is a dry-run only: it uses public market data, disables all background
workers and external notifications, redirects runtime state to a temporary
directory, and never places exchange orders.
"""
from __future__ import annotations

import copy
import json
import math
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def finite_positive(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0


def normalize_timeframe_label(value):
    """Normalize MAIN's numeric minute settings to the labels used in MTF reports."""
    raw = str(value).strip().lower()
    if raw in ("d", "1d", "1440"):
        return "1d"
    if raw.endswith(("m", "h")):
        return raw
    try:
        minutes = int(raw)
    except (TypeError, ValueError):
        return raw
    if minutes < 60:
        return f"{minutes}m"
    if minutes % 60 == 0:
        return f"{minutes // 60}h"
    return f"{minutes}m"


def closed_5m_timestamp(report):
    alignment = report.get("multi_timeframe_alignment") if isinstance(report, dict) else None
    frames = alignment.get("timeframes") if isinstance(alignment, dict) else None
    frame = frames.get("5m") if isinstance(frames, dict) else None
    return frame.get("last_closed_candle_timestamp") if isinstance(frame, dict) else None


def main() -> int:
    import main as app

    captured = []
    delivery_outcomes = []
    simulated_telegram_calls = []
    original_record_scenario = app._record_scenario

    # Isolate all mutable runtime state and audit output from the real project.
    temp = tempfile.TemporaryDirectory(prefix="kryptoman-fresh-validation-")
    temp_root = Path(temp.name)
    app.RUNTIME_STATE_PATH = temp_root / "runtime_state.json"
    app._MARKET_AUDIT_PATH = temp_root / "market_audit.jsonl"
    app.RUNTIME_STATE = {
        "schema_version": 1, "scenarios": {}, "positions": {}, "alerted": {},
        "pending_reversal_scans": {}, "decision_history": {},
    }
    app.RUNTIME_STATE_LOADED = True
    app.RUNTIME_STATE_LOAD_ERROR = None
    app._RUNTIME_STATE_COMMITTED = copy.deepcopy(app.RUNTIME_STATE)

    # Disable workers, persistence and all message delivery for this run.
    app.ensure_position_monitor = lambda: {"started": False, "status": "DRY_RUN_DISABLED"}
    app.ensure_emergency_risk_monitor = lambda: {"started": False, "status": "DRY_RUN_DISABLED"}
    app.ensure_blockchain_collector = lambda: {"started": False, "status": "DRY_RUN_DISABLED"}
    app.ensure_whale_scanner = lambda: {"started": False, "status": "DRY_RUN_DISABLED"}
    app.get_whale_component_report = lambda: {"status": "UNAVAILABLE", "alerts": [], "directional_signal": None}
    app.ensure_orderbook_engine = lambda symbols: {"status": "DRY_RUN_DISABLED", "symbols": 0}
    app.get_orderbook_component_report = lambda symbol=None: {
        "status": "UNAVAILABLE", "direction": "NEUTRAL",
        "score_applied_to_trade_direction": False, "symbol": symbol,
    }
    app.get_blockchain_component_report = lambda: {
        "status": "UNAVAILABLE", "collector_running": False,
        "directional_signal": None, "events": [],
    }
    app._save_market_memory = lambda report: None
    app._append_market_audit_record = lambda record: True
    app._update_existing_scenarios = lambda report: None
    app._update_sideways_watch_state = lambda *args, **kwargs: None
    app.analyze_news_for_market = lambda force=False: {
        "status": "UNAVAILABLE_DRY_RUN", "articles_count": 0,
        "summary": "News excluded from this isolated market-logic validation.",
        "warnings": ["News source deliberately disabled in dry-run validation."],
    }
    app.get_last_run_report = lambda: {}
    # Keep MAIN's real scenario/Telegram gates in the dry run. Only the
    # external Telegram transport is simulated; no message leaves this job.
    app.memory_component.save_knowledge = lambda *args, **kwargs: {"status": "DRY_RUN_DISABLED"}
    app._track_telegram_delivery = lambda *args, **kwargs: None

    def dry_run_record_scenario(report):
        result = original_record_scenario(report)
        scenario = report.get("profitability_scenario") if isinstance(report.get("profitability_scenario"), dict) else {}
        pullback = scenario.get("pullback_entry_context") if isinstance(scenario.get("pullback_entry_context"), dict) else (
            report.get("pullback_entry_context") if isinstance(report.get("pullback_entry_context"), dict) else {}
        )
        delivery_outcomes.append({
            "symbol": str(report.get("symbol") or "").upper(),
            "direction": report.get("direction"),
            "result": str(result),
            "pipeline_final_approved": report.get("final_approved") is True,
            "counter_impulse": pullback.get("countermove_1m"),
            "entry_type": scenario.get("entry_type"),
            "entry_zone_status": scenario.get("entry_state") or scenario.get("entry_zone_state") or pullback.get("entry_zone_state") or pullback.get("status"),
            "entry_zone_low": scenario.get("entry_zone_low") if scenario.get("entry_zone_low") is not None else pullback.get("candidate_entry_zone_low"),
            "entry_zone_high": scenario.get("entry_zone_high") if scenario.get("entry_zone_high") is not None else pullback.get("candidate_entry_zone_high"),
            "entry_zone_basis": scenario.get("entry_zone_basis") or scenario.get("entry_basis") or pullback.get("candidate_entry_zone_basis"),
        })
        captured.append(copy.deepcopy(report))
        return result

    app._record_scenario = dry_run_record_scenario

    tg = app.telegram_component
    def simulate_queue(method, *args, **kwargs):
        simulated_telegram_calls.append(method)
        return {"status": "QUEUED", "queued": True, "sent": False, "dry_run": True}
    for method in (
        "send_signal", "send_signal_async", "send_scanner_event",
        "send_position_event", "send_system_event",
    ):
        if hasattr(tg, method):
            setattr(tg, method, lambda *args, _method=method, **kwargs: simulate_queue(_method, *args, **kwargs))

    print("KRYPTOMAN FRESH LIVE-MARKET VALIDATION")
    print("UTC_START=" + datetime.now(timezone.utc).isoformat())
    print("MODE=PUBLIC_BYBIT_DATA_DRY_RUN")
    print("SYMBOL_TARGET=" + str(app.MAX_SYMBOLS_PER_SCAN))
    print("TIMEFRAMES=" + ",".join(app.ANALYSIS_TIMEFRAMES))
    print("TELEGRAM_DELIVERY=DISABLED")
    print("ORDER_EXECUTION=DISABLED")
    print("RUNTIME_STATE=PERSISTENCE_ISOLATED_TO_TEMP_DIRECTORY")
    print("SCAN_CYCLES=3 | TEMPORAL_STATE=ISOLATED | TEMPORAL_CONFIRMATION_NOT_EVALUATED")

    cycle_counts = []
    for cycle in range(1, 4):
        before = len(captured)
        print(f"SCAN_CYCLE_START={cycle} UTC={datetime.now(timezone.utc).isoformat()}", flush=True)
        try:
            app._run_market_scan_impl()
        except Exception as exc:
            print(f"FATAL_SCAN_ERROR cycle={cycle}: {type(exc).__name__}: {exc}")
            return 2
        cycle_rows = captured[before:]
        cycle_counts.append({
            "cycle": cycle,
            "reports": len(cycle_rows),
            "symbols": sorted({str(r.get("symbol")) for r in cycle_rows if r.get("symbol")}),
            "candidate_directions": sum(r.get("direction") in ("LONG BIAS", "SHORT BIAS") for r in cycle_rows),
            "signal_approved": sum(r.get("signal_approved") is True for r in cycle_rows),
            "pipeline_final_approved": sum(r.get("final_approved") is True for r in cycle_rows),
            "closed_5m_timestamps": sorted({
                str(timestamp) for r in cycle_rows
                if (timestamp := closed_5m_timestamp(r)) is not None
            }),
            "temporal_states": {
                str(r.get("symbol")): {
                    "status": (r.get("multi_timeframe_alignment") or {}).get("temporal_confirmation"),
                    "observations": (r.get("multi_timeframe_alignment") or {}).get("temporal_observations"),
                    "required": (r.get("multi_timeframe_alignment") or {}).get("temporal_required"),
                } for r in cycle_rows
            },
        })
        print("SCAN_CYCLE_SUMMARY=" + json.dumps(cycle_counts[-1], ensure_ascii=False, default=str), flush=True)

    if not captured:
        print("RESULT=FAIL_NO_UNIFIED_SYMBOL_REPORTS")
        return 3

    rows = []
    violations = []
    cycle_by_index = {}
    cursor = 0
    for item in cycle_counts:
        for index in range(cursor, cursor + item["reports"]):
            cycle_by_index[index] = item["cycle"]
        cursor += item["reports"]
    for report_index, report in enumerate(captured):
        scenario = report.get("profitability_scenario") if isinstance(report.get("profitability_scenario"), dict) else {}
        pullback_context = scenario.get("pullback_entry_context") if isinstance(scenario.get("pullback_entry_context"), dict) else (
            report.get("pullback_entry_context") if isinstance(report.get("pullback_entry_context"), dict) else {}
        )
        side = report.get("direction")
        alignment = report.get("multi_timeframe_alignment") if isinstance(report.get("multi_timeframe_alignment"), dict) else {}
        alignment_frames = alignment.get("timeframes") if isinstance(alignment.get("timeframes"), dict) else {}
        row = {
            "cycle": cycle_by_index.get(report_index),
            "symbol": report.get("symbol"),
            "direction": side,
            "signal_status": report.get("signal_status"),
            "signal_approved": report.get("signal_approved") is True,
            "final_status": report.get("final_status"),
            "pipeline_final_approved": report.get("final_approved") is True,
            "scenario_status": scenario.get("scenario_status"),
            "scenario_approved": scenario.get("approved") is True,
            "entry_price": scenario.get("entry_price"),
            "stop_loss": scenario.get("stop_loss"),
            "take_profit_1": scenario.get("take_profit_1"),
            "take_profit_2": scenario.get("take_profit_2"),
            "take_profit_3": scenario.get("take_profit_3"),
            "reward_to_risk": scenario.get("reward_to_risk"),
            "live_price": report.get("price"),
            "live_price_status": report.get("live_price_status"),
            "ticker_timestamp": report.get("ticker_timestamp"),
            "last_closed_candle_timestamp": report.get("last_closed_candle_timestamp"),
            "timeframe_coverage": {
                "available": sorted(str(k) for k in alignment_frames),
                "count": len(alignment_frames),
                "expected": len({normalize_timeframe_label(tf) for tf in app.ANALYSIS_TIMEFRAMES}),
                "missing": sorted(
                    {normalize_timeframe_label(tf) for tf in app.ANALYSIS_TIMEFRAMES}
                    - {str(k) for k in alignment_frames}
                ),
            },
            "temporal_confirmation": alignment.get("temporal_confirmation"),
            "temporal_observations": alignment.get("temporal_observations"),
            "temporal_required": alignment.get("temporal_required"),
            "temporal_gate_verified": (
                isinstance(alignment.get("temporal_required"), int)
                and alignment.get("temporal_required", 0) > 0
                and isinstance(alignment.get("temporal_observations"), int)
                and alignment.get("temporal_observations", 0) >= alignment.get("temporal_required", 0)
            ),
            "main_direction_candidate": alignment.get("main_direction_candidate"),
            "primary_execution_candidate": alignment.get("primary_execution_candidate"),
            "primary_execution_confirmed": alignment.get("primary_execution_confirmed") is True,
            "execution_conflict": alignment.get("execution_conflict") is True,
            "senior_support_frames": alignment.get("senior_support_frames", []),
            "primary_family_directions": {
                tf: (alignment_frames.get(tf, {}).get("family_directions")
                     if isinstance(alignment_frames.get(tf), dict) else None)
                for tf in ("5m", "15m")
            },
            "primary_participation_diagnostics": {
                tf: (alignment_frames.get(tf, {}).get("participation_diagnostics")
                     if isinstance(alignment_frames.get(tf), dict) else None)
                for tf in ("5m", "15m")
            },
            "closed_5m_timestamp": (
                alignment_frames.get("5m", {}).get("last_closed_candle_timestamp")
                if isinstance(alignment_frames.get("5m"), dict) else None
            ),
            "signal_reasons": report.get("signal_reasons", []),
            "final_gate_reason": report.get("final_gate_reason"),
            "warnings": report.get("warnings", []),
            "preliminary_warnings": report.get("preliminary_warnings", []),
            "critic_errors": report.get("critic_errors", []),
            "counter_impulse": pullback_context.get("countermove_1m"),
            "entry_type": scenario.get("entry_type"),
            "entry_zone_status": scenario.get("entry_state") or scenario.get("entry_zone_state") or pullback_context.get("entry_zone_state") or pullback_context.get("status"),
            "entry_zone_low": scenario.get("entry_zone_low") if scenario.get("entry_zone_low") is not None else pullback_context.get("candidate_entry_zone_low"),
            "entry_zone_high": scenario.get("entry_zone_high") if scenario.get("entry_zone_high") is not None else pullback_context.get("candidate_entry_zone_high"),
            "entry_zone_basis": scenario.get("entry_zone_basis") or scenario.get("entry_basis") or pullback_context.get("candidate_entry_zone_basis"),
            "telegram_delivery_result": (
                delivery_outcomes[report_index].get("result")
                if report_index < len(delivery_outcomes) else "NOT_RECORDED"
            ),
        }
        rows.append(row)

        # Approved unified reports must not present stale preliminary NO TRADE
        # messages as if they were the final MTF decision.
        if row["signal_approved"]:
            stale_markers = (
                "preliminary technical signal only; final decision belongs to main.py",
                "snapshot remains watch/no trade",
                "insufficient directional technical evidence:",
                "shared mtf evaluator withheld candidate:",
                "mtf: критическое противоречие между 5m и старшими таймфреймами",
                "mtf: единого направленного преимущества недостаточно",
                "main did not retain an approved unified technical direction after mtf/temporal gates",
            )
            if any(any(marker in str(warning).casefold() for marker in stale_markers)
                   for warning in row["warnings"]):
                violations.append(f"{row['symbol']}: approved signal retains stale preliminary NO TRADE warning")

        # A failed mandatory signal gate must also reject the nested scenario.
        if report.get("signal_approved") is not True:
            if scenario.get("approved") is True or scenario.get("signal_approved") is True or scenario.get("scenario_status") == "APPROVED":
                violations.append(f"{row['symbol']}: rejected signal retained an approved scenario")

        # Final approval must imply every upstream approval layer.
        if report.get("final_approved") is True:
            if report.get("signal_approved") is not True or scenario.get("approved") is not True or scenario.get("signal_approved") is not True:
                violations.append(f"{row['symbol']}: final approval bypassed an upstream approval gate")
            if scenario.get("scenario_status") != "APPROVED":
                violations.append(f"{row['symbol']}: final approval has non-approved scenario status")

        # Every approved final scenario must carry a real structural limit-entry zone.
        if report.get("final_approved") is True:
            zone_low = scenario.get("entry_zone_low")
            zone_high = scenario.get("entry_zone_high")
            if not finite_positive(zone_low) or not finite_positive(zone_high):
                violations.append(f"{row['symbol']}: approved scenario has no structural Entry Zone")
            elif float(zone_low) > float(zone_high):
                violations.append(f"{row['symbol']}: structural Entry Zone bounds are inverted")
            elif finite_positive(scenario.get("entry_price")) and not (float(zone_low) <= float(scenario["entry_price"]) <= float(zone_high)):
                violations.append(f"{row['symbol']}: Entry Price lies outside its structural Entry Zone")

        # Validate SL/TP ordering for every scenario actually marked approved.
        if scenario.get("approved") is True:
            entry, stop = scenario.get("entry_price"), scenario.get("stop_loss")
            tps = [scenario.get("take_profit_1"), scenario.get("take_profit_2"), scenario.get("take_profit_3")]
            if not all(finite_positive(x) for x in [entry, stop, *tps]):
                violations.append(f"{row['symbol']}: approved scenario has missing/non-positive Entry/SL/TP")
            elif side == "LONG BIAS":
                if not (stop < entry < tps[0] < tps[1] < tps[2]):
                    violations.append(f"{row['symbol']}: LONG Entry/SL/TP geometry is invalid")
            elif side == "SHORT BIAS":
                if not (stop > entry > tps[0] > tps[1] > tps[2]):
                    violations.append(f"{row['symbol']}: SHORT Entry/SL/TP geometry is invalid")
            else:
                violations.append(f"{row['symbol']}: approved scenario has no LONG/SHORT direction")

    symbols = sorted({r["symbol"] for r in rows if r.get("symbol")})
    if len(cycle_counts) != 3:
        violations.append(f"Expected 3 repeated dry-run scans, got {len(cycle_counts)}")
    for cycle in cycle_counts:
        cycle_symbols = [r.get("symbol") for r in rows if r.get("cycle") == cycle["cycle"] and r.get("symbol")]
        if len(cycle_symbols) != len(set(cycle_symbols)):
            violations.append(f"Duplicate unified symbol reports in cycle {cycle['cycle']}")
    all_closed_5m = sorted({str(r.get("closed_5m_timestamp")) for r in rows if r.get("closed_5m_timestamp") is not None})

    summary = {
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "scan_cycles": cycle_counts,
        "cycle_count": len(cycle_counts),
        "observed_closed_5m_timestamps": all_closed_5m,
        "mode": "PUBLIC_BYBIT_DATA_DRY_RUN",
        "symbols_analyzed": len(symbols),
        "reports_total": len(rows),
        "symbols": symbols,
        "directional_candidates": sum(r["direction"] in ("LONG BIAS", "SHORT BIAS") for r in rows),
        "signal_candidates": sum(r["signal_approved"] for r in rows),
        "pipeline_final_approved": sum(r["pipeline_final_approved"] for r in rows),
        "live_signal_verified": False,
        "temporal_gate_verified": sum(r["temporal_gate_verified"] for r in rows),
        "no_trade_or_rejected": sum(not r["pipeline_final_approved"] for r in rows),
        "scenario_approved": sum(r["scenario_approved"] for r in rows),
        "violations": violations,
        "telegram_delivery": {
            "mode": "SIMULATED_QUEUE_NO_EXTERNAL_MESSAGES",
            "queue_calls_simulated": len(simulated_telegram_calls),
            "queued_final_signals": sum(item.get("result") == "QUEUED" for item in delivery_outcomes),
            "counter_impulse_context_available": sum(bool(item.get("counter_impulse")) for item in delivery_outcomes),
            "structural_entry_zone_available": sum(
                item.get("entry_zone_low") is not None and item.get("entry_zone_high") is not None
                for item in delivery_outcomes
            ),
            "queue_rejected": sum(item.get("result") == "QUEUE_REJECTED" for item in delivery_outcomes),
            "outcomes": delivery_outcomes,
        },
        "exchange_orders_placed": 0,
        "reports": rows,
    }
    out = ROOT / "artifacts" / "fresh_market_validation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print("FRESH_VALIDATION_SUMMARY=" + json.dumps({k: v for k, v in summary.items() if k != "reports"}, ensure_ascii=False, default=str))
    for row in rows:
        print("SYMBOL_RESULT=" + json.dumps(row, ensure_ascii=False, default=str))
    if violations:
        print("RESULT=FAIL")
        for item in violations:
            print("SAFETY_VIOLATION=" + item)
        return 4
    print("RESULT=PASS_PIPELINE_INVARIANTS")
    print("NOTE=This three-cycle dry run validates repeated-scan pipeline invariants only; it does not evaluate multi-scan temporal confirmation or profitability.")
    print("NOTE=Telegram and exchange orders were disabled; no external messages or orders were sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
