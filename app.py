"""
Tra triệu chứng thú y — CƠ SỞ DỮ LIỆU TỰ SOẠN + lưu tự động qua GitHub API.
- Không cấu hình GitHub  → chế độ CỤC BỘ: sửa trong phiên, lưu bằng nút Tải xuống.
- Có cấu hình GitHub      → nút Lưu/Xóa commit thẳng diseases.json lên repo,
                            và app nạp dữ liệu từ GitHub khi khởi động.

Streamlit Secrets cần đặt (chế độ GitHub):
    GITHUB_TOKEN  = "github_pat_..."          # fine-grained, quyền Contents: Read and write
    GITHUB_REPO   = "tachaupttt-svg/ten-repo" # owner/repo
    GITHUB_BRANCH = "main"                     # tùy chọn, mặc định main
    GITHUB_PATH   = "diseases.json"            # tùy chọn, mặc định diseases.json
"""

import base64
import json
import os
import re
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Tra triệu chứng thú y", page_icon="🐾", layout="centered")

DB_PATH = os.path.join(os.path.dirname(__file__), "diseases.json")
SPECIES_ALL = ["Chó", "Mèo", "Gia cầm", "Lợn", "Bò", "Khác"]
URG = {
    "emergency": ("Khẩn cấp — đến bác sĩ thú y ngay", "#B23A2E"),
    "soon": ("Nên khám sớm trong 24–48h", "#B77514"),
    "monitor": ("Có thể theo dõi tại nhà", "#2E7D5B"),
}
MED_COLS = ["drug", "dose", "route", "frequency", "note"]

# ── GitHub persistence ───────────────────────────────────────────────
def gh_config():
    tok = st.secrets.get("GITHUB_TOKEN", "")
    repo = st.secrets.get("GITHUB_REPO", "")
    if not tok or not repo:
        return None
    return {
        "token": tok,
        "repo": repo,
        "branch": st.secrets.get("GITHUB_BRANCH", "main"),
        "path": st.secrets.get("GITHUB_PATH", "diseases.json"),
    }


def _gh_headers(cfg):
    return {
        "Authorization": f"Bearer {cfg['token']}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def gh_get(cfg):
    """Trả về (data, sha). (None, None) nếu file chưa tồn tại."""
    url = f"https://api.github.com/repos/{cfg['repo']}/contents/{cfg['path']}"
    r = requests.get(url, headers=_gh_headers(cfg), params={"ref": cfg["branch"]}, timeout=15)
    if r.status_code == 404:
        return None, None
    r.raise_for_status()
    j = r.json()
    data = json.loads(base64.b64decode(j["content"]).decode("utf-8"))
    return data, j["sha"]


def gh_put(cfg, db, message):
    """Commit diseases.json mới lên repo."""
    url = f"https://api.github.com/repos/{cfg['repo']}/contents/{cfg['path']}"
    _, sha = gh_get(cfg)
    content = json.dumps(db, ensure_ascii=False, indent=2).encode("utf-8")
    payload = {
        "message": message,
        "content": base64.b64encode(content).decode("ascii"),
        "branch": cfg["branch"],
    }
    if sha:
        payload["sha"] = sha
    r = requests.put(url, headers=_gh_headers(cfg), json=payload, timeout=20)
    r.raise_for_status()
    return True


def load_local():
    try:
        with open(DB_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def initial_load():
    cfg = gh_config()
    if cfg:
        try:
            data, _ = gh_get(cfg)
            if data is not None:
                return data
        except Exception as e:
            st.warning(f"Không tải được từ GitHub ({e}). Dùng bản cục bộ.")
    return load_local()


def persist(message):
    """Lưu session_state.db. GitHub nếu có cấu hình, ngược lại chỉ giữ trong phiên."""
    cfg = gh_config()
    if not cfg:
        return None  # chế độ cục bộ
    try:
        gh_put(cfg, st.session_state.db, message)
        return True
    except Exception as e:
        st.error(f"Lưu lên GitHub thất bại: {e}")
        return False


# ── CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
  .stApp { background:#EEF2F0; }
  .vt-head { background:#16332E; color:#EAF2EF; padding:20px 22px; border-radius:14px; margin-bottom:16px; }
  .vt-head h1 { font-size:24px; margin:4px 0 2px; }
  .vt-head p  { opacity:.8; margin:0; font-size:13.5px; }
  .vt-card { background:#fff; border:1px solid #DCE4E1; border-radius:14px; padding:15px 17px; margin-bottom:13px; }
  .vt-pill { display:inline-block; color:#fff; font-size:12px; font-weight:700; padding:3px 10px; border-radius:999px; }
  .vt-chip { display:inline-block; font-size:12.5px; padding:3px 9px; border-radius:8px; margin:0 4px 4px 0; }
  .vt-hit  { background:#E7F3EC; border:1px solid #B9DEC8; color:#2E7D5B; font-weight:600; }
  .vt-oth  { background:#F7FAF9; border:1px solid #DCE4E1; color:#7A8A84; }
  .vt-med  { background:#F7FAF9; border-radius:10px; padding:9px 12px; margin-bottom:7px; }
  .vt-note { color:#B77514; font-size:12.5px; margin-top:3px; }
  .vt-foot { color:#5A6B65; font-size:12px; line-height:1.6; border-top:1px solid #DCE4E1; padding-top:12px; margin-top:16px; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="vt-head">
  <div style="font-size:12px;letter-spacing:2px;text-transform:uppercase;opacity:.7">Công cụ tham khảo thú y · dữ liệu tự soạn</div>
  <h1>Tra triệu chứng → bệnh khả dĩ</h1>
  <p>So trùng triệu chứng với cơ sở dữ liệu đã kiểm duyệt. Không cần internet.</p>
</div>
""", unsafe_allow_html=True)

if "db" not in st.session_state:
    st.session_state.db = initial_load()
db = st.session_state.db
GH_ON = gh_config() is not None


def all_symptoms(species=None):
    s = set()
    for d in db:
        if species and species != "Tất cả" and species not in d.get("species", []):
            continue
        s.update(d.get("symptoms", []))
    return sorted(s)


def slugify(name):
    base = re.sub(r"[^a-z0-9]+", "-", name.lower().strip()).strip("-") or "benh"
    ids = {d["id"] for d in db}
    sid, i = base, 2
    while sid in ids:
        sid, i = f"{base}-{i}", i + 1
    return sid


def render_disease(d, hits=None):
    hits = hits or set()
    label, color = URG.get(d.get("urgency", ""), ("", "#5A6B65"))
    pill = f'<span class="vt-pill" style="background:{color}">{label}</span>' if label else ""
    chips = ""
    for s in d.get("symptoms", []):
        cls = "vt-hit" if s in hits else "vt-oth"
        chips += f'<span class="vt-chip {cls}">{s}</span>'
    meds = ""
    for m in d.get("medications", []):
        line = " · ".join(x for x in [
            f'<b>Liều:</b> {m.get("dose")}' if m.get("dose") and m.get("dose") != "-" else "",
            m.get("route") if m.get("route") and m.get("route") != "-" else "",
            m.get("frequency") if m.get("frequency") and m.get("frequency") != "-" else "",
        ] if x)
        note = f'<div class="vt-note">⚠ {m["note"]}</div>' if m.get("note") else ""
        meds += (f'<div class="vt-med"><b>{m.get("drug","")}</b>'
                 f'<div style="color:#5A6B65;font-size:13px;margin-top:2px">{line}</div>{note}</div>')
    meds_block = (f'<div style="border-top:1px solid #DCE4E1;padding-top:9px;margin-top:6px">'
                  f'<div style="font-size:12px;font-weight:700;text-transform:uppercase;color:#5A6B65;'
                  f'margin-bottom:7px">Thuốc tham khảo</div>{meds}</div>') if meds else ""
    diag = ("<div style='margin-top:8px;font-size:13.5px'><b>Xét nghiệm đề xuất:</b> "
            + "; ".join(d.get("diagnostics", [])) + "</div>") if d.get("diagnostics") else ""
    red = ("<div style='margin-top:8px;font-size:13.5px;color:#B23A2E'><b>Dấu hiệu cấp cứu:</b> "
           + "; ".join(d.get("redFlags", [])) + "</div>") if d.get("redFlags") else ""
    st.markdown(
        f'<div class="vt-card">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px">'
        f'<h3 style="margin:0;font-size:18px">{d.get("name","")}</h3>{pill}</div>'
        f'<p style="margin:7px 0 9px;font-size:14px">{d.get("summary","")}</p>'
        f'<div>{chips}</div>{diag}{meds_block}{red}</div>',
        unsafe_allow_html=True,
    )


tab_look, tab_manage = st.tabs(["🔎 Tra cứu", "🗂 Quản lý dữ liệu"])

# ── TAB TRA CỨU ──────────────────────────────────────────────────────
with tab_look:
    if not db:
        st.info("Cơ sở dữ liệu trống. Sang tab Quản lý dữ liệu để thêm bệnh.")
    else:
        sp = st.selectbox("Loài", ["Tất cả"] + SPECIES_ALL)
        chosen = st.multiselect("Chọn các triệu chứng quan sát được", all_symptoms(sp))
        if st.button("Tra cứu", type="primary", use_container_width=True):
            if not chosen:
                st.warning("Chọn ít nhất một triệu chứng.")
            else:
                sel = set(chosen)
                ranked = []
                for d in db:
                    if sp != "Tất cả" and sp not in d.get("species", []):
                        continue
                    dsym = set(d.get("symptoms", []))
                    hits = sel & dsym
                    if hits:
                        coverage = len(hits) / len(dsym) if dsym else 0
                        ranked.append((len(hits), coverage, d, hits))
                ranked.sort(key=lambda x: (x[0], x[1]), reverse=True)
                if not ranked:
                    st.info("Không có bệnh nào khớp triệu chứng đã chọn.")
                else:
                    st.caption(f"{len(ranked)} bệnh khả dĩ (xếp theo số triệu chứng trùng).")
                    for n_hit, cov, d, hits in ranked:
                        st.markdown(
                            f'<div style="font-size:13px;color:#2E7D5B;font-weight:600;margin:2px 0">'
                            f'Khớp {n_hit}/{len(chosen)} triệu chứng đã chọn</div>',
                            unsafe_allow_html=True)
                        render_disease(d, hits)

# ── TAB QUẢN LÝ ──────────────────────────────────────────────────────
with tab_manage:
    if GH_ON:
        st.success(f"🟢 Đồng bộ GitHub: `{gh_config()['repo']}` — nút Lưu/Xóa commit thẳng lên repo.")
        if st.button("🔄 Tải lại từ GitHub"):
            st.session_state.db = initial_load()
            st.rerun()
    else:
        st.warning("🟡 Chế độ cục bộ (chưa cấu hình GitHub). Sửa xong dùng nút **Tải xuống** để lưu. "
                   "Xem hướng dẫn bật đồng bộ ở cuối tab.")

    st.caption(f"Đang có {len(db)} bệnh trong cơ sở dữ liệu.")
    names = ["➕ Thêm bệnh mới"] + [d["name"] for d in db]
    pick = st.selectbox("Chọn bệnh để sửa, hoặc thêm mới", names)
    editing = None if pick == "➕ Thêm bệnh mới" else next(d for d in db if d["name"] == pick)

    with st.form("disease_form"):
        name = st.text_input("Tên bệnh", value=editing["name"] if editing else "")
        species = st.multiselect("Loài áp dụng", SPECIES_ALL,
                                 default=editing["species"] if editing else [])
        urgency = st.selectbox("Mức độ khẩn", list(URG.keys()),
                               index=list(URG.keys()).index(editing["urgency"]) if editing else 2,
                               format_func=lambda k: URG[k][0])
        summary = st.text_area("Mô tả ngắn", value=editing.get("summary", "") if editing else "")

        existing_syms = all_symptoms()
        cur_syms = editing.get("symptoms", []) if editing else []
        picked_syms = st.multiselect("Triệu chứng (chọn từ danh sách sẵn có)",
                                     sorted(set(existing_syms) | set(cur_syms)), default=cur_syms)
        new_syms = st.text_input("Thêm triệu chứng mới (phân cách bằng dấu phẩy)", "")

        diagnostics = st.text_area("Xét nghiệm/thăm khám đề xuất (mỗi dòng 1 mục)",
                                   value="\n".join(editing.get("diagnostics", [])) if editing else "")
        red_flags = st.text_area("Dấu hiệu cấp cứu (mỗi dòng 1 mục)",
                                 value="\n".join(editing.get("redFlags", [])) if editing else "")

        st.markdown("**Thuốc tham khảo**")
        med_seed = editing.get("medications", []) if editing else []
        med_df = pd.DataFrame(med_seed, columns=MED_COLS) if med_seed else pd.DataFrame(columns=MED_COLS)
        med_edit = st.data_editor(med_df, num_rows="dynamic", use_container_width=True,
                                  column_config={
                                      "drug": "Thuốc", "dose": "Liều (mg/kg)",
                                      "route": "Đường dùng", "frequency": "Tần suất", "note": "Lưu ý"})

        submitted = st.form_submit_button("💾 Lưu bệnh", type="primary")

    if submitted:
        syms = list(dict.fromkeys(picked_syms + [s.strip() for s in new_syms.split(",") if s.strip()]))
        meds = [{c: (str(row.get(c, "")).strip()) for c in MED_COLS}
                for _, row in med_edit.iterrows()
                if str(row.get("drug", "")).strip()]
        record = {
            "id": editing["id"] if editing else slugify(name or "benh-moi"),
            "name": name.strip(),
            "species": species,
            "urgency": urgency,
            "symptoms": syms,
            "summary": summary.strip(),
            "diagnostics": [x.strip() for x in diagnostics.splitlines() if x.strip()],
            "medications": meds,
            "redFlags": [x.strip() for x in red_flags.splitlines() if x.strip()],
        }
        if not record["name"]:
            st.error("Tên bệnh không được để trống.")
        else:
            if editing:
                for i, d in enumerate(db):
                    if d["id"] == editing["id"]:
                        db[i] = record
                action = f"Cập nhật bệnh: {record['name']}"
            else:
                db.append(record)
                action = f"Thêm bệnh: {record['name']}"
            st.session_state.db = db
            ok = persist(action)
            if ok is True:
                st.success(f"Đã lưu “{record['name']}” và commit lên GitHub.")
            elif ok is None:
                st.success(f"Đã lưu “{record['name']}” trong phiên. Nhớ Tải xuống JSON để giữ vĩnh viễn.")

    if editing:
        if st.button(f"🗑 Xóa bệnh “{editing['name']}”"):
            st.session_state.db = [d for d in db if d["id"] != editing["id"]]
            ok = persist(f"Xóa bệnh: {editing['name']}")
            if ok is True:
                st.success("Đã xóa và commit lên GitHub.")
            elif ok is None:
                st.success("Đã xóa trong phiên. Tải xuống JSON để cập nhật repo.")
            st.rerun()

    st.divider()
    st.download_button("⬇ Tải xuống diseases.json",
                       data=json.dumps(db, ensure_ascii=False, indent=2),
                       file_name="diseases.json", mime="application/json",
                       use_container_width=True)
    up = st.file_uploader("Nhập diseases.json (thay toàn bộ dữ liệu)", type="json")
    if up and st.button("Áp dụng file đã tải lên"):
        try:
            st.session_state.db = json.load(up)
            persist("Nhập lại toàn bộ diseases.json")
            st.success("Đã nạp dữ liệu mới.")
            st.rerun()
        except Exception:
            st.error("File JSON không hợp lệ.")

    if not GH_ON:
        with st.expander("⚙ Cách bật lưu tự động qua GitHub"):
            st.markdown(
                "1. Tạo **fine-grained personal access token** với quyền *Contents: Read and write* trên repo chứa app.\n"
                "2. Trong **Streamlit → Settings → Secrets**, thêm:\n"
                "```toml\n"
                'GITHUB_TOKEN = "github_pat_..."\n'
                'GITHUB_REPO  = "tachaupttt-svg/ten-repo"\n'
                'GITHUB_BRANCH = "main"\n'
                'GITHUB_PATH  = "diseases.json"\n'
                "```\n"
                "3. Deploy lại. Từ đó nút Lưu/Xóa sẽ commit thẳng lên repo."
            )

st.markdown(
    '<div class="vt-foot">Công cụ chỉ mang tính <b>tham khảo</b>, không thay thế chẩn đoán, kê đơn '
    'hay khám trực tiếp của bác sĩ thú y. Liều thuốc là khoảng gợi ý và phải được bác sĩ xác nhận theo '
    'cân nặng, giống và tình trạng cụ thể của con vật.</div>',
    unsafe_allow_html=True,
)
