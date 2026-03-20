#!/usr/bin/env python3
"""Quick import test."""

try:
    from trace_plan_sessions_py.models import Plan, PlanStatus, SessionHit, SignalType
    from trace_plan_sessions_py.signals import SignalPipeline
    from trace_plan_sessions_py.classifiers import HeuristicClassifier
    from trace_plan_sessions_py.pipeline import TracePlansPipeline
    
    print("✓ All imports successful")
    print(f"  Plan: {Plan}")
    print(f"  SignalType: {SignalType}")
    print(f"  SignalPipeline: {SignalPipeline}")
    
except ImportError as e:
    print(f"✗ Import failed: {e}")
    import traceback
    traceback.print_exc()
