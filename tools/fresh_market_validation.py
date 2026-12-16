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
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def finite_positive(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0


def main() -> int:
    import main as app

    captured = []
    active_cycle = [0]
    cycle_summaries = []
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
    app._record_scenario = lambda report: captured.append({"cycle": active_cycle[0], "report": copy.deepcopy(report)}) or "DRY_RUN_CAPTURED"

    tg = app.telegram_component
    def suppress(*args, **kwargs):
        suppressed_notifications.append({"method": "suppressed"})
        return {"status": "DRY_RUN_SUPPRESSED", "queued": False}
    for method in (
        "send_signal", "send_signal_async", "send_scanner_event",
        "send_position_event", "send_system_event",
    ):
        if hasattr(tg, method):
            setattr(tg, method, suppress)

    print("KRYPTOMAN FRESH LIVE-MARKET VALIDATION")
    print("UTC_START=" + datetime.now(timezone.utc).isoformat())
    print("MODE=PUBLIC_BYBIT_DATA_DRY_RUN")
    print("SYMBOL_TARGET=" + str(app.MAX_SYMBOLS_PER_SCAN))
    print("TIMEFRAMES=" + ",".join(app.ANALYSIS_TIMEFRAMES))
    print("TELEGRAM_DELIVERY=DISABLED")
    print("ORDER_EXECUTION=DISABLED")
    print("RUNTIME_STATE=PERSISTENCE_ISOLATED_TO_TEMP_DIRECTORY")

    try:
        # Keep isolated runtime state between scans. Cycle two starts after a
        # new 5m candle close so temporal confirmation sees distinct evidence.
        for cycle in (1, 2):
            if cycle > 1:
                now_ts = datetime.now(timezone.utc).timestamp()
                next_close_ts = (int(now_ts // 300) + 1) * 300 + 5
                wait_seconds = max(0.0, next_close_ts - now_ts)
                print(f"WAITING_FOR_NEXT_CLOSED_5M_CANDLE_SECONDS={wait_seconds:.1f}")
                time.sleep(wait_seconds)
            active_cycle[0] = cycle
            before = len(captured)
            print(f"SCAN_CYCLE_START={cycle} UTC={datetime.now(timezone.utc).isoformat()}")
            app._run_market_scan_impl()
            cycle_reports = [item["report"] for item in captured[before:]]
            if not cycle_reports:
                raise RuntimeError(f"Cycle {cycle} produced no unified symbol reports")
            cycle_summaries.append({
                "cycle": cycle,
                "reports": len(cycle_reports),
                "symbols": [item.get("symbol") for item in cycle_reports],
                "directional": sum(item.get("direction") in ("LONG BIAS", "SHORT BIAS") for item in cycle_reports),
                "final_approved": sum(item.get("final_approved") is True for item in cycle_reports),
                "temporal": {
                    item.get("symbol"): {
                        "status": (item.get("multi_timeframe_alignment") or {}).get("temporal_confirmation"),
                        "observations": (item.get("multi_timeframe_alignment") or {}).get("temporal_observations"),
                        "closed_5m_timestamp": item.get("last_closed_candle_timestamp"),
                    } for item in cycle_reports
                },
            })
    except Exception as exc:
        print(f"FATAL_SCAN_ERROR={type(exc).__name__}: {exc}")
        return 2

    if not captured:
        print("RESULT=FAIL_NO_UNIFIED_SYMBOL_REPORTS")
        return 3

    rows = []
    violations = []
    for captured_item in captured:
        report = captured_item["report"]
        scenario = report.get("profitability_scenario") if isinstance(report.get("profitability_scenario"), dict) else {}
        side = report.get("direction")
        alignment = report.get("multi_timeframe_alignment") if isinstance(report.get("multi_timeframe_alignment"), dict) else {}
        alignment_frames = alignment.get("timeframes") if isinstance(alignment.get("timeframes"), dict) else {}
        row = {
            "cycle": captured_item["cycle"],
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
                "frames_analyzed": alignment.get("frames_analyzed"),
                "frames_expected": alignment.get("frames_expected"),
                "required_frames": alignment.get("required_frames"),
                "status": alignment.get("status"),
            },
            "primary_impulse_diagnostics": {
                tf: {
                    "direction": (alignment_frames.get(tf) or {}).get("direction"),
                    "family_directions": (alignment_frames.get(tf) or {}).get("family_directions"),
                    "last_closed_candle_timestamp": (alignment_frames.get(tf) or {}).get("last_closed_candle_timestamp"),
                } for tf in ("5m", "15m")
            },
            "component_consensus_direction": (report.get("component_consensus") or {}).get("direction"),
            "temporal_confirmation": alignment.get("temporal_confirmation"),
            "temporal_observations": alignment.get("temporal_observations"),
            "signal_reasons": report.get("signal_reasons", []),
            "critic_errors": report.get("critic_errors", []),
        }
        rows.append(row)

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
    for cycle_summary in cycle_summaries:
        cycle_symbols = [x for x in cycle_summary["symbols"] if x]
        if len(cycle_symbols) != len(set(cycle_symbols)):
            violations.append(f"Cycle {cycle_summary['cycle']} produced duplicate unified symbol reports")
    if len(cycle_summaries) != 2:
        violations.append("Expected exactly two consecutive live scan cycles")

    summary = {
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "PUBLIC_BYBIT_DATA_DRY_RUN_TWO_CYCLES",
        "scan_cycles": cycle_summaries,
        "symbols_analyzed": len(symbols),
        "reports_total": len(rows),
        "symbols": symbols,
        "signal_candidates": sum(r["signal_approved"] for r in rows),
        "final_approved": sum(r["final_approved"] for r in rows),
        "no_trade_or_rejected": sum(not r["signal_approved"] for r in rows),
        "scenario_approved": sum(r["scenario_approved"] for r in rows),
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
    print("NOTE=Two-cycle observations test temporal state continuity; market outcomes remain a sample, not proof of predictive profitability.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
