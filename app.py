import json
import random
import streamlit as st
from datetime import datetime
from pathlib import Path

st.set_page_config(page_title="英単語クイズ（12問）", page_icon="📚")

WORDS_FILE = "words.json"

# ----------------- ユーティリティ -----------------
@st.cache_data
def load_words():
    path = Path(WORDS_FILE)
    if not path.exists():
        st.warning(f"{WORDS_FILE} が見つかりません。サンプルを作成してください。")
        return []
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)

def make_quiz_set(all_words, n=12, seed=None):
    if seed is not None:
        random.seed(seed)
    pool = all_words[:]
    random.shuffle(pool)
    return pool[:min(n, len(pool))]

def normalize(s):
    return s.strip().lower()

def reset_answers():
    for k in list(st.session_state.keys()):
        if k.startswith("ans-"):
            del st.session_state[k]

# ----------------- 初期化 -----------------
if "quiz_set" not in st.session_state:
    st.session_state.quiz_set = []
if "mode" not in st.session_state:
    st.session_state.mode = "日→英"
if "started" not in st.session_state:
    st.session_state.started = False
if "student" not in st.session_state:
    st.session_state.student = ""
if "seed" not in st.session_state:
    st.session_state.seed = random.randint(0, 10**9)

words = load_words()

# ----------------- ヘッダー -----------------
st.title("📚 英単語クイズ（12問）")
st.caption("生徒向け・スマホOK／ランダム12問・採点・間違いだけ再挑戦")

# ----------------- 基本設定 -----------------
col1, col2 = st.columns([2,1])
with col1:
    st.session_state.student = st.text_input("お名前（記録用・任意）", value=st.session_state.student, placeholder="例）S. Suzuki")
with col2:
    st.session_state.mode = st.radio("出題方向", ["日→英", "英→日"], index=0 if st.session_state.mode=="日→英" else 1)

st.markdown("---")

# ----------------- スタート／新規セット -----------------
start_cols = st.columns(3)
with start_cols[0]:
    if st.button("▶️ 12問でスタート（新しく選ぶ）", use_container_width=True):
        reset_answers()
        st.session_state.seed = random.randint(0, 10**9)
        st.session_state.quiz_set = make_quiz_set(words, n=12, seed=st.session_state.seed)
        st.session_state.started = True

with start_cols[1]:
    if st.button("🔄 別の12問を選び直す", use_container_width=True):
        reset_answers()
        st.session_state.seed = random.randint(0, 10**9)
        st.session_state.quiz_set = make_quiz_set(words, n=12, seed=st.session_state.seed)
        st.session_state.started = True

with start_cols[2]:
    if st.button("🧹 回答をリセット（同じ問題）", use_container_width=True):
        reset_answers()

# 案内
if not st.session_state.started or not st.session_state.quiz_set:
    st.info("「▶️ 12問でスタート」を押すと、ランダムに12問を出題します。")
    st.stop()

# ----------------- 出題（12問） -----------------
st.subheader(f"問題（{st.session_state.mode}）")

def ask_item(i, item, mode):
    if mode == "日→英":
        prompt = f"{i+1}. 「{item['jp']}」を英語で？"
        key = f"ans-{i}"
        ans = st.text_input(prompt, key=key, placeholder="英語で入力")
    else:
        prompt = f"{i+1}. 「{item['word']}」を日本語で？"
        key = f"ans-{i}"
        ans = st.text_input(prompt, key=key, placeholder="日本語で入力")
    return ans

for i, it in enumerate(st.session_state.quiz_set):
    ask_item(i, it, st.session_state.mode)

st.markdown("---")

# ----------------- 採点 -----------------
grade_col1, grade_col2, grade_col3 = st.columns(3)
graded_key = "graded"
if graded_key not in st.session_state:
    st.session_state[graded_key] = False

with grade_col1:
    grade = st.button("✅ 採点する", type="primary", use_container_width=True)
with grade_col2:
    retry_wrong = st.button("❗ 間違いだけでもう一度", use_container_width=True)
with grade_col3:
    new_round = st.button("🎲 新しい12問でやり直し", use_container_width=True)

# 採点処理
if grade:
    wrong, correct_cnt = [], 0
    for i, it in enumerate(st.session_state.quiz_set):
        ans = st.session_state.get(f"ans-{i}", "").strip()
        if st.session_state.mode == "日→英":
            ok = (normalize(ans) == normalize(it["word"]))
            correct = it["word"]
            shown_q = it["jp"]
        else:
            ok = (ans.strip() == it["jp"])
            correct = it["jp"]
            shown_q = it["word"]
        if ok:
            correct_cnt += 1
        else:
            wrong.append((i, shown_q, ans, correct))

    total = len(st.session_state.quiz_set)
    st.success(f"スコア：{correct_cnt} / {total}（正答率 {round(correct_cnt/total*100,1)}%）")

    if wrong:
        st.warning("間違えた問題：")
        for _, q, ans, correct in wrong:
            st.write(f"- 問題「{q}」｜あなたの回答「{ans or '（未入力）'}」→ 正解「{correct}」")
    else:
        st.balloons()
        st.write("🎉 全問正解！すばらしい！")

    st.session_state[graded_key] = True
    st.session_state["last_wrong_indices"] = [idx for idx, *_ in wrong]

# 間違いだけ再挑戦
if retry_wrong:
    indices = st.session_state.get("last_wrong_indices", [])
    if not indices:
        st.info("直近の採点で間違いがありません。先に「採点する」を押してください。")
    else:
        # 間違えた問題のみで新たなセットを作る
        st.session_state.quiz_set = [st.session_state.quiz_set[i] for i in indices]
        reset_answers()
        st.session_state[graded_key] = False
        st.experimental_rerun()

# 新しい12問
if new_round:
    reset_answers()
    st.session_state.seed = random.randint(0, 10**9)
    st.session_state.quiz_set = make_quiz_set(words, n=12, seed=st.session_state.seed)
    st.session_state[graded_key] = False
    st.experimental_rerun()

# ちょいメモ
st.caption(f"問題数：{len(st.session_state.quiz_set)}｜{datetime.now().strftime('%Y/%m/%d %H:%M')}")

