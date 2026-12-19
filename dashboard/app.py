import os

import duckdb
import streamlit as st

DB_PATH = os.environ.get("WAREHOUSE_PATH", "warehouse.duckdb")


@st.cache_data(ttl=600)
def query(sql):
    con = duckdb.connect(DB_PATH, read_only=True)
    df = con.sql(sql).df()
    con.close()
    return df


st.title("Tech Trends")

# 1. Data health first: can we trust what is below?
st.header("Data health")
health = query(
    """
    select
        max(_loaded_at)                                          as last_load,
        date_diff('hour', max(_loaded_at), current_timestamp::timestamp) as hours_since_load
    from raw.hn_stories
    """
)
rejected = query("select count(*) as n from main.stories_rejected")["n"][0]

col1, col2, col3 = st.columns(3)
col1.metric("Last load", str(health["last_load"][0])[:16])
col2.metric("Hours since last load", int(health["hours_since_load"][0]))
col3.metric("Rejected stories", int(rejected))

if health["hours_since_load"][0] > 26:
    st.error("Data is more than 26 hours old: the daily pipeline did not run.")

per_day = query("select day, n_stories from main.stories_per_day order by day")
st.subheader("Stories per day (completeness)")
st.bar_chart(per_day, x="day", y="n_stories")

# 2. Then the trends
st.header("Activity by hour of the day (UTC)")
by_hour = query("select hour_utc, n_stories from main.stories_by_hour order by hour_utc")
st.bar_chart(by_hour, x="hour_utc", y="n_stories")