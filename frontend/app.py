
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from io import BytesIO

# ---------------- CONFIGURATION ----------------

API_URL = "https://nexus-ai-f58q.onrender.com"

st.set_page_config(
    page_title="NEXUS AI",
    page_icon="🧠",
    layout="wide"
)

# ---------------- DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background-color: #0e1117;
    color: white;
}

[data-testid="stSidebar"] {
    background-color: #161b22;
}

h1, h2, h3 {
    color: white;
}

.metric-card, .insight-card {
    background-color: #1c2333;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #30363d;
    margin-bottom: 12px;
}

.stButton button {
    background-color: #2563eb;
    color: white;
    border-radius: 8px;
    border: none;
    padding: 8px 20px;
}

.stButton button:hover {
    background-color: #1d4ed8;
    color: white;
}

</style>
""", unsafe_allow_html=True)


# ---------------- API FUNCTIONS ----------------

def get_file():
    if uploaded_file is None:
        return None

    return {
        "file": (
            uploaded_file.name,
            uploaded_file.getvalue(),
            uploaded_file.type
        )
    }


def call_api(endpoint, method="POST"):
    try:
        response = requests.request(
            method,
            f"{API_URL}/{endpoint}",
            files=get_file(),
            timeout=60
        )

        response.raise_for_status()
        return response

    except requests.exceptions.RequestException as e:
        st.error(f"Backend Error: {e}")
        return None


def read_uploaded_dataset():
    try:
        file_bytes = uploaded_file.getvalue()

        if uploaded_file.name.endswith(".csv"):
            return pd.read_csv(BytesIO(file_bytes))

        return pd.read_excel(BytesIO(file_bytes))

    except Exception as e:
        st.error(f"Could not read dataset: {e}")
        return None


# ---------------- ASK NEXUS API ----------------

def ask_nexus(question):
    try:
        files = {
            "file": (
                uploaded_file.name,
                uploaded_file.getvalue(),
                uploaded_file.type
            )
        }

        data = {
            "question": question
        }

        response = requests.post(
            f"{API_URL}/ask",
            files=files,
            data=data,
            timeout=60
        )

        response.raise_for_status()
        return response.json()

    except requests.exceptions.RequestException as e:
        st.error(f"Could not connect to NEXUS AI: {e}")
        return None




def get_ai_status():
    try:
        response = requests.get(f"{API_URL}/ai-status", timeout=5)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException:
        return {"enabled": False, "provider": "Unavailable"}


# ---------------- SIDEBAR ----------------

st.sidebar.title("🧠 NEXUS AI")
st.sidebar.caption("Intelligent Data Analysis Platform")

st.sidebar.divider()

uploaded_file = st.sidebar.file_uploader(
    "Upload Your Dataset",
    type=["csv", "xlsx"]
)

st.sidebar.divider()

st.sidebar.info(
    "Upload a CSV or Excel dataset to explore, "
    "check quality, clean data, analyze sales "
    "and ask questions using NEXUS AI."
)


# ---------------- SESSION STATE ----------------

if "ask_history" not in st.session_state:
    st.session_state.ask_history = []


# ---------------- HEADER ----------------

st.title("🧠 NEXUS AI")

st.markdown("### Intelligent Data Analysis Dashboard")

st.caption("Upload • Explore • Clean • Analyze • Discover • Ask")


# ---------------- BACKEND STATUS ----------------

try:
    backend_response = requests.get(API_URL, timeout=3)

    if backend_response.status_code == 200:
        st.success("🟢 Backend Connected")
    else:
        st.warning("Backend is responding with an unexpected status.")

except requests.exceptions.RequestException:
    st.error(
        "🔴 Backend is not connected. "
        "Please start the FastAPI server."
    )


# ---------------- MAIN APPLICATION ----------------

if uploaded_file is None:

    st.divider()

    st.markdown("## Welcome to NEXUS AI")

    st.write(
        "Your intelligent data analysis workspace. "
        "Upload your dataset from the sidebar to get started."
    )

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.info("📂 Dataset Upload")

    with col2:
        st.info("🔍 Data Quality")

    with col3:
        st.info("🧹 Data Cleaning")

    with col4:
        st.info("📊 Data Analysis")

    with col5:
        st.info("💬 Ask NEXUS")

    st.divider()

    st.markdown("### How to get started")

    st.write("1. Upload a CSV or Excel file.")
    st.write("2. Explore your dataset.")
    st.write("3. Check missing values and duplicates.")
    st.write("4. Clean your dataset.")
    st.write("5. Analyze your business performance.")
    st.write("6. Generate automated business insights.")
    st.write("7. Ask NEXUS questions about your dataset.")

else:

    df = read_uploaded_dataset()

    if df is not None:

        st.success(f"Dataset uploaded: {uploaded_file.name}")

        # ---------------- TABS ----------------

        dataset_tab, quality_tab, cleaning_tab, analyze_tab, insights_tab, ask_tab = st.tabs([
            "📁 Dataset",
            "🔍 Data Quality",
            "🧹 Data Cleaning",
            "📊 Analysis",
            "🤖 AI Insights",
            "💬 Ask NEXUS"
        ])

        # ==================================================
        # DATASET TAB
        # ==================================================

        with dataset_tab:

            st.header("Dataset Overview")

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Total Rows", len(df))

            with col2:
                st.metric("Total Columns", len(df.columns))

            with col3:
                st.metric(
                    "Missing Values",
                    int(df.isnull().sum().sum())
                )

            st.divider()

            st.subheader("Dataset Preview")

            st.dataframe(
                df.head(100),
                width="stretch"
            )

            st.subheader("Column Information")

            column_info = pd.DataFrame({
                "Column": df.columns,
                "Data Type": df.dtypes.astype(str).values,
                "Missing Values": df.isnull().sum().values
            })

            st.dataframe(
                column_info,
                width="stretch"
            )

        # ==================================================
        # DATA QUALITY TAB
        # ==================================================

        with quality_tab:

            st.header("Data Quality Report")

            if st.button("Check Data Quality"):

                with st.spinner("Checking dataset quality..."):

                    response = call_api("quality")

                    if response is not None:

                        result = response.json()

                        col1, col2, col3 = st.columns(3)

                        with col1:
                            st.metric(
                                "Total Missing Values",
                                result.get("total_missing_values", 0)
                            )

                        with col2:
                            st.metric(
                                "Duplicate Rows",
                                result.get("duplicate_rows", 0)
                            )

                        with col3:
                            st.metric(
                                "Empty Rows",
                                result.get("completely_empty_rows", 0)
                            )

                        st.divider()

                        st.subheader("Quality Status")

                        status = result.get(
                            "quality_status",
                            "Unknown"
                        )

                        if status == "Good":
                            st.success(status)
                        else:
                            st.warning(status)

                        st.subheader("Missing Values by Column")

                        missing_data = result.get(
                            "missing_values_by_column",
                            {}
                        )

                        if missing_data:

                            missing_df = pd.DataFrame(
                                list(missing_data.items()),
                                columns=["Column", "Missing Values"]
                            )

                            st.dataframe(
                                missing_df,
                                width="stretch"
                            )

                            fig = px.bar(
                                missing_df,
                                x="Column",
                                y="Missing Values",
                                title="Missing Values Analysis",
                                color="Column"
                            )

                            fig.update_layout(template="plotly_dark")

                            st.plotly_chart(
                                fig,
                                width="stretch"
                            )

                        st.subheader("Column Data Types")

                        data_types = result.get(
                            "column_data_types",
                            {}
                        )

                        if data_types:
                            st.json(data_types)

        # ==================================================
        # DATA CLEANING TAB
        # ==================================================

        with cleaning_tab:

            st.header("Data Cleaning")

            st.write(
                "Remove duplicate rows, handle missing values "
                "and prepare your dataset for analysis."
            )

            if st.button("Clean My Dataset"):

                with st.spinner("Cleaning your dataset..."):

                    response = call_api("clean")

                    if response is not None:

                        result = response.json()

                        st.success("Dataset cleaning completed!")

                        col1, col2, col3 = st.columns(3)

                        with col1:
                            st.metric(
                                "Original Rows",
                                result.get("original_rows", 0)
                            )

                        with col2:
                            st.metric(
                                "Cleaned Rows",
                                result.get("cleaned_rows", 0)
                            )

                        with col3:
                            st.metric(
                                "Duplicates Removed",
                                result.get("duplicate_rows_removed", 0)
                            )

                        st.divider()

                        st.subheader("Cleaning Summary")

                        st.json(result)

                        cleaned_preview = result.get(
                            "cleaned_preview",
                            []
                        )

                        if cleaned_preview:

                            st.subheader("Cleaned Dataset Preview")

                            cleaned_df = pd.DataFrame(cleaned_preview)

                            st.dataframe(
                                cleaned_df,
                                width="stretch"
                            )

                        st.divider()

                        st.subheader("Download Cleaned Dataset")

                        download_response = call_api("clean/download")

                        if download_response is not None:

                            st.download_button(
                                label="⬇️ Download Cleaned CSV",
                                data=download_response.content,
                                file_name=(
                                    "cleaned_"
                                    + uploaded_file.name.rsplit(".", 1)[0]
                                    + ".csv"
                                ),
                                mime="text/csv"
                            )

        # ==================================================
        # ANALYSIS TAB
        # ==================================================


        with analyze_tab:

            st.header("📊 Universal Data Analytics")
            st.write("Explore numerical patterns, categories and business performance in your dataset.")

            if df is None or df.empty:
                st.info("Please upload a dataset in the Dataset tab to begin analysis.")
            else:
                numeric_cols = df.select_dtypes(include="number").columns.tolist()
                categorical_cols = df.select_dtypes(
                    include=["object", "category", "bool"]
                ).columns.tolist()

                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Total Records", f"{len(df):,}")
                c2.metric("Total Columns", len(df.columns))
                c3.metric("Numeric Columns", len(numeric_cols))
                c4.metric("Categorical Columns", len(categorical_cols))

                st.subheader("Dataset Preview")
                st.dataframe(df.head(10), use_container_width=True)

                if numeric_cols:
                    st.subheader("Numerical Statistics")
                    stats = df[numeric_cols].describe().T
                    st.dataframe(stats, use_container_width=True)

                    st.subheader("Numerical Distribution")
                    selected_numeric = st.selectbox(
                        "Choose a numerical column",
                        numeric_cols,
                        key="universal_numeric_chart"
                    )
                    fig = px.histogram(
                        df,
                        x=selected_numeric,
                        title=f"Distribution of {selected_numeric}",
                        marginal="box"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No numerical columns were found in this dataset.")

                if categorical_cols:
                    st.subheader("Categorical Analysis")
                    selected_category = st.selectbox(
                        "Choose a categorical column",
                        categorical_cols,
                        key="universal_category_chart"
                    )
                    category_counts = (
                        df[selected_category]
                        .fillna("Missing")
                        .astype(str)
                        .value_counts()
                        .head(15)
                        .rename_axis("Category")
                        .reset_index(name="Count")
                    )
                    fig = px.bar(
                        category_counts,
                        x="Category",
                        y="Count",
                        title=f"Top Categories in {selected_category}"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                    st.dataframe(category_counts, use_container_width=True)

                column_lookup = {str(col).strip().lower(): col for col in df.columns}
                product_col = column_lookup.get("product")
                quantity_col = column_lookup.get("quantity")
                price_col = column_lookup.get("price")

                if quantity_col and price_col:
                    st.subheader("Business Performance")
                    quantity = pd.to_numeric(df[quantity_col], errors="coerce")
                    price = pd.to_numeric(df[price_col], errors="coerce")
                    revenue = quantity * price

                    b1, b2, b3 = st.columns(3)
                    b1.metric("Total Revenue", f"{revenue.sum():,.2f}")
                    b2.metric("Total Units", f"{quantity.sum():,.0f}")
                    b3.metric("Average Price", f"{price.mean():,.2f}")

                    if product_col:
                        sales_data = pd.DataFrame({
                            "Product": df[product_col].fillna("Unknown").astype(str),
                            "Revenue": revenue
                        })
                        product_revenue = (
                            sales_data.groupby("Product", as_index=False)["Revenue"]
                            .sum()
                            .sort_values("Revenue", ascending=False)
                        )
                        st.plotly_chart(
                            px.bar(
                                product_revenue.head(10),
                                x="Product",
                                y="Revenue",
                                title="Revenue by Product"
                            ),
                            use_container_width=True
                        )
                else:
                    st.caption(
                        "Sales-specific metrics are shown when the dataset contains "
                        "Quantity and Price columns."
                    )



        with insights_tab:

            st.header("AI Business Insights")
            st.write("Interactive business intelligence with live filters.")

            if df is None or df.empty:
                st.info("Please upload a dataset in the Dataset tab.")
            else:
                if st.button("Generate Advanced Business Insights", type="primary"):
                    with st.spinner("NEXUS AI is analysing your business data..."):
                        response = call_api("insights")

                    if response is not None:
                        st.session_state["nexus_advanced_insights"] = response.json()

                result = st.session_state.get("nexus_advanced_insights")

                if result:
                    quality = result.get("data_quality", {})

                    columns = {str(c).strip().lower(): c for c in df.columns}

                    def find_column(names):
                        for name in names:
                            if name in columns:
                                return columns[name]
                        return None

                    date_col = find_column(["date", "order date", "transaction date"])
                    product_col = find_column(["product", "product name", "item"])
                    category_col = find_column(["category", "product category"])
                    region_col = find_column(["region", "location", "city"])
                    quantity_col = find_column(["quantity", "qty", "units"])
                    price_col = find_column(["price", "unit price", "selling price"])

                    st.divider()
                    st.subheader("Interactive Filters")

                    filtered = df.copy()
                    filter_cols = st.columns(4)

                    if date_col is not None:
                        dates = pd.to_datetime(filtered[date_col], errors="coerce")
                        valid = dates.dropna()

                        if not valid.empty:
                            with filter_cols[0]:
                                date_range = st.date_input(
                                    "Date range",
                                    value=(valid.min().date(), valid.max().date()),
                                    key="nexus_date_filter"
                                )

                            if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
                                first, last = date_range
                                filtered = filtered[
                                    dates.dt.date.between(first, last)
                                ]

                    filter_specs = [
                        ("Product", product_col, filter_cols[1], "nexus_product_filter"),
                        ("Category", category_col, filter_cols[2], "nexus_category_filter"),
                        ("Region", region_col, filter_cols[3], "nexus_region_filter")
                    ]

                    for label, column, container, key in filter_specs:
                        if column is not None:
                            options = sorted(
                                filtered[column].dropna().astype(str).unique().tolist()
                            )
                            with container:
                                selected = st.multiselect(
                                    label, options, default=options, key=key
                                )
                            filtered = filtered[
                                filtered[column].astype(str).isin(selected)
                            ]

                    st.caption(f"Showing {len(filtered)} of {len(df)} records")

                    if filtered.empty:
                        st.warning("No records match these filters.")
                    else:
                        revenue_product = {}
                        revenue_category = {}
                        revenue_region = {}
                        total_revenue = None
                        total_units = None

                        if quantity_col and price_col:
                            qty = pd.to_numeric(filtered[quantity_col], errors="coerce")
                            price = pd.to_numeric(filtered[price_col], errors="coerce")
                            filtered = filtered.copy()
                            filtered["_NEXUS_Revenue"] = qty * price

                            total_revenue = filtered["_NEXUS_Revenue"].sum()
                            total_units = qty.sum()

                            def grouped_revenue(column):
                                if column is None:
                                    return {}
                                return filtered.groupby(column)["_NEXUS_Revenue"].sum().sort_values(
                                    ascending=False
                                ).to_dict()

                            revenue_product = grouped_revenue(product_col)
                            revenue_category = grouped_revenue(category_col)
                            revenue_region = grouped_revenue(region_col)

                        top_product = next(iter(revenue_product), "N/A")
                        top_category = next(iter(revenue_category), "N/A")
                        top_region = next(iter(revenue_region), "N/A")

                        st.divider()
                        st.subheader("Filtered Dataset Overview")

                        c1, c2, c3, c4 = st.columns(4)
                        c1.metric("Records", len(filtered))
                        c2.metric("Columns", len(df.columns))
                        c3.metric("Missing Values", int(filtered.isna().sum().sum()))
                        c4.metric("Duplicate Rows", int(filtered.duplicated().sum()))

                        st.divider()
                        st.subheader("Filtered Business Performance")

                        c1, c2, c3 = st.columns(3)
                        c1.metric(
                            "Total Revenue",
                            f"₹{total_revenue:,.2f}" if total_revenue is not None else "N/A"
                        )
                        c2.metric(
                            "Units Sold",
                            f"{total_units:,.0f}" if total_units is not None else "N/A"
                        )
                        c3.metric("Top Product", top_product)

                        c1, c2 = st.columns(2)
                        c1.metric("Top Region", top_region)
                        c2.metric("Top Category", top_category)

                        st.divider()
                        st.subheader("Filtered Revenue Analysis")

                        chart_sections = [
                            ("Product-wise Revenue", revenue_product),
                            ("Category-wise Revenue", revenue_category),
                            ("Region-wise Revenue", revenue_region)
                        ]

                        for title, values in chart_sections:
                            if values:
                                chart_df = pd.DataFrame(
                                    list(values.items()), columns=["Name", "Revenue"]
                                )
                                chart_df["Label"] = chart_df["Revenue"].map(
                                    lambda x: f"₹{x:,.0f}"
                                )

                                figure = px.bar(
                                    chart_df, x="Name", y="Revenue",
                                    text="Label", title=title
                                )
                                figure.update_traces(textposition="outside")
                                figure.update_layout(
                                    xaxis_title="", yaxis_title="Revenue (₹)"
                                )
                                st.plotly_chart(figure, width="stretch")

                        if total_revenue is None:
                            st.info("Revenue analysis requires Quantity and Price columns.")

                        st.divider()
                        st.subheader("AI Business Insights")
                        st.caption("These insights refer to the complete uploaded dataset.")

                        for item in result.get("business_insights", []):
                            st.write(f"- {item}")

                        st.subheader("AI Recommendations")
                        for item in result.get("recommendations", []):
                            st.write(f"- {item}")

                        report = [
                            "NEXUS AI - FILTERED BUSINESS REPORT",
                            "=" * 45,
                            f"Filtered records: {len(filtered)}",
                            f"Total revenue: {total_revenue}",
                            f"Units sold: {total_units}",
                            f"Top product: {top_product}",
                            f"Top category: {top_category}",
                            f"Top region: {top_region}",
                            "",
                            "PRODUCT REVENUE"
                        ]

                        report.extend(
                            f"{name}: INR {value:,.2f}"
                            for name, value in revenue_product.items()
                        )
                        report.extend(["", "CATEGORY REVENUE"])
                        report.extend(
                            f"{name}: INR {value:,.2f}"
                            for name, value in revenue_category.items()
                        )
                        report.extend(["", "REGION REVENUE"])
                        report.extend(
                            f"{name}: INR {value:,.2f}"
                            for name, value in revenue_region.items()
                        )

                        report.extend(["", "AI RECOMMENDATIONS"])
                        report.extend(
                            f"- {item}" for item in result.get("recommendations", [])
                        )

                        st.download_button(
                            "Download Filtered Business Report",
                            data="\n".join(report),
                            file_name="nexus_ai_filtered_business_report.txt",
                            mime="text/plain"
                        )

                else:
                    st.info("Click Generate Advanced Business Insights to begin.")
# NEW: ASK NEXUS CHAT TAB
        # ==================================================

        with ask_tab:

            st.header("💬 Ask NEXUS")

            st.write(
                "Ask questions about your uploaded dataset "
                "using normal English."
            )

            st.info(
                "NEXUS AI analyses your uploaded dataset "
                "and provides answers to supported questions."
            )

            ai_status = get_ai_status()
            if ai_status.get("enabled"):
                st.success(
                    f"Hybrid AI enabled · {ai_status.get('provider')} · "
                    f"{ai_status.get('model')} · Python verifies calculations"
                )
            else:
                st.info(
                    "Python analytics is active. Add an OpenAI API key in "
                    "backend/.env to enable AI question understanding and explanations."
                )

            # EXAMPLE QUESTIONS

            st.subheader("💡 Try asking")

            examples = [
                "Which region generated the highest revenue?",
                "Which product generated the highest revenue?",
                "Which product sold the most units?",
                "How many units were sold?",
                "What is the total revenue?",
                "Give me a summary of this dataset."
            ]

            example_cols = st.columns(2)

            for index, example in enumerate(examples):

                with example_cols[index % 2]:

                    st.caption("• " + example)

            st.divider()

            # CLEAR CHAT

            col1, col2 = st.columns([5, 1])

            with col2:

                if st.button(
                    "🗑️ Clear Chat",
                    key="clear_nexus_chat"
                ):

                    st.session_state.ask_history = []
                    st.rerun()

            # DISPLAY CHAT HISTORY

            for chat in st.session_state.ask_history:

                with st.chat_message("user"):
                    st.write(chat["question"])

                with st.chat_message("assistant"):
                    st.write(chat["answer"])
                    if chat.get("ai_explanation"):
                        st.caption("AI explanation")
                        st.write(chat["ai_explanation"])
                    if chat.get("engine"):
                        st.caption(f"Analysis engine: {chat['engine']}")

            # QUESTION INPUT

            with st.form(
                "ask_nexus_form",
                clear_on_submit=True
            ):

                question = st.text_input(
                    "Ask your question",
                    placeholder="Example: Which region generated the highest revenue?"
                )

                submit_question = st.form_submit_button(
                    "🚀 Ask NEXUS",
                    width="stretch"
                )

            if submit_question:

                if not question.strip():

                    st.warning("Please enter a question first.")

                else:

                    with st.spinner(
                        "NEXUS AI is analyzing your question..."
                    ):

                        result = ask_nexus(question.strip())

                    if result is not None:

                        answer = result.get(
                            "answer",
                            "NEXUS could not generate an answer."
                        )

                        st.session_state.ask_history.append({
                            "question": question.strip(),
                            "answer": answer,
                            "ai_explanation": result.get("ai_explanation"),
                            "engine": result.get("engine", "python")
                        })

                        st.rerun()

            st.divider()

            st.caption(
                "NEXUS AI | Ask questions. Discover insights. "
                "Make better decisions."
            )

