"""
Dashboard: Egypt vs US stocks (2016 to today).
Run from the project root:   streamlit run dashboard/app.py
It only needs data/clean/analysis_ready.csv (made by python run_all.py).
Every number is calculated here from that file, with the same formulas as src/03_analysis.py.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Egypt vs US Stocks", layout="wide")
BASE = Path(__file__).resolve().parents[1]
COLORS = {"Egypt": "#C8102E", "USA": "#1F4E79"}     # same colours as the EDA notebook
TD = 252                                             # trading days in a year


# ------------------------------------------------------------------ data
@st.cache_data
def load():
    d = pd.read_csv(BASE / "data" / "clean" / "analysis_ready.csv", parse_dates=["Date"])
    d = d.sort_values(["Ticker", "Date"]).reset_index(drop=True)
    fx = d.groupby("Ticker")["USD_EGP"].pct_change()
    # US stock return in EGP = (1 + USD return) x change in USD/EGP - 1 (same formula as 03_analysis.py)
    d["Daily_Return_EGP"] = np.where(d["Currency"] == "EGP", d["Daily_Return"],
                                     (1 + d["Daily_Return"]) * (1 + fx) - 1)
    d["Float_Day"] = fx.abs() > 0.30      # the two days USD/EGP jumped (Nov 2016 and Mar 2024)
    return d


def pulled_at():
    p = BASE / "data" / "raw" / "download_log.csv"
    return str(pd.read_csv(p)["pulled_at"].iloc[0]) if p.exists() else "unknown"


# ------------------------------------------------------------------ calculations
def stats(r, ppy=TD):
    """Total return, CAGR, volatility, return/risk (risk-free = 0) and max drawdown of a return series."""
    r = r.dropna()
    if len(r) < 10:
        return None
    growth = (1 + r).cumprod().values
    total = growth[-1] - 1
    years = (r.index[-1] - r.index[0]).days / 365.25 if ppy == TD else len(r) / ppy
    vol = r.std() * ppy ** 0.5
    curve = np.r_[1.0, growth]
    return {"Total return": total,
            "CAGR": (1 + total) ** (1 / years) - 1 if years > 0.25 and total > -1 else np.nan,
            "Volatility": vol,
            "Return/Risk": r.mean() * ppy / vol if vol > 0 else np.nan,
            "Max drawdown": (curve / np.maximum.accumulate(curve) - 1).min()}


def fmt(name, v):
    return "n/a" if pd.isna(v) else (f"{v:.2f}" if name == "Return/Risk" else f"{v:.1%}")


def port(frame):
    """Equal-weight daily return of the stocks in `frame`."""
    return frame.pivot(index="Date", columns="Ticker", values=col).mean(axis=1).dropna()


def monthly(x):
    """Daily returns -> compounded monthly returns (an empty month stays NaN)."""
    per = x.index.to_period("M")
    return ((1 + x).groupby(per).prod() - 1).where(x.groupby(per).count() > 0)


def growth_curve(r):
    return (1 + r).cumprod() * 100


# ------------------------------------------------------------------ sidebar filters
d = load()
sectors = sorted(d["Sector"].unique())
periods = sorted(d["Period"].dropna().unique())
st.sidebar.header("Filters")
country = st.sidebar.multiselect("Country", list(COLORS), default=list(COLORS))
sector = st.sidebar.multiselect("Sector", sectors, default=sectors)
period = st.sidebar.multiselect("Period", periods, default=periods,
                                help="Economic periods. The first one has only 10 months, read it with care.")
lens = st.sidebar.radio("Currency view", ["USD", "EGP"],
                        help="USD = fair comparison between markets. EGP = the Egyptian investor's own view "
                             "(US stocks are converted with the USD/EGP rate).")
no_float = st.sidebar.checkbox("Remove the 2 float days (what-if)",
                               help="Removes the days USD/EGP jumped more than 30% (2016-11-04, 2024-03-07). "
                                    "A what-if, not reality: it is an upper bound for Egypt in USD.")

col = "Daily_Return_USD" if lens == "USD" else "Daily_Return_EGP"
f = d[d["Country"].isin(country) & d["Sector"].isin(sector) & d["Period"].isin(period)].copy()
if no_float:
    f.loc[f["Float_Day"], col] = np.nan

st.title("Egypt vs US Stocks, 2016 to today")
if f.empty:
    st.warning("No data for this selection. Choose at least one country, sector and period.")
    st.stop()
ports = {c: port(f[f["Country"] == c]) for c in country}
ports = {c: r for c, r in ports.items() if len(r) > 10}
if not ports:
    st.warning("Not enough days for this selection.")
    st.stop()
st.caption(f"{f['Ticker'].nunique()} stocks | {len(f):,} rows | view: {lens} | equal-weight portfolios | "
           f"data pulled {pulled_at()}")

# one row per stock (used by the sector and drill-down tabs)
rows = []
for t, g in f.groupby("Ticker"):
    s = stats(g.set_index("Date")[col])
    if s:
        rows.append({"Ticker": t, "Company": g["Company"].iloc[0], "Country": g["Country"].iloc[0],
                     "Sector": g["Sector"].iloc[0], **s})
tbl = pd.DataFrame(rows)

tabs = st.tabs(["Overview", "FX effect", "Yearly and sectors", "Risk and diversification",
                "Stock drill-down", "About"])

# ------------------------------------------------------------------ 1) overview
with tabs[0]:
    for c, r in ports.items():
        st.subheader(c)
        s = stats(r)
        for box, (name, v) in zip(st.columns(5), s.items()):
            box.metric(name, fmt(name, v))
    curves = pd.DataFrame({c: growth_curve(r) for c, r in ports.items()})
    fig = px.line(curves, color_discrete_map=COLORS, title=f"Growth of 100 invested ({lens})")
    fig.update_layout(yaxis_title="Value of 100", xaxis_title="", legend_title="")
    st.plotly_chart(fig)
    st.caption("Takeaway: look at where the lines drop suddenly. Those are the float days.")
    dd = pd.DataFrame({c: (growth_curve(r) / growth_curve(r).cummax() - 1) * 100 for c, r in ports.items()})
    fig = px.line(dd, color_discrete_map=COLORS, title="Drawdown: fall from the previous peak")
    fig.update_layout(yaxis_title="% below previous peak", xaxis_title="", legend_title="")
    st.plotly_chart(fig)

# ------------------------------------------------------------------ 2) FX effect (Egypt only)
with tabs[1]:
    st.write("The same Egyptian portfolio in EGP and in USD. Uses the sector and period filters.")
    eg = d[(d["Country"] == "Egypt") & d["Sector"].isin(sector) & d["Period"].isin(period)].copy()
    if no_float:
        eg.loc[eg["Float_Day"], ["Daily_Return", "Daily_Return_USD"]] = np.nan
    r_egp = eg.pivot(index="Date", columns="Ticker", values="Daily_Return").mean(axis=1).dropna()
    r_usd = eg.pivot(index="Date", columns="Ticker", values="Daily_Return_USD").mean(axis=1).dropna()
    both = r_egp.index.intersection(r_usd.index)
    if len(both) < 10:
        st.info("Select at least one sector and period with Egyptian stocks.")
    else:
        lr, ur = (1 + r_egp[both]).prod() - 1, (1 + r_usd[both]).prod() - 1
        a, b, c3 = st.columns(3)
        a.metric("Return in EGP", f"{lr:.1%}")
        b.metric("Return in USD", f"{ur:.1%}")
        c3.metric("EGP loss vs USD", f"{(1 + lr) / (1 + ur) - 1:.1%}",
                  help="(1 + EGP return) / (1 + USD return) - 1")
        curves = pd.DataFrame({"Egypt in EGP": growth_curve(r_egp[both]), "Egypt in USD": growth_curve(r_usd[both])})
        fig = px.line(curves, color_discrete_map={"Egypt in EGP": "#E07B00", "Egypt in USD": COLORS["Egypt"]},
                      title="Same Egyptian portfolio in EGP and in USD (log scale)")
        fig.update_yaxes(type="log")
        fig.update_layout(yaxis_title="Value of 100 (log scale)", xaxis_title="", legend_title="")
        st.plotly_chart(fig)
        st.caption("The gap opens on the float days and then stays almost parallel: the exchange rate, "
                   "not the stocks, explains most of it.")

# ------------------------------------------------------------------ 3) yearly returns and sector pairs
with tabs[2]:
    y = pd.DataFrame({c: (1 + r).groupby(r.index.year).prod() - 1 for c, r in ports.items()}) * 100
    fig = px.bar(y, barmode="group", color_discrete_map=COLORS,
                 title=f"Calendar-year return in {lens} (the first and last years can be partial)")
    fig.update_layout(yaxis_title="Return, %", xaxis_title="", legend_title="")
    st.plotly_chart(fig)
    if not tbl.empty:
        fig = px.bar(tbl.assign(CAGR_pct=tbl["CAGR"] * 100), x="CAGR_pct", y="Sector", color="Country",
                     barmode="group", orientation="h", color_discrete_map=COLORS, hover_name="Company",
                     title=f"CAGR in {lens} by sector (one stock per country)")
        fig.update_layout(xaxis_title="CAGR, % per year", yaxis_title="", legend_title="")
        st.plotly_chart(fig)
        st.caption("Each bar is ONE company, so these are examples, not conclusions about whole sectors.")

# ------------------------------------------------------------------ 4) correlation and diversification
with tabs[3]:
    piv = f.pivot(index="Date", columns="Ticker", values=col)
    mon = monthly(piv)
    corr = mon.corr(min_periods=12)
    ctry = d.drop_duplicates("Ticker").set_index("Ticker")["Country"]
    order = sorted(corr.columns, key=lambda t: (ctry[t] != "Egypt", t))
    if len(order) >= 2 and corr.notna().sum().sum() > 0:
        eg_t = [t for t in order if ctry[t] == "Egypt"]
        us_t = [t for t in order if ctry[t] == "USA"]
        if eg_t and us_t:
            st.metric("Average correlation, Egyptian stock vs US stock (monthly)",
                      f"{np.nanmean(corr.loc[eg_t, us_t].values):.2f}",
                      help="Close to 0 = they move almost independently, so mixing them reduces risk.")
        fig = px.imshow(corr.loc[order, order], zmin=-1, zmax=1, color_continuous_scale="BrBG",
                        labels={"color": "Correlation"}, title=f"Correlation of monthly {lens} returns")
        st.plotly_chart(fig)
    else:
        st.info("Need at least two stocks and 12 months to show correlations.")
    if len(ports) == 2:
        m = pd.DataFrame({c: monthly(r) for c, r in ports.items()}).dropna()
        if len(m) >= 12:
            mix = 0.5 * m["Egypt"] + 0.5 * m["USA"]
            out = []
            for name, s in {"Egypt 100%": m["Egypt"], "USA 100%": m["USA"], "50/50 mix": mix}.items():
                out.append({"Portfolio": name, **{k: fmt(k, v) for k, v in stats(s, 12).items()}})
            st.subheader("Does mixing both markets reduce risk? (monthly data)")
            st.dataframe(pd.DataFrame(out), hide_index=True)
            st.caption("Compare the Volatility column. Try the float-day checkbox: the answer depends on it.")
    else:
        st.info("Select both countries to compare Egypt, USA and a 50/50 mix.")

# ------------------------------------------------------------------ 5) stock drill-down
with tabs[4]:
    if tbl.empty:
        st.info("No stocks for this selection.")
    else:
        show = tbl.copy()
        for k in ["Total return", "CAGR", "Volatility", "Return/Risk", "Max drawdown"]:
            show[k] = show[k].map(lambda v, k=k: fmt(k, v))
        st.dataframe(show, hide_index=True)
        pick = st.selectbox("Drill down: choose a stock", tbl["Ticker"])
        sec = tbl.loc[tbl["Ticker"] == pick, "Sector"].iloc[0]
        fig = go.Figure()
        for _, row in tbl[tbl["Sector"] == sec].iterrows():
            r = f[f["Ticker"] == row["Ticker"]].set_index("Date")[col].dropna()
            fig.add_scatter(x=r.index, y=growth_curve(r), name=f"{row['Company']} ({row['Ticker']})",
                            line={"color": COLORS[row["Country"]], "width": 3 if row["Ticker"] == pick else 1.5})
        fig.update_layout(title=f"{sec}: growth of 100 invested ({lens}), the chosen stock is the thick line",
                          yaxis_title="Value of 100", xaxis_title="")
        st.plotly_chart(fig)

# ------------------------------------------------------------------ 6) about
with tabs[5]:
    st.markdown(f"""
**Question:** an Egyptian investor splitting savings between Egyptian (EGX) and US stocks. Which gave the better
return for the risk since 2016, how much did the pound's fall cost, and does mixing the two markets reduce risk?

**Data:** 8 EGX and 8 US stocks paired by sector, daily, 2016 to today (Yahoo Finance, pulled {pulled_at()}),
EGX30 from Investing.com (manual download), USD/EGP rate. Equal-weight portfolios, dividends and splits included.

**How to read it**
- *USD view* compares the markets fairly. *EGP view* is what an Egyptian investor experienced.
- The float days (2016-11-04 and 2024-03-07) dominate the USD results. The checkbox shows the what-if without them.
- Return/Risk uses a risk-free rate of 0, so the EGP view overstates it.

**Limits:** only 16 survivor stocks (survivorship bias), one stock per sector, official exchange rate only, past
performance does not predict the future. Taxes, fees and capital controls are not included.

**This is an educational analysis, not investment advice.**
""")