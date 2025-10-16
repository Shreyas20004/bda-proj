"""
Streamlit Data Analysis & Dashboard Generator (Updated)
- Upload any CSV/Excel dataset
- Performs basic EDA (head, dtypes, missing values, summary stats)
- Shows interactive Plotly graphs (histograms, boxplots, correlation heatmap, top categories)
- Generates a multi-page PDF report of static Matplotlib figures for download
- Lets user select datetime and numeric columns for PDF report generation

Dependencies:
pip install streamlit pandas plotly matplotlib pillow python-dateutil openpyxl

Run:
streamlit run streamlit_data_dashboard.py
"""

import io
from datetime import datetime

import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

st.set_page_config(page_title="Auto Data Analysis & Dashboard", layout="wide")

# ---- Helpers ----

def read_uploaded_file(uploaded_file):
    try:
        return pd.read_csv(uploaded_file)
    except Exception:
        try:
            uploaded_file.seek(0)
            return pd.read_excel(uploaded_file)
        except Exception as e:
            st.error(f"Couldn't read file: {e}")
            return None


def summarize_df(df):
    desc = df.describe(include='all').T
    missing = df.isnull().sum()
    types = df.dtypes
    summary = pd.concat([types, missing, desc[['count','mean','std','min','25%','50%','75%','max']].fillna('')], axis=1)
    summary.columns = ["dtype", "missing", "count","mean","std","min","25%","50%","75%","max"]
    return summary


def create_matplotlib_plots_for_pdf(df, numeric_cols, category_cols, datetime_cols, dt_override=None, num_override=None):
    figs = []

    # 1) Histogram for numeric columns
    if len(numeric_cols):
        cols = numeric_cols[:8]
        n = len(cols)
        rows = (n + 1) // 2
        fig, axes = plt.subplots(rows, 2, figsize=(8.5, 11))
        axes = axes.flatten()
        for i, c in enumerate(cols):
            axes[i].hist(df[c].dropna(), bins=30)
            axes[i].set_title(f"Histogram: {c}")
        for j in range(i + 1, len(axes)):
            axes[j].axis('off')
        plt.tight_layout()
        figs.append(fig)

    # 2) Boxplots for numeric columns
    if len(numeric_cols):
        fig, ax = plt.subplots(figsize=(8.5, 6))
        df[numeric_cols[:6]].boxplot(ax=ax)
        ax.set_title('Boxplots (first 6 numeric cols)')
        plt.tight_layout()
        figs.append(fig)

    # 3) Correlation heatmap
    if len(numeric_cols) > 1:
        corr = df[numeric_cols].corr()
        fig, ax = plt.subplots(figsize=(8.5, 6))
        im = ax.imshow(corr, interpolation='nearest', aspect='auto')
        ax.set_xticks(range(len(corr.columns)))
        ax.set_xticklabels(corr.columns, rotation=45, ha='right')
        ax.set_yticks(range(len(corr.index)))
        ax.set_yticklabels(corr.index)
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        ax.set_title('Correlation matrix')
        plt.tight_layout()
        figs.append(fig)

    # 4) Top categories barplots
    if len(category_cols):
        col = category_cols[0]
        top = df[col].value_counts().nlargest(10)
        fig, ax = plt.subplots(figsize=(8.5, 6))
        ax.barh(top.index.astype(str)[::-1], top.values[::-1])
        ax.set_title(f'Top values for {col}')
        plt.tight_layout()
        figs.append(fig)

    # 5) Time-series aggregate if datetime
    dt = dt_override or (datetime_cols[0] if datetime_cols else None)
    num = num_override or (numeric_cols[0] if numeric_cols else None)

    if dt and num and dt in df.columns and num in df.columns:
        tmp = df.dropna(subset=[dt, num]).copy()
        tmp[dt] = pd.to_datetime(tmp[dt], errors='coerce')
        if tmp[dt].notna().any():
            agg = tmp.set_index(dt).resample('M')[num].sum()
            fig, ax = plt.subplots(figsize=(8.5, 6))
            ax.plot(agg.index, agg.values, marker='o')
            ax.set_title(f'Monthly {num} (by {dt})')
            plt.tight_layout()
            figs.append(fig)

    return figs

# ---- UI ----
st.title('Auto Data Analysis & Dashboard Generator')
st.caption('Upload a CSV or Excel file and get instant EDA, interactive charts, and a downloadable PDF report.')

uploaded_file = st.file_uploader('Upload CSV / Excel', type=['csv', 'xls', 'xlsx'])

if uploaded_file is not None:
    df = read_uploaded_file(uploaded_file)
    if df is None:
        st.stop()

    df.columns = df.columns.str.strip()

    st.sidebar.header('Preview & Options')
    sample_n = st.sidebar.slider('Rows to preview', 5, 100, 10)
    show_head = st.sidebar.checkbox('Show head', True)
    show_tail = st.sidebar.checkbox('Show tail', False)

    st.header('Data Snapshot')
    if show_head:
        st.subheader('Head')
        st.dataframe(df.head(sample_n))
    if show_tail:
        st.subheader('Tail')
        st.dataframe(df.tail(sample_n))

    st.subheader('Columns / Types / Missing')
    summary = summarize_df(df)
    st.dataframe(summary)

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    datetime_cols = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]

    if not datetime_cols:
        for c in df.columns:
            try:
                parsed = pd.to_datetime(df[c], errors='coerce')
                if parsed.notna().sum() > len(df) * 0.3:
                    datetime_cols.append(c)
            except Exception:
                pass

    category_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()

    st.write(f"Numeric cols: {numeric_cols}")
    st.write(f"Datetime cols detected: {datetime_cols}")
    st.write(f"Categorical cols: {category_cols}")

    st.header('Interactive Charts')
    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader('Distribution / Scatter / Box')
        selected_num = st.selectbox('Numeric column for distribution', [None] + numeric_cols)
        if selected_num:
            st.plotly_chart(px.histogram(df, x=selected_num, nbins=30, title=f'Histogram of {selected_num}'), use_container_width=True)
            st.plotly_chart(px.box(df, y=selected_num, title=f'Boxplot of {selected_num}'), use_container_width=True)

        if len(numeric_cols) >= 2:
            xcol = st.selectbox('X (scatter)', [None] + numeric_cols, index=0)
            ycol = st.selectbox('Y (scatter)', [None] + numeric_cols, index=1)
            if xcol and ycol:
                st.plotly_chart(px.scatter(df, x=xcol, y=ycol, trendline='ols', title=f'{ycol} vs {xcol}'), use_container_width=True)

    with col2:
        st.subheader('Categorical / Time')
        if category_cols:
            cat = st.selectbox('Categorical column', [None] + category_cols)
            if cat:
                topk = df[cat].value_counts().nlargest(10)
                st.plotly_chart(px.bar(topk, x=topk.index, y=topk.values, labels={'x':'value','y':'count'}, title=f'Top values in {cat}'), use_container_width=True)

        if datetime_cols and numeric_cols:
            dt_col = st.selectbox('Datetime column', [None] + datetime_cols)
            num_col = st.selectbox('Numeric to aggregate', [None] + numeric_cols)
            if dt_col and num_col:
                tmp = df.copy()
                tmp[dt_col] = pd.to_datetime(tmp[dt_col], errors='coerce')
                tmp = tmp.dropna(subset=[dt_col, num_col])
                agg = tmp.set_index(dt_col).resample('M')[num_col].sum().reset_index()
                st.plotly_chart(px.line(agg, x=dt_col, y=num_col, title=f'Monthly {num_col}'), use_container_width=True)

    if len(numeric_cols) > 1:
        st.subheader('Correlation Heatmap')
        corr = df[numeric_cols].corr()
        fig = px.imshow(corr, text_auto=True, title='Correlation matrix')
        st.plotly_chart(fig, use_container_width=True)

    st.header('Export & Reporting')
    with st.expander('Download Data & Summary'):
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button('Download CSV', data=csv, file_name='data.csv', mime='text/csv')

        summary_csv = summary.to_csv().encode('utf-8')
        st.download_button('Download Summary (CSV)', data=summary_csv, file_name='data_summary.csv', mime='text/csv')

    st.subheader('Generate PDF Report')
    selected_dt = st.selectbox('Datetime column for PDF report', [None] + datetime_cols)
    selected_num = st.selectbox('Numeric column for PDF report', [None] + numeric_cols)
    pdf_button = st.button('Create PDF report')

    if pdf_button:
        with st.spinner('Generating PDF...'):
            figs = create_matplotlib_plots_for_pdf(df, numeric_cols, category_cols, datetime_cols, dt_override=selected_dt, num_override=selected_num)
            if not figs:
                st.error('Not enough columns to create visual report.')
            else:
                buffer = io.BytesIO()
                with PdfPages(buffer) as pdf:
                    fig_cover = plt.figure(figsize=(8.5, 11))
                    fig_cover.text(0.5, 0.6, 'Automated Data Analysis Report', ha='center', fontsize=20)
                    fig_cover.text(0.5, 0.5, f'Generated: {datetime.utcnow().isoformat()}Z', ha='center')
                    pdf.savefig(fig_cover)
                    plt.close(fig_cover)

                    for f in figs:
                        pdf.savefig(f)
                        plt.close(f)
                buffer.seek(0)
                st.download_button('Download PDF report', data=buffer, file_name='data_report.pdf', mime='application/pdf')

    st.markdown('---')
    st.caption('Built with Streamlit • pandas • plotly • matplotlib')

else:
    st.info('Upload a CSV/XLSX file to start. For an example sales dataset see Keith Galli\'s Pandas Data Science Tasks repository.')
