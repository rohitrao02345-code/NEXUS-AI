
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.responses import StreamingResponse
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd
from io import BytesIO
import json
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

# ==================================================
#                  CONFIGURATION
# ==================================================

app = FastAPI(
    title="NEXUS AI",
    description="From Raw Data to Intelligent Decisions",
    version="1.2.0"
)


# ==================================================
#                 COMMON FILE READER
# ==================================================

def read_dataset(file_name, contents):

    filename = (file_name or "").lower()

    try:
        if filename.endswith(".csv"):
            return pd.read_csv(BytesIO(contents))

        elif filename.endswith(".xlsx"):
            return pd.read_excel(BytesIO(contents))

        else:
            raise HTTPException(
                status_code=400,
                detail="Only CSV and XLSX files are supported."
            )

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Could not read dataset: {str(error)}"
        )


# ==================================================
#               INTELLIGENT DATA CLEANER
# ==================================================

def clean_dataframe(df):

    df = df.copy()
    df = df.replace(r"^\s*$", pd.NA, regex=True)

    original_rows = len(df)
    original_missing = int(df.isnull().sum().sum())

    empty_rows_removed = int(df.isnull().all(axis=1).sum())
    df = df.dropna(how="all")

    rows_before_duplicates = len(df)
    df = df.drop_duplicates()

    duplicates_removed = rows_before_duplicates - len(df)

    filled_values = {}

    for column in df.columns:

        missing_count = int(df[column].isnull().sum())

        if missing_count == 0:
            continue

        if pd.api.types.is_numeric_dtype(df[column]):

            median_value = df[column].median()

            if pd.isna(median_value):
                filled_values[str(column)] = {
                    "method": "Not filled - no valid numeric values",
                    "filled_count": 0
                }
                continue

            valid_values = df[column].dropna()

            integer_like = all(
                float(value).is_integer()
                for value in valid_values
            )

            if integer_like:
                fill_value = int(
                    Decimal(str(median_value)).quantize(
                        Decimal("1"),
                        rounding=ROUND_HALF_UP
                    )
                )
                method = "Rounded median for integer-like column"

            else:
                fill_value = float(median_value)
                method = "Median"

            df[column] = df[column].fillna(fill_value)

            filled_values[str(column)] = {
                "method": method,
                "filled_count": missing_count,
                "value_used": fill_value
            }

        else:
            df[column] = df[column].fillna("Unknown")

            filled_values[str(column)] = {
                "method": "Unknown",
                "filled_count": missing_count
            }

    remaining_missing = int(df.isnull().sum().sum())

    summary = {
        "original_rows": int(original_rows),
        "cleaned_rows": int(len(df)),
        "empty_rows_removed": int(empty_rows_removed),
        "duplicate_rows_removed": int(duplicates_removed),
        "original_missing_values": int(original_missing),
        "remaining_missing_values": int(remaining_missing),
        "filled_values_by_column": filled_values
    }

    return df, summary


# ==================================================
#                   HOME API
# ==================================================

@app.get("/")
def home():

    return {
        "project": "NEXUS AI",
        "message": "Welcome to NEXUS AI!",
        "status": "Backend is running successfully",
        "version": "1.2.0"
    }


# ==================================================
#                 DATA UPLOAD API
# ==================================================

@app.post("/upload")
async def upload_dataset(file: UploadFile = File(...)):

    try:
        contents = await file.read()
        df = read_dataset(file.filename, contents)

        return {
            "filename": file.filename,
            "total_rows": int(len(df)),
            "total_columns": int(len(df.columns)),
            "column_names": list(df.columns),
            "preview": df.head(5).fillna("").to_dict(
                orient="records"
            )
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Upload failed: {str(error)}"
        )


# ==================================================
#                  DATA ANALYSIS API
# ==================================================


@app.post("/analyze")
async def analyze_dataset(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        df = read_dataset(file.filename, contents)

        if df.empty:
            raise HTTPException(
                status_code=400,
                detail="The uploaded dataset is empty."
            )

        df = df.replace(r"^\\s*$", pd.NA, regex=True)

        numeric_columns = []
        numeric_data = {}

        for column in df.columns:
            converted = pd.to_numeric(df[column], errors="coerce")
            valid_ratio = converted.notna().mean()

            if valid_ratio >= 0.70:
                numeric_columns.append(str(column))
                numeric_data[str(column)] = converted

        categorical_columns = [
            str(column)
            for column in df.columns
            if str(column) not in numeric_columns
        ]

        numeric_statistics = {}

        for column, values in numeric_data.items():
            valid = values.dropna()

            if not valid.empty:
                numeric_statistics[column] = {
                    "count": int(valid.count()),
                    "sum": round(float(valid.sum()), 2),
                    "mean": round(float(valid.mean()), 2),
                    "median": round(float(valid.median()), 2),
                    "minimum": round(float(valid.min()), 2),
                    "maximum": round(float(valid.max()), 2)
                }

        categorical_breakdowns = {}

        for column in categorical_columns:
            counts = (
                df[column]
                .dropna()
                .astype(str)
                .value_counts()
                .head(10)
            )

            categorical_breakdowns[column] = {
                str(category): int(count)
                for category, count in counts.items()
            }

        result = {
            "filename": file.filename,
            "analysis_type": "Universal Dataset Analysis",
            "dataset_summary": {
                "total_rows": int(len(df)),
                "total_columns": int(len(df.columns)),
                "numeric_columns": numeric_columns,
                "categorical_columns": categorical_columns
            },
            "numeric_statistics": numeric_statistics,
            "categorical_breakdowns": categorical_breakdowns,
            "missing_values": int(df.isnull().sum().sum()),
            "duplicate_rows": int(df.duplicated().sum())
        }

        # Preserve sales-specific metrics when applicable.
        if all(column in df.columns for column in ["Product", "Quantity", "Price"]):
            quantity = pd.to_numeric(df["Quantity"], errors="coerce")
            price = pd.to_numeric(df["Price"], errors="coerce")
            revenue = quantity * price

            product_sales = (
                pd.DataFrame({
                    "Product": df["Product"],
                    "Quantity": quantity
                })
                .dropna(subset=["Product", "Quantity"])
                .groupby("Product")["Quantity"]
                .sum()
                .sort_values(ascending=False)
            )

            result.update({
                "total_revenue": round(float(revenue.sum()), 2),
                "average_unit_price": (
                    round(float(price.mean()), 2)
                    if price.notna().any() else None
                ),
                "best_selling_product": (
                    str(product_sales.index[0])
                    if not product_sales.empty else None
                ),
                "total_units_sold": (
                    float(quantity.sum()) if quantity.notna().any() else 0
                )
            })

        return result

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Analysis failed: {str(error)}"
        )


@app.post("/quality")
async def check_data_quality(file: UploadFile = File(...)):

    try:
        contents = await file.read()
        df = read_dataset(file.filename, contents)

        if df.empty:
            raise HTTPException(
                status_code=400,
                detail="The uploaded dataset is empty."
            )

        df = df.replace(r"^\s*$", pd.NA, regex=True)

        missing_by_column = {
            str(column): int(count)
            for column, count in df.isnull().sum().items()
        }

        total_missing = int(df.isnull().sum().sum())
        duplicate_rows = int(df.duplicated().sum())
        empty_rows = int(df.isnull().all(axis=1).sum())

        column_types = {
            str(column): str(dtype)
            for column, dtype in df.dtypes.items()
        }

        quality_status = (
            "Good"
            if total_missing == 0 and duplicate_rows == 0
            else "Issues Found"
        )

        return {
            "filename": file.filename,
            "quality_status": quality_status,
            "total_rows": int(len(df)),
            "total_columns": int(len(df.columns)),
            "total_missing_values": total_missing,
            "missing_values_by_column": missing_by_column,
            "duplicate_rows": duplicate_rows,
            "completely_empty_rows": empty_rows,
            "column_data_types": column_types
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Quality check failed: {str(error)}"
        )


# ==================================================
#                AUTOMATIC DATA CLEANING
# ==================================================

@app.post("/clean")
async def clean_dataset(file: UploadFile = File(...)):

    try:
        contents = await file.read()
        df = read_dataset(file.filename, contents)

        if df.empty:
            raise HTTPException(
                status_code=400,
                detail="The uploaded dataset is empty."
            )

        cleaned_df, summary = clean_dataframe(df)

        return {
            "filename": file.filename,
            "cleaning_status": "Completed",
            **summary,
            "cleaned_preview": cleaned_df.head(10).fillna("").to_dict(
                orient="records"
            )
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Cleaning failed: {str(error)}"
        )


# ==================================================
#                 DOWNLOAD CLEANED CSV
# ==================================================

@app.post("/clean/download")
async def download_cleaned_dataset(file: UploadFile = File(...)):

    try:
        contents = await file.read()
        df = read_dataset(file.filename, contents)

        if df.empty:
            raise HTTPException(
                status_code=400,
                detail="The uploaded dataset is empty."
            )

        cleaned_df, summary = clean_dataframe(df)

        csv_data = cleaned_df.to_csv(index=False)
        csv_buffer = BytesIO(csv_data.encode("utf-8"))

        output_filename = (
            "cleaned_" + file.filename.rsplit(".", 1)[0] + ".csv"
        )

        return StreamingResponse(
            csv_buffer,
            media_type="text/csv",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{output_filename}"'
                )
            }
        )

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Download failed: {str(error)}"
        )


# ==================================================
#                BUSINESS INSIGHTS API
# ==================================================


@app.post("/insights")
async def generate_business_insights(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        df = read_dataset(file.filename, contents)

        if df.empty:
            raise HTTPException(
                status_code=400,
                detail="The uploaded dataset is empty."
            )

        df = df.replace(r"^\\s*$", pd.NA, regex=True)

        missing_values = int(df.isnull().sum().sum())
        duplicate_rows = int(df.duplicated().sum())

        numeric_columns = []
        numeric_statistics = {}

        for column in df.columns:
            converted = pd.to_numeric(df[column], errors="coerce")

            if converted.notna().mean() >= 0.70:
                numeric_columns.append(str(column))
                valid = converted.dropna()

                if not valid.empty:
                    numeric_statistics[str(column)] = {
                        "average": round(float(valid.mean()), 2),
                        "minimum": round(float(valid.min()), 2),
                        "maximum": round(float(valid.max()), 2)
                    }

        categorical_columns = [
            str(column) for column in df.columns
            if str(column) not in numeric_columns
        ]

        insights = [
            f"The dataset contains {len(df)} records and {len(df.columns)} columns.",
            f"{len(numeric_columns)} numeric columns and "
            f"{len(categorical_columns)} categorical columns were detected."
        ]

        recommendations = []
        categorical_patterns = {}

        if missing_values:
            insights.append(f"The dataset contains {missing_values} missing values.")
            recommendations.append("Review and handle missing values before business analysis.")
        else:
            insights.append("No missing values were detected.")

        if duplicate_rows:
            insights.append(f"The dataset contains {duplicate_rows} duplicate rows.")
            recommendations.append("Review duplicate records to avoid inaccurate calculations.")
        else:
            insights.append("No duplicate rows were detected.")

        for column in categorical_columns:
            counts = df[column].dropna().astype(str).value_counts().head(5)
            categorical_patterns[column] = {
                str(value): int(count) for value, count in counts.items()
            }

            if not counts.empty:
                insights.append(
                    f"In {column}, '{counts.index[0]}' is the most frequent value "
                    f"({int(counts.iloc[0])} records)."
                )

        for column, stats in numeric_statistics.items():
            insights.append(
                f"{column} has an average of {stats['average']}, "
                f"with values ranging from {stats['minimum']} to {stats['maximum']}."
            )

        # Initialize business analysis fields.
        total_revenue = None
        total_units = None
        best_product = None
        top_revenue_product = None
        lowest_revenue_product = None
        top_region = None
        top_category = None

        revenue_by_product = {}
        regional_data = {}
        revenue_by_category = {}

        # Match column names without depending on capitalization.
        column_lookup = {
            str(column).strip().lower(): column
            for column in df.columns
        }

        product_col = column_lookup.get("product")
        quantity_col = column_lookup.get("quantity")
        price_col = column_lookup.get("price")
        region_col = column_lookup.get("region")
        category_col = column_lookup.get("category")

        if quantity_col is not None and price_col is not None:
            quantity = pd.to_numeric(df[quantity_col], errors="coerce")
            price = pd.to_numeric(df[price_col], errors="coerce")
            revenue = quantity * price

            total_revenue = round(float(revenue.sum()), 2)
            total_units = round(float(quantity.sum()), 2)

            sales_data = pd.DataFrame({
                "Quantity": quantity,
                "Revenue": revenue
            })

            if product_col is not None:
                sales_data["Product"] = df[product_col].fillna("Unknown").astype(str)

                product_sales = (
                    sales_data.groupby("Product")["Quantity"]
                    .sum()
                    .sort_values(ascending=False)
                )

                if not product_sales.empty:
                    best_product = str(product_sales.index[0])
                    insights.append(
                        f"{best_product} is the best-selling product by quantity sold."
                    )

                product_revenue = (
                    sales_data.groupby("Product")["Revenue"]
                    .sum()
                    .sort_values(ascending=False)
                )

                revenue_by_product = {
                    str(name): round(float(value), 2)
                    for name, value in product_revenue.items()
                }

                if not product_revenue.empty:
                    top_revenue_product = str(product_revenue.index[0])
                    lowest_revenue_product = str(product_revenue.index[-1])

                    insights.append(
                        f"{top_revenue_product} generated the highest revenue "
                        f"({product_revenue.iloc[0]:,.2f})."
                    )

                    if len(product_revenue) > 1:
                        insights.append(
                            f"{lowest_revenue_product} generated the lowest revenue "
                            f"({product_revenue.iloc[-1]:,.2f})."
                        )

                    recommendations.append(
                        f"Review the performance of {top_revenue_product} "
                        "and investigate opportunities to grow its sales."
                    )

                    if len(product_revenue) > 1:
                        recommendations.append(
                            f"Investigate why {lowest_revenue_product} has the lowest "
                            "revenue and evaluate whether pricing or promotion changes are needed."
                        )

            if region_col is not None:
                sales_data["Region"] = df[region_col].fillna("Unknown").astype(str)

                region_revenue = (
                    sales_data.groupby("Region")["Revenue"]
                    .sum()
                    .sort_values(ascending=False)
                )

                regional_data = {
                    str(name): round(float(value), 2)
                    for name, value in region_revenue.items()
                }

                if not region_revenue.empty:
                    top_region = str(region_revenue.index[0])
                    insights.append(
                        f"{top_region} generated the highest regional revenue "
                        f"({region_revenue.iloc[0]:,.2f})."
                    )
                    recommendations.append(
                        f"Study what is driving sales in {top_region} "
                        "and consider applying successful practices to other regions."
                    )

            if category_col is not None:
                sales_data["Category"] = df[category_col].fillna("Unknown").astype(str)

                category_revenue = (
                    sales_data.groupby("Category")["Revenue"]
                    .sum()
                    .sort_values(ascending=False)
                )

                revenue_by_category = {
                    str(name): round(float(value), 2)
                    for name, value in category_revenue.items()
                }

                if not category_revenue.empty:
                    top_category = str(category_revenue.index[0])
                    insights.append(
                        f"{top_category} generated the highest category revenue "
                        f"({category_revenue.iloc[0]:,.2f})."
                    )
                    recommendations.append(
                        f"Analyze demand in the {top_category} category "
                        "and explore opportunities to expand its sales."
                    )

            insights.append(f"Total sales revenue is {total_revenue:,.2f}.")

        if not recommendations:
            recommendations.append(
                "Explore the detected numeric and categorical patterns "
                "to identify useful trends."
            )

        return {
            "filename": file.filename,
            "insights_status": "Completed",
            "analysis_type": "Universal Data-Driven Insights",
            "dataset_summary": {
                "total_rows": int(len(df)),
                "total_columns": int(len(df.columns)),
                "numeric_columns": numeric_columns,
                "categorical_columns": categorical_columns
            },
            "business_summary": {
                "total_revenue": total_revenue,
                "total_units_sold": total_units,
                "best_selling_product": best_product,
                "regions_analyzed": len(regional_data),
                "top_revenue_product": top_revenue_product,
                "lowest_revenue_product": lowest_revenue_product,
                "top_region": top_region,
                "top_category": top_category
            },
            "numeric_statistics": numeric_statistics,
            "categorical_patterns": categorical_patterns,
            "business_insights": insights,
            "recommendations": recommendations,
            "revenue_by_region": regional_data,
            "revenue_by_product": revenue_by_product,
            "revenue_by_category": revenue_by_category,
            "data_quality": {
                "missing_values": missing_values,
                "duplicate_rows": duplicate_rows
            }
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Business insights failed: {str(error)}"
        )



# ==================================================
#             OPTIONAL AI INTELLIGENCE LAYER
# ==================================================

ALLOWED_AI_OPERATIONS = {
    "mean", "sum", "min", "max", "median", "count", "nunique",
    "describe", "group_mean", "group_sum", "group_min", "group_max",
    "group_count"
}


def get_ai_client():
    """Return an OpenAI client only when an API key is configured."""
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return None

    try:
        from openai import OpenAI
        return OpenAI(api_key=api_key)
    except ImportError:
        return None
    except Exception:
        return None


def ai_configuration():
    return {
        "enabled": bool(os.getenv("OPENAI_API_KEY", "").strip()) and get_ai_client() is not None,
        "provider": "OpenAI",
        "model": os.getenv("OPENAI_MODEL", "gpt-5.5")
    }


def dataframe_schema_for_ai(df):
    """Share schema only, never dataset rows, with the language model."""
    numeric_columns = []
    categorical_columns = []

    for column in df.columns:
        converted = pd.to_numeric(df[column], errors="coerce")
        valid = int(converted.notna().sum())
        threshold = max(1, int(len(df) * 0.7))
        if pd.api.types.is_numeric_dtype(df[column]) or valid >= threshold:
            if valid:
                numeric_columns.append(str(column))
        else:
            categorical_columns.append(str(column))

    return {
        "rows": int(len(df)),
        "columns": [str(c) for c in df.columns],
        "numeric_columns": numeric_columns,
        "categorical_columns": categorical_columns,
        "dtypes": {str(c): str(df[c].dtype) for c in df.columns}
    }


def ask_ai_for_intent(question, df):
    """Translate a question into a restricted calculation plan."""
    client = get_ai_client()
    if client is None:
        return None

    schema = dataframe_schema_for_ai(df)
    instructions = (
        "You are the query-understanding component of a data analytics app. "
        "Return JSON only. Never calculate or invent numeric answers. "
        "Choose only an operation from: " + ", ".join(sorted(ALLOWED_AI_OPERATIONS)) + ". "
        "Use exact column names from the supplied schema. "
        "For a comparison across categories use group_mean/group_sum/group_min/group_max/group_count, "
        "set group_by to the category column, metric_column to the numeric column, "
        "and direction to highest or lowest. For a simple aggregate use mean/sum/min/max/median. "
        "For a row count use count and metric_column null. For a dataset overview use describe. "
        "If the question cannot be answered from the schema, set operation to unsupported. "
        "JSON keys: operation, metric_column, group_by, direction, filter_column, filter_value."
    )
    try:
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-5.5"),
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": json.dumps({"question": question, "schema": schema})}
            ]
        )
        content = response.choices[0].message.content or "{}"
        intent = json.loads(content)
        if intent.get("operation") not in ALLOWED_AI_OPERATIONS:
            return None
        return intent
    except Exception:
        return None


def execute_ai_intent(df, intent):
    """Validate the model's plan and execute all calculations locally with Pandas."""
    operation = intent.get("operation")
    if operation not in ALLOWED_AI_OPERATIONS:
        return None

    def resolve_column(candidate):
        if candidate is None:
            return None
        candidate = str(candidate).strip()
        for column in df.columns:
            if str(column).casefold() == candidate.casefold():
                return column
        return None

    metric = resolve_column(intent.get("metric_column"))
    group_by = resolve_column(intent.get("group_by"))
    filter_column = resolve_column(intent.get("filter_column"))
    working = df.copy()

    if intent.get("metric_column") and metric is None:
        return None
    if intent.get("group_by") and group_by is None:
        return None
    if intent.get("filter_column") and filter_column is None:
        return None

    if filter_column is not None and intent.get("filter_value") is not None:
        target = str(intent.get("filter_value")).strip().casefold()
        working = working[
            working[filter_column].astype(str).str.strip().str.casefold() == target
        ]

    if operation == "describe":
        numeric = working.select_dtypes(include="number")
        summary = numeric.describe().round(2).replace({float("nan"): None}).to_dict()
        answer = f"Your dataset has {len(working)} rows and {len(working.columns)} columns. I also calculated descriptive statistics for {len(numeric.columns)} numeric columns."
        return answer, {"rows": int(len(working)), "columns": [str(c) for c in working.columns], "numeric_summary": summary}

    if operation in {"count", "nunique"} and metric is None:
        value = int(len(working)) if operation == "count" else None
        if operation == "nunique":
            return None
        return f"Your dataset contains {value} rows.", {"operation": operation, "value": value}

    if metric is None:
        return None

    values = pd.to_numeric(working[metric], errors="coerce")
    if operation.startswith("group_"):
        if group_by is None:
            return None
        base_operation = operation.replace("group_", "")
        if base_operation == "count":
            grouped = working.groupby(group_by, dropna=True)[metric].count()
        else:
            grouped_values = pd.DataFrame({"group": working[group_by], "value": values}).dropna()
            if grouped_values.empty:
                return None
            grouped = grouped_values.groupby("group")["value"].agg(base_operation)
        if grouped.empty:
            return None
        direction = "lowest" if str(intent.get("direction", "highest")).lower() == "lowest" else "highest"
        grouped = grouped.sort_values(ascending=(direction == "lowest"))
        label, value = grouped.index[0], grouped.iloc[0]
        value = float(value) if pd.notna(value) else 0.0
        label = str(label)
        answer = f"{label} has the {direction} {base_operation} {metric} ({value:,.2f})."
        return answer, {
            "operation": operation, "metric_column": str(metric),
            "group_by": str(group_by), "direction": direction,
            "top_category": label, "value": round(value, 4),
            "grouped_values": {str(k): float(v) for k, v in grouped.head(30).items()}
        }

    clean_values = values.dropna()
    if operation == "count":
        value = int(clean_values.count())
    elif operation == "nunique":
        value = int(working[metric].nunique(dropna=True))
    elif clean_values.empty:
        return None
    elif operation == "mean":
        value = float(clean_values.mean())
    elif operation == "sum":
        value = float(clean_values.sum())
    elif operation == "min":
        value = float(clean_values.min())
    elif operation == "max":
        value = float(clean_values.max())
    elif operation == "median":
        value = float(clean_values.median())
    else:
        return None

    answer = f"The {operation} of {metric} is {value:,.2f}."
    return answer, {"operation": operation, "metric_column": str(metric), "value": round(float(value), 4)}


def generate_ai_explanation(question, answer, result):
    """Optionally make a verified Python result easier to understand."""
    client = get_ai_client()
    if client is None:
        return None
    try:
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-5.5"),
            temperature=0.2,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You explain data analysis results clearly and briefly. "
                        "The supplied answer and result were calculated by Python and are authoritative. "
                        "Do not change, recalculate, or add numeric facts. Do not claim causation. "
                        "Explain the result in 1-3 sentences."
                    )
                },
                {
                    "role": "user",
                    "content": json.dumps({"question": question, "verified_answer": answer, "verified_result": result})
                }
            ]
        )
        text = response.choices[0].message.content
        return text.strip() if text else None
    except Exception:
        return None


@app.get("/ai-status")
def ai_status():
    config = ai_configuration()
    return {
        "enabled": config["enabled"],
        "provider": config["provider"],
        "model": config["model"],
        "fallback": "Python analytics remains available when AI is not configured."
    }


# ==================================================
#                    ASK NEXUS API
# ==================================================




@app.post("/ask")
async def ask_nexus(
    file: UploadFile = File(...),
    question: str = Form(...)
):
    try:
        # 1. Read uploaded dataset
        contents = await file.read()
        df = read_dataset(file.filename, contents)

        if df.empty:
            raise HTTPException(
                status_code=400,
                detail="The uploaded dataset is empty."
            )

        if not question.strip():
            raise HTTPException(
                status_code=400,
                detail="Please enter a question."
            )

        q = question.lower().strip()

        # 2. Normalize text
        def normalize(value):
            return " ".join(
                "".join(
                    ch.lower() if ch.isalnum() else " "
                    for ch in str(value)
                ).split()
            )

        normalized_question = normalize(q)
        padded_question = f" {normalized_question} "
        question_words = set(normalized_question.split())

        # 3. Detect numeric columns
        numeric_data = pd.DataFrame(index=df.index)
        numeric_columns = []

        for column in df.columns:
            converted = pd.to_numeric(
                df[column], errors="coerce"
            )

            valid_count = int(converted.notna().sum())
            required_count = max(1, int(len(df) * 0.7))

            if (
                pd.api.types.is_numeric_dtype(df[column])
                or valid_count >= required_count
            ):
                if valid_count > 0:
                    numeric_data[str(column)] = converted
                    numeric_columns.append(str(column))

        # 4. Calculate Revenue when possible
        if "Quantity" in df.columns and "Price" in df.columns:
            quantity = pd.to_numeric(
                df["Quantity"], errors="coerce"
            )
            price = pd.to_numeric(
                df["Price"], errors="coerce"
            )

            numeric_data["Revenue"] = quantity * price

            if "Revenue" not in numeric_columns:
                numeric_columns.append("Revenue")

        # 5. Identify mentioned columns
        def column_is_mentioned(column):
            column_name = normalize(column)
            column_words = set(column_name.split())

            if not column_words:
                return False

            if f" {column_name} " in padded_question:
                return True

            return any(
                word in question_words
                for word in column_words
                if len(word) >= 3
            )

        mentioned_numeric = [
            column for column in numeric_columns
            if column_is_mentioned(column)
        ]

        mentioned_categorical = [
            str(column) for column in df.columns
            if str(column) not in numeric_columns
            and column_is_mentioned(column)
        ]

        # 6. Detect category values
        category_matches = []

        for column in df.columns:
            if str(column) in numeric_columns:
                continue

            unique_values = df[column].dropna().unique()

            for value in unique_values:
                normalized_value = normalize(value)

                if len(normalized_value) < 2:
                    continue

                if f" {normalized_value} " in padded_question:
                    category_matches.append({
                        "column": str(column),
                        "value": value,
                        "normalized": normalized_value
                    })

        category_matches.sort(
            key=lambda item: len(item["normalized"]),
            reverse=True
        )

        answer = ""
        result = {}

        # 7. Dataset summary
        if any(word in q for word in [
            "summarize", "summary", "overview",
            "describe dataset", "tell me about this dataset"
        ]):
            answer = (
                f"Your dataset contains {len(df)} rows "
                f"and {len(df.columns)} columns. "
                f"Available columns: {', '.join(map(str, df.columns))}."
            )

            result = {
                "total_rows": int(len(df)),
                "total_columns": int(len(df.columns)),
                "columns": list(map(str, df.columns))
            }

        # 8. Missing values
        elif "missing" in q or "null" in q:
            missing = int(df.isnull().sum().sum())

            answer = f"Your dataset contains {missing} missing values."

            result = {
                "missing_values": missing,
                "missing_by_column": {
                    str(column): int(count)
                    for column, count in df.isnull().sum().items()
                }
            }

        # 9. Duplicate rows
        elif "duplicate" in q:
            duplicates = int(df.duplicated().sum())

            answer = f"Your dataset contains {duplicates} duplicate rows."

            result = {
                "duplicate_rows": duplicates
            }

        # 10. Available columns
        elif "column" in q or "fields" in q:
            columns = list(map(str, df.columns))

            answer = "Available columns: " + ", ".join(columns) + "."

            result = {
                "columns": columns
            }

        # 11. Total number of rows
        elif any(word in q for word in [
            "how many rows", "number of rows",
            "total records", "number of records",
            "how many students", "how many employees"
        ]):
            answer = f"Your dataset contains {len(df)} records."

            result = {
                "total_rows": int(len(df))
            }

        # 12. Category-based calculations
        elif mentioned_numeric and category_matches and any(
            word in q for word in [
                "average", "mean", "sum", "total",
                "highest", "maximum", "largest",
                "lowest", "minimum", "smallest"
            ]
        ):
            metric = mentioned_numeric[0]
            category_info = category_matches[0]

            category_column = category_info["column"]
            category_value = category_info["value"]

            filtered_values = numeric_data.loc[
                df[category_column].apply(normalize)
                == category_info["normalized"],
                metric
            ].dropna()

            if filtered_values.empty:
                answer = (
                    f"No valid {metric} values were found "
                    f"for {category_value}."
                )

            else:
                if any(word in q for word in [
                    "average", "mean"
                ]):
                    value = float(filtered_values.mean())
                    operation = "average"

                elif any(word in q for word in [
                    "highest", "maximum", "largest"
                ]):
                    value = float(filtered_values.max())
                    operation = "maximum"

                elif any(word in q for word in [
                    "lowest", "minimum", "smallest"
                ]):
                    value = float(filtered_values.min())
                    operation = "minimum"

                else:
                    value = float(filtered_values.sum())
                    operation = "total"

                answer = (
                    f"The {operation} of {metric} for "
                    f"{category_value} is {value:,.2f}."
                )

                result = {
                    "column": metric,
                    "category_column": category_column,
                    "category_value": str(category_value),
                    "operation": operation,
                    "value": round(value, 2)
                }

        # 13. Compare averages or totals across categories
        elif (
            mentioned_numeric
            and mentioned_categorical
            and any(word in q for word in [
                "highest", "maximum", "top", "most",
                "best", "lowest", "minimum", "least"
            ])
        ):
            metric = mentioned_numeric[0]
            category = mentioned_categorical[0]

            comparison_df = pd.DataFrame({
                "category": df[category],
                "value": numeric_data[metric]
            }).dropna()

            if comparison_df.empty:
                answer = (
                    f"No valid data was found for {metric} "
                    f"and {category}."
                )

            else:
                # Decide whether the user wants average or total
                if any(word in q for word in [
                    "average", "mean"
                ]):
                    grouped = comparison_df.groupby(
                        "category"
                    )["value"].mean()

                    operation = "average"

                else:
                    grouped = comparison_df.groupby(
                        "category"
                    )["value"].sum()

                    operation = "total"

                # Decide highest or lowest
                if any(word in q for word in [
                    "lowest", "minimum", "least"
                ]):
                    grouped = grouped.sort_values(
                        ascending=True
                    )
                    direction = "lowest"

                else:
                    grouped = grouped.sort_values(
                        ascending=False
                    )
                    direction = "highest"

                category_value = str(grouped.index[0])
                metric_value = float(grouped.iloc[0])

                answer = (
                    f"{category_value} has the {direction} "
                    f"{operation} {metric} "
                    f"({metric_value:,.2f})."
                )

                result = {
                    "category_column": category,
                    "metric_column": metric,
                    "operation": operation,
                    "direction": direction,
                    "top_category": category_value,
                    "value": round(metric_value, 2)
                }

        # 14. Best-selling product
        elif (
            "Product" in df.columns
            and "Quantity" in numeric_data.columns
            and any(word in q for word in [
                "best selling", "best-selling",
                "most sold", "top selling",
                "highest selling", "sold the most"
            ])
        ):
            product_sales = pd.DataFrame({
                "Product": df["Product"],
                "Quantity": numeric_data["Quantity"]
            }).dropna().groupby("Product")["Quantity"].sum()

            if product_sales.empty:
                answer = "No valid product sales data was found."

            else:
                product = str(product_sales.idxmax())
                units = float(product_sales.max())

                answer = (
                    f"{product} is your best-selling product "
                    f"with {units:g} units sold."
                )

                result = {
                    "best_selling_product": product,
                    "units_sold": units
                }

        # 15. Generic numeric calculations
        elif mentioned_numeric:
            column = mentioned_numeric[0]
            values = numeric_data[column].dropna()

            if values.empty:
                answer = (
                    f"No valid numeric values were found in {column}."
                )

            else:
                if any(word in q for word in [
                    "average", "mean"
                ]):
                    value = float(values.mean())
                    operation = "average"

                elif any(word in q for word in [
                    "maximum", "highest", "largest"
                ]):
                    value = float(values.max())
                    operation = "maximum"

                elif any(word in q for word in [
                    "minimum", "lowest", "smallest"
                ]):
                    value = float(values.min())
                    operation = "minimum"

                elif any(word in q for word in [
                    "sum", "total", "overall"
                ]):
                    value = float(values.sum())
                    operation = "total"

                else:
                    value = float(values.mean())
                    operation = "average"

                answer = (
                    f"The {operation} of {column} is {value:,.2f}."
                )

                result = {
                    "column": column,
                    "operation": operation,
                    "value": round(value, 2)
                }

        # 16. Generic dataset information
        elif any(word in q for word in [
            "how many", "count", "number of records"
        ]):
            answer = f"Your dataset contains {len(df)} records."

            result = {
                "total_records": int(len(df))
            }

        # 17. Unsupported question
        else:
            answer = (
                "I could not understand that question yet. "
                "Try asking about dataset summary, missing values, "
                "duplicates, available columns, or calculations "
                "such as total, average, highest and lowest values."
            )

        engine = "python"
        ai_explanation = None

        # If rule-based matching cannot interpret the request, let the AI
        # translate it into a restricted plan. Pandas still performs the math.
        if not result and answer.startswith("I could not understand"):
            intent = ask_ai_for_intent(question, df)
            if intent is not None:
                executed = execute_ai_intent(df, intent)
                if executed is not None:
                    answer, result = executed
                    engine = "hybrid-ai + pandas"

        # When an API key is configured, AI can explain a verified result.
        if get_ai_client() is not None and result:
            ai_explanation = generate_ai_explanation(question, answer, result)
            if ai_explanation:
                engine = "hybrid-ai + pandas"

        return {
            "project": "NEXUS AI",
            "filename": file.filename,
            "question": question,
            "answer": answer,
            "ai_explanation": ai_explanation,
            "result": result,
            "engine": engine,
            "status": "Success"
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Question processing failed: {str(error)}"
        )

