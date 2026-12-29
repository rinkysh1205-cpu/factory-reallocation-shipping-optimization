
import streamlit as st
import pandas as pd
from pathlib import Path
import plotly.express as px

st.set_page_config(page_title="Nassau Candy Shipping Optimization", page_icon="🚚", layout="wide")
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "Nassau_Candy_Processed.csv"
st.title("Factory Reallocation & Shipping Optimization")
st.caption("Nassau Candy Distributor | Decision-support prototype")

df = pd.read_csv(DATA)
df["Order Date parsed"] = pd.to_datetime(df["Order Date parsed"], errors="coerce")
df["Ship Date parsed"] = pd.to_datetime(df["Ship Date parsed"], errors="coerce")
df["Lead Time Days"] = (df["Ship Date parsed"] - df["Order Date parsed"]).dt.days
factory_map = {
"Wonka Bar - Nutty Crunch Surprise":"Lot's O' Nuts","Wonka Bar - Fudge Mallows":"Lot's O' Nuts",
"Wonka Bar -Scrumdiddlyumptious":"Lot's O' Nuts","Wonka Bar - Milk Chocolate":"Wicked Choccy's",
"Wonka Bar - Triple Dazzle Caramel":"Wicked Choccy's","Laffy Taffy":"Sugar Shack","SweeTARTS":"Sugar Shack",
"Nerds":"Sugar Shack","Fun Dip":"Sugar Shack","Fizzy Lifting Drinks":"Sugar Shack",
"Everlasting Gobstopper":"Secret Factory","Hair Toffee":"The Other Factory",
"Lickable Wallpaper":"Secret Factory","Wonka Gum":"Secret Factory","Kazookles":"The Other Factory"}
df["Current Factory"] = df["Product Name"].map(factory_map)

st.warning("Data validation required: recorded order-to-ship durations appear unusually long. Check source dates before using predictions for operational decisions.")
c1,c2,c3,c4=st.columns(4)
c1.metric("Records", f"{len(df):,}")
c2.metric("Products", df["Product Name"].nunique())
c3.metric("Regions", df["Region"].nunique())
c4.metric("Rows with >365-day lead", f"{(df['Lead Time Days']>365).sum():,}")

with st.sidebar:
    st.header("Filters")
    regions=st.multiselect("Region", sorted(df["Region"].dropna().unique()), default=sorted(df["Region"].dropna().unique()))
    modes=st.multiselect("Ship mode", sorted(df["Ship Mode"].dropna().unique()), default=sorted(df["Ship Mode"].dropna().unique()))
    products=st.multiselect("Product", sorted(df["Product Name"].dropna().unique()))
f=df[df["Region"].isin(regions) & df["Ship Mode"].isin(modes)]
if products: f=f[f["Product Name"].isin(products)]

tab1,tab2,tab3,tab4=st.tabs(["Overview","Product & Factory","What-if simulator","Data quality"])
with tab1:
    st.subheader("Shipping performance")
    a,b=st.columns(2)
    a.plotly_chart(px.bar(f.groupby("Ship Mode",as_index=False)["Lead Time Days"].mean(),x="Ship Mode",y="Lead Time Days",title="Mean recorded lead time by ship mode"),use_container_width=True)
    b.plotly_chart(px.bar(f.groupby("Region",as_index=False)["Lead Time Days"].mean(),x="Region",y="Lead Time Days",title="Mean recorded lead time by region"),use_container_width=True)
    st.dataframe(f.groupby("Division",as_index=False).agg(Orders=("Order ID","nunique"),Sales=("Sales","sum"),Gross_Profit=("Gross Profit","sum"),Mean_Lead_Time=("Lead Time Days","mean")),use_container_width=True)
with tab2:
    st.subheader("Current product-to-factory mapping")
    st.dataframe(f.groupby(["Product Name","Division","Current Factory"],as_index=False).agg(Orders=("Order ID","nunique"),Units=("Units","sum"),Sales=("Sales","sum"),Gross_Profit=("Gross Profit","sum"),Mean_Lead_Time=("Lead Time Days","mean")),use_container_width=True)
    st.info("Factory mapping is supplied in the project brief; it is not a factory-origin field in the transaction dataset.")
with tab3:
    st.subheader("Scenario exploration")
    st.write("Select a product and compare its observed historical lead time with a proposed factory assignment.")
    product=st.selectbox("Product", sorted(df["Product Name"].dropna().unique()))
    factories=["Lot's O' Nuts","Wicked Choccy's","Sugar Shack","Secret Factory","The Other Factory"]
    current=factory_map.get(product,"Not mapped")
    proposed=st.selectbox("Proposed factory",factories,index=factories.index(current) if current in factories else 0)
    row=df[df["Product Name"]==product]
    st.metric("Current mapped factory",current)
    st.metric("Proposed factory",proposed)
    st.metric("Observed mean lead time (days)", f"{row['Lead Time Days'].mean():,.1f}")
    st.warning("This is a mapping scenario only. The dataset does not contain factory origin, destination coordinates, route distance, capacity, or factory-specific processing times. Therefore no defensible predicted lead-time change or profit impact can be calculated from this dataset alone.")
with tab4:
    st.subheader("Date and data quality checks")
    st.write("Order date range:",df["Order Date parsed"].min(),"to",df["Order Date parsed"].max())
    st.write("Ship date range:",df["Ship Date parsed"].min(),"to",df["Ship Date parsed"].max())
    st.write("Lead-time range:",df["Lead Time Days"].min(),"to",df["Lead Time Days"].max(),"days")
    st.write("Rows with lead time above 365 days:",int((df["Lead Time Days"]>365).sum()))
    st.write("Missing values:",int(df.isna().sum().sum()),"| Duplicate rows:",int(df.duplicated().sum()))
    st.caption("No automatic deletion or date correction is applied.")
