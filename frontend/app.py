"""Agri-Edge MENA — Streamlit entry point.  Run:  streamlit run app.py"""
import streamlit as st

st.set_page_config(page_title="Agri-Edge MENA", page_icon="🌿", layout="centered",
                   initial_sidebar_state="collapsed")

from agri_edge import state, theme  # noqa: E402
from agri_edge.components import language_switch  # noqa: E402
from agri_edge.pages import context, disease, watering, nutrient, review, results  # noqa: E402

ROUTES = {"context": context, "disease": disease, "watering": watering,
          "nutrient": nutrient, "review": review, "results": results}

state.init()
theme.inject(state.lang())
language_switch()
ROUTES[st.session_state.page].render()
