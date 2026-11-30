import streamlit as st
import pandas as pd
import random
import os
import threading
import uuid
import base64
import hashlib
import json
import hmac
from html import escape
from pathlib import Path
from scipy.stats import ttest_ind, sem, t
import matplotlib.pyplot as plt
import numpy as np

# ============================================================
# 1. 設定
# ============================================================
BASE_DIR = Path(__file__).resolve().parent
# ★★★★★ 授業中に変更するのはここ ★★★★★
A_TITLE = '食品ロス削減に関するお知らせ'
A_MESSAGE = '食品廃棄量削減のため、対象商品を値引き販売しております。ご利用をお願いいたします。'

# 学生が考えたB案に、この2行を書き換えてください。
B_TITLE = 'おいしく食べて、食品ロス削減。'
B_MESSAGE = '今日の一品で、まだおいしい総菜を救いませんか。お財布にも、地球にもやさしい選択を。'

# 同じ文案で別の授業・実験を行う場合のみ番号を変更。
EXPERIMENT_ID = 'pop01'
# ★★★★★ 変更箇所はここまで ★★★★★

# 教員が保存する共有設定（全セッションで同じファイルを読む）
CONFIG_FILE = BASE_DIR / 'foodloss_pop_active.json'
DEFAULT_VERSION = hashlib.sha256(repr((EXPERIMENT_ID, A_TITLE, A_MESSAGE, B_TITLE, B_MESSAGE)).encode('utf-8')).hexdigest()[:12]

def read_config():
    if CONFIG_FILE.exists():
        return json.loads(CONFIG_FILE.read_text(encoding='utf-8'))
    return {'title': B_TITLE, 'message': B_MESSAGE, 'version': DEFAULT_VERSION}

def start_experiment(title, message):
    # 呼び出し元で共有ロックを取得する。毎回新しいIDを発行する。
    config = {'title': title, 'message': message, 'version': uuid.uuid4().hex[:12]}
    tmp = CONFIG_FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(config, ensure_ascii=False), encoding='utf-8')
    os.replace(tmp, CONFIG_FILE)
    return config

IMAGE_FILE = BASE_DIR / 'data' / 'foodloss.png' 

# False: 各学生を確率1/2で割付（リンクを開くだけ）
# True : 匿名参加番号1～30を使い、A・B各15名に割付
USE_PARTICIPANT_CODES = False
N_STUDENTS = 30
ASSIGNMENT_SEED = 20261130  # 番号方式の割付用。実験途中で変更しない
ALPHA = 0.05
COLUMNS = ['response_id', 'ad_type', 'score', 'timestamp']

st.set_page_config(page_title='スーパーの食品ロス削減', page_icon='🛒', layout='centered')

# 複数の学生が同時にCSVを書き換えないようにする（1サーバー・1プロセス用）
@st.cache_resource
def get_lock():
    return threading.Lock()

lock = get_lock()
with lock:
    config = read_config()
version = config['version']
DATA_FILE = BASE_DIR / f'foodloss_{version}.csv'
CLOSED_FILE = BASE_DIR / f'foodloss_{version}.flag'



def read_data():
    if DATA_FILE.exists():
        return pd.read_csv(DATA_FILE, dtype={'response_id': str})
    return pd.DataFrame(columns=COLUMNS)


def save_response(response_id, ad_type, score):
    with lock:
        if read_config()['version'] != version:
            return 'changed'
        if CLOSED_FILE.exists():
            return 'closed'
        df = read_data()
        if response_id in df['response_id'].values:
            return 'duplicate'
        new_row = pd.DataFrame([{
            'response_id': response_id,
            'ad_type': ad_type,
            'score': int(score),
            'timestamp': pd.Timestamp.now(tz='Asia/Tokyo').isoformat()
        }])
        df = pd.concat([df, new_row], ignore_index=True) if len(df) else new_row
        # 一時ファイルを経由してCSVを更新
        tmp = DATA_FILE.with_suffix('.tmp')
        df.to_csv(tmp, index=False)
        os.replace(tmp, DATA_FILE)
        return 'saved'


def balanced_group(number):
    groups = ['A'] * (N_STUDENTS // 2) + ['B'] * (N_STUDENTS - N_STUDENTS // 2)
    random.Random(ASSIGNMENT_SEED).shuffle(groups)
    return groups[number - 1]


# ============================================================
# 2. 売り場ページ（A/Bで異なるのは見出しと本文だけ）
# ============================================================
st.markdown('''<style>
.stApp {background:#f4f5ef;color:#26372c;}
.block-container {max-width:1100px;padding-top:2rem;padding-bottom:2rem;}
.market-header {display:flex;justify-content:space-between;align-items:center;background:#234b37;color:white;border-radius:12px;padding:17px 22px;gap:10px;}
.market-brand {font-size:22px;font-weight:750;letter-spacing:.08em;}
.market-hours {font-size:12px;text-align:right;}
.situation {font-size:14px;line-height:1.8;margin:16px 0;color:#405246;}
 .shelf {position:relative;container-type:inline-size;border-radius:10px;overflow:hidden;background:#fff;line-height:0;}
.shelf img {width:100%;height:auto;display:block;}
/* 写真の空白POPに合わせた相対位置。画像を切り抜かないこと。 */
.pop-copy {position:absolute;left:20%;top:12%;width:33%;height:26%;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:#303b29;gap:0.65cqw;transform:rotate(0deg);line-height:1.35;overflow:hidden;}
.pop-title {font-size:2.45cqw;font-weight:800;line-height:1.25;white-space:pre-line;overflow-wrap:anywhere;max-width:100%;}
.pop-message {font-size:1.55cqw;font-weight:500;line-height:1.43;white-space:pre-line;overflow-wrap:anywhere;max-width:100%;}
.pop-discount {font-size:1.95cqw;font-weight:800;color:#a53928;line-height:1.2;}
.shelf-note {padding:10px 16px;font-size:12px;color:#536254;background:white;}
.question-label {font-size:11px;letter-spacing:.13em;color:#42694d;font-weight:700;}
.question-title {font-size:19px;font-weight:700;color:#26372c;margin:6px 0;}
.question-hint {font-size:13px;color:#536254;margin-bottom:8px;}
.scale-ends {display:flex;justify-content:space-between;gap:10px;font-size:12px;color:#536254;}
[data-testid="stForm"] {background:#fff;border:1px solid #dce2d5;border-radius:14px;padding:20px 24px;}
[data-testid="stRadio"] [role="radiogroup"] {gap:8px;flex-wrap:wrap;}
[data-testid="stRadio"] [role="radiogroup"] > label {background:white;border:1px solid #dce2d5;border-radius:8px;padding:8px 10px;}
@media(max-width:700px){.block-container{padding:1.5rem 1rem;}.market-brand{font-size:18px;}}
</style>''', unsafe_allow_html=True)


@st.cache_data
def image_base64():
    return base64.b64encode(IMAGE_FILE.read_bytes()).decode('ascii')


def show_scene(title, message):
    # 画像は固定。文字のみ写真の空白POPに重ねる。
    title = escape(title)
    message = escape(message)
    st.markdown(f'''<div class="shelf"><img src="data:image/png;base64,{image_base64()}" alt="閉店前のスーパーの総菜売り場"><div class="pop-copy"><div class="pop-title">{title}</div><div class="pop-message">{message}</div><div class="pop-discount">対象商品 30% OFF</div></div></div>''', unsafe_allow_html=True)


def show_product(ad_type):
    title, message = (A_TITLE, A_MESSAGE) if ad_type == 'A' else (config['title'], config['message'])
    st.markdown('''<div class="market-header"><div class="market-brand">まちのスーパーマーケット</div><div class="market-hours">現在 20:00<br>閉店 21:00</div></div>
<div class="situation">あなたは午後8時、スーパーで買い物をしています。閉店まであと1時間。特に総菜を買う予定はなく、売り場の前を通り過ぎようとしています。ふと、目の前の売り場のPOPが目に入りました。</div>''', unsafe_allow_html=True)
    show_scene(title, message)
    st.caption('売り場の前にいるつもりで、写真を見てください。')


# ============================================================
# 3. データ分析（以前のコードと同じ pandas / scipy / matplotlib）
# ============================================================
def compute_ci(data, alpha=0.05):
    n = len(data)
    if n < 2:
        return None
    m = data.mean()
    half = t.ppf(1 - alpha / 2, df=n - 1) * sem(data)
    return m - half, m + half


def show_results(df, teacher=False):
    st.title('A/Bテストの実験結果')
    st.caption('成果指標：購入意欲（1～10点）')
    if df.empty:
        st.info('まだ回答がありません。')
        return

    summary = df.groupby('ad_type')['score'].agg(['count', 'mean', 'std']).reindex(['A', 'B'])
    summary['count'] = summary['count'].fillna(0).astype(int)
    a_data = df[df['ad_type'] == 'A']['score']
    b_data = df[df['ad_type'] == 'B']['score']
    diff = b_data.mean() - a_data.mean()
    col1, col2, col3, col4 = st.columns(4)
    col1.metric('回答人数', len(df))
    col2.metric('A群 平均', f'{a_data.mean():.2f}' if len(a_data) else '—')
    col3.metric('B群 平均', f'{b_data.mean():.2f}' if len(b_data) else '—')
    col4.metric('平均差 B−A', f'{diff:+.2f}' if pd.notna(diff) else '—')
    st.subheader('基本統計量')
    st.dataframe(summary.round(3), use_container_width=True)

    st.subheader('購入意欲の分布')
    col1, col2 = st.columns(2)
    with col1:
        fig1, ax1 = plt.subplots(figsize=(5, 3.6))
        bins = np.arange(0.5, 11.5, 1)
        ax1.hist(a_data, bins=bins, alpha=0.65, label='A', color='#527c9c')
        ax1.hist(b_data, bins=bins, alpha=0.65, label='B', color='#b28453')
        ax1.set_xticks(range(1, 11))
        ax1.set_xlabel('Purchase intention (score)')
        ax1.set_ylabel('Frequency')
        ax1.set_title('Histogram')
        ax1.legend()
        fig1.tight_layout()
        st.pyplot(fig1)
        plt.close(fig1)
    with col2:
        fig2, ax2 = plt.subplots(figsize=(5, 3.6))
        for position, data, color in [(1, a_data, '#527c9c'), (2, b_data, '#b28453')]:
            if len(data):
                ax2.boxplot([data], positions=[position], widths=0.5, patch_artist=True,
                            boxprops={'facecolor': color, 'alpha': 0.65})
                # 各回答も表示（横方向だけジッター）
                jitter = np.random.default_rng(0).uniform(-0.12, 0.12, len(data))
                ax2.scatter(position + jitter, data, color=color, s=15, alpha=0.8, zorder=3)
        ax2.set_xticks([1, 2], ['A', 'B'])
        ax2.set_xlim(0.5, 2.5)
        ax2.set_ylim(0.5, 10.5)
        ax2.set_ylabel('Purchase intention (score)')
        ax2.set_title('Boxplot & individual scores')
        fig2.tight_layout()
        st.pyplot(fig2)
        plt.close(fig2)

    st.subheader('平均購入意欲の95%信頼区間')
    for name, data in [('A', a_data), ('B', b_data)]:
        ci = compute_ci(data)
        if ci is not None:
            st.write(f'{name}群の平均：{data.mean():.2f} 点（95% CI: [{ci[0]:.2f}, {ci[1]:.2f}]）')
        else:
            st.write(f'{name}群：信頼区間の計算には2件以上の回答が必要です。')

    st.subheader('平均の差のt検定（小標本・等分散を仮定しない・両側）')
    st.latex(r'H_0:\mu_A=\mu_B,\qquad H_1:\mu_A\ne\mu_B')
    st.latex(r'T=\frac{\bar X_B-\bar X_A}{\sqrt{s_A^2/n_A+s_B^2/n_B}}')
    st.caption('n：標本サイズ、X̄：標本平均、s²：不偏分散。独立2標本を想定し、帰無仮説の下でt分布を用いて近似します。')
    if len(a_data) >= 2 and len(b_data) >= 2:
        va = a_data.var(ddof=1) / len(a_data)
        vb = b_data.var(ddof=1) / len(b_data)
        se2 = va + vb
        if se2 > 0:
            t_stat, p_value = ttest_ind(b_data, a_data, equal_var=False)
            df_t = se2**2 / (va**2 / (len(a_data)-1) + vb**2 / (len(b_data)-1))
            half = t.ppf(0.975, df_t) * np.sqrt(se2)
            st.write(f'平均差（B−A）= {diff:+.2f} 点')
            st.write(f'平均差の95%信頼区間：[{diff-half:.2f}, {diff+half:.2f}]')
            st.latex(r'T=\frac{'+f'{b_data.mean():.4f}-{a_data.mean():.4f}'+r'}{\sqrt{\frac{'+f'{a_data.var(ddof=1):.4f}'+r'}{'+str(len(a_data))+r'}+\frac{'+f'{b_data.var(ddof=1):.4f}'+r'}{'+str(len(b_data))+r'}}}'+f'\u2248 {t_stat:.3f}')
            st.latex(r'\nu=\frac{(s_A^2/n_A+s_B^2/n_B)^2}{(s_A^2/n_A)^2/(n_A-1)+(s_B^2/n_B)^2/(n_B-1)}')
            st.write(f't値 = {t_stat:.3f}　／　自由度 = {df_t:.2f}')
            st.write(f'p値 = {p_value:.4g}')
            st.caption('p値：帰無仮説の下で、観測された検定統計量と同程度以上に極端な値が得られる確率。')
            if p_value < ALPHA:
                st.success('5%水準で統計的に有意な差が認められます。')
            else:
                st.info('5%水準で有意差は認められません。差がないと証明されたわけではありません。')
        else:
            st.warning('平均差の標準誤差が0のため、通常のt検定は計算できません。')
    else:
        st.warning('検定には各群で2件以上の回答が必要です。')
    st.caption('この実験が識別するのは、売り場の見出し・本文を変更した施策の効果です。実際の購入率への効果とは区別します。')

    # 教員用URLの集計は公開。匿名IDと回答時刻は表示・配布しない。
    if teacher:
        st.divider()
        st.subheader('これまでに記録された全データ')
        # 回答順も公開しないよう、群・点数で並べ替える。
        public_df = df[['ad_type', 'score']].sort_values(['ad_type', 'score']).reset_index(drop=True)
        st.dataframe(public_df, use_container_width=True)
        st.download_button('CSVダウンロード（R分析用）', public_df.to_csv(index=False).encode('utf-8-sig'),
                           file_name='foodloss_ab_results.csv', mime='text/csv')


# ============================================================
# 4. 教員画面（URL末尾に ?mode=teacher を追加）
# ============================================================
# 結果閲覧は公開。文案の編集のみパスワードが必要。
# URLを知っている人は集計と匿名の点数CSVを閲覧できます。
# 文案変更後に以前のセッションの回答状態を引き継がない。
if st.session_state.get('experiment_version') != version:
    for key in ('ad_type', 'response_id', 'answer_form', 'shown_version'):
        st.session_state.pop(key, None)
    st.session_state.experiment_version = version

mode = st.query_params.get('mode')
if mode in ('teacher', 'results'):
    teacher_view = mode == 'teacher'
    st.caption('教員用画面' if teacher_view else '学生用・結果確認画面（閲覧専用）')
    if teacher_view:
        st.subheader('B案の文案を変更する')
        # 閲覧は公開、変更操作だけをパスワードで保護する。
        password = os.environ.get('ADMIN_PASSWORD', '')
        if not password:
            try:
                password = str(st.secrets.get('ADMIN_PASSWORD', ''))
            except Exception:
                password = ''
        entered = st.text_input('編集用パスワード', type='password', key='admin_password')
        authorized = bool(password) and hmac.compare_digest(entered.encode(), password.encode())
        if not password:
            st.info('文案変更には Secrets または環境変数に ADMIN_PASSWORD を設定してください。結果閲覧は可能です。')
        elif not authorized:
            st.info('文案を編集するにはパスワードを入力してください。')
        if authorized:
            st.caption('保存すると新しい実験を開始します。以前の回答は別CSVに保持されます。')
            with st.form('edit_copy_' + version):
                new_title = st.text_input('B案の見出し（24文字以内）', value=config['title'], max_chars=24)
                new_message = st.text_area('B案の本文（75文字以内）', value=config['message'], max_chars=75)
                confirm = st.checkbox('新しい実験を開始する（現在の集計を切り替える）')
                publish = st.form_submit_button('文案を保存して新しい実験を開始', type='primary')
            if publish:
                if not confirm or not new_title.strip() or not new_message.strip() or len(new_title.strip()) > 24 or len(new_message.strip()) > 75:
                    st.warning('見出し・本文を入力し、確認欄にチェックしてください。')
                else:
                    with lock:
                        if read_config()['version'] == version:
                            start_experiment(' '.join(new_title.split()), ' '.join(new_message.split()))
                    st.rerun()
        st.write('現在のB案：', config['title'])
        st.text(config['message'])
        with st.expander('現在のPOPを確認する（A案・B案）', expanded=False):
            st.caption('A案')
            show_scene(A_TITLE, A_MESSAGE)
            st.caption('B案')
            show_scene(config['title'], config['message'])
        if authorized:
            with st.expander('過去の実験CSVを取得する'):
                archives = sorted(p for p in BASE_DIR.glob('foodloss_*.csv') if p != DATA_FILE)
                if archives:
                    selected = st.selectbox('過去の実験', archives, format_func=lambda p: p.name)
                    with lock:
                        archived = pd.read_csv(selected)[['ad_type', 'score']].sort_values(['ad_type','score'])
                    st.download_button('過去のCSVをダウンロード', archived.to_csv(index=False).encode('utf-8-sig'), file_name=selected.name, mime='text/csv')
                else:
                    st.caption('過去の回答ファイルはありません。')
        st.divider()
    st.button('最新の結果に更新する', key='results_refresh')
    # Streamlitのボタン操作はスクリプト全体を再実行する。
    # ボタンの後で毎回CSVを読み直す（データをキャッシュしない）。
    with lock:
        df = read_data()
        closed = CLOSED_FILE.exists()
    if closed:
        st.info('回答受付は終了しています。')
    else:
        st.info('回答受付中：以下は途中集計です。全員の回答後に更新してください。')
    st.caption(f'予定人数：{N_STUDENTS}名 ｜ 実験：{EXPERIMENT_ID} / {version}')
    show_results(df, teacher=teacher_view)
    st.stop()


# ============================================================
# 5. 学生画面：ランダム割付 → 商品表示 → 回答記録
# ============================================================
# 旧版で受付終了済みの場合も、結果は必ず閲覧できる。
if CLOSED_FILE.exists():
    st.button('最新の結果に更新する', key='closed_refresh')
    with lock:
        df = read_data()
    st.info('回答受付は終了しています。')
    show_results(df)
    st.stop()

if 'ad_type' not in st.session_state:
    if USE_PARTICIPANT_CODES:
        st.title('授業用A/Bテスト')
        st.caption('教員から配布された匿名の参加番号を入力してください。氏名・学籍番号は不要です。')
        with st.form('participant_code'):
            code = st.text_input(f'参加番号（1～{N_STUDENTS}）')
            start = st.form_submit_button('実験を開始する')
        if not start:
            st.stop()
        if not code.isascii() or not code.isdigit() or not 1 <= int(code) <= N_STUDENTS:
            st.error('配布された参加番号を入力してください。')
            st.stop()
        number = int(code)
        st.session_state.response_id = f'code-{number:02d}'
        st.session_state.ad_type = balanced_group(number)
    else:
        # 以前のコードと同じ、確率1/2でランダム割付
        st.session_state.ad_type = random.choice(['A', 'B'])
        st.session_state.response_id = uuid.uuid4().hex

# CSVを確認してから商品を表示する。回答済みなら商品ページを再描画しない。
with lock:
    already_answered = st.session_state.response_id in read_data()['response_id'].values

if already_answered:
    st.success('回答を受け付けました。ご協力ありがとうございます。')
    st.info('以下は途中集計です。全員の回答が終わったら、更新ボタンを押してください。他の学生の回答前に結果を共有しないでください。')
    st.button('最新の結果に更新する／新しい実験へ', key='student_refresh')
    # クリック時も含め、毎回CSVから最新のデータを取得。
    with lock:
        df = read_data()
    show_results(df)
    st.stop()

# 未回答の学生にはA/Bいずれか一方だけを提示する。
st.button('教員が文案を変更した場合はこちらを押す', key='refresh_experiment')
show_product(st.session_state.ad_type)
with st.form('answer_form_' + version):
    st.markdown('''<div class="question-label">QUESTION · 01</div><div class="question-title">この売り場の総菜を、どのくらい購入したいと思いますか？</div><div class="question-hint">総菜売り場の前を通りかかった場面を想像して回答してください。正解はありません。</div>''', unsafe_allow_html=True)
    score = st.radio('購入意欲（1～10点）', options=list(range(1, 11)),
                     index=None, horizontal=True, label_visibility='collapsed', key='score_' + version)
    st.markdown('<div class="scale-ends"><span>1：まったく買いたくない</span><span>10：とても買いたい</span></div>', unsafe_allow_html=True)
    submitted = st.form_submit_button('回答を送信する', type='primary')
if submitted:
    if score is None:
        st.warning('1～10のいずれかを選択してください。')
    else:
        result = save_response(st.session_state.response_id, st.session_state.ad_type, score)
        if result in ('saved', 'duplicate'):
            # 次の実行ではCSVの回答済み判定が真になり、結果画面へ移る。
            st.rerun()
        elif result in ('closed', 'changed'):
            st.rerun()

st.caption('授業用の架空の売り場です。実際の購入は行われません。氏名・学籍番号は取得しません。')
