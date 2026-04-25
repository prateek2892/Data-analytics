import streamlit as st
import pandas as pd
import plotly.express as px
import json

st.set_page_config(page_title="Procurement AI Dashboard", layout="wide")

# ---------------- LOAD CONFIG ----------------
with open("config.json", "r") as f:
    config = json.load(f)

enabled_metrics = config["enabled_metrics"]

st.title("📊 Procurement AI Dashboard")

# ---------------- FILE UPLOAD ----------------
uploaded_file = st.file_uploader("Upload Excel File", type=["xlsx"])

if uploaded_file:
    df = pd.read_excel(uploaded_file)

    # ---------------- DATA CLEANING ----------------
    df["PR Date"] = pd.to_datetime(df["PR Date"])
    df["PO approval Date"] = pd.to_datetime(df["PO approval Date"])

    df["Month"] = df["PR Date"].dt.to_period("M").astype(str)
    df["Quarter"] = df["PR Date"].dt.to_period("Q").astype(str)
    df["Year"] = df["PR Date"].dt.year

    # ---------------- METRICS ----------------
    total_spend = df["Final Price INR"].sum()
    sla_breach = df["SLA Breach"].sum()
    sla_percent = (sla_breach / len(df)) * 100
    distinct_vendors = df["Supplier Name"].nunique()

    # Maverick Spend (>20% increase)
    df_sorted = df.sort_values(by=["Material Code", "PR Date"])
    df_sorted["Price Change"] = df_sorted.groupby("Material Code")["Price per unit"].pct_change()
    maverick = df_sorted[df_sorted["Price Change"] > 0.2]

    # ---------------- SIDEBAR ----------------
    metric = st.sidebar.selectbox("Select Metric", enabled_metrics)

    # ---------------- KPI CARDS ----------------
    col1, col2, col3 = st.columns(3)

    col1.metric("Total Spend (INR)", f"{total_spend:,.0f}")
    col2.metric("SLA Breach %", f"{sla_percent:.2f}%")
    col3.metric("Distinct Vendors", distinct_vendors)

    st.divider()

    # ---------------- VISUALS ----------------
    if metric == "Category Spend":
        fig = px.bar(df, x="Main Category", y="Final Price INR", color="Main Category")
        st.plotly_chart(fig, use_container_width=True)

    elif metric == "Supplier Spend":
        fig = px.bar(df, x="Supplier Name", y="Final Price INR")
        st.plotly_chart(fig, use_container_width=True)

    elif metric == "Monthly Spend":
        monthly = df.groupby("Month")["Final Price INR"].sum().reset_index()
        fig = px.line(monthly, x="Month", y="Final Price INR")
        st.plotly_chart(fig, use_container_width=True)

    elif metric == "Plant Spend":
        fig = px.bar(df, x="Plant Name", y="Final Price INR")
        st.plotly_chart(fig, use_container_width=True)

    elif metric == "CAP/OP/IM/SRVS":
        fig = px.pie(df, names="CAP/OP/IM/SRVS", values="Final Price INR")
        st.plotly_chart(fig)

    elif metric == "Maverick Spend":
        st.subheader("⚠️ Maverick Spend (>20% Increase)")
        st.dataframe(maverick)

    elif metric == "SLA Breach %":
        fig = px.pie(df, names="SLA Breach")
        st.plotly_chart(fig)

    elif metric == "Total Spend":
        st.subheader(f"Total Spend: ₹{total_spend:,.0f}")

# ---------------- ADMIN PANEL ----------------
st.sidebar.subheader("⚙️ Admin Panel")

new_metric = st.sidebar.text_input("Add New Metric")

if st.sidebar.button("Add Metric"):
    if new_metric:
        enabled_metrics.append(new_metric)
        config["enabled_metrics"] = enabled_metrics
        with open("config.json", "w") as f:
            json.dump(config, f, indent=4)
        st.sidebar.success("Metric Added!")