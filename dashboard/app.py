"""
Dashboard: Egypt vs US stocks (2016 to today).
Run from the project root:   streamlit run dashboard/app.py
Every number in the metrics and tables is read from results/ (made by python run_all.py).
data/clean/analysis_ready.csv is used only to draw the daily growth and drawdown lines.
"""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="EGP Lens: Egypt vs US Stocks", layout="wide")
BASE = Path(__file__).resolve().parents[1]
RES = BASE / "results"
COLORS = {"Egypt": "#C8102E", "USA": "#1F4E79"}
PCT = ["Total_Return", "CAGR", "Ann_Vol", "Max_Drawdown"]


@st.cache_data
def read(name, mtime):
    return pd.read_csv(RES / name)


def res(name):
    p = RES / name
    if not p.exists():
        st.error(f"results/{name} is missing. Run: python run_all.py")
        st.stop()
    return read(name, p.stat().st_mtime)


@st.cache_data
def daily(mtime):
    """Equal-weight daily portfolio returns, same formulas as src/03_analysis.py (charts only)."""
    d = pd.read_csv(BASE / "data" / "clean" / "analysis_ready.csv", parse_dates=["Date"])
    d = d.sort_values(["Ticker", "Date"]).reset_index(drop=True)
    fx = d["USD_EGP"] / d.groupby("Ticker")["USD_EGP"].shift()
    d["Daily_Return_EGP"] = d["Daily_Return"].where(d["Currency"] == "EGP", (1 + d["Daily_Return"]) * fx - 1)
    d["Float_Day"] = (fx - 1).abs() > 0.30
    return d[["Date", "Ticker", "Country", "Period", "Float_Day", "Daily_Return_USD", "Daily_Return_EGP"]]


def pct(frame, cols):
    """Format fraction columns as percentages for display."""
    out = frame.copy()
    for c in cols:
        out[c] = out[c].map(lambda v: "n/a" if pd.isna(v) else f"{v:.1%}")
    return out


def table(frame):
    st.dataframe(frame, hide_index=True)


kpi_base = res("kpi_by_country_period.csv")
st.sidebar.header("View")
lens = st.sidebar.radio("Currency view", ["USD", "EGP"],
                        help="USD = fair comparison. EGP = the Egyptian investor's view.")
period = st.sidebar.selectbox("Period", list(kpi_base["Period"].unique()))
no_float = st.sidebar.checkbox("Remove the 2 float days (what-if)",
                               help="2016-11-04 and 2024-03-07. An upper bound for Egypt in USD, not reality.")
suffix = "_excl_float" if no_float else ""

st.title("EGP Lens: Egypt vs US Stocks")
st.caption(f"{lens} view | {period} | equal-weight portfolios | numbers from results/")

tabs = st.tabs(["Overview", "FX effect", "Real returns", "Yearly and sectors",
                "Risk and diversification", "Stocks"])

with tabs[0]:
    kpi = res(f"kpi_by_country_period{suffix}.csv")
    sel = kpi[(kpi["Lens"] == lens) & (kpi["Period"] == period)]
    for _, r in sel.iterrows():
        st.subheader(r["Country"])
        boxes = st.columns(5)
        for box, (label, col) in zip(boxes, [("Total return", "Total_Return"), ("CAGR", "CAGR"),
                                             ("Volatility", "Ann_Vol"), ("Return/Risk", "Return_Risk"),
                                             ("Max drawdown", "Max_Drawdown")]):
            v = r[col]
            box.metric(label, "n/a" if pd.isna(v) else f"{v:.2f}" if col == "Return_Risk" else f"{v:.1%}")

    p = BASE / "data" / "clean" / "analysis_ready.csv"
    if p.exists():
        d = daily(p.stat().st_mtime)
        col = f"Daily_Return_{lens}"
        if no_float:
            d = d.assign(**{col: d[col].mask(d["Float_Day"])})
        curves = {}
        for c in COLORS:
            r = d[d["Country"] == c].pivot(index="Date", columns="Ticker", values=col).mean(axis=1).dropna()
            if period != "ALL":
                days = d.drop_duplicates("Date").set_index("Date")["Period"]
                r = r[days.reindex(r.index).values == period]
            curves[c] = (1 + r).cumprod() * 100
        curves = pd.DataFrame(curves)
        drawdown = (curves / curves.cummax().clip(lower=100) - 1) * 100
        for data, title, axis in [(curves, f"Growth of 100 invested ({lens})", "Value of 100"),
                                  (drawdown, "Drawdown from the previous peak", "%")]:
            fig = px.line(data, color_discrete_map=COLORS, title=title)
            fig.update_layout(yaxis_title=axis, xaxis_title="", legend_title="")
            st.plotly_chart(fig)
    else:
        st.info("Charts need data/clean/analysis_ready.csv. Run: python run_all.py")

with tabs[1]:
    st.caption("Egyptian stocks in pounds and in dollars. Float days are included.")
    fxd = res("fx_decomposition_egypt.csv")
    sel = fxd[fxd["Period"] == period]
    port = sel[sel["Item"].str.startswith("EG portfolio")].iloc[0]
    a, b, c = st.columns(3)
    a.metric("Return in EGP", f"{port['Local_Return_EGP']:.1%}")
    b.metric("Return in USD", f"{port['USD_Return']:.1%}")
    c.metric("EGP depreciation effect", f"{port['EGP_Depreciation']:.1%}")
    table(pct(sel.drop(columns="Period"), ["Local_Return_EGP", "USD_Return", "EGP_Depreciation"]))

with tabs[2]:
    st.caption("EGP view, full calendar years, float days included. Sidebar filters do not apply here.")
    s = res("real_returns_summary.csv")
    cols = ["Nominal_Annualized", "Real_Annualized", "TBill_Annualized", "Annualized_Excess_over_TBill"]
    table(pct(s[["Portfolio", "First_Year", "Last_Year", *[c for c in cols if c in s]]],
              [c for c in cols if c in s]))
    y = res("real_returns_by_year.csv")
    fig = px.bar(y.assign(Real=y["Real_EGP"] * 100), x="Year", y="Real", color="Portfolio", barmode="group",
                 color_discrete_map=COLORS, title="Return after Egyptian inflation, %")
    st.plotly_chart(fig)

with tabs[3]:
    st.caption("All periods, float days included. The first and last years can be partial.")
    y = res("returns_by_year.csv")
    y = y[y["Lens"] == lens]
    fig = px.bar(y.assign(Return=y["Return"] * 100), x="Year", y="Return", color="Country", barmode="group",
                 color_discrete_map=COLORS, title=f"Calendar-year return in {lens}, %")
    st.plotly_chart(fig)
    sp = res("sector_pairs.csv")
    cols = [f"EG_CAGR_{lens}", f"US_CAGR_{lens}"]
    st.subheader(f"CAGR by sector in {lens} (one company per country)")
    table(pct(sp[["Sector", "EG_Ticker", "US_Ticker", *cols]], cols))

with tabs[4]:
    st.caption("Monthly data, all periods. The float-day checkbox changes the portfolio table.")
    div = res(f"diversification{suffix}.csv")
    div = div[div["Lens"] == lens].drop(columns="Lens")
    table(pct(div, PCT).round({"Return_Risk": 2}))
    cs = res("correlation_summary.csv")
    row = cs[cs["Period"] == period]
    if not row.empty and pd.notna(row["Cross_Egypt_USA"].iloc[0]):
        st.metric("Average correlation, Egyptian vs US stock (USD)", f"{row['Cross_Egypt_USA'].iloc[0]:.2f}")
    else:
        st.info("Not enough months in this period for a correlation.")
    corr = res("corr_matrix_monthly_usd.csv").set_index("Ticker")
    st.plotly_chart(px.imshow(corr, zmin=-1, zmax=1, color_continuous_scale="BrBG",
                              title="Correlation of monthly USD returns, all periods"))
    boot = res("bootstrap_return_difference.csv")
    st.subheader("Egypt minus USA, average return gap (95% bootstrap interval)")
    cols = ["Mean_Diff_Annualized", "CI95_Low", "CI95_High"]
    table(pct(boot[boot["Lens"] == lens][["Lens", *cols, "CI_Includes_Zero"]], cols))

with tabs[5]:
    st.caption("All periods, float days included.")
    k = res("kpi_by_stock.csv")
    cols = ["CAGR_Local", "CAGR_USD", "CAGR_EGP", "Vol_USD", "MaxDD_USD"]
    table(pct(k[["Ticker", "Company", "Country", "Sector", *cols, "RR_USD"]], cols).round({"RR_USD": 2}))

st.divider()
st.caption("Limits: 16 surviving stocks, one per sector; no fees or taxes. Return/Risk uses a risk-free rate of 0. "
           "Historical analysis, not investment advice.")