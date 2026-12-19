#!/usr/bin/env python3
"""Fresh Bybit market validation through MAIN's real analysis/final-gate pipeline.

This is a dry-run only: it uses public market data, disables all background
workers and external notifications, redirects runtime state to a temporary
directory, exercises the real scenario/final-entry gate, suppresses every
Telegram send method, and never places exchange orders.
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
    suppressed_notifications = []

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
    if hasattr(app.memory_component, "save_knowledge"):
        app.memory_component.save_knowledge = lambda *args, **kwargs: True

    scenario_results = []
    original_record_scenario = app._record_scenario

    def capture_and_record_scenario(report):
        # Exercise the real final-entry/1m forecast/Telegram admission path.
        # All state is isolated to temp_root and every Telegram send method is
        # replaced below with a deterministic suppression stub.
        suppressed_before = len(suppressed_notifications)
        result = original_record_scenario(report)
        suppressed_methods = [
            item.get("method") for item in suppressed_notifications[suppressed_before:]
            if isinstance(item, dict)
        ]
        symbol = str(report.get("symbol") or "").upper()
        one_minute_source = report.get("one_minute_forecast_source")
        one_minute_source = one_minute_source if isinstance(one_minute_source, dict) else {}
        early_event = one_minute_source.get("early_market_warning")
        early_event = early_event if isinstance(early_event, dict) else {}
        forecast_records = app.RUNTIME_STATE.get("impulse_forecasts")
        forecast_records = forecast_records if isinstance(forecast_records, dict) else {}
        forecast_record = forecast_records.get(symbol)
        forecast_record = forecast_record if isinstance(forecast_record, dict) else {}
        forecast_state = forecast_record.get("state")
        forecast_state = forecast_state if isinstance(forecast_state, dict) else {}
        forecast_definition = forecast_record.get("forecast")
        forecast_definition = forecast_definition if isinstance(forecast_definition, dict) else {}
        result_row = {
            "symbol": symbol,
            "direction": report.get("direction"),
            "result": result,
            "signal_approved": report.get("signal_approved") is True,
            "final_approved": report.get("final_approved") is True,
            "one_minute_timing_classification": early_event.get("classification"),
            "one_minute_counter_impulse_direction": early_event.get("direction"),
            "forecast_status": forecast_state.get("status") or forecast_definition.get("status"),
            "forecast_direction": forecast_definition.get("impulse_direction") or forecast_state.get("impulse_direction"),
            "entry_zone_low": forecast_definition.get("entry_zone_low") or forecast_state.get("entry_zone_low"),
            "entry_zone_high": forecast_definition.get("entry_zone_high") or forecast_state.get("entry_zone_high"),
            "telegram_suppressed_methods": suppressed_methods,
            "dry_run_result": (
                "FINAL_SIGNAL_ATTEMPT_SUPPRESSED"
                if "send_signal_async" in suppressed_methods
                else "ENTRY_ZONE_OR_OTHER_NOTIFICATION_SUPPRESSED"
                if suppressed_methods
                else result
            ),
        }
        scenario_results.append(result_row)
        captured.append(copy.deepcopy(report))
        print("SCENARIO_GATE_RESULT=" + json.dumps(result_row, ensure_ascii=False, default=str), flush=True)
        return result

    app._record_scenario = capture_and_record_scenario

    tg = app.telegram_component
    def suppress(method_name):
        def _suppress(*args, **kwargs):
            payload = args[0] if args and isinstance(args[0], dict) else {}
            suppressed_notifications.append({
                "method": method_name,
                "symbol": str(payload.get("symbol") or "").upper() or None,
                "direction": payload.get("direction"),
            })
            return {
                "status": "DRY_RUN_SUPPRESSED",
                "queued": False,
                "sent": False,
                "reason": "External Telegram delivery is disabled in this dry run.",
            }
        return _suppress

    for method in (
        "send_signal", "send_signal_async", "send_scanner_event",
        "send_position_event", "send_system_event",
    ):
        if hasattr(tg, method):
            setattr(tg, method, suppress(method))

    print("KRYPTOMAN FRESH LIVE-MARKET VALIDATION")
    print("UTC_START=" + datetime.now(timezone.utc).isoformat())
    print("MODE=PUBLIC_BYBIT_DATA_DRY_RUN")
    print("SYMBOL_TARGET=" + str(app.MAX_SYMBOLS_PER_SCAN))
    print("TIMEFRAMES=" + ",".join(app.ANALYSIS_TIMEFRAMES))
    print("TELEGRAM_DELIVERY=DISABLED")
    print("ORDER_EXECUTION=DISABLED")
    print("RUNTIME_STATE=PERSISTENCE_ISOLATED_TO_TEMP_DIRECTORY")
    print("SCAN_CYCLES=1 | TEMPORAL_STATE=ISOLATED | NO_5M_CLOSE_WAIT")

    cycle_counts = []
    for cycle in range(1, 2):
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
            "final_approved": sum(r.get("final_approved") is True for r in cycle_rows),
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

    scenario_results_by_symbol = {
        str(item.get("symbol") or "").upper(): item
        for item in scenario_results if isinstance(item, dict) and item.get("symbol")
    }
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
            "final_approved": report.get("final_approved") is True,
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
            "warnings": report.get("warnings", []),
            "preliminary_warnings": report.get("preliminary_warnings", []),
            "critic_errors": report.get("critic_errors", []),
            "scenario_record_result": scenario_results_by_symbol.get(str(report.get("symbol") or "").upper(), {}).get("result"),
            "dry_run_scenario_result": scenario_results_by_symbol.get(str(report.get("symbol") or "").upper(), {}).get("dry_run_result"),
            "entry_forecast_status": scenario_results_by_symbol.get(str(report.get("symbol") or "").upper(), {}).get("forecast_status"),
            "entry_forecast_direction": scenario_results_by_symbol.get(str(report.get("symbol") or "").upper(), {}).get("forecast_direction"),
            "entry_zone_low": scenario_results_by_symbol.get(str(report.get("symbol") or "").upper(), {}).get("entry_zone_low"),
            "entry_zone_high": scenario_results_by_symbol.get(str(report.get("symbol") or "").upper(), {}).get("entry_zone_high"),
            "telegram_final_signal_attempt_suppressed": "send_signal_async" in (
                scenario_results_by_symbol.get(str(report.get("symbol") or "").upper(), {}).get("telegram_suppressed_methods") or []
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
    if len(cycle_counts) != 1:
        violations.append(f"Expected 1 immediate dry-run scan, got {len(cycle_counts)}")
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
        "final_approved": sum(r["final_approved"] for r in rows),
        "no_trade_or_rejected": sum(not r["final_approved"] for r in rows),
        "scenario_approved": sum(r["scenario_approved"] for r in rows),
        "scenario_record_results": scenario_results,
        "scenario_record_result_counts": {
            status: sum(1 for item in scenario_results if item.get("result") == status)
            for status in sorted({str(item.get("result")) for item in scenario_results})
        },
        "forecasts_prepared": sum(
            1 for item in scenario_results
            if str(item.get("forecast_status") or "").upper() in ("PREPARED", "APPROACHING", "WAITING_FOR_PULLBACK")
        ),
        "forecast_pending_results": sum(1 for item in scenario_results if item.get("result") == "FORECAST_PENDING"),
        "final_signal_attempts_suppressed": sum(
            1 for item in scenario_results if "send_signal_async" in (item.get("telegram_suppressed_methods") or [])
        ),
        "entry_approach_attempts_suppressed": sum(
            1 for item in scenario_results if "send_scanner_event" in (item.get("telegram_suppressed_methods") or [])
        ),
        "violations": violations,
        "telegram_notifications_suppressed": len(suppressed_notifications),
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
    print("NOTE=Market outcomes are point-in-time observations, not evidence of predictive profitability.")
    print("NOTE=Repeated scans preserve isolated decision_history state; no 5m candle-close timer is used.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
