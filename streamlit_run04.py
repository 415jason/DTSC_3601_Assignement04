def main():
    import numpy as np
    import pandas as pd
    import streamlit as st
    import supabase as supabase
    from supabase import create_client, Client
    import os
    import plotly.express as px

    supabase_url = os.environ.get("SUPABASE_URL")
    supabase_key = os.environ.get("SUPABASE_KEY")
    print(supabase_key)
    print(supabase_url)
    if supabase_url and supabase_key:
        try:
            supabase: Client = create_client(supabase_url, supabase_key)

            df_to_supabase = pd.read_csv("marathon_data.csv")
            data_to_insert = df_to_supabase.to_dict(orient="records")
            table_check = supabase.table("marathon_times").select("rank").limit(1).execute()
            if not table_check.data:
                response = supabase.table("marathon_times").insert(data_to_insert).execute()
                print("Upload complete:", response)

        except Exception as e:
            st.error(f"Error connecting to Supabase: {e}")

    @st.cache_data
    def load_data(limit):
        response = supabase.table("marathon_times").select("*").limit(limit).execute()
        data = response.data
        return pd.DataFrame(data)
    
    def load_all_data():
        response = supabase.table("marathon_times").select("*").execute()
        data = response.data
        return pd.DataFrame(data)

    st.title("Marathon Data")

    limit = st.slider("Number of entries to include", 50, 1000, 500, step=10)
    slider_df = load_data(limit)
    if "year" in slider_df.columns:
        year_counts = slider_df["year"].value_counts().sort_index()
        st.markdown("### Frequency of Entries per Year")
        st.bar_chart(year_counts)
    else:
        st.error("No 'year' column found in dataset")


    if "country" in slider_df.columns:
        country_counts = slider_df["country"].value_counts()

        top_10 = country_counts.nlargest(10)
        others = country_counts.iloc[10:].sum()
        if others > 0:
            top_10["Other"] = others

        fig = px.pie(
            values=top_10.values,
            names=top_10.index,
            title="Top 10 Countries Breakdown",
            hole=0.3
        )

        st.plotly_chart(fig, use_container_width=True)

    df_all = load_all_data()
    if "year" in df_all.columns:
        cumulative_total = df_all.index + 1
        cumulative_2017_on = (df_all["year"] >= 2017).cumsum()

        df_all["percent_since_2017"] = cumulative_2017_on / cumulative_total * 100

        df_plot = df_all.iloc[49:].copy()
        df_plot["cumulative_total"] = cumulative_total[49:]

        fig_line = px.line(
            df_plot,
            x="cumulative_total",
            y="percent_since_2017",
            title="Percentage of Entries Since 2017 (Vaporfly 4% Hits the Market)"
        )

        fig_line.update_yaxes(title_text="Percentage (%)", range=[0, 100])
        fig_line.update_xaxes(title_text="Number of Entries Included")

        st.plotly_chart(fig_line, use_container_width=True)

if __name__ == "__main__":
    main()