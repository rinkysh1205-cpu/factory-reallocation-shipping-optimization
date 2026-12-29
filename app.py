
import streamlit as st
import pandas as pd
from pathlib import Path
import plotly.express as px

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Nassau Candy Shipping Optimization",
    page_icon="🚚",
    layout="wide"
)

st.title("Factory Reallocation & Shipping Optimization")
st.caption("Nassau Candy Distributor | Decision-support prototype")

# --------------------------------------------------
# DATASET PATH - CORRECTED
# Supports app.py in root OR inside app/ folder
# --------------------------------------------------

APP_DIR = Path(__file__).resolve().parent

possible_paths = [
    APP_DIR / "data" / "Nassau_Candy_Processed.csv",
    APP_DIR.parent / "data" / "Nassau_Candy_Processed.csv"
]

DATA = next((path for path in possible_paths if path.exists()), None)

if DATA is None:
    st.error("Dataset file not found!")
    st.write("Expected file: data/Nassau_Candy_Processed.csv")
    st.write("Please check that the data folder is uploaded to GitHub.")
    st.stop()

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

try:
    df = pd.read_csv(DATA)
except Exception as e:
    st.error(f"Unable to read the dataset: {e}")
    st.stop()

# Check required columns
required_columns = [
    "Order Date parsed",
    "Ship Date parsed",
    "Product Name",
    "Region",
    "Ship Mode",
    "Division",
    "Order ID",
    "Sales",
    "Gross Profit",
    "Units"
]

missing_columns = [col for col in required_columns if col not in df.columns]

if missing_columns:
    st.error(f"Required columns are missing: {missing_columns}")
    st.stop()

# --------------------------------------------------
# DATE PROCESSING
# --------------------------------------------------

df["Order Date parsed"] = pd.to_datetime(
    df["Order Date parsed"], errors="coerce"
)

df["Ship Date parsed"] = pd.to_datetime(
    df["Ship Date parsed"], errors="coerce"
)

df["Lead Time Days"] = (
    df["Ship Date parsed"] - df["Order Date parsed"]
).dt.days

# --------------------------------------------------
# PRODUCT TO FACTORY MAPPING
# --------------------------------------------------

factory_map = {
    "Wonka Bar - Nutty Crunch Surprise": "Lot's O' Nuts",
    "Wonka Bar - Fudge Mallows": "Lot's O' Nuts",
    "Wonka Bar -Scrumdiddlyumptious": "Lot's O' Nuts",
    "Wonka Bar - Milk Chocolate": "Wicked Choccy's",
    "Wonka Bar - Triple Dazzle Caramel": "Wicked Choccy's",
    "Laffy Taffy": "Sugar Shack",
    "SweeTARTS": "Sugar Shack",
    "Nerds": "Sugar Shack",
    "Fun Dip": "Sugar Shack",
    "Fizzy Lifting Drinks": "Sugar Shack",
    "Everlasting Gobstopper": "Secret Factory",
    "Hair Toffee": "The Other Factory",
    "Lickable Wallpaper": "Secret Factory",
    "Wonka Gum": "Secret Factory",
    "Kazookles": "The Other Factory"
}

df["Current Factory"] = df["Product Name"].map(factory_map)

# --------------------------------------------------
# DATA VALIDATION WARNING
# --------------------------------------------------

st.warning(
    "Data validation required: recorded order-to-ship durations "
    "appear unusually long. Check source dates before using "
    "predictions for operational decisions."
)

# --------------------------------------------------
# KEY PERFORMANCE INDICATORS
# --------------------------------------------------

c1, c2, c3, c4 = st.columns(4)

c1.metric("Records", f"{len(df):,}")
c2.metric("Products", df["Product Name"].nunique())
c3.metric("Regions", df["Region"].nunique())
c4.metric(
    "Rows with >365-day lead",
    f"{(df['Lead Time Days'] > 365).sum():,}"
)

# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

with st.sidebar:
    st.header("Filters")

    available_regions = sorted(df["Region"].dropna().unique())
    available_modes = sorted(df["Ship Mode"].dropna().unique())
    available_products = sorted(df["Product Name"].dropna().unique())

    regions = st.multiselect(
        "Region",
        available_regions,
        default=available_regions
    )

    modes = st.multiselect(
        "Ship Mode",
        available_modes,
        default=available_modes
    )

    products = st.multiselect(
        "Product",
        available_products
    )

# Apply filters
f = df[
    df["Region"].isin(regions)
    & df["Ship Mode"].isin(modes)
]

if products:
    f = f[f["Product Name"].isin(products)]

# --------------------------------------------------
# DASHBOARD TABS
# --------------------------------------------------

tab1, tab2, tab3, tab4 = st.tabs([
    "Overview",
    "Product & Factory",
    "What-if Simulator",
    "Data Quality"
])

# --------------------------------------------------
# TAB 1: OVERVIEW
# --------------------------------------------------

with tab1:

    st.subheader("Shipping Performance")

    a, b = st.columns(2)

    mode_data = (
        f.groupby("Ship Mode", as_index=False)["Lead Time Days"]
        .mean()
    )

    region_data = (
        f.groupby("Region", as_index=False)["Lead Time Days"]
        .mean()
    )

    a.plotly_chart(
        px.bar(
            mode_data,
            x="Ship Mode",
            y="Lead Time Days",
            title="Mean Recorded Lead Time by Ship Mode"
        ),
        use_container_width=True
    )

    b.plotly_chart(
        px.bar(
            region_data,
            x="Region",
            y="Lead Time Days",
            title="Mean Recorded Lead Time by Region"
        ),
        use_container_width=True
    )

    st.subheader("Division Performance")

    division_data = f.groupby("Division", as_index=False).agg(
        Orders=("Order ID", "nunique"),
        Sales=("Sales", "sum"),
        Gross_Profit=("Gross Profit", "sum"),
        Mean_Lead_Time=("Lead Time Days", "mean")
    )

    st.dataframe(division_data, use_container_width=True)

# --------------------------------------------------
# TAB 2: PRODUCT AND FACTORY
# --------------------------------------------------

with tab2:

    st.subheader("Current Product-to-Factory Mapping")

    factory_data = f.groupby(
        ["Product Name", "Division", "Current Factory"],
        as_index=False
    ).agg(
        Orders=("Order ID", "nunique"),
        Units=("Units", "sum"),
        Sales=("Sales", "sum"),
        Gross_Profit=("Gross Profit", "sum"),
        Mean_Lead_Time=("Lead Time Days", "mean")
    )

    st.dataframe(factory_data, use_container_width=True)

    st.info(
        "Factory mapping is supplied in the project brief. "
        "It is not a factory-origin field in the transaction dataset."
    )

# --------------------------------------------------
# TAB 3: WHAT-IF SIMULATOR
# --------------------------------------------------

with tab3:

    st.subheader("Factory Scenario Exploration")

    st.write(
        "Select a product and compare its observed historical "
        "lead time with a proposed factory assignment."
    )

    product = st.selectbox(
        "Select Product",
        sorted(df["Product Name"].dropna().unique())
    )

    factories = [
        "Lot's O' Nuts",
        "Wicked Choccy's",
        "Sugar Shack",
        "Secret Factory",
        "The Other Factory"
    ]

    current = factory_map.get(product, "Not mapped")

    proposed = st.selectbox(
        "Proposed Factory",
        factories,
        index=factories.index(current) if current in factories else 0
    )

    row = df[df["Product Name"] == product]

    st.metric("Current Mapped Factory", current)
    st.metric("Proposed Factory", proposed)

    mean_lead_time = row["Lead Time Days"].mean()

    if pd.notna(mean_lead_time):
        st.metric(
            "Observed Mean Lead Time (Days)",
            f"{mean_lead_time:,.1f}"
        )
    else:
        st.metric("Observed Mean Lead Time (Days)", "Not available")

    st.warning(
        "This is a mapping scenario only. The dataset does not contain "
        "factory origin, destination coordinates, route distance, "
        "capacity, or factory-specific processing times. Therefore, "
        "a defensible predicted lead-time change or profit impact "
        "cannot be calculated from this dataset alone."
    )

# --------------------------------------------------
# TAB 4: DATA QUALITY
# --------------------------------------------------

with tab4:

    st.subheader("Date and Data Quality Checks")

    st.write(
        "Order Date Range:",
        df["Order Date parsed"].min(),
        "to",
        df["Order Date parsed"].max()
    )

    st.write(
        "Ship Date Range:",
        df["Ship Date parsed"].min(),
        "to",
        df["Ship Date parsed"].max()
    )

    st.write(
        "Lead-Time Range:",
        df["Lead Time Days"].min(),
        "to",
        df["Lead Time Days"].max(),
        "days"
    )

    st.write(
        "Rows with lead time above 365 days:",
        int((df["Lead Time Days"] > 365).sum())
    )

    st.write(
        "Missing Values:",
        int(df.isna().sum().sum())
    )

    st.write(
        "Duplicate Rows:",
        int(df.duplicated().sum())
    )

    st.caption(
        "No automatic deletion or date correction is applied."
    )

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Nassau Candy Distributor | Factory Reallocation & "
    "Shipping Optimization | Decision-support prototype"
)
