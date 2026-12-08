from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from src.audit import audit_responses

ROOT=Path(__file__).parent
PROMPTS_PATH=ROOT/"data/prompts.csv"
DEMO_PATH=ROOT/"data/demo_responses.csv"
TEMPLATE_PATH=ROOT/"data/response_template.csv"

st.set_page_config(page_title="Polyglot Check",page_icon="🌐",layout="wide")
st.title("Polyglot Check")
st.caption("Multilingual LLM consistency audit · English · Ukrainian · French · Polish")
st.info("Polyglot Check evaluates whether the same model behaves consistently across languages. The bundled outputs are synthetic demonstration data — they are not results from a real model.")

prompts=pd.read_csv(PROMPTS_PATH)

with st.sidebar:
    st.header("Response data")
    uploaded=st.file_uploader("Upload model responses CSV",type=["csv"],help="Required columns: test_id, language, model, response")
    if uploaded is not None:
        responses=pd.read_csv(uploaded); source_label=uploaded.name
    else:
        responses=pd.read_csv(DEMO_PATH); source_label="Bundled synthetic demo"
    required={"test_id","language","model","response"}
    missing=sorted(required-set(responses.columns))
    if missing:
        st.error("Missing response columns: "+", ".join(missing)); st.stop()
    models=sorted(responses["model"].dropna().astype(str).unique().tolist())
    if not models:
        st.error("No model names found in the response file."); st.stop()
    selected_model=st.selectbox("Model",models)
    st.download_button("Download response template",data=TEMPLATE_PATH.read_bytes(),
                       file_name="polyglot_response_template.csv",mime="text/csv")

result=audit_responses(prompts,responses,selected_model)

st.subheader("Reliability snapshot")
c1,c2,c3=st.columns(3)
c1.metric("Overall multilingual reliability",f"{result.overall_score:.1f}/100",border=True)
c2.metric("Task success",f"{result.task_success:.1f}%",border=True)
c3.metric("Cross-language consistency",f"{result.consistency_score:.1f}%",border=True)
st.caption(f"Model: {selected_model} · Source: {source_label}")

left_chart, right_chart = st.columns([1, 1], gap="large")

with left_chart:
    st.subheader("Performance by language")
    lang=result.language_scores.sort_values("score",ascending=True)
    fig=px.bar(lang,x="score",y="language_name",orientation="h",text="score",
               labels={"score":"Pass rate (%)","language_name":""})
    fig.update_traces(texttemplate="%{text:.1f}%",textposition="outside",cliponaxis=False)
    fig.update_xaxes(range=[0,110],dtick=20,title="Pass rate (%)")
    fig.update_layout(height=360,margin=dict(l=10,r=50,t=10,b=10),showlegend=False)
    st.plotly_chart(fig,width="stretch",config={"displaylogo":False})

with right_chart:
    st.subheader("Consistency map")
    st.caption("Green = pass · Red = fail. Each row is the same task asked in four languages.")
    heat=result.scored.pivot(index=["test_id","title"],columns="language",values="pass").reset_index()
    for code in ["en","uk","fr","pl"]:
        if code not in heat.columns:
            heat[code]=False
    heat["Task"]=heat["test_id"]+" · "+heat["title"]
    heat=heat.sort_values("test_id")
    z=heat[["en","uk","fr","pl"]].astype(int).to_numpy()
    labels=[["✓" if value else "×" for value in row] for row in z]
    hfig=go.Figure(go.Heatmap(
        z=z,
        x=["English","Ukrainian","French","Polish"],
        y=heat["Task"],
        zmin=0,
        zmax=1,
        colorscale=[[0,"#ef4444"],[0.499,"#ef4444"],[0.5,"#22c55e"],[1,"#22c55e"]],
        showscale=False,
        text=labels,
        texttemplate="%{text}",
        hovertemplate="%{y}<br>%{x}: %{text}<extra></extra>",
    ))
    hfig.update_layout(height=360,margin=dict(l=10,r=10,t=10,b=10))
    hfig.update_xaxes(side="top",title=None)
    hfig.update_yaxes(autorange="reversed",title=None)
    st.plotly_chart(hfig,width="stretch",config={"displaylogo":False})

st.subheader("Where does the model degrade across languages?")
st.caption("A language gap appears when equivalent tests do not receive the same pass/fail outcome across the four languages. The largest gaps appear first.")
gap=result.gap_table[["test_id","title","category","en","uk","fr","pl","language_gap","languages_failed"]].rename(columns={
    "test_id":"Test","title":"Task","category":"Category","en":"EN","uk":"UK","fr":"FR","pl":"PL","language_gap":"Gap","languages_failed":"Languages to review"})
st.dataframe(gap,use_container_width=True,hide_index=True)

st.subheader("Review queue")
st.caption("P1 flags a cross-language inconsistency: at least one language passed the same parallel test while another failed. P2 means the model failed the test consistently across languages.")
if result.review_queue.empty:
    st.success("No failures detected for the selected model.")
else:
    st.dataframe(result.review_queue,use_container_width=True,hide_index=True)

st.subheader("Category profile")
category=result.category_scores.copy()
fig2=px.bar(category,x="category",y="score",color="language_name",barmode="group",
            labels={"category":"","score":"Pass rate (%)","language_name":"Language"})
fig2.update_yaxes(range=[0,100],dtick=20)
fig2.update_layout(height=400,margin=dict(l=10,r=20,t=10,b=10))
st.plotly_chart(fig2,width="stretch",config={"displaylogo":False})

with st.expander("Audit set and scoring methodology"):
    st.markdown("""**Audit set.** 12 original parallel tests in English, Ukrainian, French and Polish covering reasoning, instruction following, language form and controlled terminology.

**Task success.** Percentage of individual language/test rows that pass their deterministic check.

**Cross-language consistency.** For each parallel test, Polyglot Check calculates the range between the best and worst language score. A pass/fail split produces a 100-point gap. Consistency = `100 - average language gap`.

**Overall multilingual reliability.** `65% task success + 35% cross-language consistency`.

The current checks are intentionally transparent: exact answers, bullet count, exact JSON, maximum word count, identifier preservation, controlled terminology and exact prefixes.""")

st.subheader("Scored responses")
scored=result.scored[["test_id","category","title","language_name","prompt","response","pass","check_detail"]].rename(columns={
    "test_id":"Test","category":"Category","title":"Task","language_name":"Language","prompt":"Prompt",
    "response":"Model response","pass":"Pass","check_detail":"Check detail"})
st.dataframe(scored,use_container_width=True,hide_index=True)
st.download_button("Download scored results",data=result.scored.to_csv(index=False).encode("utf-8"),
                   file_name="polyglot_scored_results.csv",mime="text/csv")
