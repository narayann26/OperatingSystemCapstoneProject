import pandas as pd
import streamlit as st
from resource_manager import create_sample_manager

st.set_page_config(
    page_title="Deadlock-Aware Resource Allocation System",
    layout="wide",
)

if "rm" not in st.session_state:
    st.session_state.rm = create_sample_manager()
if "last_result" not in st.session_state:
    st.session_state.last_result = None

rm = st.session_state.rm

st.title("Deadlock-Aware Resource Allocation System")
st.caption("Interactive Resource Manager with Safe-State Check, Safe Sequence, Avoidance & Prevention")

with st.sidebar:
    st.header("System Controls")
    prevent_hw = st.toggle(
        "Deadlock Prevention: Block Hold-and-Wait",
        value=False,
        help="If enabled, a process holding resources cannot request additional resources.",
    )
    if st.button("Reset to Default Scenario", use_container_width=True):
        st.session_state.rm = create_sample_manager()
        st.session_state.last_result = None
        st.rerun()

st.subheader("Resource Pool Status")
cols = st.columns(len(rm.resource_names))
for idx, res_name in enumerate(rm.resource_names):
    with cols[idx]:
        st.metric(
            label=f"{res_name} (Available / Total)",
            value=f"{rm.available[idx]} / {rm.total[idx]}",
        )

is_safe, safe_seq = rm.check_safety()
if is_safe:
    st.success(f"SYSTEM SAFE | Safe Sequence: {' -> '.join(safe_seq)}")
else:
    st.error("DEADLOCK WARNING: System is currently in an UNSAFE state!")

if st.session_state.last_result:
    granted, msg = st.session_state.last_result
    if granted:
        st.info(msg)
    else:
        st.warning(msg)

st.divider()

need_map = rm.get_need()
col_alloc, col_max, col_need = st.columns(3)

with col_alloc:
    st.markdown("**Allocation Matrix**")
    df_alloc = pd.DataFrame.from_dict(rm.allocation, orient="index", columns=rm.resource_names)
    st.dataframe(df_alloc, use_container_width=True)

with col_max:
    st.markdown("**Max Need Matrix**")
    df_max = pd.DataFrame.from_dict(rm.max_need, orient="index", columns=rm.resource_names)
    st.dataframe(df_max, use_container_width=True)

with col_need:
    st.markdown("**Remaining Need (Max - Alloc)**")
    df_need = pd.DataFrame.from_dict(need_map, orient="index", columns=rm.resource_names)
    st.dataframe(df_need, use_container_width=True)

st.divider()

act_left, act_right = st.columns(2)

with act_left:
    st.subheader("Resource Request")
    req_proc = st.selectbox("Select Process (Request)", rm.processes, key="req_proc")
    req_vals = []
    req_cols = st.columns(len(rm.resource_names))
    for i, res_name in enumerate(rm.resource_names):
        with req_cols[i]:
            val = st.number_input(
                f"Req {res_name}",
                min_value=0,
                max_value=rm.total[i],
                value=0,
                step=1,
                key=f"req_{res_name}",
            )
            req_vals.append(int(val))

    if st.button("Submit Resource Request", type="primary", use_container_width=True):
        ok, message, _ = rm.request_resources(
            req_proc, req_vals, prevent_hold_and_wait=prevent_hw
        )
        st.session_state.last_result = (ok, message)
        st.rerun()

with act_right:
    st.subheader("Resource Release")
    rel_proc = st.selectbox("Select Process (Release)", rm.processes, key="rel_proc")
    rel_vals = []
    rel_cols = st.columns(len(rm.resource_names))
    for i, res_name in enumerate(rm.resource_names):
        with rel_cols[i]:
            current_held = rm.allocation[rel_proc][i]
            val = st.number_input(
                f"Rel {res_name} (Held: {current_held})",
                min_value=0,
                max_value=current_held,
                value=0,
                step=1,
                key=f"rel_{res_name}_{rel_proc}",
            )
            rel_vals.append(int(val))

    if st.button("Release Selected Resources", use_container_width=True):
        ok, message = rm.release_resources(rel_proc, rel_vals)
        st.session_state.last_result = (ok, message)
        st.rerun()

st.divider()

st.subheader("Execution & Deadlock Audit Log")
for entry in reversed(rm.logs):
    st.text(entry)
    