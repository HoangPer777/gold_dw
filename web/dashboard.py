import streamlit as st
import pandas as pd
import plotly.express as px
from connect_Dbmart import get_mart_connection
import time

# Page Configuration
st.set_page_config(
    page_title="Gold Price Dashboard",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# CSS for "Real Website" feel
st.markdown("""
<style>
    .main {
        background-color: #f5f5f5;
    }
    .stApp {
        max-width: 100%;
        padding: 1rem;
    }
    .metric-card {
        background-color: white;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        text-align: center;
    }
    h1, h2, h3 {
        color: #333;
    }
</style>
""", unsafe_allow_html=True)

def load_data():
    """Fetches data from the gold_price_monthly table."""
    try:
        conn = get_mart_connection()
        query = "SELECT * FROM gold_price_monthly ORDER BY record_date DESC"
        df = pd.read_sql(query, conn)
        conn.close()
        return df
    except Exception as e:
        st.error(f"Error connecting to database: {e}")
        return pd.DataFrame()

# Sidebar
with st.sidebar:
    st.title("💰 Gold Dashboard")
    st.markdown("---")
    st.write("Dashboard monitoring gold prices from Datamart.")
    
    if st.button("🔄 Refresh Data"):
        st.cache_data.clear()
        st.rerun()
    
    st.markdown("---")
    st.caption("Last updated: " + time.strftime("%Y-%m-%d %H:%M:%S"))

# Main Content
st.title("Gold Price Analytics Dashboard")

# Load Data
df = load_data()

if not df.empty:
    # Top Metrics
    col1, col2, col3, col4 = st.columns(4)
    
    latest_record = df.iloc[0]
    
    with col1:
        st.metric("Latest Buy Price", f"{latest_record['buy_price_avg']:,.0f} VND", delta=f"{latest_record['price_change']:,.0f}")
    with col2:
        st.metric("Latest Sell Price", f"{latest_record['sell_price_avg']:,.0f} VND")
    with col3:
        st.metric("Price Diff", f"{latest_record['price_diff']:,.0f} VND")
    with col4:
        st.metric("Trend", latest_record['trend'])

    st.markdown("---")

    # Filters
    col_filter1, col_filter2 = st.columns(2)
    with col_filter1:
        selected_brand = st.multiselect("Select Brand", options=df['brand'].unique(), default=df['brand'].unique())
    with col_filter2:
        selected_product = st.multiselect("Select Product", options=df['product_name'].unique(), default=df['product_name'].unique())

    # Filter Data
    filtered_df = df[df['brand'].isin(selected_brand) & df['product_name'].isin(selected_product)]

    # Charts
    st.subheader("Price Trends Over Time")
    
    tab1, tab2 = st.tabs(["📈 Line Chart", "📊 Data Table"])
    
    with tab1:
        if not filtered_df.empty:
            fig = px.line(filtered_df, x='record_date', y=['buy_price_avg', 'sell_price_avg'], 
                          color='product_name', 
                          title='Buy vs Sell Price Trends',
                          markers=True)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No data available for selected filters.")

    with tab2:
        st.dataframe(filtered_df, use_container_width=True)

else:
    st.warning("No data found in the database.")

# Auto-refresh logic (optional, can be handled by user clicking refresh)
# st.empty() # Placeholder if we wanted a loop, but Streamlit works best with interaction or explicit rerun.
