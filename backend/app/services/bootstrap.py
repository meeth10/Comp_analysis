from backend.app.core.ontology import UNIVERSAL_METRICS

def seed_metrics(db):
    for canonical, display, category, formula in UNIVERSAL_METRICS:
        db.execute("INSERT OR IGNORE INTO metric_definitions(canonical_metric,display_name,category,is_universal,formula) VALUES(?,?,?,?,?)", (canonical, display, category, 1, formula))
    db.commit()
