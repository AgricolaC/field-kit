"""projection.py —— Authoritative manifest of scripts projected to .understory/scripts/.

CORE_SYNC_FILES is the engine a template vault ships. TELEMETRY_SYNC_FILES is
the personal pulse and biometrics engine; core modules reach it only through
telemetry_port.py, so a vault without it still runs. GRE_SYNC_FILES is the
optional GRE engine, which core never imports (tests/test_core_independence.py).
"""

CORE_SYNC_FILES = frozenset([
    "operator_profile.py",
    "vault_setup.py",
    "operator_cli.py",
    "frontmatter.py",
    "graph_analyzer.py",
    "graph_visualizer.py",
    "graphify_common.py",
    "index_generator.py",
    "ingest_principles.py",
    "lint.py",
    "note_adapter.py",
    "notification_manager.py",
    "semantic_engine.py",
    "vault_root.py",
    "telemetry_port.py",
    "vault_config.py",
    "understory_maintenance.py",
    "understory_cli.py",
    "decision_memory.py",
    "retrieval.py",
    "horizon.py",
    "pursuit_horizon.py",
    "day_boundary.py",
    "life_hq.py",
    "agent_grill.py",
    "anki_local_sync.py",
    "srs/__init__.py",
    "srs/cas_validator.py",
    "srs/db.py",
    "srs/fsrs.py",
    "srs/latex_render.py",
    "study_cli.py",
    "modern_python.py",
    "study/__init__.py",
    "study/types.py",
    "study/params.py",
    "study/radar.py",
    "study/store.py",
    "study/sessions.py",
    "study/feedback.py",
    "study/rating.py",
    "study/agenda.py",
    "study/value.py",
    "study/compose.py",
    "study/ledger.py",
    "study/repair.py",
    "study/planner.py",
    "tests/__init__.py",
    "migrations/001_init.sql",
    "migrations/002_meta_date.sql",
    "migrations/003_fts_trigram.sql",
])

TELEMETRY_SYNC_FILES = frozenset([
    "tests/test_telemetry.py",
    "pulse_store.py",
    "pulse_sources.py",
    "pulse_telegram.py",
    "pulse_daemon.py",
    "day_evidence.py",
    "wake_debrief.py",
    "ingest_biometrics.py",
    "telemetry_sync.py",
    "templates/com.berkcalisir.fieldkit.pulse.plist",
])

# The GRE engine (IRT ability, equating, scheduling): an optional study engine
# for one exam. Nothing in core imports it (tests/test_core_independence.py).
GRE_SYNC_FILES = frozenset([
    "gre/__init__.py",
    "gre/rasch.py",
    "gre/equating.py",
    "gre/rating.py",
    "gre/scheduling.py",
    "gre/store.py",
    "gre/seed.py",
    "gre_engine.py",
])

EXPECTED_SYNC_FILES = CORE_SYNC_FILES | TELEMETRY_SYNC_FILES | GRE_SYNC_FILES
