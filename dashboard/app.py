"""Tech Trends: the tech event detector. Reads only the dbt marts, never computes."""
import os
import tempfile

import duckdb
import streamlit as st

MAX_AGE_HOURS = 26

st.set_page_config(page_title="Tech Trends · Détecteur d'événements", layout="wide")


@st.cache_resource(ttl=3600)
def warehouse_path():
    """Local file on your PC or in Docker; a fresh copy from S3 when deployed online."""
    try:
        aws = st.secrets["aws"]
    except (KeyError, FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        return os.environ.get("WAREHOUSE_PATH", "warehouse.duckdb")

    import boto3  # only needed online

    path = os.path.join(tempfile.gettempdir(), "warehouse.duckdb")
    s3 = boto3.client(
        "s3",
        aws_access_key_id=aws["access_key_id"],
        aws_secret_access_key=aws["secret_access_key"],
        region_name=aws["region"],
    )
    s3.download_file(aws["bucket"], "warehouse.duckdb", path)
    return path


@st.cache_data(ttl=600)
def query(sql, params=None):
    con = duckdb.connect(warehouse_path(), read_only=True)
    df = con.execute(sql, params or []).df()
    con.close()
    return df


if not os.path.exists(warehouse_path()):
    st.title("Tech Trends · Détecteur d'événements")
    st.warning(
        "Aucune base publiée pour l'instant : le pipeline n'a encore jamais réussi. "
        "Lance le flow « backfill » depuis Prefect (http://localhost:4200), puis recharge cette page."
    )
    st.stop()

# A base published by an older version of the pipeline lacks the newer tables.
needed = {
    "raw.hn_stories", "raw.wiki_pageviews", "ops.pipeline_runs",
    "main.stories_clean", "main.stories_rejected", "main.topic_daily", "main.tech_events",
    "main.tech_event_stories", "main.topic_momentum", "main.best_hour_to_post",
}
present = set(
    query("select table_schema || '.' || table_name as t from information_schema.tables")["t"]
)
if not needed <= present:
    st.title("Tech Trends · Détecteur d'événements")
    st.warning(
        f"La base publiée est incomplète (tables manquantes : {', '.join(sorted(needed - present))}). "
        "Elle vient d'un ancien run. Relance le flow « backfill » depuis Prefect, puis recharge cette page."
    )
    st.stop()

# --- Masthead + freshness banner: look at the warning lights first -------------
health = query(
    """
    select 'Hacker News' as source,
           max(_loaded_at) as last_load,
           date_diff('hour', max(_loaded_at), current_timestamp::timestamp) as age_h
    from raw.hn_stories
    union all
    select 'Wikipedia',
           max(_loaded_at),
           date_diff('hour', max(_loaded_at), current_timestamp::timestamp)
    from raw.wiki_pageviews
    """
)

st.title("Tech Trends · Détecteur d'événements")
st.caption("Un événement = un pic de vues Wikipedia ET des articles Hacker News sur le même sujet, le même jour (± 1 jour).")

late = health[health["age_h"] > MAX_AGE_HOURS]
if late.empty:
    st.success(f"Données à jour : dernier chargement il y a {int(health['age_h'].max())} h.")
else:
    names = ", ".join(late["source"])
    st.error(f"Données en retard ({names}) : plus de {MAX_AGE_HOURS} h. Les événements récents peuvent manquer.")

with st.sidebar:
    st.header("Réglages")
    if st.button("Recharger les données"):
        st.cache_resource.clear()
        st.cache_data.clear()
        st.rerun()

# --- Section 1: detected events -------------------------------------------------
st.header("Question 1 · Événements détectés")
events = query("select * from main.tech_events order by day desc, views_ratio desc")

if events.empty:
    st.info("Aucun événement détecté pour l'instant. C'est normal les premiers jours : il faut 14 jours d'historique Wikipedia et des stories HN les mêmes jours.")
else:
    c1, c2, c3 = st.columns(3)
    c1.metric("Événements détectés", len(events))
    c2.metric("Dernier événement", events.iloc[0]["event_id"])
    c3.metric("Plus gros pic", f"x{events['views_ratio'].max():.1f}")

    stories = query("select * from main.tech_event_stories order by points desc")
    for event in events.head(10).itertuples():
        badge = "🔴 majeur" if event.level == "majeur" else "🟠 notable"
        with st.container(border=True):
            st.subheader(f"{event.topic} · {event.day:%d/%m/%Y}  ({badge})")
            st.write(
                f"Wikipedia : **{event.views:,} vues**, soit **x{event.views_ratio}** la normale "
                f"({event.baseline_avg:,.0f} vues/jour). Hacker News : **{event.hn_stories_3d} stories** autour de ce jour."
            )
            linked = stories[stories["event_id"] == event.event_id].head(5)
            for s in linked.itertuples():
                link = s.url or f"https://news.ycombinator.com/item?id={s.story_id}"
                st.markdown(f"- [{s.title}]({link}) · {s.points} points")

# --- Section 2: explore one topic ----------------------------------------------
st.header("Explorer un sujet")
topics = query("select distinct topic from main.topic_daily order by topic")["topic"].tolist()
topic = st.selectbox("Sujet", topics)
daily = query(
    "select day, views, baseline_avg, hn_stories, is_spike from main.topic_daily where topic = ? order by day",
    [topic],
)
left, right = st.columns(2)
with left:
    st.subheader("Vues Wikipedia et normale")
    st.line_chart(daily, x="day", y=["views", "baseline_avg"])
with right:
    st.subheader("Stories Hacker News par jour")
    st.bar_chart(daily, x="day", y="hn_stories")

# --- Questions 2 and 3 ------------------------------------------------------------
st.header("Question 2 · Ce qui monte cette semaine")
st.caption("7 derniers jours comparés aux 28 jours d'avant. 1,0 = comme d'habitude ; 2,0 = deux fois plus.")
momentum = query("select * from main.topic_momentum order by hn_growth desc")
left, right = st.columns(2)
with left:
    st.subheader("Chez les développeurs (Hacker News)")
    st.bar_chart(momentum.head(10), x="topic", y="hn_growth", horizontal=True)
with right:
    st.subheader("Dans le grand public (Wikipedia)")
    st.bar_chart(momentum.sort_values("wiki_growth", ascending=False).head(10), x="topic", y="wiki_growth", horizontal=True)

st.header("Question 3 · À quelle heure poster sur Hacker News ?")
hours = query("select * from main.best_hour_to_post order by hour_paris")
if hours.empty:
    st.info("Pas encore de stories « mûres » (chargées 24 h ou plus après leur création). Reviens après deux jours de pipeline.")
else:
    # Most stories never take off (median 2-3 points at every hour): the share of stories
    # that reach 100 points separates the hours much better.
    best = hours.sort_values("pct_over_100_points", ascending=False).iloc[0]
    st.metric(
        "Meilleure heure (Paris)",
        f"{int(best.hour_paris)} h",
        f"{best.pct_over_100_points:.1f} % des stories dépassent 100 points",
    )
    st.bar_chart(hours, x="hour_paris", y="pct_over_100_points")
    st.caption(f"Calculé sur {int(hours['n_stories'].sum()):,} stories mûres.")

# --- Section 3: data health ----------------------------------------------------
st.header("Santé des données")
coverage = query(
    """
    select
        (select count(distinct day) from main.topic_daily)                      as wiki_days,
        (select count(distinct cast(created_at as date)) from main.stories_clean) as hn_days,
        (select count(*) from main.stories_rejected)                             as rejected
    """
)
h1, h2, h3, h4 = st.columns(4)
h1.metric("Jours Wikipedia", int(coverage["wiki_days"][0]))
h2.metric("Jours Hacker News", int(coverage["hn_days"][0]))
h3.metric("Stories rejetées", int(coverage["rejected"][0]))
h4.metric("Sujets suivis", len(topics))
st.dataframe(health, hide_index=True)

st.subheader("Les dernières exécutions du pipeline")
runs = query(
    """
    select flow, started_at, round(duration_s) as duration_s, status, hn_rows, wiki_rows, error
    from ops.pipeline_runs
    order by started_at desc
    limit 10
    """
)
st.dataframe(runs, hide_index=True)
