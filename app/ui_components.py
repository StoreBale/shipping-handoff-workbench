"""共用畫面：員工作業時間與包裹明細。"""
import streamlit as st
from app.common import dt, readable_reason
from app.database import add_note, history


def time_label(value):
    if not value:
        return "待確認"
    try:
        return dt(value).strftime("%m/%d %H:%M")
    except (ValueError, TypeError):
        return str(value)


def package_label(row):
    return f"{row['order_id']} · {row['package_id']} ｜ {row['shop']} · {row['logistics']}"


def package_table(rows):
    st.dataframe([
        {"訂單／包裹": f"{r['order_id']} · {r['package_id']}",
         "賣場／物流": f"{r['shop']} · {r['logistics']}",
         "期限": r.get("urgency", "") + (" · " + time_label(r["effective_deadline"]) if r.get("effective_deadline") else ""),
         "待辦": r.get("category", ""), "下一步": r.get("next_step", "")} for r in rows
    ], hide_index=True, width="stretch", row_height=56,
        column_config={"訂單／包裹": st.column_config.TextColumn(width=140),
                       "賣場／物流": st.column_config.TextColumn(width=160),
                       "期限": st.column_config.TextColumn(width=190),
                       "待辦": st.column_config.TextColumn(width=165),
                       "下一步": st.column_config.TextColumn(width=330)})


def package_detail(db, row, key="detail"):
    with st.container(border=True):
        st.subheader(f"{row['order_id']} · {row['package_id']}")
        st.caption(f"{row['platform']} ／ {row['shop']} ／ {row['logistics']}")
        st.write(f"**{row['category']}** · {row['urgency']}")
        st.write(readable_reason(row["reason"]))
        st.info("下一步：" + row["next_step"])
        a, b = st.columns(2)
        with a:
            st.markdown("**來源與交接證據**")
            st.write("來源狀態：" + row.get("source_status", "待確認"))
            if row.get("deadline") and row["deadline"] != row.get("effective_deadline"):
                st.caption("來源截止　" + time_label(row["deadline"]))
            labels = {"effective_deadline": "出貨截止", "source_updated_at": "來源更新", "prepared_at": "完成備貨",
                      "label_printed_at": "列印寄件單", "arranged_at": "安排出貨", "collected_at": "物流收件", "dropped_at": "門市交寄"}
            for field, label in labels.items():
                st.caption(f"{label}　{time_label(row.get(field))}")
            if row.get("pickup_window"):
                st.caption("本次收件時段　" + row["pickup_window"])
        with b:
            st.markdown("**交班紀錄**")
            with st.form(key + "_note_" + str(row["id"])):
                options = ["待確認", "處理中", "已結案"]
                status = st.radio("處理狀態", options, index=options.index(row["internal_status"]), horizontal=True)
                note = st.text_area("備註與下一步", placeholder="例如：已聯絡窗口，15:30 再確認。請勿填個資。")
                st.caption("內部結案不代表物流已完成交接。")
                if st.form_submit_button("儲存交班紀錄", type="primary"):
                    add_note(db, row["id"], status, note)
                    st.session_state.note_saved = f"{row['order_id']} · {row['package_id']}（{status}）"
                    st.session_state.pop("handoff", None)
                    st.rerun()
            records = history(db, row["id"])
            with st.expander(f"查看歷次紀錄（{len(records)}）"):
                if not records:
                    st.caption("尚無交班紀錄。")
                for record in records:
                    st.caption(time_label(record["created_at"]) + " · " + record["status"])
                    st.write(record["note"] or "未填備註")
