import pandas as pd
from backend.app.main import execute_ai_intent, dataframe_schema_for_ai


def test_group_mean_highest_department():
    df = pd.DataFrame({
        "Department": ["IT", "IT", "HR", "HR"],
        "Salary": [50000, 60000, 35000, 40000],
    })
    answer, result = execute_ai_intent(df, {
        "operation": "group_mean",
        "metric_column": "Salary",
        "group_by": "Department",
        "direction": "highest",
    })
    assert result["top_category"] == "IT"
    assert result["value"] == 55000.0
    assert "55,000.00" in answer


def test_filter_and_average():
    df = pd.DataFrame({"Department": ["IT", "HR", "IT"], "Salary": [50000, 40000, 60000]})
    answer, result = execute_ai_intent(df, {
        "operation": "mean", "metric_column": "Salary",
        "filter_column": "Department", "filter_value": "IT"
    })
    assert result["value"] == 55000.0


def test_reject_unknown_column():
    df = pd.DataFrame({"Salary": [1, 2, 3]})
    assert execute_ai_intent(df, {"operation": "mean", "metric_column": "NotAColumn"}) is None


def test_schema_has_no_row_values():
    df = pd.DataFrame({"Name": ["Alice", "Bob"], "Salary": [10, 20]})
    schema = dataframe_schema_for_ai(df)
    assert schema["columns"] == ["Name", "Salary"]
    assert "Alice" not in str(schema)
