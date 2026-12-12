"""Shared Streamlit helpers: one database connection per session, auto-seeding, the data banner."""

import streamlit as st

from . import db, seed


@st.cache_resource
def get_conn():
    conn = db.connect()
    if db.is_empty(conn):
        seed.seed(conn)
    else:   # databases created by older versions: add the fund and any missing DDQ answers
        seed.ensure_ddq(conn)
    return conn


def get_tables() -> dict:
    return db.load_all(get_conn())


def header(title: str, caption: str = "") -> None:
    st.set_page_config(page_title=f"LP Intel - {title}", layout="wide")
    st.title(title)
    if caption:
        st.caption(caption)
    st.info("Demo build: all LPs, people, funds and figures are synthetic and fictional.", icon="ℹ️")


def money(x) -> str:
    try:
        return f"${float(x):,.0f}M"
    except (TypeError, ValueError):
        return "-"
