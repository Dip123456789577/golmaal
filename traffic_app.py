import streamlit as st
import networkx as nx
import matplotlib.pyplot as plt
import pandas as pd
import random
import time
import os

# ------------------ PAGE CONFIG ------------------
st.set_page_config(page_title="Smart Traffic System", layout="wide")
st.title("🚦 Intelligent Traffic & Emergency Coordination System")

# ------------------ LOAD DATA ------------------
@st.cache_data
def load_data():
    try:
        if not os.path.exists("traffic_data.txt"):
            st.error("❌ TXT file not found!")
            return pd.DataFrame()
        df = pd.read_csv("traffic_data.txt", sep=None, engine="python")
        df.columns = df.columns.str.strip().str.lower()
        df = df.rename(columns={
            "from": "From",
            "to": "To",
            "traffic_level": "Traffic_Level",
            "condition": "Condition"
        })
        return df
    except Exception as e:
        st.error(f"❌ Error loading TXT file: {e}")
        return pd.DataFrame()

df = load_data()

# ------------------ BUILD GRAPH ------------------
def build_graph(df):
    graph = {}
    for _, row in df.iterrows():
        a, b, w = row.get("From"), row.get("To"), row.get("Traffic_Level")
        if pd.isna(a) or pd.isna(b) or pd.isna(w):
            continue
        graph.setdefault(a, {})
        graph.setdefault(b, {})
        graph[a][b] = int(w)
        graph[b][a] = int(w)
    return graph

# ------------------ SESSION ------------------
if "graph" not in st.session_state:
    st.session_state.graph = build_graph(df)
if "path" not in st.session_state:
    st.session_state.path = None
if "events" not in st.session_state:
    st.session_state.events = {}
if "pos" not in st.session_state:
    st.session_state.pos = {}
if "alternative_path" not in st.session_state:
    st.session_state.alternative_path = None

graph = st.session_state.graph
nodes = list(graph.keys())

traffic_label = {1: "Low 🟢", 2: "Medium 🟡", 3: "High 🔴", 10: "Blocked 🚫"}

if not nodes:
    st.error("⚠ No data available!")
    st.stop()

# ------------------ DIJKSTRA ------------------
def find_shortest_path(graph, start, end, emergency=False):
    unvisited = list(graph.keys())
    distances = {node: float("inf") for node in graph}
    previous = {}

    distances[start] = 0

    while unvisited:
        current = min(unvisited, key=lambda node: distances[node])
        unvisited.remove(current)

        if distances[current] == float("inf"):
            break

        for neighbor, cost in graph[current].items():

            if emergency:
                if cost == 10:
                    continue
                cost = 1

            new_distance = distances[current] + cost

            if new_distance < distances[neighbor]:
                distances[neighbor] = new_distance
                previous[neighbor] = current

    path = []
    current = end
    try:
        while current != start:
            path.insert(0, current)
            current = previous[current]
        path.insert(0, start)
    except:
        return None, float("inf")

    return path, distances[end]

# ------------------ LAYOUT ------------------
col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("🚑 Control Dashboard")
    tab1, tab2, tab3 = st.tabs(["Routing", "Events", "Controls"])

    # ROUTING
    with tab1:
        start = st.selectbox("Start Location", nodes)
        end = st.selectbox("Destination", nodes)
        emergency_mode = st.toggle("🚑 Emergency Mode")

        if st.button("Find Best Route"):
            normal_path, normal_cost = find_shortest_path(graph, start, end, False)
            path, cost = find_shortest_path(graph, start, end, emergency_mode)

            st.session_state.path = path

            if emergency_mode:
                st.warning("🚑 Emergency Mode Active")

            if path:
                st.success(f"Route: {path}")
                st.info(f"Cost: {cost}")

                if emergency_mode:
                    st.write("Normal:", normal_path, normal_cost)
                    st.write("Emergency:", path, cost)

    # EVENTS
    with tab2:
        if st.button("🚧 Accident"):
            a = random.choice(nodes)
            if graph[a]:
                b = random.choice(list(graph[a].keys()))
                graph[a][b] = 10
                graph[b][a] = 10
                st.session_state.events[(a,b)] = "accident"

        if st.button("🌧 Rain"):
            for n in graph:
                for m in graph[n]:
                    if graph[n][m] < 10:
                        graph[n][m] += 1
                        st.session_state.events[(n,m)] = "rain"

        if st.button("🚧 Construction"):
            a = random.choice(nodes)
            if graph[a]:
                b = random.choice(list(graph[a].keys()))
                graph[a][b] = 5
                graph[b][a] = 5
                st.session_state.events[(a,b)] = "construction"

        if st.button("🎉 Event"):
            for _ in range(5):
                a = random.choice(nodes)
                if graph[a]:
                    b = random.choice(list(graph[a].keys()))
                    graph[a][b] = 3
                    graph[b][a] = 3
                    st.session_state.events[(a,b)] = "event"

    # CONTROLS
    with tab3:
        if st.button("🎲 Random Traffic"):
            for n in graph:
                for m in graph[n]:
                    graph[n][m] = random.randint(1,3)

        with st.expander("🚫 Manual Block"):
            a = st.selectbox("From", nodes)
            b = st.selectbox("To", nodes)
            if st.button("Block"):
                graph[a][b] = 10
                graph[b][a] = 10
                st.session_state.events[(a,b)] = "blocked"

        auto = st.toggle("⏱ Real-Time Simulation")

# ------------------ GRAPH ------------------
with col2:
    st.subheader("📊 Live Network")

    G = nx.Graph()
    for n in graph:
        for m, w in graph[n].items():
            G.add_edge(n, m, weight=w)

    if not st.session_state.pos:
        st.session_state.pos = nx.spring_layout(G, seed=42)
    pos = st.session_state.pos

    node_colors = []
    node_labels = {}

    for node in G.nodes():
        color = "lightblue"
        label = node

        for (u,v), event in st.session_state.events.items():
            if node in (u,v):
                if event=="accident": color="darkred"; label+=" 🚧"
                elif event=="construction": color="orange"; label+=" 🚧"
                elif event=="event": color="purple"; label+=" 🎉"
                elif event=="rain": color="yellow"; label+=" 🌧"
                elif event=="blocked": color="black"; label+=" 🚫"

        if st.session_state.path and node in st.session_state.path:
            color="cyan"; label+=" 🚑"

        node_colors.append(color)
        node_labels[node]=label

    edge_colors=[]
    edge_widths=[]

    for u,v in G.edges():
        weight = G[u][v]['weight']
        color = "green" if weight==1 else "yellow" if weight==2 else "red" if weight==3 else "black"
        width = 2 + weight

        if (u,v) in st.session_state.events or (v,u) in st.session_state.events:
            color="purple"

        if st.session_state.path and (u,v) in zip(st.session_state.path, st.session_state.path[1:]):
            color="cyan"; width=5

        edge_colors.append(color)
        edge_widths.append(width)

    plt.figure(figsize=(10,7))
    nx.draw(G, pos, labels=node_labels,
            node_color=node_colors,
            edge_color=edge_colors,
            width=edge_widths,
            node_size=1500)
    st.pyplot(plt)

# ------------------ TABLE ------------------
st.subheader("🚦 Traffic Table")

data=[]
for n in graph:
    for m in graph[n]:
        if [m,n] not in data:
            data.append([n,m,traffic_label.get(graph[n][m],"Unknown")])

df_table = pd.DataFrame(data, columns=["From","To","Traffic"])
st.dataframe(df_table)

# ------------------ ANALYTICS ------------------
st.subheader("📊 Analytics")
st.bar_chart(df_table["Traffic"].value_counts())

# ------------------ AMBULANCE ANIMATION ------------------
if st.session_state.path:
    st.subheader("🚑 Ambulance Movement")
    ph = st.empty()
    for node in st.session_state.path:
        ph.info(f"🚑 At: {node}")
        time.sleep(0.8)

# ------------------ REAL-TIME ------------------
if 'auto' in locals() and auto:
    time.sleep(2)
    st.rerun()