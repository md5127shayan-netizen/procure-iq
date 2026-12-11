from procureiq.database import initialize_database
from procureiq.analytics import shortage_analysis, supplier_performance, overdue_pos

def test_database_and_analytics():
    initialize_database(force_reset=True)
    shortages = shortage_analysis()
    suppliers = supplier_performance()
    overdue = overdue_pos()
    assert len(shortages) == 60
    assert len(suppliers) == 25
    assert "risk_score" in shortages.columns
    assert "supplier_name" in suppliers.columns
    assert isinstance(overdue.shape[0], int)
