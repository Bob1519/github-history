from typing import Dict, Any, List
import pandas as pd
import streamlit as st
from filtering.noise_filter import FILTER_RULES, filter_commits

# Each commit in the selected range costs one GitHub API call the first time it is loaded, so the
# default range is the newest DEFAULT_WINDOW commits rather than the whole history (fastapi has
# 8,000+ commits, more than the 5,000 requests/hour token limit). Users can widen it below.
DEFAULT_WINDOW = 200


def default_oldest(all_shas: List[str]) -> str:
    return all_shas[min(len(all_shas), DEFAULT_WINDOW) - 1]


def render_commits_tab(config: Dict[str, Any]):
    st.header("📦 Commit Selection & Noise Pre-Filtering")
    st.markdown(
        "Inspect repository commit history, select a release range, and review how rule-based filtering "
        "drops noise (merges, version bumps, assets, trivial fixes) before semantic embedding."
    )

    all_shas: List[str] = st.session_state.get("all_shas", [])
    github_api = st.session_state.get("github_api", None)

    if not all_shas or not github_api:
        st.info("👈 Select a repository in the sidebar and click **'Load / Refresh Commits'** to begin.")
        return

    st.success(f"Loaded **{len(all_shas):,}** total commits for **{config['owner']}/{config['repo']}**")

    # Select commit range (Newest and Oldest)
    col1, col2 = st.columns(2)

    curr_newest = st.session_state.get("selected_newest_sha", all_shas[0])
    curr_oldest = st.session_state.get("selected_oldest_sha", default_oldest(all_shas))

    if curr_newest not in all_shas:
        curr_newest = all_shas[0]
    if curr_oldest not in all_shas:
        curr_oldest = default_oldest(all_shas)

    newest_idx_default = all_shas.index(curr_newest)
    oldest_idx_default = all_shas.index(curr_oldest)

    with col1:
        st.markdown("**1. Select Newest Commit (End of Range)**")
        selected_newest = st.selectbox(
            "Newest Commit",
            options=all_shas,
            index=newest_idx_default,
            format_func=lambda s: f"{s[:7]} (index {all_shas.index(s)})",
            key="select_newest",
        )
    with col2:
        st.markdown("**2. Select Oldest Commit (Start of Range)**")
        selected_oldest = st.selectbox(
            "Oldest Commit",
            options=all_shas,
            index=oldest_idx_default,
            format_func=lambda s: f"{s[:7]} (index {all_shas.index(s)})",
            key="select_oldest",
        )

    st.session_state["selected_newest_sha"] = selected_newest
    st.session_state["selected_oldest_sha"] = selected_oldest

    start_idx = all_shas.index(selected_newest)
    end_idx = all_shas.index(selected_oldest)

    if start_idx > end_idx:
        st.error("⚠️ The newest commit must appear before or at the oldest commit in git log order.")
        return

    range_shas = all_shas[start_idx : end_idx + 1]
    st.session_state["range_shas"] = range_shas

    # Fetch raw commits for range
    with st.spinner(f"Loading {len(range_shas)} commits in selected range..."):
        try:
            raw_commits = [github_api.get_commit(sha, use_cache=True) for sha in range_shas]
        except Exception as e:  # rate limit / network: already-fetched commits stay cached
            st.error(
                f"Could not fetch every commit in this range ({e}). Commits fetched so far are cached; "
                "add a GitHub token, wait for the rate limit to reset, or choose a smaller range."
            )
            return
        st.session_state["raw_commits"] = raw_commits

    # Filter Commits
    first_sha, last_sha = range_shas[-1], range_shas[0]
    if config["use_filter"]:
        kept, dropped = filter_commits(raw_commits, keep_shas=(first_sha, last_sha),
                                       rules=FILTER_RULES[config.get("filter_version", "v1")])
    else:
        kept = raw_commits
        dropped = []

    st.session_state["kept_commits"] = kept
    st.session_state["dropped_commits"] = dropped
    st.session_state["kept_shas"] = [c["sha"] for c in kept]

    # Display Metrics
    st.divider()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total in Range", f"{len(range_shas)}")
    m2.metric("Kept Commits (Signals)", f"{len(kept)}")
    m3.metric("Dropped Commits (Noise)", f"{len(dropped)}")
    reduction = (len(dropped) / len(range_shas) * 100) if range_shas else 0
    m4.metric("Noise Reduction", f"{reduction:.1f}%")

    # Detailed Tables
    sub_tab1, sub_tab2 = st.tabs([f"✅ Kept Commits ({len(kept)})", f"🚫 Dropped Commits ({len(dropped)})"])

    with sub_tab1:
        kept_rows = []
        parsed_kept = [github_api.parse_commit(c, use_cache=True) for c in kept]
        for p in parsed_kept:
            kept_rows.append({
                "SHA": p["sha"][:7],
                "Date": p["date"][:10],
                "Author": p["author"],
                "Files": len(p["files"]),
                "Message": p["message"].splitlines()[0] if p["message"] else "",
            })
        df_kept = pd.DataFrame(kept_rows)
        st.dataframe(df_kept, use_container_width=True, hide_index=True)

        with st.expander("🔍 Inspect Full Diff for a Kept Commit"):
            commit_map = {f"{p['sha'][:7]} - {p['message'].splitlines()[0][:50]}": p for p in parsed_kept}
            picked = st.selectbox("Pick Commit", options=list(commit_map.keys()))
            if picked:
                p_picked = commit_map[picked]
                st.code(p_picked.get("llm_summary", ""), language="markdown")

    with sub_tab2:
        if not dropped:
            st.info("No commits were dropped (Noise filtering is disabled or all commits passed).")
        else:
            dropped_rows = []
            for d in dropped:
                dropped_rows.append({
                    "SHA": d["sha"],
                    "Reason": d["reason"],
                    "Message": d["message"],
                })
            df_dropped = pd.DataFrame(dropped_rows)
            st.dataframe(df_dropped, use_container_width=True, hide_index=True)

            # Show distribution of drop reasons
            st.markdown("**Drop Reasons Breakdown:**")
            reason_counts = df_dropped["Reason"].value_counts()
            st.bar_chart(reason_counts)
