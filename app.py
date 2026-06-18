from flask import Flask, render_template, request, send_file
import pandas as pd
import os
import plotly.express as px

app = Flask(__name__)

# Upload Folder
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# Home Page
@app.route('/')
def home():
    return render_template("index.html")


# Upload Route
@app.route('/upload', methods=['POST'])
def upload():

    file = request.files['file']

    if file.filename == '':
        return "No file selected"

    # Save File
    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        file.filename
    )

    file.save(filepath)

    # Read Dataset
    try:

        if file.filename.lower().endswith('.csv'):

            encodings = [
                "utf-8",
                "latin1",
                "cp1252",
                "ISO-8859-1"
            ]

            df = None

            for enc in encodings:
                try:
                    df = pd.read_csv(
                        filepath,
                        encoding=enc
                    )
                    break
                except:
                    continue

            if df is None:
                return "Unable to read CSV file"

        else:
            df = pd.read_excel(filepath)

    except Exception as e:
        return f"Error Reading File: {e}"
    # =========================
    # AUTO DATA CLEANING
    # =========================

    clean_df = df.copy()

    # Remove Duplicates
    clean_df = clean_df.drop_duplicates()

    # Fill Missing Values

    for col in clean_df.columns:

        if clean_df[col].dtype == "object":

            clean_df[col] = clean_df[col].fillna(
                "Unknown"
        )

    else:

        clean_df[col] = clean_df[col].fillna(
            clean_df[col].median()
        )

    # Save Clean Dataset

    clean_file_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        "cleaned_dataset.csv"
    )

    clean_df.to_csv(
        clean_file_path,
        index=False
    )

    # =========================
    # DATASET INFO
    # =========================

    rows = df.shape[0]
    cols = df.shape[1]

    missing_values = int(
        df.isnull().sum().sum()
    )

    duplicate_rows = int(
        df.duplicated().sum()
    )

    numeric_cols = len(
        df.select_dtypes(include='number').columns
    )

    text_cols = len(
        df.select_dtypes(include='object').columns
    )

    # =========================
    # HEALTH SCORE
    # =========================

    health_score = 100

    if rows > 0 and cols > 0:

        health_score -= min(
            (missing_values / (rows * cols)) * 100,
            50
        )

        health_score -= min(
            (duplicate_rows / rows) * 100,
            20
        )

    health_score = round(
        max(health_score, 0),
        2
    )

    # =========================
    # KPI DETECTION
    # =========================

    total_revenue = 0
    avg_revenue = 0
    max_revenue = 0
    total_quantity = 0

    for col in df.columns:

        col_lower = str(col).lower()

        if (
            "amount" in col_lower or
            "revenue" in col_lower or
            "sales" in col_lower
        ):

            try:
                total_revenue = round(
                    df[col].sum(),
                    2
                )

                avg_revenue = round(
                    df[col].mean(),
                    2
                )

                max_revenue = round(
                    df[col].max(),
                    2
                )

            except:
                pass

        if "quantity" in col_lower:

            try:
                total_quantity = int(
                    df[col].sum()
                )
            except:
                pass

    # =========================
    # AI INSIGHTS
    # =========================

    insights = []

    insights.append(
        f"Dataset contains {rows} rows and {cols} columns."
    )

    if missing_values == 0:
        insights.append(
            "No missing values found."
        )
    else:
        insights.append(
            f"{missing_values} missing values detected."
        )

    if duplicate_rows == 0:
        insights.append(
            "No duplicate rows found."
        )
    else:
        insights.append(
            f"{duplicate_rows} duplicate rows detected."
        )

    if health_score >= 90:
        insights.append(
            "Dataset quality is excellent."
        )
    elif health_score >= 70:
        insights.append(
            "Dataset quality is good."
        )
    else:
        insights.append(
            "Dataset needs cleaning before analysis."
        )

    if total_revenue > 0:
        insights.append(
            f"Total Revenue detected: ₹{total_revenue}"
        )

    if total_quantity > 0:
        insights.append(
            f"Total Quantity Sold: {total_quantity}"
        )

    # =========================
    # MULTIPLE CHARTS
    # =========================

    scatter_chart = ""
    bar_chart = ""
    pie_chart = ""
    heatmap_chart = ""

    try:

        numeric_columns = list(
            df.select_dtypes(
                include='number'
            ).columns
        )

        text_columns = list(
            df.select_dtypes(
                include='object'
            ).columns
        )

        # ---------------------
        # Scatter Plot
        # ---------------------

        if len(numeric_columns) >= 2:

            fig_scatter = px.scatter(
                df,
                    x=numeric_columns[0],
                    y=numeric_columns[1],
                    title=f"{numeric_columns[0]} vs {numeric_columns[1]}"
            )

            scatter_chart = fig_scatter.to_html(
                full_html=False
            )

        # ---------------------
        # Bar Chart
        # ---------------------

        if len(text_columns) >= 1 and len(numeric_columns) >= 1:

            category_col = text_columns[0]
            value_col = numeric_columns[0]

            bar_data = (
                df.groupby(category_col)[value_col]
                    .sum()
                    .reset_index()
                    .head(10)
            )

            fig_bar = px.bar(
                bar_data,
                x=category_col,
                y=value_col,
                title=f"{value_col} by {category_col}"
            )

            bar_chart = fig_bar.to_html(
                full_html=False
         )

        # ---------------------
        # Pie Chart
        # ---------------------

        if len(text_columns) >= 1 and len(numeric_columns) >= 1:

            pie_data = (
                df.groupby(category_col)[value_col]
                .sum()
                .reset_index()
                .head(6)
            )

            fig_pie = px.pie(
                pie_data,
                names=category_col,
                values=value_col,
                title=f"{value_col} Distribution"
            )

            pie_chart = fig_pie.to_html(
                full_html=False
            )

         # ---------------------
         # Heatmap
         # ---------------------

            if len(numeric_columns) >= 2:

             corr_matrix = df[
                numeric_columns
            ].corr()

            fig_heatmap = px.imshow(
                corr_matrix,
                text_auto=True,
                title="Correlation Heatmap"
           )

            heatmap_chart = fig_heatmap.to_html(
                full_html=False
            )

    except Exception as e:
        print(e)
    # =========================
    # DATASET PREVIEW
    # =========================

    table = df.head(10).to_html(
        classes="table table-striped table-hover",
        index=False
    )

    return render_template(
        "dashboard.html",

        rows=rows,
        cols=cols,

        missing_values=missing_values,
        duplicate_rows=duplicate_rows,

        numeric_cols=numeric_cols,
        text_cols=text_cols,

        health_score=health_score,

        total_revenue=total_revenue,
        avg_revenue=avg_revenue,
        max_revenue=max_revenue,
        total_quantity=total_quantity,

        insights=insights,

        scatter_chart=scatter_chart,
        bar_chart=bar_chart,
        pie_chart=pie_chart,
        heatmap_chart=heatmap_chart,
        clean_file=True,

        table=table
    )
@app.route('/download-cleaned')
def download_cleaned():

    return send_file(
        "uploads/cleaned_dataset.csv",
        as_attachment=True
    )


if __name__ == "__main__":
    app.run(debug=True) 