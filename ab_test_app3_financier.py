import streamlit as st
import pandas as pd
import random
import os
import threading
import uuid
import base64
from pathlib import Path
from scipy.stats import ttest_ind, sem, t
import matplotlib.pyplot as plt
import numpy as np

# ============================================================
# 1. 設定
# ============================================================
BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / 'ab_test_data.csv'
CLOSED_FILE = BASE_DIR / 'experiment_closed.flag'
IMAGE_FILE = BASE_DIR / 'data' / 'financier.png'

# False: 各学生を確率1/2で割付（リンクを開くだけ）
# True : 匿名参加番号1～30を使い、A・B各15名に割付
USE_PARTICIPANT_CODES = False
N_STUDENTS = 30
ASSIGNMENT_SEED = 20261130  # 番号方式の割付用。実験途中で変更しない
ALPHA = 0.05
COLUMNS = ['response_id', 'ad_type', 'score', 'timestamp']

st.set_page_config(page_title='濃厚バターフィナンシェ', page_icon='🍰', layout='centered')

# 複数の学生が同時にCSVを書き換えないようにする（1サーバー・1プロセス用）
@st.cache_resource
def get_lock():
    return threading.Lock()

lock = get_lock()


def read_data():
    if DATA_FILE.exists():
        return pd.read_csv(DATA_FILE, dtype={'response_id': str})
    return pd.DataFrame(columns=COLUMNS)


def save_response(response_id, ad_type, score):
    with lock:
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
# 2. 商品ページのデザイン（前回のHTML版に準拠）
# ============================================================
st.markdown('''
<style>
.stApp {background:#f5f2ed; color:#312b26;}
.block-container {max-width:1080px; padding-top:2.2rem; padding-bottom:2rem;}
.shop-header {background:#fffdf9; border:1px solid #e8e0d6; border-radius:12px;
 padding:17px 22px; display:flex; justify-content:space-between; align-items:center; gap:10px;}
.brand {font:25px Georgia,serif; letter-spacing:.12em; color:#60432d;}
.brand small {display:block; font:11px sans-serif; letter-spacing:.17em; color:#80766c; margin-top:6px;}
.shop-note,.crumb {font-size:12px;color:#80766c;}
.crumb {margin:16px 0 10px;}
.product {display:grid;grid-template-columns:1fr 1fr;background:#fffdf9;
 border:1px solid #e8e0d6;border-radius:16px;overflow:hidden;box-shadow:0 8px 28px #63442609;}
.product-img {width:100%;height:100%;min-height:350px;object-fit:cover;display:block;background:#eadbc8;}
.details {padding:28px 30px;display:flex;flex-direction:column;min-width:0;color:#312b26;}
.eyebrow {font-size:11px;letter-spacing:.18em;color:#8a603b;font-weight:700;}
.details h1 {font-size:clamp(22px,3vw,32px);line-height:1.4;margin:8px 0 3px;padding:0;color:#312b26;}
.subtitle,.pack {font-size:13px;color:#80766c;}
.desc {font-size:14px;line-height:1.85;margin:18px 0 10px;}
.social {min-height:65px;display:flex;flex-direction:column;justify-content:center;gap:4px;}
.stars {font-size:17px;color:#aa6d20;letter-spacing:.06em;}
.reviews {font-size:13px;color:#6d6259;letter-spacing:0;margin-left:7px;}
.rank {font-size:12px;font-weight:700;color:#8a4c25;background:#f7ead8;border:1px solid #efd6b6;
 border-radius:4px;padding:3px 9px;align-self:flex-start;}
.pricing {margin-top:auto;padding-top:10px;border-top:1px solid #e8e0d6;}
.reference {min-height:27px;display:flex;align-items:center;gap:11px;font-size:14px;}
.reference del {color:#877a6d;}.off {color:#a44c35;background:#f9e9e2;padding:1px 8px;border-radius:4px;font-weight:700;font-size:12px;}
.price {font-size:43px;font-weight:800;line-height:1.25;letter-spacing:-.045em;}
.price small {font-size:22px;margin-left:3px;letter-spacing:0;}
.tax {font-size:11px;font-weight:400;letter-spacing:0;color:#80766c;margin-left:10px;}
.pack {margin-top:8px;}
.question-label {font-size:11px;letter-spacing:.13em;color:#8a603b;font-weight:700;}
.question-title {font-size:19px;font-weight:700;color:#312b26;margin:6px 0;}
.question-hint {font-size:13px;color:#80766c;margin-bottom:8px;}
.scale-ends {display:flex;justify-content:space-between;gap:10px;font-size:12px;color:#80766c;}
[data-testid="stForm"] {background:#fffdf9;border:1px solid #e8e0d6;border-radius:16px;padding:20px 24px;}
[data-testid="stRadio"] [role="radiogroup"] {gap:8px;flex-wrap:wrap;}
[data-testid="stRadio"] [role="radiogroup"] > label {background:white;border:1px solid #d9cfc2;
 border-radius:8px;padding:8px 10px;min-height:40px;}
@media(max-width:700px) {.block-container{padding:1.5rem 1rem;} .product{grid-template-columns:1fr;}
 .product-img{min-height:0;aspect-ratio:1.45;} .details{padding:20px;} .price{font-size:37px;}
 .shop-header{padding:14px;} .brand{font-size:20px;} [data-testid="stForm"]{padding:15px;}}
</style>
''', unsafe_allow_html=True)


def show_product(ad_type):
    image_b64 = base64.b64encode(IMAGE_FILE.read_bytes()).decode('ascii')
    # B群にだけアンカリングと社会的証明を追加
    social = ''
    reference = ''
    if ad_type == 'B':
        social = '''<div class="stars">★★★★★<span class="reviews">4.8（1,280件）</span></div>
        <div class="rank">焼き菓子部門 人気 No.1</div>'''
        reference = '<del>通常 800円</del><span class="off">37.5% OFF</span>'

    st.markdown(f'''
<div class="shop-header"><div class="brand">ATELIER BEURRE<small>焼き菓子アトリエ</small></div><div class="shop-note">オンラインストア</div></div>
<div class="crumb">ホーム　›　焼き菓子　›　フィナンシェ</div>
<div class="product"><img class="product-img" src="data:image/png;base64,{image_b64}" alt="バターフィナンシェ4個の商品イメージ"><div class="details"><div class="eyebrow">FINANCIER AU BEURRE</div><h1>濃厚バターフィナンシェ</h1><div class="subtitle">4個入り</div><div class="desc">香ばしい焦がしバターとアーモンドの豊かな風味。外はさっくり、中はしっとりと焼き上げたフィナンシェです。</div><div class="social">{social}</div><div class="pricing"><div class="reference">{reference}</div><div class="price">500<small>円</small><span class="tax">税込・送料別</span></div><div class="pack">内容量：4個　／　個包装</div></div></div></div>
''', unsafe_allow_html=True)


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

    summary = df.groupby('ad_type')['score'].agg(['count', 'mean', 'std', 'var']).reindex(['A', 'B'])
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

    st.subheader('平均の差のt検定（小標本・等分散を仮定・両側）')
    st.latex(r'H_0:\ \mu_A=\mu_B,\qquad H_1:\ \mu_A\neq\mu_B')
    st.caption('独立な2標本と共通の母分散を仮定します。n は標本サイズ、X̄ は標本平均、s² は不偏分散です。')
    st.write('① プールされた不偏分散（教科書の式9.22）')
    st.latex(r's_p^2=\frac{(n_A-1)s_A^2+(n_B-1)s_B^2}{n_A+n_B-2}')
    st.write('② 検定統計量（教科書の式9.25、平均差はB−A）')
    st.latex(r'T=\frac{\bar{X}_B-\bar{X}_A}{\sqrt{\frac{(n_A-1)s_A^2+(n_B-1)s_B^2}{n_A+n_B-2}}\sqrt{\frac{1}{n_A}+\frac{1}{n_B}}}')
    st.write('③ 自由度とp値')
    st.latex(r'\nu=n_A+n_B-2,\qquad T\mid H_0\sim t_\nu')
    st.latex(r'p=2\Pr(t_\nu\geq |t_{\mathrm{obs}}|)')
    st.caption('独立な正規母集団と等分散性の仮定の下では、帰無仮説の下で厳密にt分布に従います。今回の1～10点の離散データでは、t分布を用いた近似的な分析となります。')
    if len(a_data) >= 2 and len(b_data) >= 2:
        n_a, n_b = len(a_data), len(b_data)
        s2_a, s2_b = a_data.var(ddof=1), b_data.var(ddof=1)
        df_t = n_a + n_b - 2
        # 2群の不偏分散を自由度で加重平均する（等分散を仮定）
        sp2 = ((n_a - 1) * s2_a + (n_b - 1) * s2_b) / df_t
        se2 = sp2 * (1 / n_a + 1 / n_b)
        if np.isfinite(se2) and se2 > 0:
            t_stat, p_value = ttest_ind(b_data, a_data, equal_var=True)
            half = t.ppf(1 - ALPHA / 2, df_t) * np.sqrt(se2)
            st.write('実際のデータを代入した計算')
            st.latex(rf's_p^2=\frac{{({n_a}-1)\times {s2_a:.4f}+({n_b}-1)\times {s2_b:.4f}}}{{{n_a}+{n_b}-2}}\approx {sp2:.4f}')
            st.latex(rf'T=\frac{{{b_data.mean():.4f}-{a_data.mean():.4f}}}{{\sqrt{{{sp2:.4f}}}\sqrt{{\frac{{1}}{{{n_a}}}+\frac{{1}}{{{n_b}}}}}}}\approx {t_stat:.3f}')
            st.latex(rf'\nu={n_a}+{n_b}-2={df_t}')
            st.caption('表示した数値は丸めています。検定の計算には丸める前の数値を使用しています。')
            st.write(f'平均差（B−A）= {diff:+.2f} 点')
            st.write(f'平均差の95%信頼区間：[{diff-half:.2f}, {diff+half:.2f}]')
            st.write(f't値 = {t_stat:.3f}　／　自由度 = {df_t}')
            st.write(f'p値 = {p_value:.4g}')
            st.caption('p値：帰無仮説の下で、観測された検定統計量の絶対値以上に極端な値が得られる確率（上記のt分布を使用）。')
            if p_value < ALPHA:
                st.success('5%水準で統計的に有意な差が認められます。')
            else:
                st.info('5%水準で有意差は認められません。差がないと証明されたわけではありません。')
        else:
            st.warning('平均差の標準誤差が0、または計算不能のため、通常のt検定は計算できません。')
    else:
        st.warning('検定には各群で2件以上の回答が必要です。')
    st.caption('この実験が識別するのは、アンカリングと社会的証明を組み合わせた施策の効果です。実際の購入率への効果とは区別します。')

    # 教員用URLは閲覧専用・公開。匿名IDと回答時刻は表示・配布しない。
    if teacher:
        st.divider()
        st.subheader('これまでに記録された全データ')
        # 回答順も公開しないよう、群・点数で並べ替える。
        public_df = df[['ad_type', 'score']].sort_values(['ad_type', 'score']).reset_index(drop=True)
        st.dataframe(public_df, use_container_width=True)
        st.download_button('CSVダウンロード（R分析用）', public_df.to_csv(index=False).encode('utf-8-sig'),
                           file_name='financier_ab_results.csv', mime='text/csv')


# ============================================================
# 4. 教員画面（URL末尾に ?mode=teacher を追加）
# ============================================================
# 閲覧専用の結果画面。パスワードや終了操作は不要。
# URLを知っている人は集計と匿名の点数CSVを閲覧できます。
mode = st.query_params.get('mode')
if mode in ('teacher', 'results'):
    teacher_view = mode == 'teacher'
    st.caption('教員用・結果確認画面（閲覧専用）' if teacher_view else '学生用・結果確認画面（閲覧専用）')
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
    st.caption(f'予定人数：{N_STUDENTS}名')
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
    st.button('最新の結果に更新する', key='student_refresh')
    # クリック時も含め、毎回CSVから最新のデータを取得。
    with lock:
        df = read_data()
    show_results(df)
    st.stop()

# 未回答の学生にはA/Bいずれか一方だけを提示する。
show_product(st.session_state.ad_type)
with st.form('answer_form'):
    st.markdown('''<div class="question-label">QUESTION · 01</div><div class="question-title">この商品を、どのくらい購入したいと思いますか？</div><div class="question-hint">もしこの商品をオンラインストアで見かけたら、という想定で回答してください。正解はありません。</div>''', unsafe_allow_html=True)
    score = st.radio('購入意欲（1～10点）', options=list(range(1, 11)),
                     index=None, horizontal=True, label_visibility='collapsed')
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
        elif result == 'closed':
            st.rerun()

st.caption('授業用の架空の商品ページです。実際の注文・決済は行われません。氏名・学籍番号は取得しません。')
