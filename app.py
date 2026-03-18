import streamlit as st

st.title("Earnings Impact Analysis")

ticker = st.text_input("Enter the ticker to run analysis on", placeholder="AAPL")

if st.button("Run Analysis"):
    if not ticker:
        st.error("Please enter a ticker")
    else:
        st.info(f"Running Analysis on {ticker.upper()}...")
