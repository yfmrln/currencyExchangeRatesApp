import pandas as pd
import yfinance as yf
import altair as alt
import streamlit as st

st.set_page_config(page_title='為替相場確認アプリ', layout='wide')
st.title('為替相場確認アプリ')
st.write('米ドル・英ポンド・ユーロ・スイスフラン・カナダドル・オーストラリアドル・韓国ウォンの対円レートを確認します。')

currency_map = {
    '米ドル (USD)': 'USDJPY=X',
    '英ポンド (GBP)': 'GBPJPY=X',
    'ユーロ (EUR)': 'EURJPY=X',
    'スイスフラン (CHF)': 'CHFJPY=X',
    'カナダドル (CAD)': 'CADJPY=X',
    'オーストラリアドル (AUD)': 'AUDJPY=X',
    '韓国ウォン (KRW)': 'KRWJPY=X',
}

st.sidebar.header('表示設定')
selected_currencies = st.sidebar.multiselect(
    '通貨を選択してください',
    list(currency_map.keys()),
    default=list(currency_map.keys())
)

days = st.sidebar.slider('過去何日分のレートを表示するか', 1, 90, 20)

@st.cache_data
def fetch_rates(symbols, days):
    df = pd.DataFrame()
    for label, symbol in symbols.items():
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period=f'{days}d', interval='1d')
        hist = hist[['Close']].rename(columns={'Close': label})
        df = pd.concat([df, hist], axis=1)

    if not df.empty:
        df.index = pd.to_datetime(df.index)
        df = df.sort_index()
    return df

if not selected_currencies:
    st.warning('調べたい通貨を最低1つ選択してください。')
else:
    symbols = {name: currency_map[name] for name in selected_currencies}
    data = fetch_rates(symbols, days)

    if data.empty:
        st.error('データの取得に失敗しました。時間をおいて再度お試しください。')
    else:
        latest = data.tail(1).T.rename(columns={data.index[-1]: '最新レート(円)'})
        latest['前日比(円)'] = data.diff().iloc[-1].round(4)
        latest['変化率(%)'] = (data.pct_change().iloc[-1] * 100).round(2)
        latest_display = latest.reset_index().rename(columns={'index': '通貨'})

        st.subheader('最新の対円レート')
        st.dataframe(latest_display, use_container_width=True)

        chart_data = data.reset_index().melt(id_vars='Date', var_name='通貨', value_name='レート(円)')
        chart_data = chart_data.rename(columns={'Date': '日付'})
        chart = (
            alt.Chart(chart_data)
            .mark_line(point=True)
            .encode(
                x=alt.X('日付:T', title='日付'),
                y=alt.Y('レート(円):Q', title='レート(円)'),
                color='通貨:N',
                tooltip=['日付:T', '通貨:N', alt.Tooltip('レート(円):Q', format='.4f')]
            )
            .properties(height=450)
        )

        st.subheader(f'過去 {days} 日間の為替推移')
        st.altair_chart(chart, use_container_width=True)

        st.write('---')
        st.write('データはYahoo Financeから取得しています。')
